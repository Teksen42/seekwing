"""A second look at each find from lower down, before it is reported as a person.

When the search is over the drone flies to every find. It flies around it in a square, first at search altitude to
measure how tall the trees are there (treetops.py), and then the same way back just above them. The model looks at the
find in each picture from the way back, and the answer is its mean confidence.

A person who walks has left by then, so a find on the path of someone who was seen walking (walkers.py) stays a person.
A find that is not a person can still be a bag. That is a clue, because its owner may be near. A bag is so small that
leaves hide it from most sides, so for a bag only the clearest quarter of the pictures counts.

Most things that are taken for a person look like a bag too, and people rarely do. So some of the confidence in a bag is
taken away from the confidence in a person, and someone who is hidden from most sides needs less to be reported.
"""

from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any, NotRequired, TypedDict, cast

import numpy as np

from vision.drone.detector import Boxes
from vision.drone.geometry import Camera, Place, Pose, pixel_to_place, place_to_pixel
from vision.drone.walkers import Walkers
from vision.simulator.worlds import FOV_DEG, HEIGHT, WIDTH

# The files in which the finder tells `fly` where to go back to, after the first search and after the second.
AGAIN = "again.txt", "again-2.txt"
SECOND_SEARCH = "searching again", "searched again"  # the events when `fly` begins one and when it is over
ANSWERED = "answered.txt"  # how many of these places it has an answer for, and how many of them are people
FROM = "heights.txt"  # and the one that says from how high, with a line for each find once its trees are measured

# All of these are metres.
LOWER = 25  # the height of the second look. Never lower, because the limits below were set at this height.
ROOM = 6  # between the drone and the tallest tree there, which is measured a little too low (treetops.py)
TALL = 22  # as measured. Taller tops were up to 4.2 m too low on 20 flights, so there the drone keeps ROOM_TALL.
ROOM_TALL = 8
TOO_TALL = 30  # taller tops are so close to the camera that tracking loses them, and they are measured too low
OVER = 12  # from the find to the trees that count. The drone comes 6 m from it, and a crown is up to 9 m across.
AROUND = 6  # to each side of the find. From 25 m it is then seen 13 degrees from straight above, and 19 from a corner.
NEAR = 1.5  # from the find to the middle of a box that still belongs to it
EDGE = 1.0  # from the edge of the picture to a find that counts as seen
THERE = 2  # from a corner of the square. On 63 flights the drone came within 0.7 m of every corner.
AWAY = 12  # from the find. The corners of the square are 8.5 m from it, so at this distance the drone has left.

CAMERA = Camera(WIDTH, HEIGHT, FOV_DEG)
TILE = 640  # pixels both ways, the size of picture that the model was trained on
ENOUGH = 30  # pictures. Passing a find on the way to another gives about 21, and all the way around about 80.

# Mean confidence needed for a person, after AGAINST below. against.py set it on forests that had been seen, where it
# keeps most people without reporting more things than before. For a bag it is the mean of the clearest quarter of the
# pictures (docs/decision-log.md numbers 135 and 142).
SURE = 0.21
SURE_BAG = 0.78
HIGH = 29  # metres. Above this height a person covers fewer pixels, and these two apply instead (numbers 139 and 142).
SURE_HIGH = 0.17
SURE_BAG_HIGH = 0.85
AGAINST = 0.2  # of the confidence in a bag is taken from the confidence in a person first (against.py)


class Answer(TypedDict):
    """What the second look says about one find. The finder adds the time when it writes answers.jsonl."""

    find: int
    person: bool
    bag: bool
    score: float
    as_bag: float
    pictures: int
    north: float
    east: float
    file: str
    each: list[list[float]]
    walked: NotRequired[dict[str, float]]


def like_a_person(sure: float, as_bag: float, against: float) -> float:
    return sure - against * as_bag


def how_low(tallest: float | None, search: float) -> float:
    """The height for the second look. search is the height of the search, which is known to be clear. The drone stays
    there if the trees are too tall or were not measured."""
    if tallest is None or tallest > TOO_TALL:
        return float(search)
    return float(min(max(LOWER, tallest + (ROOM_TALL if tallest > TALL else ROOM)), search))


