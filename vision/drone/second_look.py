"""A second look at each find from lower down, before it is reported as a person.

When the search is over the drone flies to every find. It flies around it in a square, first at search altitude to
measure how tall the trees are there (treetops.py), and then the same way back just above them. The model looks at the
find in each picture from the way back, and the answer is its mean confidence.

A person who walks has left by then, so a find on the path of someone who was seen walking (walkers.py) stays a person.
A find that is not a person can still be a bag. That is a clue, because its owner may be near. A bag is so small that
leaves hide it from most sides, so for a bag only the clearest quarter of the pictures counts.

Most things that are taken for a person look like a bag too, and people rarely do. So a fifth of the confidence in a bag
is taken away from the confidence in a person. That leaves room for a lower limit for a person, so that someone who is
hidden from most sides is still reported.
"""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import NotRequired, TypedDict, cast

import numpy as np

from vision.drone.detector import TILE, Boxes
from vision.drone.geometry import Camera, Place, Pose, pixel_to_place, place_to_pixel
from vision.drone.walkers import Walkers
from vision.simulator.worlds import FOV_DEG, HEIGHT, WIDTH

# The files in which the finder tells `fly` where to go back to, after the first search and after the second.
AGAIN = "again.txt", "again-2.txt"
SECOND_SEARCH = "searching again", "searched again"  # the events when `fly` begins one and when it is over
ANSWERED = "answered.txt"  # how many of these places it has an answer for, and how many of them are people
FROM = "heights.txt"  # how high to fly above each of these places, with a line for each once its trees are measured

# All of these are metres.
LOWER = 25  # the height of the second look. Never lower, because the limits below were set at this height.
ROOM = 6  # between the drone and the tallest tree there, which is measured a little too low (treetops.py)
TALL = 22  # as measured. Taller tops were measured up to 4.2 m too low on 20 flights, so there it keeps ROOM_TALL.
ROOM_TALL = 8
TOO_TALL = 30  # taller tops are so close to the camera that tracking loses them, and they are measured too low
OVER = 12  # from the find to the trees that count. The drone comes 6 m from it, and a crown is up to 9 m across.
AROUND = 6  # to each side of the find. From 25 m it is then seen 13 degrees from straight above, and 19 from a corner.
NEAR = 1.5  # from the find to the middle of a box that still belongs to it
EDGE = 1.0  # from the edge of the picture to a find that counts as seen
THERE = 2  # from a corner of the square. On 63 flights the drone came within 0.7 m of every corner.
AWAY = 12  # from the find. The corners of the square are 8.5 m from it, so at this distance the drone has left.

CAMERA = Camera(WIDTH, HEIGHT, FOV_DEG)
# Gives the boxes of each kind in a tile of a picture, from its file and the left and top of the tile.
Closer = Callable[[str, tuple[int, int]], dict[str, Boxes]]
ENOUGH = 30  # pictures. Passing a find on the way to another gives about 21, and all the way around about 70.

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


Seen = tuple[float, Place | None, str]  # in one picture: the highest confidence, where that box is, and the file


@dataclass
class Visit:
    """One find, and what has been seen of it from lower down."""

    place: Place
    time: float | None  # of its picture. None for a bag: a person who walked past it has a find of their own.
    height: float | None  # to look at it from, or None until the trees around it are measured
    corners_left: set[Place]  # of the square around it
    last_corner: Place | None = None  # that the drone was at
    person: list[Seen] = field(default_factory=list)
    bag: list[Seen] = field(default_factory=list)
    answered: bool = False

    def is_near(self, pose: Pose) -> bool:
        return bool(np.hypot(pose.north - self.place[0], pose.east - self.place[1]) <= AWAY)

    def is_round(self, pose: Pose) -> bool:
        """Whether the drone has been to every corner and left the last one. If it stays at search altitude all the
        time, what it sees from the way around the next find must not count here."""
        if self.corners_left or self.last_corner is None:
            return False
        north, east = self.last_corner
        return bool(np.hypot(pose.north - north, pose.east - east) > THERE)

    def look(self, pose: Pose, file: str, closer: Closer) -> None:
        """Adds what the model sees at this place in a picture."""
        corner = tile_at(CAMERA, pose, *self.place)
        seen = closer(file, corner)
        for kind, pictures in (("person", self.person), ("bag", self.bag)):
            boxes, confidences = seen[kind]
            in_the_picture = [np.asarray(box) + np.tile(corner, 2) for box in boxes]
            pictures.append((*surest(CAMERA, pose, *self.place, in_the_picture, confidences), file))

    def pass_corners(self, pose: Pose) -> None:
        for corner in list(self.corners_left):
            if np.hypot(pose.north - corner[0], pose.east - corner[1]) <= THERE:
                self.corners_left.remove(corner)
                self.last_corner = corner


