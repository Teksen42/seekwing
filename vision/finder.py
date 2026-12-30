"""Looks for people while the drone flies, and writes each find in finds.jsonl.

    python3 vision/finder.py <run folder>

seen.jsonl has a line for each picture with a box around everything that looked like a person in it. Only a few
of those become finds. The ground station draws them on the picture. "weaker" has the boxes that someone who walks is
known from as well. A find with "kind": "bag" is something that somebody may have left behind.

It reads what the drone itself has: the pictures, and where the drone believed it was. The right
answers in truth.json are never opened here. With "detector": "trained" in config.json it looks with the
model from train_model.py, and then it needs the packages in ~/drone-build/venv-model.

With "lower_m" in config.json the drone looks at each find again after the search. The finder writes the places in again.txt
when the search is over. At each of them the drone first sees the treetops from above, and gets a line in heights.txt with a
height that is over them. The answers come in answers.jsonl when the drone has been down there.
"""

import json
import os
import sys
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import NamedTuple

# NumPy starts a thread for every core in each process, and they get in the way of the simulator.
# It has to be set before NumPy is loaded.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import cv2
import numpy as np
from PIL import Image

from finding import Grid, look
from geometry import Camera, pixel_to_place, place_to_pixel
from ground_map import GroundMap
from poses import attitude_at, camera_pose
from second_look import AGAIN, FROM, OVER, TILE, SecondLook, how_low
from spots import person_like
from treetops import Treetops
from walkers import Walkers
from worlds import CAMERA_ABOVE_FEET, FIELD, FOV_DEG, HEIGHT, WIDTH

