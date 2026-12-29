"""A second look at each find from lower down, before it is reported as a person.

When the search is over the drone flies around every find in a square, just above the trees. The model looks
at the find in each of those pictures, and the answer is how sure it was on average. Someone who walked is gone by then,
so a find on the way of somebody who was seen to walk (walkers.py) stays a person.
"""

import numpy as np

from geometry import Camera, pixel_to_place, place_to_pixel
from walkers import Walkers
from worlds import FOV_DEG, HEIGHT, WIDTH

LOWER = 25  # metres. The tallest trees are 20 m, and the drone cannot see them.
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


def tile_at(camera, pose, north, east):
    """The left and top of the tile with this place in its middle, or as near as the edges allow."""
    u, v = place_to_pixel(camera, pose, north, east)
    return (int(np.clip(round(float(u)) - TILE // 2, 0, camera.width - TILE)),
            int(np.clip(round(float(v)) - TILE // 2, 0, camera.height - TILE)))


def sees(pose, north, east):
    """If this place is in the picture, and not just in its edge."""
    u, v = place_to_pixel(CAMERA, pose, north, east)
    edge = EDGE * CAMERA.focal / pose.altitude
    return bool(edge <= u <= CAMERA.width - edge and edge <= v <= CAMERA.height - edge)


def surest(camera, pose, north, east, boxes, confidences):
    """How sure the model is of a person at this place, and where exactly. 0 and None if it has no box there."""
    best, where = 0.0, None
    for (left, top, right, bottom), confidence in zip(boxes, confidences):
        there = pixel_to_place(camera, pose, (left + right) / 2, (top + bottom) / 2)
        if np.hypot(there[0] - north, there[1] - east) <= NEAR and confidence > best:
            best, where = float(confidence), tuple(map(float, there))
    return best, where


def corners(north, east):
    """Of the square that the drone flies around a find."""
    return {(north + n, east + e) for n in (-AROUND, AROUND) for e in (-AROUND, AROUND)}


class SecondLook:
    """places is the north and east of each find from the search and times is when its picture was taken. walkers is those
    who walked during the search."""

    def __init__(self, places, times=None, walkers=None):
        self.times, self.walkers = times or [0.0] * len(places), walkers or Walkers()
        self.places, self.seen, self.decided = places, [[] for _ in places], set()
        self.corners_left = [corners(*place) for place in places]

    def add(self, pose, file, persons):
        """The answers that are ready after one more picture. persons(file, corner) gives the boxes in a tile of it."""
        if abs(pose.altitude - LOWER) > 2:
            return []
        for i, place in enumerate(self.places):
            if i not in self.decided and sees(pose, *place):
                corner = tile_at(CAMERA, pose, *place)
                boxes, confidences = persons(file, corner)
                boxes = [np.asarray(box) + np.tile(corner, 2) for box in boxes]
                self.seen[i].append((*surest(CAMERA, pose, *place, boxes, confidences), file))
            self.corners_left[i] -= {(north, east) for north, east in self.corners_left[i]
                                     if np.hypot(pose.north - north, pose.east - east) <= THERE}
        # Not as soon as it is out of the picture: the drone leans in the corners, and then it often is for a moment.
        left = [i for i, (north, east) in enumerate(self.places) if np.hypot(pose.north - north, pose.east - east) > AWAY]
        answers = self.decide(left)
        for i in left:
            if self.corners_left[i]:  # it only went past on the way to another find, and begins again when it comes back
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
            sure = float(np.mean([one for one, _, _ in self.seen[i]]))
            where = [place for _, place, _ in self.seen[i] if place]
            north, east = np.median(where, axis=0) if where else self.places[i]
            walker = None if sure > SURE else self.walkers.who_passed(self.places[i], self.times[i])
            answers.append({"find": i, "person": sure > SURE or walker is not None, "score": round(sure, 3), "pictures": len(self.seen[i]),
                            "north": round(float(north), 2), "east": round(float(east), 2), "file": max(self.seen[i], key=lambda one: one[0])[2]}
                           | ({"walked": {"speed": round(walker.speed, 1), "heading": round(walker.heading), "last_seen": walker.last,
                                          "north": round(walker.way[-1][0], 2), "east": round(walker.way[-1][1], 2)}} if walker else {}))
        return answers