class SecondLook:
    """Collects the pictures of each find and gives an answer when the drone has been all the way around it.

    places: (north, east) of each find.
    times: when its picture was taken. None for a bag.
    walkers: the people seen walking during the search.
    heights: for each find, None until it is known.
    """

    def __init__(
        self,
        places: Sequence[Place],
        times: Sequence[float | None] | None = None,
        walkers: Walkers | None = None,
        heights: Sequence[float | None] | None = None,
    ) -> None:
        self.walkers = walkers or Walkers()
        self.visits: list[Visit] = []
        self.ask(places, times or [0.0] * len(places), heights or [LOWER] * len(places))

    def ask(
        self, places: Sequence[Place], times: Sequence[float | None], heights: Sequence[float | None] | None = None
    ) -> None:
        """Adds finds."""
        for place, time, height in zip(places, times, heights or [None] * len(places), strict=True):
            self.visits.append(Visit(place, time, height, corners(*place)))

    def add(self, pose: Pose, file: str, closer: Closer) -> list[Answer]:
        """Adds a picture and returns the answers that are ready."""
        known = [i for i, visit in enumerate(self.visits) if visit.height is not None]
        for i in known:
            visit = self.visits[i]
            if abs(pose.altitude - visit.height) > 2:
                continue
            if not visit.answered and not visit.is_round(pose) and sees(pose, *visit.place):
                visit.look(pose, file, closer)
            visit.pass_corners(pose)
        # Not as soon as the find is out of the picture: the drone leans in the corners and loses sight of it briefly.
        left = [i for i in known if not self.visits[i].is_near(pose)]
        answers = self.decide([i for i in known if i in left or self.visits[i].is_round(pose)])
        for i in left:
            # The drone only passed on its way to another find, and starts from the beginning when it comes back.
            if self.visits[i].corners_left:
                self.visits[i].corners_left = corners(*self.visits[i].place)
        return answers

    def decide(self, finds: Iterable[int] | None = None) -> list[Answer]:
        """The answers for these finds, or for all that are left. A find gets none until the drone has been all the way
        around it. From the square around another find it is seen from one side only, where a person can be hidden."""
        answers = []
        for i in range(len(self.visits)) if finds is None else finds:
            visit = self.visits[i]
            if not visit.answered and not visit.corners_left and len(visit.person) >= ENOUGH:
                visit.answered = True
                answers.append(self.answer(i, visit))
        return answers

    def answer(self, find: int, visit: Visit) -> Answer:
        sure = float(np.mean([one for one, _, _ in visit.person]))
        as_bag = clearest([one for one, _, _ in visit.bag])
        high = visit.height is not None and visit.height > HIGH
        enough, enough_bag = (SURE_HIGH, SURE_BAG_HIGH) if high else (SURE, SURE_BAG)
        alike = like_a_person(sure, as_bag, AGAINST) > enough
        bag = not alike and as_bag > enough_bag
        # Somebody who walked is gone now. A bag that still lies there was most likely the find itself: weak boxes on it
        # and on something beside it can look like a walk.
        still = alike or bag or visit.time is None
        walker = None if still else self.walkers.who_passed(visit.place, visit.time)
        pictures = visit.bag if bag else visit.person
        where = [place for _, place, _ in pictures if place]
        north, east = np.median(where, axis=0) if where else visit.place
        answer: Answer = {
            "find": find,
            "person": alike or walker is not None,
            "bag": bag,
            "score": round(sure, 3),
            "as_bag": round(as_bag, 3),
            "pictures": len(pictures),
            "north": round(float(north), 2),
            "east": round(float(east), 2),
            "file": max(pictures, key=lambda one: one[0])[2],
            # Person, bag and the place of the person in each picture, so that another rule can be tried later.
            "each": [
                [round(person, 3), round(as_bag, 3), *(round(metres, 2) for metres in place or ())]
                for (person, place, _), (as_bag, _, _) in zip(visit.person, visit.bag)
            ],
        }
        if walker:
            answer["walked"] = {
                "speed": round(walker.speed, 1),
                "heading": round(walker.heading),
                "last_seen": walker.last,
                "north": round(walker.way[-1][0], 2),
                "east": round(walker.way[-1][1], 2),
            }
        return answer
