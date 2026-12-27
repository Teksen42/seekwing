"""A flight seen from outside, for the film.

    python3 vision/outside.py take-off ~/drone-data/runs/2026-12-27_091456-forest-search-2006 pictures/

The flight is over. The same forest is made again from its seed, a drone without motors is moved along
the track that was flown, and another camera follows it. So nothing here can change a measurement.
"""

import argparse
import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

from finder import Poses
from forest import SEARCH, forest
from geometry import Pose
from measure import read_lines
from worlds import CAMERA, CAMERA_ABOVE_FEET, FOV_DEG, HEIGHT, WIDTH, draw_textures, world

WIDE = 1280, 720, 65  # width and height in pixels, and degrees across
BASE = Path.home() / "PX4-Autopilot/Tools/simulation/gz/models/x500_base"
BODY = 0.24  # metres from the drone's feet to its middle


def soft(share):
    """From 0 to 1, slowly at both ends."""
    return share * share * (3 - 2 * share)


def look_at(eye, target):
    """The pose of a camera at eye with target in the middle of its picture. North, east and height."""
    north, east, up = np.subtract(target, eye)
    return Pose(*eye, pitch=90 + np.degrees(np.arctan2(up, np.hypot(north, east))), yaw=np.degrees(np.arctan2(east, north)))


def smooth(values, width):
    """The mean of the width values around each one. width is odd. The first and the last go on outside the ends."""
    padded = np.pad(values, ((width // 2, width // 2), (0, 0)), "edge")
    return np.stack([np.convolve(column, np.full(width, 1 / width), "valid") for column in padded.T], axis=1)


def behind(track, back, up, width):
    """A camera that follows the drone. It is calmer than the drone, so that you can see it lean and turn."""
    place = smooth(np.array([(pose.north, pose.east, pose.altitude) for pose in track]), width)
    yaw = np.radians([pose.yaw for pose in track])
    nose = smooth(np.stack([np.cos(yaw), np.sin(yaw)], axis=1), width)
    nose /= np.linalg.norm(nose, axis=1)[:, None]
    eyes = place - back * np.column_stack([nose, np.zeros(len(track))]) + (0, 0, up)
    return [look_at(tuple(map(float, eye)), (pose.north, pose.east, pose.altitude)) for eye, pose in zip(eyes, track)]


def rotors():
    """Forward, left and up from the middle of the drone, in metres."""
    links = ET.parse(BASE / "model.sdf").findall("model/link")
    return [tuple(map(float, link.findtext("pose").split()[:3])) for link in links if link.get("name").startswith("rotor_")]


def drone():
    """How PX4's x500 looks, and nothing else of it. A rotor that turns is a thin shadow of a disc."""
    base = ET.parse(BASE / "model.sdf").find("model/link[@name='base_link']")
    visuals = "".join(ET.tostring(visual, "unicode") for visual in base.findall("visual")).replace("model://x500_base", str(BASE))
    for i, (forward, left, up) in enumerate(rotors()):
        visuals += f"""
        <visual name="disc_{i}">
          <pose>{forward} {left} {up} 0 0 0</pose>
          <transparency>0.6</transparency>
          <cast_shadows>false</cast_shadows>
          <geometry><cylinder><radius>0.16</radius><length>0.004</length></cylinder></geometry>
          <material><ambient>0.1 0.1 0.1 1</ambient><diffuse>0.1 0.1 0.1 1</diffuse></material>
        </visual>"""
    return f"""
    <model name="flown">
      <link name="link"><gravity>false</gravity>{visuals}</link>
    </model>"""


def seen_from_outside(folder, track, eyes):
    """One picture for each pose of the drone and of the camera."""
    from rig import RIG, STEP, take_pictures  # needs Gazebo

    config = json.loads((folder / "config.json").read_text())
    models, _ = forest(config["seed"], config["density"], SEARCH, config["persons"])
    draw_textures(config["seed"])
    width, height, across = WIDE
    camera = (CAMERA.replace(f"<width>{WIDTH}</width><height>{HEIGHT}</height>", f"<width>{width}</width><height>{height}</height>")
              .replace(f"{np.radians(FOV_DEG):.6f}", f"{np.radians(across):.6f}"))
    text = world("forest", models + drone(), 0, STEP, RIG.replace(CAMERA, camera))
    with tempfile.TemporaryDirectory() as place:
        path = Path(place) / "forest.sdf"
        path.write_text(text.replace("<background>0.7 0.7 0.7 1</background>", "<sky/>"))
        yield from take_pictures(path, eyes, moved={"flown": track})


class Flown:
    """The track of a flight, and the ways to look at it."""

    def __init__(self, folder):
        self.folder, self.poses = folder, Poses()
        for line in read_lines(folder / "flight.jsonl"):
            if "q" in line:
                self.poses.add(line)
        self.up = next(time for time, place in zip(self.poses.time, self.poses.place) if place[2] > 0.3)  # when it left the ground

    def track(self, start, seconds, number):
        """The middle of the drone at each picture. start is in seconds after it left the ground."""
        poses = [self.poses.at(self.up + start + seconds * i / number) for i in range(number)]
        lift = BODY - CAMERA_ABOVE_FEET
        return [Pose(pose.north, pose.east, pose.altitude + lift, pose.roll, pose.pitch, pose.yaw) for pose in poses]

    def take_off(self, number):
        """From the forest floor, while the drone rises over the trees."""
        track = self.track(-1, 14, number)
        return track, [look_at((-3.2, 1.6, 0.9), (pose.north, pose.east, pose.altitude)) for pose in track]

    def follow(self, start, seconds, number):
        track = self.track(start, seconds, number)
        return track, behind(track, back=3.2, up=1.1, width=2 * (number // 8) + 1)

    def dive(self, moment, person, number):
        """From the drone at this moment on the simulator's clock and down to the person."""
        pose = self.poses.at(moment)
        far = np.array([pose.north, pose.east, pose.altitude - 1])
        near = np.array([person["north"], person["east"], 0]) + [-2.6, -1.4, 3.2]
        eyes = [tuple(map(float, far + soft(i / (number - 1)) * (near - far))) for i in range(number)]
        return [pose] * number, [look_at(eye, (person["north"], person["east"], 0.2)) for eye in eyes]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("shot", choices=["take-off", "follow", "dive"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--start", type=float, default=30, help="seconds after take-off, for follow")
    parser.add_argument("--number", type=int, default=6, help="pictures")
    arguments = parser.parse_args()
    flown = Flown(arguments.folder)
    if arguments.shot == "take-off":
        shot = flown.take_off(arguments.number)
    elif arguments.shot == "follow":
        shot = flown.follow(arguments.start, 10, arguments.number)
    else:
        truth = json.loads((arguments.folder / "truth.json").read_text())
        find = min(read_lines(arguments.folder / "finds.jsonl"), key=lambda find: np.hypot(
            find["north"] - truth["persons"][0]["north"], find["east"] - truth["persons"][0]["east"]))
        frame = next(frame for frame in read_lines(arguments.folder / "frames.jsonl") if frame["file"] == find["file"])
        shot = flown.dive(frame["time"], truth["persons"][0], arguments.number)
    arguments.out.mkdir(parents=True, exist_ok=True)
    for i, picture in enumerate(seen_from_outside(arguments.folder, *shot)):
        Image.fromarray(picture).save(arguments.out / f"{i:04d}.jpg", quality=92)


if __name__ == "__main__":
    main()