SMALLER = 2  # the pictures are halved, which is enough for a person and four times as fast
CAMERA = Camera(WIDTH // SMALLER, HEIGHT // SMALLER, FOV_DEG)
GRID = Grid(north=(0, FIELD), east=(0, FIELD), cell=0.1)
# The method, its threshold, and whether to ask for the length and colours of a person. That takes a
# whole person, and among trees there is rarely one to see. Chosen with sweep.py.
# The forest has the method that found most among 300 and 400 trees per hectare, with its threshold at 300.
SETTINGS = {"field": ("B", 35.0, True), "forest": ("A", 65.5, False)}
# The model that has seen real and simulated people, no two alike in the simulated ones, from both heights, and things that are
# not people. Its threshold is from the forests in docs/results/model/both-steps (limits.py): with 0.41 it finds two more of
# 250 persons, but then the drone has to fly back to 20 places on a flight where there is nothing, and now to two. DECISIONS.md
# number 119.
TRAINED = "A", 0.61
# The same for a bag, on a map of its own.
BAG = "A", 0.61
# Someone who walks is known from many boxes on a line, so each of them can be weaker (walkers.py). DECISIONS.md number 120.
WEAKER = 0.4
MODEL = Path.home() / "drone-data/model/trained-varied/checkpoint_best_total.pth"
ROUTE_FLOWN = "route flown"  # the event when the drone turns for home
SEEN_FROM_ABOVE = "seen from above"  # and when it has been around a find as high as the search
AT_ONCE = 3  # pictures looked at in parallel, to keep up with a drone at five times real time
LEAST = 10  # pictures of a place before it can be a find. A place on the track is in about 28.
# Metres between two finds. A little more than NEAR in second_look.py, or a person who lies beside a rucksack would belong to
# neither: no find of their own, and too far from the rucksack to count when the drone looks at it again.
APART = 2.0


class Lines:
    """The new lines of a file that another program is still writing."""

    def __init__(self, path):
        self.path, self.read_to = path, 0

    def new(self):
        if not self.path.exists():
            return []
        with open(self.path, "rb") as file:
            file.seek(self.read_to)
            text = file.read()
        text = text[: text.rfind(b"\n") + 1]  # the last line may be half written
        self.read_to += len(text)
        return [json.loads(line) for line in text.splitlines()]


class Poses:
    """Where the drone believed it was. Lines are added as they come."""

    def __init__(self):
        self.time, self.place, self.attitude = [], [], []

    def add(self, line):
        self.time.append(line["time"])
        self.place.append((line["north"], line["east"], line["altitude"]))
        self.attitude.append(line["q"])

    def at(self, moment):
        after = int(np.clip(np.searchsorted(self.time, moment), 1, len(self.time) - 1))
        near = slice(after - 1, after + 1)
        time, place = np.array(self.time[near]), np.array(self.place[near])
        north, east, altitude = (np.interp(moment, time, place[:, i]) for i in range(3))
        return camera_pose(
            (north, east, altitude), attitude_at(moment, time, np.array(self.attitude[near])), CAMERA_ABOVE_FEET
        )


def look_for_people(picture, altitude, whole_person=True):
    """How odd each pixel of a full-size picture is, in half size. 0 where nothing is like a person,
    if a whole person is what to look for."""
    small = np.asarray(picture.reduce(SMALLER))
    odd = look(CAMERA, [small], altitude)[0]
    return person_like(odd, small, altitude / CAMERA.focal) if whole_person else odd


def look_at_file(path, altitude, whole_person):
    return look_for_people(Image.open(path), altitude, whole_person)


def only_persons(path, altitude, whole_person):
    return {"person": look_at_file(path, altitude, whole_person)}


def trained_eyes():
    """The same for the trained model: how sure it is of a person at each pixel, in half size, and how sure of a bag. And
    the boxes of both kinds in a tile of a picture, for the second look."""
    from compare_model import Detector, confidence_map, with_middles

    detector = Detector(MODEL)

    def look_at(path):
        (found,) = detector.found([np.asarray(Image.open(path).convert("RGB"))])
        return {
            kind: confidence_map((CAMERA.height, CAMERA.width), *with_middles(*boxes)) for kind, boxes in found.items()
        }

    def look_closer(path, corner):
        left, top = corner
        return detector.found([np.asarray(Image.open(path).convert("RGB").crop((left, top, left + TILE, top + TILE)))])[
            0
        ]

    return look_at, look_closer


def marks(odd, threshold):
    """A box around each spot over the threshold: left, top, width and height in shares of the picture, and the highest score."""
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
    file: str = ""  # the picture where it was clearest. A candidate has none yet
    kind: str = "person"


class Search:
    """What has been found so far.

    A place over the threshold is a candidate. It is a find if it is still over the threshold when it has
    left the picture, because only then have all the pictures had their say.
    """

    def __init__(self, method, threshold, least=LEAST, ground=None):
        self.ground, self.rules = ground or GroundMap(GRID), (method, threshold, least, APART)
        self.candidates, self.finds = [], []

    def add(self, odd, pose, file):
        """The new finds after one more picture."""
        self.ground.add(CAMERA, odd, pose, file)
        return self.after(pose)

    def after(self, pose):
        """The same when the picture is already on the map."""
        self.candidates += [
            Find(*place)
            for place in self.ground.new_finds(*self.rules, self.finds + self.candidates, self.ground.changed)
        ]
        return self.decide([place for place in self.candidates if not in_picture(pose, place)])

    def decide(self, places):
        """The candidates that are finds. They move to the highest place nearby."""
        before = len(self.finds)
        for place in list(places):
            self.candidates.remove(place)
            nearby = self.ground.around(place.north, place.east, APART / 2)
            self.finds += [
                Find(*best, self.ground.clearest(*best[1:]))
                for best in self.ground.new_finds(*self.rules, self.finds, nearby)[:1]
            ]
        return self.finds[before:]


def middle_on_the_ground(pose, box):
    left, top, width, height, _ = box
    return tuple(
        map(float, pixel_to_place(CAMERA, pose, (left + width / 2) * CAMERA.width, (top + height / 2) * CAMERA.height))
    )


def those_who_walked(walkers, finds, taken, drawn):
    """A find for each one who was seen to walk and has none, from the last picture of them. There is only one find for each
    place, so somebody who comes by where something was found before gives no new one. taken is when the picture of a find is
    from, and drawn is the picture and its boxes at each time: (score, north, east)."""
    new = []
    for walker in walkers.without_a_find([((find.north, find.east), taken[find.file]) for find in finds]):
        file, boxes = drawn[walker.last]
        new.append(Find(*min(boxes, key=lambda box: np.hypot(*np.subtract(box[1:], walker.way[-1]))), file))
    return new


def in_picture(pose, place):
    u, v = place_to_pixel(CAMERA, pose, place.north, place.east)
    return 0 <= u < CAMERA.width and 0 <= v < CAMERA.height


def bags_alone(bags, finds):
    """The bags that lie where nobody was found. A rucksack that somebody has on is no clue."""
    return [
        Find(*bag[:4], kind="bag")
        for bag in bags
        if all(np.hypot(bag.north - find.north, bag.east - find.east) >= APART for find in finds)
    ]


def write_at_once(path, text):
    """For "fly", which reads the file as soon as it is there."""
    half_done = path.with_suffix(".new")
    half_done.write_text(text)
    half_done.rename(path)


def ask_for_a_second_look(path, finds):
    """The places for "fly", and the order it flies to them in: a person had the highest score on 28 of the 30 flights that this was
    tried on (order.py). Bags come last."""
    order = sorted(range(len(finds)), key=lambda i: (finds[i].kind == "bag", -finds[i].score))
    write_at_once(path, "".join(f"{round(finds[i].north, 2)} {round(finds[i].east, 2)}\n" for i in order))
    return order


def is_searching(pose, altitude):
    """Not on the way up or down."""
    return abs(pose.altitude - altitude) <= 3


def main(folder):
    folder = Path(folder)
    config = json.loads((folder / "config.json").read_text())
    altitude, (method, threshold, whole_person) = config["altitude_m"], SETTINGS[config["world"]]
    if config.get("detector") == "trained":
        method, threshold = TRAINED
        (look_at, look_closer), pool = trained_eyes(), ThreadPoolExecutor(1)  # the graphics card does the work
    else:
        look_at, pool = (
            partial(only_persons, altitude=altitude, whole_person=whole_person),
            ProcessPoolExecutor(AT_ONCE),
        )
    flight, frames = Lines(folder / "flight.jsonl"), Lines(folder / "frames.jsonl")
    poses, search, waiting, down, walkers = Poses(), Search(method, threshold), deque(), False, Walkers()
    bags, treetops = Search(*BAG), Treetops()
    taken, drawn = {}, {}  # when each picture of the search was taken, and the boxes in it on the ground
    route_flown, second_look = np.inf, None  # when the search was over, and what comes after it
    from_above, heights = (
        deque(),
        [],
    )  # when the trees around a find had been seen, and the height for each of these finds

    def write(path, lines, frame):
        with open(folder / path, "a") as out:
            for line in lines:  # late_s is how long after the picture the line is ready, on the clock on the wall
                out.write(
                    json.dumps({"time": frame["time"]} | line | {"late_s": round(time.monotonic() - frame["wall"], 1)})
                    + "\n"
                )

    def write_finds(finds, frame):
        write(
            "finds.jsonl",
            [
                {
                    "kind": find.kind,
                    "north": round(find.north, 2),
                    "east": round(find.east, 2),
                    "score": round(find.score, 3),
                    "file": find.file,
                }
                for find in finds
            ],
            frame,
        )

    def closer(file, corner):
        from compare_model import confidence_map

        found = pool.submit(look_closer, folder / file, corner).result()
        boxes, confidences = found["person"]
        close.append(
            confidence_map(
                (CAMERA.height, CAMERA.width), [np.asarray(box) + np.tile(corner, 2) for box in boxes], confidences
            )
        )
        return found

    def the_rest():
        """What can only be told when the search is over: somebody who walked, and the bags."""
        walked = those_who_walked(walkers, search.finds, taken, drawn)
        bags.decide(bags.candidates)
        return walked + bags_alone(bags.finds, search.finds + walked)

    (folder / "finds.jsonl").touch()
    with pool:
        while not down or waiting:
            for frame in frames.new():  # before the flight log, so that no picture is left when it ends
                waiting.append(
                    (frame, None if frame["time"] > route_flown else pool.submit(look_at, folder / frame["file"]))
                )
            for line in flight.new():
                if "q" in line:
                    poses.add(line)
                down |= line.get("event") in ("landed", "failed")
                if config.get("lower_m") and line.get("event") == ROUTE_FLOWN:
                    route_flown = line["time"]
                if line.get("event") == SEEN_FROM_ABOVE:
                    from_above.append(line["time"])
            while waiting and poses.time and (down or poses.time[-1] >= waiting[0][0]["time"]):
                frame, odd = waiting.popleft()
                pose, close, boxes, weaker = poses.at(frame["time"]), [], [], []
                if frame["time"] > route_flown:
                    if second_look is None:
                        write_finds(search.decide(search.candidates), frame)
                        write_finds(rest := the_rest(), frame)
                        search.finds += rest
                        places = [(find.north, find.east) for find in search.finds]
                        second_look = SecondLook(
                            places,
                            [None if find.kind == "bag" else taken[find.file] for find in search.finds],
                            walkers,
                            [None] * len(places),
                        )
                        order = ask_for_a_second_look(folder / AGAIN, search.finds)
                        (folder / "answers.jsonl").touch()
                    if from_above and frame["time"] > from_above[0]:
                        from_above.popleft()
                        i = order[len(heights)]
                        heights.append(how_low(treetops.tallest(places[i], OVER), altitude))
                        second_look.lower[i] = heights[-1]
                        write_at_once(folder / FROM, "".join(f"{height:.1f}\n" for height in heights))
                    if is_searching(pose, altitude):
                        treetops.look(CAMERA, folder / frame["file"], pose)
                    write("answers.jsonl", second_look.add(pose, frame["file"], closer), frame)
                    boxes = marks(np.max(close, axis=0), threshold) if close else []
                elif is_searching(pose, altitude):
                    taken[frame["file"]] = frame["time"]
                    odd = odd.result()
                    write_finds(search.add(odd["person"], pose, frame["file"]), frame)
                    boxes = marks(odd["person"], threshold)
                    if config.get("lower_m"):
                        bags.add(odd["bag"], pose, frame["file"])
                        weaker = marks(odd["person"], WEAKER)
                        places = [middle_on_the_ground(pose, box) for box in weaker]
                        walkers.add(frame["time"], places)
                        drawn[frame["time"]] = frame["file"], [(box[-1], *place) for box, place in zip(weaker, places)]
                else:  # the last candidates are decided when the search is over
                    odd.cancel()
                    write_finds(search.decide(search.candidates), frame)
                write("seen.jsonl", [{"file": frame["file"], "boxes": boxes, "weaker": weaker}], frame)
            if not down:
                time.sleep(0.05)
        if search.candidates:
            write_finds(search.decide(search.candidates), frame)  # if it never came down
        if second_look is None and (rest := the_rest()):
            write_finds(rest, frame)  # the flight was broken off, and nobody looks again
        if second_look:
            write("answers.jsonl", second_look.decide(), frame)


if __name__ == "__main__":
    main(sys.argv[1])
