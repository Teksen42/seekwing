"""Converts a pixel to a place on the ground, and back again.

World: metres north, metres east, height above flat ground.
Drone: forward, right, down. Positive roll is right side down, positive pitch is nose up,
yaw is the compass direction of the nose. Angles are in degrees.
The camera looks straight down out of the drone, with the top of the picture towards the nose.
"""

from dataclasses import dataclass
from typing import overload

import numpy as np


Place = tuple[float, float]  # metres north and east


@dataclass(frozen=True)
class Camera:
    width: int
    height: int
    fov_deg: float  # across the width

    @property
    def focal(self) -> float:
        return self.width / 2 / np.tan(np.radians(self.fov_deg / 2))


@dataclass(frozen=True)
class Pose:
    north: float
    east: float
    altitude: float
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0

    def rotation(self) -> np.ndarray:
        """Matrix that turns (forward, right, down) into (north, east, down)."""
        (sr, sp, sy) = np.sin(np.radians([self.roll, self.pitch, self.yaw]))
        (cr, cp, cy) = np.cos(np.radians([self.roll, self.pitch, self.yaw]))
        about_forward = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        about_right = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
        about_down = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
        return about_down @ about_right @ about_forward


@overload
def pixel_to_place(camera: Camera, pose: Pose, u: float, v: float, height: float = ...) -> Place: ...
@overload
def pixel_to_place(
    camera: Camera, pose: Pose, u: np.ndarray, v: np.ndarray, height: float | np.ndarray = ...
) -> tuple[np.ndarray, np.ndarray]: ...
def pixel_to_place(
    camera: Camera, pose: Pose, u: float | np.ndarray, v: float | np.ndarray, height: float | np.ndarray = 0.0
) -> tuple[float | np.ndarray, float | np.ndarray]:
    """Where the ray through pixel (u, v) meets the horizontal plane at this height.

    (0, 0) is the outer corner of the first pixel, so the centre of pixel i is i + 0.5.
    A ray that never comes down gives NaN.
    """
    right = (np.asarray(u) - camera.width / 2) / camera.focal
    back = (np.asarray(v) - camera.height / 2) / camera.focal
    m = pose.rotation()
    north, east, down = (-m[i, 0] * back + m[i, 1] * right + m[i, 2] for i in range(3))
    stretch = (pose.altitude - height) / np.where(down > 0, down, np.nan)
    return pose.north + stretch * north, pose.east + stretch * east


@overload
def place_to_pixel(
    camera: Camera, pose: Pose, north: float, east: float, height: float = ...
) -> tuple[float, float]: ...
@overload
def place_to_pixel(
    camera: Camera, pose: Pose, north: np.ndarray, east: np.ndarray, height: float = ...
) -> tuple[np.ndarray, np.ndarray]: ...
def place_to_pixel(
    camera: Camera, pose: Pose, north: float | np.ndarray, east: float | np.ndarray, height: float = 0.0
) -> tuple[float | np.ndarray, float | np.ndarray]:
    """The pixel that sees this place. It may lie outside the picture."""
    m = pose.rotation()
    north, east = np.asarray(north) - pose.north, np.asarray(east) - pose.east
    down = pose.altitude - height
    # The transpose turns the other way, from world to drone.
    forward, right, below = (m[0, i] * north + m[1, i] * east + m[2, i] * down for i in range(3))
    below = np.where(below > 0, below, np.nan)
    return (camera.width / 2 + camera.focal * right / below, camera.height / 2 - camera.focal * forward / below)


def footprint(camera: Camera, altitude: float) -> tuple[float, float]:
    """Metres of ground across and along the picture of a level drone."""
    across = altitude * camera.width / camera.focal
    return across, across * camera.height / camera.width
