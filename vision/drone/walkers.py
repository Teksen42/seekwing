"""Recognises people who walk, from the pictures of the search.

A person who walks is in a new place in each picture, and has left when the drone comes back for a second look. So they
have to be recognised during the search. The model's boxes are projected onto the ground. If enough of them lie on a
line, one after the other and at walking pace, they are a person who walks. Boxes that two stationary objects can
explain do not count.

An object high up in a tree looks like a person who walks towards the drone, because the place it hides on the ground
moves as the drone flies past. If the model took it for a person in four pictures it would count as a walker, and the
second look could not reject it. docs/decision-log.md number 97 says how many flights have been checked for this.
"""

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

import numpy as np

from vision.drone.geometry import Place

PACE = 0.6, 2.2  # metres per second: from slow in a forest to fast on a path
WITHIN = 0.5  # metres from the line to the middle of a box that is on it
PICTURES = 4  # the fewest that must show the person on the line
LASTS = 1.5  # seconds from the first of these to the last. A person walks 2 m in that time.
WINDOW = 8.0  # seconds. A place is in the picture for about 7.
STAYS = 0.25  # metres. If two stationary objects explain the boxes this closely, nobody walked.
PASSED = 2.0  # metres from the walker to a find that is the same person
AROUND_THEN = 2.0  # seconds. The picture of such a find may be this much earlier or later than those of the walker.


@dataclass
class Walker:
    way: list[Place]  # (north, east), from the first place to the last
    times: list[float]  # when they were at each of these places, in seconds
    speed: float
    heading: float  # degrees, from north towards east
    pictures: int
    first: float  # seconds
    last: float

    def position(self, time: float) -> Place:
        """Where they were at this time. Before the first place it is the first, and after the last it is the last."""
        return cast(Place, tuple(float(np.interp(time, self.times, side)) for side in zip(*self.way)))


def on_the_line(times: np.ndarray, places: np.ndarray, start: np.ndarray, pace: np.ndarray, time: float) -> np.ndarray:
    """The index of the box nearest to the line in each picture, if one is near enough."""
    off = np.linalg.norm(places - (start + np.outer(times - time, pace)), axis=1)
    best: dict[float, np.integer] = {}
    for i in np.flatnonzero(off <= WITHIN):
        if times[i] not in best or off[i] < off[best[times[i]]]:
            best[times[i]] = i
    return np.array(sorted(best.values()), int)


def two_that_stay(places: np.ndarray) -> float:
    """How well two stationary objects explain the boxes: the first ones at one place and the rest at another. Metres
    (root mean square), with the boxes in the order of time."""

    def off(some: np.ndarray) -> float:
        return ((some - some.mean(axis=0)) ** 2).sum()

    return np.sqrt(min(off(places[:i]) + off(places[i:]) for i in range(1, len(places))) / len(places))


def moved_on(times: np.ndarray, places: np.ndarray, line: np.ndarray, speed: float) -> np.ndarray:
    """Drops the boxes on the line that have another box in the same place while the walker was elsewhere. Those belong
    to a stationary object."""
    near = np.linalg.norm(places[line, None] - places[None], axis=2) <= WITHIN
    elsewhere = np.abs(times[line, None] - times[None]) * speed > 2 * WITHIN
    return line[~(near & elsewhere).any(axis=1)]


def walker_among(pictures: list[tuple[float, list[Place]]]) -> Walker | None:
    """The walker who is in most of the pictures, including the last one, or None. Each picture is (time, [(north, east)
    of each box])."""
    boxes = np.array([(time, *box) for time, some in pictures for box in some], float)
    if len(boxes) < PICTURES or not pictures[-1][1]:
        return None
    times, places = boxes[:, 0], boxes[:, 1:]
    best = np.array([], int)
    for last in np.flatnonzero(times == times[-1]):
        for i in np.flatnonzero(times <= times[last] - LASTS):
            pace = (places[last] - places[i]) / (times[last] - times[i])
            if PACE[0] <= np.hypot(*pace) <= PACE[1]:
                line = moved_on(times, places, on_the_line(times, places, places[i], pace, times[i]), np.hypot(*pace))
                if (
                    len(line) > max(len(best), PICTURES - 1)
                    and np.ptp(times[line]) >= LASTS
                    and two_that_stay(places[line]) > STAYS
                ):
                    best = line
    if len(best) < PICTURES:
        return None
    first, middle, end = times[best].min(), times[best].mean(), times[best].max()
    place, pace = places[best].mean(axis=0), np.polyfit(times[best] - middle, places[best], 1)[0]
    if not PACE[0] <= np.hypot(*pace) <= PACE[1]:
        return None
    way = [cast(Place, tuple(map(float, place + pace * (time - middle)))) for time in (first, end)]
    return Walker(
        way,
        [float(first), float(end)],
        float(np.hypot(*pace)),
        float(np.degrees(np.arctan2(pace[1], pace[0])) % 360),
        len(best),
        float(first),
        float(end),
    )


class Walkers:
    """The people seen walking so far."""

    pictures: deque[tuple[float, list[Place]]]
    found: list[Walker]

    def __init__(self) -> None:
        self.pictures, self.found = deque(), []

    def add(self, time: float, boxes: list[Place]) -> None:
        """Adds a picture. boxes is the place on the ground of each box in it: north and east."""
        self.pictures.append((time, boxes))
        while self.pictures[0][0] < time - WINDOW:
            self.pictures.popleft()
        pictures = list(self.pictures)
        for _ in boxes:  # two can walk at once, but no more than there are boxes
            walker = walker_among(pictures)
            if walker is None:
                return
            pictures = [
                (when, [box for box in some if off(box, walker.position(when)) > 2 * WITHIN]) for when, some in pictures
            ]
            self.remember(walker)

    def remember(self, walker: Walker) -> None:
        for i, known in enumerate(self.found):
            if walker.first <= known.last and off(walker.way[-1], known.way[-1]) <= PASSED + PACE[1] * (
                walker.last - known.last
            ):
                walker.way, walker.times, walker.first = (
                    known.way + walker.way[-1:],
                    known.times + walker.times[-1:],
                    known.first,
                )
                walker.pictures = max(walker.pictures, known.pictures)
                self.found[i] = walker
                return
        self.found.append(walker)

    def who_passed(self, place: Place, time: float) -> Walker | None:
        """The walker who went past this place at about this time, or None."""
        return next((walker for walker in self.found if went_past(walker, place, time)), None)

    def without_a_find(self, finds: Sequence[tuple[Place, float]]) -> list[Walker]:
        """The walkers that none of the finds belongs to. Each find is ((north, east), when its picture was taken)."""
        return [walker for walker in self.found if not any(went_past(walker, *find) for find in finds)]


def went_past(walker: Walker, place: Place, time: float) -> bool:
    return (
        walker.first - AROUND_THEN <= time <= walker.last + AROUND_THEN and off(place, walker.position(time)) <= PASSED
    )


def off(place: Place, other: Place) -> float:
    """Metres between two places."""
    return float(np.hypot(place[0] - other[0], place[1] - other[1]))
