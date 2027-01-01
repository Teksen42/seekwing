"""Measures how tall the trees under the drone are, before it descends to look at a find again.

When the drone moves 1 m, a treetop moves further in the picture than the ground does, because it is nearer. So corners
are tracked from one picture to the next, and the two rays to a corner meet at the height of the leaf. This needs only
the pictures and the drone's own position, and no other instrument.

The top of a tall tree is in the picture only when the drone is almost directly above it. From 40 m a top 30 m up is
seen at most 4.7 m to each side, and the tracks of the search are 28 m apart. So the heights are known only along the
route that the drone has just flown.

vision/experiments/tree_heights.py compares the heights with the true ones.
"""

from pathlib import Path
from typing import cast

import cv2
import numpy as np

from vision.drone.geometry import Camera, Place, Pose, pixel_to_place, place_to_pixel

GUESS = 15.0  # metres up. The search for a corner in the next picture starts here, between the ground and the treetops.
BASE = 0.9  # metres between the two pictures. With 1.8 tops 30 m up were lost, and measured 5 m too low.
CORNERS = 1500  # to track in each picture
MEET = 0.25  # metres. If the two rays pass further apart than this, they do not belong to the same leaf.
CELL = 4.0  # metres. A crown is 3 to 9 m across.
AGREE = 4  # points in a cell that must reach a height before it counts, because a few are always wrong

Pixels = tuple[np.ndarray, np.ndarray]  # how far right and how far down


def height_of(
    camera: Camera, pose: Pose, pixels: Pixels, later: Pose, later_pixels: Pixels
) -> tuple[np.ndarray, np.ndarray]:
    """The height at which the two rays are closest, and how far apart they are there."""
    (north, east), (north_up, east_up) = (
        np.subtract(pixel_to_place(camera, pose, *pixels, height), pixel_to_place(camera, later, *later_pixels, height))
        for height in (0.0, 1.0)
    )
    by_north, by_east = north_up - north, east_up - east  # how much the distance between the rays changes per metre up
    height = -(north * by_north + east * by_east) / (by_north**2 + by_east**2)
    return height, np.hypot(north + height * by_north, east + height * by_east)


def follow(
    camera: Camera, picture: np.ndarray, later_picture: np.ndarray, pose: Pose, later: Pose
) -> tuple[Pixels, Pixels]:
    """Tracks corners from one grey picture to a later one. Returns their pixels in both."""
    corners = cv2.goodFeaturesToTrack(picture, CORNERS, 0.01, 5)
    if corners is None:
        return (np.empty(0),) * 2, (np.empty(0),) * 2
    # OpenCV calls the middle of the first pixel 0, and geometry.py calls it 0.5.
    start = (
        np.stack(
            place_to_pixel(
                camera, later, *pixel_to_place(camera, pose, *cast(Pixels, corners[:, 0].T + 0.5), GUESS), GUESS
            ),
            axis=1,
        ).astype(np.float32)[:, None]
        - 0.5
    )
    size, use_start = (15, 15), cv2.OPTFLOW_USE_INITIAL_FLOW
    there, found, _ = cv2.calcOpticalFlowPyrLK(
        picture, later_picture, corners, start.copy(), winSize=size, maxLevel=3, flags=use_start
    )
    back, found_back, _ = cv2.calcOpticalFlowPyrLK(
        later_picture, picture, there, corners.copy(), winSize=size, maxLevel=3, flags=use_start
    )
    good = (found[:, 0] == 1) & (found_back[:, 0] == 1) & (np.abs(back - corners).max(axis=(1, 2)) < 0.5)
    return tuple(corners[good, 0].T + 0.5), tuple(there[good, 0].T + 0.5)


class Treetops:
    """The heights of the leaves that have been seen so far."""

    last: tuple[np.ndarray, Pose] | None  # the previous picture, in grey
    heights: dict[tuple[int, int], list[float]]  # for each cell
    way: set[tuple[int, int]]  # the cells that the drone flew over

    def __init__(self) -> None:
        self.last, self.heights, self.way = None, {}, set()

    def look(self, camera: Camera, path: Path, pose: Pose) -> None:
        """add() from a full-size picture file. The file is only read if the drone has moved far enough."""
        if self.has_moved(pose):
            self.add(camera, cv2.imread(str(path), cv2.IMREAD_REDUCED_GRAYSCALE_2), pose)

    def has_moved(self, pose: Pose) -> bool:
        return self.last is None or np.hypot(self.last[1].north - pose.north, self.last[1].east - pose.east) >= BASE

    def add(self, camera: Camera, picture: np.ndarray, pose: Pose) -> None:
        """Compares a grey picture with the previous one, if the drone has moved far enough since then."""
        if not self.has_moved(pose):
            return
        if self.last:
            earlier, there = self.last
            pixels, later_pixels = follow(camera, earlier, picture, there, pose)
            height, apart = height_of(camera, there, pixels, pose, later_pixels)
            good = (apart < MEET) & (height < there.altitude)  # nothing above the camera can be in the picture
            self.keep(
                *pixel_to_place(camera, there, *cast(Pixels, (some[good] for some in pixels)), height[good]),
                height[good],
            )
        self.last = picture, pose
        self.over(pose)

    def over(self, pose: Pose) -> None:
        self.way.add((int(pose.north // CELL), int(pose.east // CELL)))

    def keep(self, north: np.ndarray, east: np.ndarray, height: np.ndarray) -> None:
        for cell, up in zip(
            zip((north // CELL).astype(int).tolist(), (east // CELL).astype(int).tolist()), height.tolist()
        ):
            self.heights.setdefault(cell, []).append(up)

    def tops(self) -> dict[tuple[int, int], float]:
        """The height that AGREE points reach, in each cell with that many."""
        return {
            cell: float(np.partition(some, -AGREE)[-AGREE]) for cell, some in self.heights.items() if len(some) >= AGREE
        }

    def tallest(self, place: Place = (0.0, 0.0), within: float = np.inf) -> float | None:
        """The tallest top of all, or in the cells that begin at most this far north, south, east and west of a place.
        None if the drone flew over one of those cells without measuring anything there: the height is then unknown."""

        def near(cell: tuple[int, int]) -> bool:
            return np.abs((np.array(cell) + 0.5) * CELL - place).max() <= within + CELL / 2

        tops = self.tops()
        if any(near(cell) for cell in self.way - tops.keys()):
            return None
        return max((height for cell, height in tops.items() if near(cell)), default=None)
