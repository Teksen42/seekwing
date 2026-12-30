"""A second look at each find from lower down, before it is reported as a person.

When the search is over the drone flies to every find. It goes around it in a square, first as high as the search to see how
tall the trees are there (treetops.py), and then the same way back just above them. The model looks at the find in each of the
pictures from the way back, and the answer is how sure it was on average. Someone who walked is gone by then,
so a find on the way of somebody who was seen to walk (walkers.py) stays a person. What is not a person can still be a
bag that somebody left. That is a clue: whoever carried it may be near. A bag is so small that leaves hide it from most
sides, so there the clearest quarter of the pictures counts.
"""

import numpy as np

from geometry import Camera, pixel_to_place, place_to_pixel
from walkers import Walkers
from worlds import FOV_DEG, HEIGHT, WIDTH

AGAIN = "again.txt"  # where the finder writes what "fly" must go back to
FROM = "heights.txt"  # and from how high, a line for each when the drone has seen the trees there from right above
LOWER = 25  # metres. Never lower, because it is what the limits below are for.
ROOM = 6  # metres between the drone and the tallest tree there, which is measured a little too low (treetops.py)
TOO_TALL = 30  # metres. So near to the camera a top moves too far in the picture to be followed, and one that is taller is measured too low.
OVER = 12  # metres from the find to the trees that count. The drone comes 6 m from it, and a crown is up to 9 m across.
AROUND = 6  # metres to each side of the find. From 25 m it is then seen 13 degrees from straight above, and 19 from a corner.
CAMERA = Camera(WIDTH, HEIGHT, FOV_DEG)
TILE = 640  # pixels both ways, the size of picture that the model knows
NEAR = 1.5  # metres from the find to the middle of a box that still belongs to it
EDGE = 1.0  # metres from the edge of the picture to a find that is seen
THERE = 2  # metres from a corner of the square. On 63 flights the drone came within 0.7 m of every one.
AWAY = 12  # metres from the find. The corners of the square are 8.5 m from it, so then the drone has left.
ENOUGH = 30  # pictures. Straight past on the way to another find gives about 21, and all the way around about 80.
# On average, or it is not a person. The limit that kept most persons without reporting more of the things that somebody left
# than the model before this one, in forests that no verdict rests on (limits.py). DECISIONS.md number 114 and 115.
SURE = 0.28
SURE_HIGH = (
    0.2  # from more than HIGH metres, where a person is smaller in the picture (higher.py). DECISIONS.md number 133.
)
HIGH = 29
SURE_BAG = 0.5
SURE_BAG_HIGH = 0.5  # from more than HIGH metres


def how_low(tallest, search):
    """Where to look again from. search is the height of the search, where nothing was in the way. If the drone does not know how tall
    the trees are, or if they are very tall, it stays there."""
    return float(search if tallest is None or tallest > TOO_TALL else min(max(LOWER, tallest + ROOM), search))


def looked_from(folder, north, east):
    """How high a drone was when it looked again at the find at this place. The first flights always did it from LOWER."""
    if not (folder / FROM).exists():
        return float(LOWER)
    heights, places = (
        np.array([line.split() for line in (folder / name).read_text().splitlines()], float) for name in (FROM, AGAIN)
    )
    return float(heights[np.argmin(np.hypot(*(places[: len(heights)] - (north, east)).T)), 0])


