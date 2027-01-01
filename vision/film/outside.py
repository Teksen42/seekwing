"""Renders a recorded flight as seen from outside, for the film.

    python3 -m vision.film.outside take_off ~/drone-data/runs/2026-12-27_091456-forest-search-2006 pictures/

This runs after the flight. The same forest is generated again from its seed, a model of the drone is moved along the
recorded track, and a second camera follows it. So nothing here can affect a measurement.
"""

import argparse
import json
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import numpy as np
from PIL import Image

from vision.drone.finder import ROUTE_FLOWN
from vision.drone.geometry import Pose
from vision.drone.poses import Poses
from vision.flights.measure import judge_finds, read_lines
from vision.flights.run import with_somebody
from vision.simulator.worlds import CAMERA, CAMERA_ABOVE_FEET, FOV_DEG, HEIGHT, WIDTH, draw_textures, world

# Width and height in pixels, and the field of view in degrees. The film has fewer pixels, which makes the edges smooth.
WIDE = 2560, 1440, 65
BASE = Path.home() / "PX4-Autopilot/Tools/simulation/gz/models/x500_base"
BODY = 0.24  # metres from the drone's feet to its middle
FLOOR = -2.4, -2.6, 1.5  # a place near the forest floor by the take-off point: north, east and height


def soft(share: float) -> float:
    """Eases a share from 0 to 1, slowly at both ends."""
    return share * share * (3 - 2 * share)


def look_at(eye: tuple[float, float, float], target: tuple[float, float, float]) -> Pose:
    """The pose of a camera at eye that points at target. Both are (north, east, height)."""
    north, east, up = np.subtract(target, eye)
    return Pose(
        *eye, pitch=90 + np.degrees(np.arctan2(up, np.hypot(north, east))), yaw=np.degrees(np.arctan2(east, north))
    )