def looked_from(folder: Path, north: float, east: float) -> float:
    """The height of the second look at the find at this place in a recorded flight. Early flights always used LOWER."""
    if not (folder / FROM).exists():
        return float(LOWER)
    written = {name: (folder / name).read_text() for name in (FROM, *AGAIN) if (folder / name).exists()}
    heights, places = (
        np.array([line.split() for name in names for line in written.get(name, "").splitlines()], float)
        for names in ([FROM], AGAIN)
    )
    return float(heights[np.argmin(np.hypot(*(places[: len(heights)] - (north, east)).T)), 0])


def tile_at(camera: Camera, pose: Pose, north: float, east: float) -> tuple[int, int]:
    """The left and top of the tile with this place in its middle, or as near to it as the edges allow."""
    u, v = place_to_pixel(camera, pose, north, east)
    return (
        int(np.clip(round(float(u)) - TILE // 2, 0, camera.width - TILE)),
        int(np.clip(round(float(v)) - TILE // 2, 0, camera.height - TILE)),
    )


def sees(pose: Pose, north: float, east: float) -> bool:
    """Whether this place is in the picture, and not at the very edge."""
    u, v = place_to_pixel(CAMERA, pose, north, east)
    edge = EDGE * CAMERA.focal / pose.altitude
    return bool(edge <= u <= CAMERA.width - edge and edge <= v <= CAMERA.height - edge)


def surest(
    camera: Camera, pose: Pose, north: float, east: float, boxes: Iterable[np.ndarray], confidences: Sequence[float]
) -> tuple[float, Place | None]:
    """The highest confidence within NEAR of this place, and the position of that box. 0 and None if there is no box."""
    best, where = 0.0, None
    for (left, top, right, bottom), confidence in zip(boxes, confidences):
        there = pixel_to_place(camera, pose, (left + right) / 2, (top + bottom) / 2)
        if np.hypot(there[0] - north, there[1] - east) <= NEAR and confidence > best:
            best, where = float(confidence), cast(Place, tuple(map(float, there)))
    return best, where


def clearest(sure: list[float]) -> float:
    """The mean confidence in the clearest quarter of the pictures (docs/decision-log.md number 135)."""
    return float(np.mean(sorted(sure)[-max(1, round(len(sure) / 4)) :]))


def corners(north: float, east: float) -> set[Place]:
    """The corners of the square that the drone flies around a find."""
    return {(north + n, east + e) for n in (-AROUND, AROUND) for e in (-AROUND, AROUND)}


class SecondLook:
    """Collects the pictures of each find and gives an answer when the drone has been all the way around it.

    places: (north, east) of each find.
    times: when its picture was taken. None for a bag, because a person who walked past it has a find of their own.
    walkers: the people seen walking during the search.
    lower: the height for each find, None until it is known.
    """

    places: list[Place]
    times: list[float | None]
    lower: list[float | None]
    seen: list[list[tuple[float, Place | None, str]]]  # confidence, place and file name for each picture of a find
    bags: list[list[tuple[float, Place | None, str]]]  # the same for a bag
    corners_left: list[set[Place]]
    decided: set[int]
    last_corner: list[Place | None]

    def __init__(
        self,
        places: Sequence[Place],
        times: Sequence[float | None] | None = None,
        walkers: Walkers | None = None,
        lower: Sequence[float | None] | None = None,
    ) -> None:
        self.walkers = walkers or Walkers()
        self.places, self.times, self.lower, self.seen, self.bags = [], [], [], [], []
        self.corners_left, self.decided = [], set()
        self.last_corner = []  # that the drone was at, for each find
        self.ask(places, times or [0.0] * len(places), lower or [LOWER] * len(places))

    def ask(
        self, places: Sequence[Place], times: Sequence[float | None], lower: Sequence[float | None] | None = None
    ) -> None:
        """Adds finds."""
        self.places += places
        self.times += times
        self.lower += lower or [None] * len(places)
        self.seen += [[] for _ in places]
        self.bags += [[] for _ in places]
        self.corners_left += [corners(*place) for place in places]
        self.last_corner += [None] * len(places)

    def add(self, pose: Pose, file: str, closer: Callable[[str, tuple[int, int]], dict[str, Boxes]]) -> list[Answer]:
        """Adds a picture and returns the answers that are ready. closer(file, corner) gives the boxes of each kind in a
        tile of the picture."""
        known = [i for i, lower in enumerate(self.lower) if lower is not None]
        for i in known:
            place = self.places[i]
            if abs(pose.altitude - self.lower[i]) > 2:
                continue
            if i not in self.decided and not self.is_round(i, pose) and sees(pose, *place):
                corner = tile_at(CAMERA, pose, *place)
                sure = {
                    kind: surest(
                        CAMERA, pose, *place, [np.asarray(box) + np.tile(corner, 2) for box in boxes], confidences
                    )
                    for kind, (boxes, confidences) in closer(file, corner).items()
                }
                self.seen[i].append((*sure["person"], file))
                self.bags[i].append((*sure["bag"], file))
            for corner in list(self.corners_left[i]):
                if np.hypot(pose.north - corner[0], pose.east - corner[1]) <= THERE:
                    self.corners_left[i].remove(corner)
                    self.last_corner[i] = corner
        # Not as soon as the find is out of the picture: the drone leans in the corners and loses sight of it briefly.
        left = [i for i in known if np.hypot(pose.north - self.places[i][0], pose.east - self.places[i][1]) > AWAY]
        answers = self.decide([i for i in known if i in left or self.is_round(i, pose)])
        for i in left:
            # The drone only passed on its way to another find, and starts from the beginning when it comes back.
            if self.corners_left[i]:
                self.corners_left[i] = corners(*self.places[i])
        return answers

    def is_round(self, i: int, pose: Pose) -> bool:
        """Whether the drone has been to every corner of this find and left the last one. If it stays at search
        altitude all the time, what it sees from the way around the next find must not count here."""
        if self.corners_left[i]:
            return False
        north, east = self.last_corner[i]
        return np.hypot(pose.north - north, pose.east - east) > THERE

    def decide(self, finds: Iterable[int] | None = None) -> list[Answer]:
        """The answers for these finds, or for all that are left. A find gets none until the drone has been all the way
        around it. From the square around another find it is seen from one side only, where a person can be hidden."""
        answers: list[Any] = []
        for i in range(len(self.places)) if finds is None else finds:
            if i in self.decided or self.corners_left[i] or len(self.seen[i]) < ENOUGH:
                continue
            self.decided.add(i)
            sure = float(np.mean([one for one, _, _ in self.seen[i]]))
            as_bag = clearest([one for one, _, _ in self.bags[i]])
            enough, enough_bag = (SURE_HIGH, SURE_BAG_HIGH) if self.lower[i] > HIGH else (SURE, SURE_BAG)
            alike = like_a_person(sure, as_bag, AGAINST) > enough
            bag = not alike and as_bag > enough_bag
            # Somebody who walked is gone now. A bag that still lies there was most likely the find itself: weak boxes on
            # it and on something beside it can look like a walk.
            still = alike or bag or self.times[i] is None
            walker = None if still else self.walkers.who_passed(self.places[i], self.times[i])
            person = alike or walker is not None
            it = self.bags[i] if bag else self.seen[i]
            where = [place for _, place, _ in it if place]
            north, east = np.median(where, axis=0) if where else self.places[i]
            answers.append(
                {
                    "find": i,
                    "person": person,
                    "bag": bag,
                    "score": round(sure, 3),
                    "as_bag": round(as_bag, 3),
                    "pictures": len(it),
                    "north": round(float(north), 2),
                    "east": round(float(east), 2),
                    "file": max(it, key=lambda one: one[0])[2],
                    # Person, bag and the place of the person in each picture, so that another rule can be tried later.
                    "each": [
                        [round(person, 3), round(bag, 3), *(round(metres, 2) for metres in place or ())]
                        for (person, place, _), (bag, _, _) in zip(self.seen[i], self.bags[i])
                    ],
                }
                | (
                    {
                        "walked": {
                            "speed": round(walker.speed, 1),
                            "heading": round(walker.heading),
                            "last_seen": walker.last,
                            "north": round(walker.way[-1][0], 2),
                            "east": round(walker.way[-1][1], 2),
                        }
                    }
                    if walker
                    else {}
                )
            )
        return answers
