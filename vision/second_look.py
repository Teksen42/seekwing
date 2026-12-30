"""A second look at each find from lower down, before it is reported as a person.

When the search is over the drone flies to every find. It flies around it in a square, first at search altitude to
measure how tall the trees are there (treetops.py), and then the same way back just above them. Over tall trees it stays
at search altitude instead and flies a wider square, so that it still sees in under the crowns from the side. The model
looks at the find in each picture from the second round, and the answer is its mean confidence.

A person who walks has left by then, so a find on the path of someone who was seen walking (walkers.py) stays a person.
A find that is not a person can still be a bag. That is a clue, because its owner may be near. A bag is so small that
leaves hide it from most sides, so for a bag only the clearest quarter of the pictures counts.

Most things that are taken for a person look like a bag too, and people rarely do. So some of the confidence in a bag is
taken away from the confidence in a person, and someone who is hidden from most sides needs less to be reported.
"""

import numpy as np

from geometry import Camera, pixel_to_place, place_to_pixel
from walkers import Walkers
from worlds import FOV_DEG, HEIGHT, WIDTH

AGAIN = "again.txt"  # the file in which the finder tells `fly` where to go back to
FROM = "heights.txt"  # and the one that says from how high, with a line for each find once its trees are measured

# All of these are metres.
LOWER = 25  # the height of the second look. Never lower, because the limits below were set at this height.
ROOM = 6  # between the drone and the tallest tree there, which is measured a little too low (treetops.py)
HIGH = 29  # the highest that the drone goes down to. If the trees need more than this, it stays at search altitude.
OVER = 12  # from the find to the trees that count. The drone comes 6 m from it, and a crown is up to 9 m across.
AROUND = 6  # to each side of the find. From 25 m it is then seen 13 degrees from straight above, and 19 from a corner.
NEAR = 1.5  # from the find to the middle of a box that still belongs to it
EDGE = 1.0  # from the edge of the picture to a find that counts as seen
THERE = 2  # from a corner of the square. On 63 flights the drone came within 0.7 m of every corner.

CAMERA = Camera(WIDTH, HEIGHT, FOV_DEG)
TILE = 640  # pixels both ways, the size of picture that the model was trained on
ENOUGH = 30  # pictures. Passing a find on the way to another gives about 21, and all the way around about 80.

# Mean confidence needed for a person, after AGAINST below. against.py set it on forests that had been seen, where it
# keeps most people without reporting more things than before. For a bag it is the mean of the clearest quarter of the
# pictures (docs/decisions.md numbers 135 and 142).
SURE = 0.21
SURE_BAG = 0.78
# From search altitude a person covers fewer pixels, and these two apply instead (docs/decisions.md number 143).
SURE_HIGH = 0.18
SURE_BAG_HIGH = 0.86
AGAINST = 0.2  # of the confidence in a bag is taken from the confidence in a person first (against.py)


def like_a_person(sure, as_bag, against):
    return sure - against * as_bag


def how_low(tallest, search):
    """The height for the second look. search is the height of the search, which is known to be clear. The drone stays
    there if the trees are too tall or were not measured."""
    return float(search if tallest is None or tallest + ROOM > min(HIGH, search) else max(LOWER, tallest + ROOM))


def aside(lower):
    """How far to each side of the find the drone flies at this height. From search altitude it is at the same angle as
    from LOWER. flight/route.cpp does the same calculation."""
    return AROUND * lower / LOWER if lower > HIGH else AROUND


def looked_from(folder, north, east):
    """The height of the second look at the find at this place in a recorded flight. Early flights always used LOWER."""
    if not (folder / FROM).exists():
        return float(LOWER)
    heights, places = (
        np.array([line.split() for line in (folder / name).read_text().splitlines()], float) for name in (FROM, AGAIN)
    )
    return float(heights[np.argmin(np.hypot(*(places[: len(heights)] - (north, east)).T)), 0])