def smooth(values: np.ndarray, width: int) -> np.ndarray:
    """The moving average over width values, which must be odd. The first and the last value are repeated at the
    ends."""
    padded = np.pad(values, ((width // 2, width // 2), (0, 0)), "edge")
    return np.stack([np.convolve(column, np.full(width, 1 / width), "valid") for column in padded.T], axis=1)


def behind(track: list[Pose], back: float, up: float, width: int) -> list[Pose]:
    """A camera that follows the drone. It moves more smoothly than the drone, so that the drone can be seen to lean and
    turn."""
    place = smooth(np.array([(pose.north, pose.east, pose.altitude) for pose in track]), width)
    yaw = np.radians([pose.yaw for pose in track])
    nose = smooth(np.stack([np.cos(yaw), np.sin(yaw)], axis=1), width)
    nose /= np.linalg.norm(nose, axis=1)[:, None]
    eyes = place - back * np.column_stack([nose, np.zeros(len(track))]) + (0, 0, up)
    return [
        look_at(cast(tuple[float, float, float], tuple(map(float, eye))), (pose.north, pose.east, pose.altitude))
        for eye, pose in zip(eyes, track)
    ]


def rotors() -> list[tuple[float, ...]]:
    """The places of the rotors: metres forward, left and up from the middle of the drone."""
    links = ET.parse(BASE / "model.sdf").findall("model/link")
    return [
        tuple(map(float, link.findtext("pose").split()[:3])) for link in links if link.get("name").startswith("rotor_")
    ]


def drone() -> str:
    """A model with the shape of PX4's x500, but without motors and sensors. A spinning rotor is a thin transparent
    disc."""
    base = ET.parse(BASE / "model.sdf").find("model/link[@name='base_link']")
    visuals = "".join(ET.tostring(visual, "unicode") for visual in base.findall("visual")).replace(
        "model://x500_base", str(BASE)
    )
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


def seen_from_outside(folder: Path, track: list[Pose], eyes: list[Pose]) -> Iterator[np.ndarray]:
    """One picture for each pose of the drone in track and of the camera in eyes."""
    from vision.simulator.rig import RIG, STEP, take_pictures  # imported here because it needs Gazebo

    config = json.loads((folder / "config.json").read_text())
    if config.get("who") == "walking":
        sys.exit("Somebody walks on this flight, and here they would stand still")
    models, _ = with_somebody(config)
    draw_textures(config["seed"])
    width, height, across = WIDE
    camera = CAMERA.replace(
        f"<width>{WIDTH}</width><height>{HEIGHT}</height>", f"<width>{width}</width><height>{height}</height>"
    ).replace(f"{np.radians(FOV_DEG):.6f}", f"{np.radians(across):.6f}")
    text = world("forest", models + drone(), 0, STEP, RIG.replace(CAMERA, camera))
    with tempfile.TemporaryDirectory() as place:
        path = Path(place) / "forest.sdf"
        path.write_text(text.replace("<background>0.7 0.7 0.7 1</background>", "<sky/>"))
        yield from take_pictures(path, eyes, seed=None, moved={"flown": track})


class Flown:
    """The track of a flight, and the shots of it. Each shot returns the poses of the drone and of the camera."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.poses = folder, Poses.of_flight(folder)
        in_the_air = [time for time, place in zip(self.poses.time, self.poses.place) if place[2] > 0.3]
        self.up, self.down = in_the_air[0], in_the_air[-1]  # in simulated time

    def track(self, start: float, seconds: float, number: int) -> list[Pose]:
        """The pose of the middle of the drone at each picture."""
        poses = [self.poses.at(start + seconds * i / number) for i in range(number)]
        lift = BODY - CAMERA_ABOVE_FEET
        return [Pose(pose.north, pose.east, pose.altitude + lift, pose.roll, pose.pitch, pose.yaw) for pose in poses]

    def from_the_ground(self, start: float, number: int) -> tuple[list[Pose], list[Pose]]:
        track = self.track(start, 14, number)
        return track, [look_at(FLOOR, (pose.north, pose.east, pose.altitude)) for pose in track]

    def take_off(self, number: int) -> tuple[list[Pose], list[Pose]]:
        return self.from_the_ground(self.up - 1, number)

    def land(self, number: int) -> tuple[list[Pose], list[Pose]]:
        return self.from_the_ground(self.down - 12, number)

    def follow(self, number: int, start: float = 250) -> tuple[list[Pose], list[Pose]]:
        """Follows the drone from start seconds after take-off, when it is over the middle of the forest."""
        track = self.track(self.up + start, 12, number)
        return track, behind(track, back=2.4, up=1.1, width=2 * (number // 8) + 1)

    def descend(self, number: int) -> tuple[list[Pose], list[Pose]]:
        """The descent from search altitude to just above the trees, on the way to the first second look. The camera is
        high above the drone and starts late, because otherwise the edge of the forest would be in the picture."""
        searched = next(
            line["time"] for line in read_lines(self.folder / "flight.jsonl") if line.get("event") == ROUTE_FLOWN
        )
        height = self.poses.at(searched).altitude
        start = next(
            time for time, place in zip(self.poses.time, self.poses.place) if time > searched and place[2] < height - 6
        )
        track = self.track(start, 9.5, number)
        return track, behind(track, back=2.4, up=3.4, width=2 * (number // 8) + 1)

    def dive(self, number: int) -> tuple[list[Pose], list[Pose]]:
        """Moves from the drone down to the first person it found."""
        persons = json.loads((self.folder / "truth.json").read_text())["persons"]
        finds = read_lines(self.folder / "finds.jsonl")
        person, find = next(
            (person, finds[k]) for person, k in zip(persons, judge_finds(finds, persons)["first_find"]) if k is not None
        )
        frame = next(frame for frame in read_lines(self.folder / "frames.jsonl") if frame["file"] == find["file"])
        pose = self.poses.at(frame["time"])
        far = np.array([pose.north, pose.east, pose.altitude - 1])
        near = np.array([person["north"], person["east"], 0]) + [-2.6, -1.4, 3.2]
        eyes = [
            cast(tuple[float, float, float], tuple(map(float, far + soft(i / (number - 1)) * (near - far))))
            for i in range(number)
        ]
        return [pose] * number, [look_at(eye, (person["north"], person["east"], 0.2)) for eye in eyes]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("shot", choices=["take_off", "follow", "descend", "dive", "land"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--number", type=int, default=6, help="pictures")
    arguments = parser.parse_args()
    arguments.out.mkdir(parents=True, exist_ok=True)
    shot = getattr(Flown(arguments.folder), arguments.shot)(arguments.number)
    for i, picture in enumerate(seen_from_outside(arguments.folder, *shot)):
        Image.fromarray(picture).save(arguments.out / f"{i:04d}.jpg", quality=95)


if __name__ == "__main__":
    main()