def tile_at(camera, pose, north, east):
    """The left and top of the tile with this place in its middle, or as near as the edges allow."""
    u, v = place_to_pixel(camera, pose, north, east)
    return (
        int(np.clip(round(float(u)) - TILE // 2, 0, camera.width - TILE)),
        int(np.clip(round(float(v)) - TILE // 2, 0, camera.height - TILE)),
    )


def sees(pose, north, east):
    """If this place is in the picture, and not just in its edge."""
    u, v = place_to_pixel(CAMERA, pose, north, east)
    edge = EDGE * CAMERA.focal / pose.altitude
    return bool(edge <= u <= CAMERA.width - edge and edge <= v <= CAMERA.height - edge)


def surest(camera, pose, north, east, boxes, confidences):
    """How sure the model is of what it looks for at this place, and where exactly. 0 and None if it has no box there."""
    best, where = 0.0, None
    for (left, top, right, bottom), confidence in zip(boxes, confidences):
        there = pixel_to_place(camera, pose, (left + right) / 2, (top + bottom) / 2)
        if np.hypot(there[0] - north, there[1] - east) <= NEAR and confidence > best:
            best, where = float(confidence), tuple(map(float, there))
    return best, where


def clearest(sure):
    """How sure the model was on average in the clearest quarter of the pictures. DECISIONS.md number 135."""
    return float(np.mean(sorted(sure)[-max(1, round(len(sure) / 4)) :]))


def corners(north, east):
    """Of the square that the drone flies around a find."""
    return {(north + n, east + e) for n in (-AROUND, AROUND) for e in (-AROUND, AROUND)}


class SecondLook:
    """places is the north and east of each find from the search and times is when its picture was taken, or None for a bag: whoever
    walked past it has a find of their own. walkers is those who walked during the search, and lower is the height that the drone
    looks at each find from, or None as long as nobody knows."""

    def __init__(self, places, times=None, walkers=None, lower=None):
        self.times, self.walkers, self.lower = (
            times or [0.0] * len(places),
            walkers or Walkers(),
            lower or [LOWER] * len(places),
        )
        self.places, self.seen, self.bags, self.decided = places, [[] for _ in places], [[] for _ in places], set()
        self.corners_left = [corners(*place) for place in places]

    def add(self, pose, file, closer):
        """The answers that are ready after one more picture. closer(file, corner) gives the boxes in a tile of it, for each kind."""
        known = [i for i, lower in enumerate(self.lower) if lower is not None]
        for i in known:
            place = self.places[i]
            if abs(pose.altitude - self.lower[i]) > 2:
                continue
            if i not in self.decided and sees(pose, *place):
                corner = tile_at(CAMERA, pose, *place)
                sure = {
                    kind: surest(
                        CAMERA, pose, *place, [np.asarray(box) + np.tile(corner, 2) for box in boxes], confidences
                    )
                    for kind, (boxes, confidences) in closer(file, corner).items()
                }
                self.seen[i].append((*sure["person"], file))
                self.bags[i].append((*sure["bag"], file))
            self.corners_left[i] -= {
                (north, east)
                for north, east in self.corners_left[i]
                if np.hypot(pose.north - north, pose.east - east) <= THERE
            }
        # Not as soon as it is out of the picture: the drone leans in the corners, and then it often is for a moment.
        left = [i for i in known if np.hypot(pose.north - self.places[i][0], pose.east - self.places[i][1]) > AWAY]
        answers = self.decide(left)
        for i in left:
            if self.corners_left[
                i
            ]:  # it only went past on the way to another find, and begins again when it comes back
                self.corners_left[i] = corners(*self.places[i])
        return answers

    def decide(self, finds=None):
        """The answers for these finds, or for all that are left. A find gets none before the drone has been all the way
        around it: on the way around another find it is seen from one side only, and a person can be hidden from there."""
        answers = []
        for i in range(len(self.places)) if finds is None else finds:
            if i in self.decided or self.corners_left[i] or len(self.seen[i]) < ENOUGH:
                continue
            self.decided.add(i)
            sure, as_bag = (
                float(np.mean([one for one, _, _ in self.seen[i]])),
                clearest([one for one, _, _ in self.bags[i]]),
            )
            enough, enough_bag = (SURE_HIGH, SURE_BAG_HIGH) if self.lower[i] > HIGH else (SURE, SURE_BAG)
            alike = sure > enough
            walker = None if alike or self.times[i] is None else self.walkers.who_passed(self.places[i], self.times[i])
            person = alike or walker is not None
            bag = not person and as_bag > enough_bag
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
