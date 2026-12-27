"""Looks for people while the drone flies, and writes each find in finds.jsonl.

    python3 vision/finder.py <run folder>

It reads what the drone itself has: the pictures, and where the drone believed it was. The right
answers in truth.json are never opened here.
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from finding import Grid, look
from geometry import Camera
from ground_map import GroundMap
from poses import attitude_at, camera_pose
from spots import person_like
from worlds import CAMERA_ABOVE_FEET, FIELD, FOV_DEG, HEIGHT, WIDTH

SMALLER = 2  # the pictures are halved, which is enough for a person and four times as fast
CAMERA = Camera(WIDTH // SMALLER, HEIGHT // SMALLER, FOV_DEG)
GRID = Grid(north=(0, FIELD), east=(0, FIELD), cell=0.1)
METHOD, THRESHOLD = "B", 100.0  # chosen with sweep.py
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


def look_for_people(picture, altitude):
    """How odd each pixel of a full-size picture is, in half size. 0 where nothing is like a person."""
    small = np.asarray(picture.reduce(SMALLER))
    return person_like(look(CAMERA, [small], altitude)[0], small, altitude / CAMERA.focal)


def main(folder):
    folder = Path(folder)
    altitude = json.loads((folder / "config.json").read_text())["altitude_m"]
    flight, frames = Lines(folder / "flight.jsonl"), Lines(folder / "frames.jsonl")
    poses, ground, finds, waiting, down = Poses(), GroundMap(GRID), [], [], False
    with open(folder / "finds.jsonl", "w") as out:
        while not down or waiting:
            waiting += frames.new()  # before the flight log, so that no picture is left when it ends
            for line in flight.new():
                if "q" in line:
                    poses.add(line)
                down |= line.get("event") in ("landed", "failed")
            while waiting and poses.time and (down or poses.time[-1] >= waiting[0]["time"]):
                frame = waiting.pop(0)
                pose = poses.at(frame["time"])
                if abs(pose.altitude - altitude) > 3:  # on the way up or down
                    continue
                ground.add(CAMERA, look_for_people(Image.open(folder / frame["file"]), altitude), pose)
                for score, north, east in ground.new_finds(METHOD, THRESHOLD, LEAST, APART, finds):
                    finds.append((score, north, east))
                    out.write(json.dumps({"time": frame["time"], "north": round(north, 2), "east": round(east, 2),
                                          "score": round(score, 1), "file": frame["file"]}) + "\n")
                    out.flush()
            if not down:
                time.sleep(0.05)


if __name__ == "__main__":
    main(sys.argv[1])
