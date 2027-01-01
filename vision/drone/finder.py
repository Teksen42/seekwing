"""Looks for people while the drone flies, and writes each find in finds.jsonl.

    python3 -m vision.drone.finder <run folder>

seen.jsonl has one line per picture, with a box around everything that looked like a person. The ground station draws
them, and only a few become finds. "weaker" also has the low-confidence boxes that walkers.py uses. A find with
"kind": "bag" is something a person may have left behind.

The finder reads only what the drone itself has: the pictures, and where the drone believed it was. It never opens
truth.json, which has the right answers. With "detector": "trained" in config.json it uses the model from
train_model.py, and then it needs the packages in ~/drone-build/venv-model.

With "lower_m" in config.json the drone returns to each find after the search. The finder writes the places in
again.txt. At each place it measures the treetops from search altitude and writes a height that clears them in
heights.txt. The answers after the closer look go in answers.jsonl. answered.txt has two numbers: the finds answered so
far, and how many of them are people. If all are answered and none is a person, the drone searches once more, and the
places to return to after that go in again-2.txt.
"""

import faulthandler
import json
import os
import sys
import time
from collections import deque
from collections.abc import Callable, Sequence
from concurrent.futures import Executor, Future, ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import Any, NamedTuple, Self, cast

# NumPy starts one thread per core in every process, and they slow the simulator down. Must be set before NumPy is
# loaded.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import cv2
import numpy as np
from PIL import Image

from vision.drone.detector import Boxes, Detector, confidence_map, with_middles
from vision.drone.finding import Grid, look
from vision.drone.geometry import Camera, Place, Pose, pixel_to_place, place_to_pixel
from vision.drone.ground_map import GroundMap
from vision.drone.poses import Frame, attitude_at, camera_pose
from vision.drone.second_look import AGAIN, ANSWERED, FROM, OVER, SECOND_SEARCH, TILE, Answer, SecondLook, how_low
from vision.drone.spots import person_like
from vision.drone.treetops import Treetops
from vision.drone.walkers import Walkers
from vision.simulator.worlds import CAMERA_ABOVE_FEET, FIELD, FOV_DEG, HEIGHT, WIDTH

