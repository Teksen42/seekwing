"""Someone who walks is in a new place in each picture, and is gone when the drone comes back for a second look.

So they have to be known from the pictures of the search. The boxes that the model draws are laid out on the ground, and
if enough of them lie on a line, one after the other and at the pace of someone who walks, it is somebody who does.
What two things that lie still can explain does not count.

A thing high up in a tree does the same as someone who walks against the drone: the place that it hides slides away under
it as the drone flies past. If the model took it for a person in four pictures, it would be taken for a walker, and the
second look could not take that back. DECISIONS.md number 97 says how often it has been looked for.
"""

from collections import deque
from dataclasses import dataclass

import numpy as np

PACE = 0.6, 2.2  # metres in a second. Slowly through a forest, and fast on a path.
WITHIN = 0.5  # metres from the line to the middle of a box that is on it
PICTURES = 4  # that show them on the line
LASTS = 1.5  # seconds from the first of these to the last. In 1.5 seconds someone walks 2 m.
WINDOW = 8.0  # seconds. A place is in the picture for about 7.
STAYS = 0.25  # metres. Two things that lie still fit their boxes this well.
PASSED = 2.0  # metres from where they were to a find that was them
AROUND_THEN = 2.0  # seconds before the first or after the last picture of them that the picture of the find may be from


@dataclass
class Walker:
    way: list  # (north, east), from where they were first to where they were last
    times: list  # when they were at each of these, in seconds
    speed: float
    heading: float  # degrees, from north towards east
    pictures: int
    first: float  # seconds
    last: float

    def position(self, time):
        """Where they were at this time. Before and after it is where they were first and last."""
        return tuple(float(np.interp(time, self.times, side)) for side in zip(*self.way))


def on_the_line(times, places, start, pace, time):
    """The index of the box nearest to the line in each picture, if one is near enough."""
    off = np.linalg.norm(places - (start + np.outer(times - time, pace)), axis=1)
    best = {}
    for i in np.flatnonzero(off <= WITHIN):
        if times[i] not in best or off[i] < off[best[times[i]]]:
            best[times[i]] = i
    return np.array(sorted(best.values()), int)


def two_that_stay(places):
    """How far the boxes, in the order of time, are from two places: the first of them at one, and the rest at the other."""

    def off(some):
        return ((some - some.mean(axis=0)) ** 2).sum()

    return np.sqrt(min(off(places[:i]) + off(places[i:]) for i in range(1, len(places))) / len(places))


def moved_on(times, places, line, speed):
    """The boxes on the line where nothing was seen when the one who walks had not come yet, or was gone. What lies still is seen then too."""
    near = np.linalg.norm(places[line, None] - places[None], axis=2) <= WITHIN
    elsewhere = np.abs(times[line, None] - times[None]) * speed > 2 * WITHIN
    return line[~(near & elsewhere).any(axis=1)]


def walker_among(pictures):
    """The one that shows in most of the pictures and also in the last of them, or None. Each picture is (time, [(north, east)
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
    way = [tuple(map(float, place + pace * (time - middle))) for time in (first, end)]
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
    """Those who have been seen to walk so far."""

    def __init__(self):
        self.pictures, self.found = deque(), []

    def add(self, time, boxes):
        """One more picture, and the place on the ground of each box in it: north and east."""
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

    def remember(self, walker):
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

    def who_passed(self, place, time):
        """The one who went past this place at about this time, or None."""
        return next((walker for walker in self.found if went_past(walker, place, time)), None)

    def without_a_find(self, finds):
        """Those that none of the finds is. finds is ((north, east), when its picture was taken) for each."""
        return [walker for walker in self.found if not any(went_past(walker, *find) for find in finds)]


def went_past(walker, place, time):
    return (
        walker.first - AROUND_THEN <= time <= walker.last + AROUND_THEN and off(place, walker.position(time)) <= PASSED
    )


def off(place, other):
    """Metres between two places."""
    return float(np.hypot(place[0] - other[0], place[1] - other[1]))
