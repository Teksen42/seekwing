"""Looks for people while the drone flies, and writes each find in finds.jsonl.

    python3 vision/finder.py <run folder>

It reads what the drone itself has: the pictures, and where the drone believed it was. The right
answers in truth.json are never opened here.
"""

import json
import os
import sys
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

# NumPy starts a thread for every core in each process, and they get in the way of the simulator.
# It has to be set before NumPy is loaded.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from PIL import Image

from finding import Grid, look
from geometry import Camera, place_to_pixel
from ground_map import GroundMap
from poses import attitude_at, camera_pose
from spots import person_like
from worlds import CAMERA_ABOVE_FEET, FIELD, FOV_DEG, HEIGHT, WIDTH

SMALLER = 2  # the pictures are halved, which is enough for a person and four times as fast
CAMERA = Camera(WIDTH // SMALLER, HEIGHT // SMALLER, FOV_DEG)
GRID = Grid(north=(0, FIELD), east=(0, FIELD), cell=0.1)
# The method, its threshold, and whether to ask for the length and colours of a person. That takes a
# whole person, and among trees there is rarely one to see. Chosen with sweep.py.
# The forest has the method that found most among 300 and 400 trees per hectare, with its threshold at 300.
SETTINGS = {"field": ("B", 35.0, True), "forest": ("A", 65.5, False)}
AT_ONCE = 3  # pictures looked at in parallel, to keep up with a drone at five times real time
LEAST = 10  # pictures of a place before it can be a find. A place on the track is in about 28.
APART = 3.0  # metres between two finds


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
        text = text[:text.rfind(b"\n") + 1]  # the last line may be half written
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
        return camera_pose((north, east, altitude), attitude_at(moment, time, np.array(self.attitude[near])),
                           CAMERA_ABOVE_FEET)


def look_for_people(picture, altitude, whole_person=True):
    """How odd each pixel of a full-size picture is, in half size. 0 where nothing is like a person,
    if a whole person is what to look for."""
    small = np.asarray(picture.reduce(SMALLER))
    odd = look(CAMERA, [small], altitude)[0]
    return person_like(odd, small, altitude / CAMERA.focal) if whole_person else odd


def look_at_file(path, altitude, whole_person):
    return look_for_people(Image.open(path), altitude, whole_person)


class Find(NamedTuple):
    score: float
    north: float
    east: float
    file: str  # a picture with the find in it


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
        self.ground.add(CAMERA, odd, pose)
        return self.after(pose, file)

    def after(self, pose, file):
        """The same when the picture is already on the map."""
        self.candidates += [Find(*place, file) for place in
                            self.ground.new_finds(*self.rules, self.finds + self.candidates, self.ground.changed)]
        return self.decide([place for place in self.candidates if not in_picture(pose, place)])

    def decide(self, places):
        """The candidates that are finds. They move to the highest place nearby."""
        before = len(self.finds)
        for place in list(places):
            self.candidates.remove(place)
            nearby = self.ground.around(place.north, place.east, APART / 2)
            self.finds += [Find(*best, place.file) for best in self.ground.new_finds(*self.rules, self.finds, nearby)[:1]]
        return self.finds[before:]


def in_picture(pose, place):
    u, v = place_to_pixel(CAMERA, pose, place.north, place.east)
    return 0 <= u < CAMERA.width and 0 <= v < CAMERA.height


def is_searching(pose, altitude):
    """Not on the way up or down."""
    return abs(pose.altitude - altitude) <= 3


def main(folder):
    folder = Path(folder)
    config = json.loads((folder / "config.json").read_text())
    altitude, (method, threshold, whole_person) = config["altitude_m"], SETTINGS[config["world"]]
    flight, frames = Lines(folder / "flight.jsonl"), Lines(folder / "frames.jsonl")
    poses, search, waiting, down = Poses(), Search(method, threshold), deque(), False

    def write(finds, moment):
        for find in finds:
            out.write(json.dumps({"time": moment, "north": round(find.north, 2), "east": round(find.east, 2),
                                  "score": round(find.score, 1), "file": find.file}) + "\n")
        out.flush()

    with open(folder / "finds.jsonl", "w") as out, ProcessPoolExecutor(AT_ONCE) as pool:
        while not down or waiting:
            for frame in frames.new():  # before the flight log, so that no picture is left when it ends
                waiting.append((frame, pool.submit(look_at_file, folder / frame["file"], altitude, whole_person)))
            for line in flight.new():
                if "q" in line:
                    poses.add(line)
                down |= line.get("event") in ("landed", "failed")
            while waiting and poses.time and (down or poses.time[-1] >= waiting[0][0]["time"]):
                frame, odd = waiting.popleft()
                pose = poses.at(frame["time"])
                if is_searching(pose, altitude):
                    write(search.add(odd.result(), pose, frame["file"]), frame["time"])
                else:  # the last candidates are decided when the search is over
                    odd.cancel()
                    write(search.decide(search.candidates), frame["time"])
            if not down:
                time.sleep(0.05)
        if poses.time:
            write(search.decide(search.candidates), poses.time[-1])  # if it never came down


if __name__ == "__main__":
    main(sys.argv[1])