SMALLER = 2  # pictures are halved. A person is still large enough, and it is four times as fast.
CAMERA = Camera(WIDTH // SMALLER, HEIGHT // SMALLER, FOV_DEG)
GRID = Grid(north=(0, FIELD), east=(0, FIELD), cell=0.1)
# The method, its threshold, and whether to test the length and colours of a spot. That test needs a whole person in
# view, which is rare among trees. The values for the field were chosen with sweep.py. The forest has the method that
# found most people among 300 and 400 trees per hectare, with its threshold at 300.
SETTINGS = {"field": ("B", 35.0, True), "forest": ("A", 65.5, False)}
# The model trained-bags: trained on real photographs and on simulated people and things in great variety, from 40 and
# 25 m, with a name for bags. limits.py chose the thresholds on the forests in docs/results/model/both-steps. 0.40 finds
# three more of 250 people, but sends the drone back to 17 empty places per flight (docs/decision-log.md numbers 119, 135).
TRAINED = "A", 0.58
# The same for bags, which have a map of their own.
BAG = "A", 0.61
# A person who walks is recognised from many boxes on a line, so each box can be weaker (walkers.py, docs/decision-log.md
# number 120).
WEAKER = 0.4
MODEL = Path.home() / "drone-data/model/trained-bags/checkpoint_best_total.pth"
ROUTE_FLOWN = "route flown"  # the event when the drone turns for home
SEEN_FROM_ABOVE = "seen from above"  # the event when it has flown around a find at search altitude
AT_ONCE = 3  # pictures looked at in parallel, to keep up with a drone at five times real time
LEAST = 10  # pictures of a place before it can be a find. A place under the track is in about 28.
# Metres between two finds. Must be larger than NEAR in second_look.py. Otherwise a person beside a rucksack gets no
# find of their own, and is too far from the rucksack's find to count in the second look.
APART = 2.0

Config = dict[str, Any]  # config.json: how a flight was started. run.py writes it.
LookAt = Callable[[Path], dict[str, np.ndarray]]  # a picture to a map of confidence for each kind
LookCloser = Callable[[Path, tuple[int, int]], dict[str, Boxes]]  # a picture and the corner of a tile to boxes


class Lines:
    """The new lines of a file that another program is still writing."""

    def __init__(self, path: Path) -> None:
        self.path, self.read_to = path, 0

    def new(self) -> list[Any]:
        if not self.path.exists():
            return []
        with open(self.path, "rb") as file:
            file.seek(self.read_to)
            text = file.read()
        text = text[: text.rfind(b"\n") + 1]  # the last line may be half written
        self.read_to += len(text)
        return [json.loads(line) for line in text.splitlines()]


class Poses:
    """Where the drone believed it was, from the lines of flight.jsonl."""

    time: list[float]
    place: list[tuple[float, float, float]]  # north, east and altitude
    attitude: list[list[float]]

    def __init__(self) -> None:
        self.time, self.place, self.attitude = [], [], []

    @classmethod
    def of_flight(cls, folder: Path) -> Self:
        """The poses of a whole flight. During a flight the finder adds the lines as they are written."""
        poses = cls()
        for line in Lines(folder / "flight.jsonl").new():
            if "q" in line:
                poses.add(line)
        return poses

    def add(self, line: dict[str, Any]) -> None:
        self.time.append(line["time"])
        self.place.append((line["north"], line["east"], line["altitude"]))
        self.attitude.append(line["q"])

    def at(self, moment: float) -> Pose:
        after = int(np.clip(np.searchsorted(self.time, moment), 1, len(self.time) - 1))
        near = slice(after - 1, after + 1)
        time, place = np.array(self.time[near]), np.array(self.place[near])
        north, east, altitude = (np.interp(moment, time, place[:, i]) for i in range(3))
        return camera_pose(
            (north, east, altitude), attitude_at(moment, time, np.array(self.attitude[near])), CAMERA_ABOVE_FEET
        )


def look_for_people(picture: Image.Image, altitude: float, whole_person: bool = True) -> np.ndarray:
    """The RX score of each pixel of a full-size picture, in half size. With whole_person it is 0 outside the spots that
    could be a person."""
    small = np.asarray(picture.reduce(SMALLER))
    odd = look(CAMERA, [small], altitude)[0]
    return person_like(odd, small, altitude / CAMERA.focal) if whole_person else odd


def look_at_file(path: Path, altitude: float, whole_person: bool) -> np.ndarray:
    return look_for_people(Image.open(path), altitude, whole_person)


def only_persons(path: Path, altitude: float, whole_person: bool) -> dict[str, np.ndarray]:
    return {"person": look_at_file(path, altitude, whole_person)}


def trained_eyes() -> tuple[LookAt, LookCloser]:
    """Loads the trained model and returns two functions. One gives the confidence maps of a picture, in half size, for
    people and for bags. The other gives the boxes of both kinds in one tile of a picture, for the second look."""
    detector = Detector(MODEL)

    def look_at(path: Path) -> dict[str, np.ndarray]:
        (found,) = detector.found([np.asarray(Image.open(path).convert("RGB"))])
        return {
            kind: confidence_map((CAMERA.height, CAMERA.width), *with_middles(*boxes)) for kind, boxes in found.items()
        }

    def look_closer(path: Path, corner: tuple[int, int]) -> dict[str, Boxes]:
        left, top = corner
        tile = Image.open(path).convert("RGB").crop((left, top, left + TILE, top + TILE))
        return detector.found([np.asarray(tile)])[0]

    return look_at, look_closer


def marks(odd: np.ndarray, threshold: float) -> list[list[float]]:
    """A box around each spot over the threshold: left, top, width and height as shares of the picture, and the highest
    score."""
    number, labels, about, _ = cv2.connectedComponentsWithStats((odd > threshold).astype(np.uint8))
    height, width = odd.shape
    return [
        [
            round(left / width, 4),
            round(top / height, 4),
            round(wide / width, 4),
            round(high / height, 4),
            round(float(odd[labels == i].max()), 3),
        ]
        for i, (left, top, wide, high, _) in enumerate(about.tolist())
        if i > 0
    ]


class Find(NamedTuple):
    score: float
    north: float
    east: float
    file: str = ""  # the picture in which it was clearest. A candidate has none yet
    kind: str = "person"


class Search:
    """What has been found so far.

    A place over the threshold is a candidate. It becomes a find if it is still over the threshold when it has left the
    picture, because only then has every picture of it been counted.
    """

    candidates: list[Find]
    finds: list[Find]

    def __init__(self, method: str, threshold: float, least: float = LEAST, ground: GroundMap | None = None) -> None:
        self.ground, self.rules = ground or GroundMap(GRID), (method, threshold, least, APART)
        self.candidates, self.finds = [], []

    def add(self, odd: np.ndarray, pose: Pose, file: str) -> list[Find]:
        """Adds a picture to the map and returns the new finds."""
        self.ground.add(CAMERA, odd, pose, file)
        return self.after(pose)

    def after(self, pose: Pose) -> list[Find]:
        """The same when the picture is already on the map."""
        self.candidates += [
            Find(*place)
            for place in self.ground.new_finds(*self.rules, self.persons() + self.candidates, self.ground.changed)
        ]
        return self.decide([place for place in self.candidates if not in_picture(pose, place)])

    def decide(self, places: list[Find]) -> list[Find]:
        """Turns the candidates that are still over the threshold into finds, each at the highest place nearby."""
        before = len(self.finds)
        for place in list(places):
            self.candidates.remove(place)
            nearby = self.ground.around(place.north, place.east, APART / 2)
            self.finds += [
                Find(*best, self.ground.clearest(*best[1:]))
                for best in self.ground.new_finds(*self.rules, self.persons(), nearby)[:1]
            ]
        return self.finds[before:]

    def persons(self) -> list[Find]:
        """The finds that keep others away. A bag found in the first search must not hide its owner in the second."""
        return [find for find in self.finds if find.kind == "person"]


def middle_on_the_ground(pose: Pose, box: Sequence[float]) -> Place:
    left, top, width, height, _ = box
    return cast(
        Place,
        tuple(
            map(
                float,
                pixel_to_place(CAMERA, pose, (left + width / 2) * CAMERA.width, (top + height / 2) * CAMERA.height),
            )
        ),
    )


def those_who_walked(
    walkers: Walkers,
    finds: list[Find],
    taken: dict[str, float],
    drawn: dict[float, tuple[str, list[tuple[float, float, float]]]],
) -> list[Find]:
    """A find for each walker that has none, from the last picture of them. Search makes only one find per place, so a
    person who walks past an earlier find gets none there. taken maps the file name of a picture to its time. drawn maps
    the time to the file name and the boxes in it, as (score, north, east)."""
    new = []
    for walker in walkers.without_a_find([((find.north, find.east), taken[find.file]) for find in finds]):
        file, boxes = drawn[walker.last]
        new.append(Find(*min(boxes, key=lambda box: np.hypot(*np.subtract(box[1:], walker.way[-1]))), file))
    return new


def in_picture(pose: Pose, place: Find) -> bool:
    u, v = place_to_pixel(CAMERA, pose, place.north, place.east)
    return 0 <= u < CAMERA.width and 0 <= v < CAMERA.height


def bags_alone(bags: list[Find], finds: list[Find]) -> list[Find]:
    """The bags that are away from every person found. A rucksack that someone is wearing is not reported on its own."""
    return [
        Find(*bag[:4], kind="bag")
        for bag in bags
        if all(np.hypot(bag.north - find.north, bag.east - find.east) >= APART for find in finds)
    ]


def write_at_once(path: Path, text: str) -> None:
    """Writes a temporary file and renames it, because `fly` reads the file as soon as it exists."""
    half_done = path.with_suffix(".new")
    half_done.write_text(text)
    half_done.rename(path)


def ask_for_a_second_look(path: Path, finds: list[Find]) -> list[int]:
    """Writes the places to look at again, people before bags and the highest score first. On 28 of 30 flights the
    highest score was the person (order.py). Returns the order."""
    order = sorted(range(len(finds)), key=lambda i: (finds[i].kind == "bag", -finds[i].score))
    write_at_once(path, "".join(f"{round(finds[i].north, 2)} {round(finds[i].east, 2)}\n" for i in order))
    return order


def is_searching(pose: Pose, altitude: float) -> bool:
    """Whether the drone is at search altitude, and not on the way up or down."""
    return abs(pose.altitude - altitude) <= 3


class Finder:
    """What is known so far on one flight. Each picture is judged in the order it was taken: until the route is flown it
    is searched, and after that it belongs to the second look. If the second look finds nobody, the drone searches once
    more and looks again at what is new."""

    taken: dict[str, float]
    drawn: dict[float, tuple[str, list[tuple[float, float, float]]]]
    asked: list[int]
    order: list[int]
    from_above: deque[float]
    heights: list[float]

    def __init__(
        self,
        folder: Path,
        config: Config,
        settings: Sequence[Any],
        look_at: LookAt,
        look_closer: LookCloser | None,
        pool: Executor,
    ) -> None:
        self.folder, self.altitude, self.goes_lower = folder, config["altitude_m"], bool(config.get("lower_m"))
        self.threshold, self.look_at, self.look_closer, self.pool = settings[1], look_at, look_closer, pool
        self.poses, self.search, self.bags = Poses(), Search(*settings), Search(*BAG)
        self.walkers, self.treetops = Walkers(), Treetops()
        self.taken, self.drawn = {}, {}  # when each picture of the search was taken, and the boxes in it on the ground
        self.route_flown, self.second_search, self.down = np.inf, [np.inf, np.inf], False
        self.second_look, self.persons = SecondLook([], walkers=self.walkers), 0
        self.asked, self.order = [], []  # how many finds after each search, and the order they are looked at in
        # When the trees around each find had been seen from above, and the height chosen for each of these finds.
        self.from_above, self.heights = deque(), []

    def hear(self, line: dict[str, Any]) -> None:
        """Takes in one line of the flight log."""
        if "q" in line:
            self.poses.add(line)
        event = line.get("event")
        self.down |= event in ("landed", "failed")
        if self.goes_lower and event == ROUTE_FLOWN:
            self.route_flown = line["time"]
        if event in SECOND_SEARCH:
            self.second_search[SECOND_SEARCH.index(event)] = line["time"]
        if event == SEEN_FROM_ABOVE:
            self.from_above.append(line["time"])

    def is_searched(self, moment: float) -> bool:
        begins, ends = self.second_search
        return moment <= self.route_flown or begins < moment <= ends

    def start_looking(self, frame: Frame) -> Future[dict[str, np.ndarray]] | None:
        """Starts the detector on a picture from the search. It works on several at once, ahead of judge()."""
        return self.pool.submit(self.look_at, self.folder / frame["file"]) if self.is_searched(frame["time"]) else None

    def knows_the_pose_at(self, moment: float) -> bool:
        return bool(self.poses.time) and (self.down or self.poses.time[-1] >= moment)

    def judge(self, frame: Frame, odd: Future[dict[str, np.ndarray]] | None) -> None:
        """odd is what start_looking() gave. It is None if the search was over, and also for the first pictures of a
        second search, when they are read before the event that begins it."""
        boxes: list[list[float]]
        weaker: list[list[float]]
        pose, boxes, weaker = self.poses.at(frame["time"]), [], []
        if not self.is_searched(frame["time"]):
            boxes = self.look_again(frame, pose)
        elif is_searching(pose, self.altitude):
            boxes, weaker = self.look_for_the_first_time(frame, pose, (odd or self.start_looking(frame)).result())
        else:  # the last candidates are decided when the search is over
            if odd:
                odd.cancel()
            self.write_finds(self.search.decide(self.search.candidates), frame)
        self.write("seen.jsonl", [{"file": frame["file"], "boxes": boxes, "weaker": weaker}], frame)

    def look_for_the_first_time(
        self, frame: Frame, pose: Pose, odd: dict[str, np.ndarray]
    ) -> tuple[list[list[float]], list[list[float]]]:
        self.taken[frame["file"]] = frame["time"]
        self.write_finds(self.search.add(odd["person"], pose, frame["file"]), frame)
        boxes, weaker = marks(odd["person"], self.threshold), []
        if self.goes_lower:
            self.bags.add(odd["bag"], pose, frame["file"])
            weaker = marks(odd["person"], WEAKER)
            places = [middle_on_the_ground(pose, box) for box in weaker]
            self.walkers.add(frame["time"], places)
            self.drawn[frame["time"]] = frame["file"], [(box[-1], *place) for box, place in zip(weaker, places)]
        return boxes, weaker

    def look_again(self, frame: Frame, pose: Pose) -> list[list[float]]:
        if len(self.asked) < 1 + (frame["time"] > self.second_search[1]):
            self.begin_a_second_look(frame)
        if self.from_above and frame["time"] > self.from_above[0]:
            self.from_above.popleft()
            self.choose_a_height()
        if is_searching(pose, self.altitude):
            self.treetops.look(CAMERA, self.folder / frame["file"], pose)
        close = []

        def closer(file: str, corner: tuple[int, int]) -> dict[str, Boxes]:
            found = self.pool.submit(self.look_closer, self.folder / file, corner).result()
            boxes, confidences = found["person"]
            moved = [np.asarray(box) + np.tile(corner, 2) for box in boxes]
            close.append(confidence_map((CAMERA.height, CAMERA.width), moved, confidences))
            return found

        self.write_answers(self.second_look.add(pose, frame["file"], closer), frame)
        return marks(np.max(close, axis=0), self.threshold) if close else []

    def begin_a_second_look(self, frame: Frame) -> None:
        self.write_finds(self.search.decide(self.search.candidates), frame)
        rest = self.the_rest()
        self.write_finds(rest, frame)
        self.search.finds += rest
        before, path = len(self.order), self.folder / AGAIN[len(self.asked)]
        finds = self.search.finds[before:]
        self.second_look.ask(
            [(find.north, find.east) for find in finds],
            [None if find.kind == "bag" else self.taken[find.file] for find in finds],
        )
        self.write_answers([], frame)
        self.order += [before + i for i in ask_for_a_second_look(path, finds)]
        self.asked.append(len(self.order))

    def choose_a_height(self) -> None:
        """For the next find on the way, now that the trees around it have been seen from above."""
        i = self.order[len(self.heights)]
        self.heights.append(how_low(self.treetops.tallest(self.second_look.places[i], OVER), self.altitude))
        self.second_look.lower[i] = self.heights[-1]
        write_at_once(self.folder / FROM, "".join(f"{height:.1f}\n" for height in self.heights))

    def the_rest(self) -> list[Find]:
        """The finds that need the whole search: people who walked, and bags."""
        walked = those_who_walked(self.walkers, self.search.persons(), self.taken, self.drawn)
        self.bags.decide(self.bags.candidates)
        return walked + bags_alone(self.bags.finds, self.search.finds + walked)

        else:
            pool.shutdown(cancel_futures=True)  # nobody needs the pictures that were not judged
    def finish(self, frame: Frame) -> None:
        """frame is the last picture."""
        if self.is_searched(frame["time"]):  # the flight ended without a second look at these
            self.write_finds(self.search.decide(self.search.candidates), frame)
            self.write_finds(self.the_rest(), frame)
        if self.asked:
            self.write_answers(self.second_look.decide(), frame)

    def write_answers(self, answers: list[Answer], frame: Frame) -> None:
        self.write("answers.jsonl", answers, frame)
        self.persons += sum(answer["person"] for answer in answers)
        if answers or not self.asked:  # `fly` reads this to see whether it should search again
            write_at_once(self.folder / ANSWERED, f"{len(self.second_look.decided)} {self.persons}\n")

    def write(self, path: str, lines: Sequence[Any], frame: Frame) -> None:
        # late_s is how long after the picture the line is ready, in wall-clock time.
        with open(self.folder / path, "a") as out:
            for line in lines:
                late = {"late_s": round(time.monotonic() - frame["wall"], 1)}
                out.write(json.dumps({"time": frame["time"]} | line | late) + "\n")

    def write_finds(self, finds: list[Find], frame: Frame) -> None:
        lines = [
            {
                "kind": find.kind,
                "north": round(find.north, 2),
                "east": round(find.east, 2),
                "score": round(find.score, 3),
                "file": find.file,
            }
            for find in finds
        ]
        self.write("finds.jsonl", lines, frame)


def main(folder: str | Path) -> None:
    folder = Path(folder)
    config = json.loads((folder / "config.json").read_text())
    if config.get("detector") == "trained":
        settings = TRAINED
        (look_at, look_closer), pool = trained_eyes(), ThreadPoolExecutor(1)  # the graphics card does the work
    else:
        *settings, whole_person = SETTINGS[config["world"]]
        look_at = partial(only_persons, altitude=config["altitude_m"], whole_person=whole_person)
        look_closer, pool = None, ProcessPoolExecutor(AT_ONCE)
    flight, frames = Lines(folder / "flight.jsonl"), Lines(folder / "frames.jsonl")
    waiting: deque[tuple[Frame, Future[dict[str, np.ndarray]] | None]]
    finder, waiting, frame = Finder(folder, config, settings, look_at, look_closer, pool), deque(), None
    faulthandler.cancel_dump_traceback_later()
    (folder / "finds.jsonl").touch()  # run.py waits for this file before the drone takes off
    with pool:
        # A flight that failed on the ground can have pictures but no position, and then none of them can be judged.
        while not finder.down or (waiting and finder.poses.time):
            for new in frames.new():  # read before the flight log, so that no picture is left over when it ends
                waiting.append((new, finder.start_looking(new)))
            for line in flight.new():
                finder.hear(line)
            while waiting and finder.knows_the_pose_at(waiting[0][0]["time"]):
                frame, odd = waiting.popleft()
                finder.judge(frame, odd)
            if not finder.down:
                time.sleep(0.05)
        if frame:
            finder.finish(frame)


if __name__ == "__main__":
    # Has it not started after 100 s, it writes where every thread is in finder.txt and stops. run.py waits 120 s.
    faulthandler.dump_traceback_later(100, exit=True)
    main(sys.argv[1])