def tile_at(camera, pose, north, east):
    """The left and top of the tile with this place in its middle, or as near to it as the edges allow."""
    u, v = place_to_pixel(camera, pose, north, east)
    return (
        int(np.clip(round(float(u)) - TILE // 2, 0, camera.width - TILE)),
        int(np.clip(round(float(v)) - TILE // 2, 0, camera.height - TILE)),
    )


def sees(pose, north, east):
    """Whether this place is in the picture, and not at the very edge."""
    u, v = place_to_pixel(CAMERA, pose, north, east)
    edge = EDGE * CAMERA.focal / pose.altitude
    return bool(edge <= u <= CAMERA.width - edge and edge <= v <= CAMERA.height - edge)


def surest(camera, pose, north, east, boxes, confidences):
    """The highest confidence within NEAR of this place, and the position of that box. 0 and None if there is no box."""
    best, where = 0.0, None
    for (left, top, right, bottom), confidence in zip(boxes, confidences):
        there = pixel_to_place(camera, pose, (left + right) / 2, (top + bottom) / 2)
        if np.hypot(there[0] - north, there[1] - east) <= NEAR and confidence > best:
            best, where = float(confidence), tuple(map(float, there))
    return best, where


def clearest(sure):
    """The mean confidence in the clearest quarter of the pictures (docs/decisions.md number 135)."""
    return float(np.mean(sorted(sure)[-max(1, round(len(sure) / 4)) :]))


def corners(north, east, lower):
    """The corners of the square that the drone flies around a find at this height."""
    side = aside(lower)
    return {(north + n, east + e) for n in (-side, side) for e in (-side, side)}


class SecondLook:
    """Collects the pictures of each find and gives an answer when the drone has been all the way around it.

    places: (north, east) of each find.
    times: when its picture was taken. None for a bag, because a person who walked past it has a find of their own.
    walkers: the people seen walking during the search.
    lower: the height for each find, None until it is known.
    """

    def __init__(self, places, times=None, walkers=None, lower=None):
        self.times = times or [0.0] * len(places)
        self.walkers = walkers or Walkers()
        self.lower = lower or [LOWER] * len(places)
        self.places, self.seen, self.bags, self.decided = places, [[] for _ in places], [[] for _ in places], set()
        self.corners_left = [None] * len(places)  # not known before the height is
        self.last_corner = [None] * len(places)  # that the drone was at

    def add(self, pose, file, closer):
        """Adds a picture and returns the answers that are ready. closer(file, corner) gives the boxes of each kind in a
        tile of the picture."""
        known = [i for i, lower in enumerate(self.lower) if lower is not None]
        for i in known:
            place = self.places[i]
            if self.corners_left[i] is None:
                self.corners_left[i] = corners(*place, self.lower[i])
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
        # The corners are 1.4 times as far from the find as the sides, so at twice as far the drone has left.
        left = [
            i
            for i in known
            if np.hypot(pose.north - self.places[i][0], pose.east - self.places[i][1]) > 2 * aside(self.lower[i])
        ]
        answers = self.decide([i for i in known if i in left or self.is_round(i, pose)])
        for i in left:
            # The drone only passed on its way to another find, and starts from the beginning when it comes back.
            if self.corners_left[i]:
                self.corners_left[i] = corners(*self.places[i], self.lower[i])
        return answers

    def is_round(self, i, pose):
        """Whether the drone has been to every corner of this find and left the last one. Over tall trees it is at the
        same altitude all the time, and what it sees from the way around the next find must not count here."""
        if self.corners_left[i] != set():
            return False
        north, east = self.last_corner[i]
        return np.hypot(pose.north - north, pose.east - east) > THERE

    def decide(self, finds=None):
        """The answers for these finds, or for all that are left. A find gets none until the drone has been all the way
        around it. From the square around another find it is seen from one side only, where a person can be hidden."""
        answers = []
        for i in range(len(self.places)) if finds is None else finds:
            if i in self.decided or self.corners_left[i] != set() or len(self.seen[i]) < ENOUGH:
                continue
            self.decided.add(i)
            sure = float(np.mean([one for one, _, _ in self.seen[i]]))
            as_bag = clearest([one for one, _, _ in self.bags[i]])
            enough, enough_bag = (SURE_HIGH, SURE_BAG_HIGH) if self.lower[i] > HIGH else (SURE, SURE_BAG)
            alike = like_a_person(sure, as_bag, AGAINST) > enough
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
