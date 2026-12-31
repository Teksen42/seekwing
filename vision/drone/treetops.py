"""Measures how tall the trees under the drone are, before it descends to look at a find again.

    ~/drone-build/venv/bin/python -m vision.drone.treetops <run folders>
    ~/drone-build/venv/bin/python -m vision.drone.treetops --show docs/pictures/treetops.jpg <run folder>

When the drone moves 1 m, a treetop moves further in the picture than the ground does, because it is nearer. So corners
are tracked from one picture to the next, and the two rays to a corner meet at the height of the leaf. This needs only
the pictures and the drone's own position, and no other instrument.

The top of a tall tree is in the picture only when the drone is almost directly above it. From 40 m a top 30 m up is
seen at most 4.7 m to each side, and the tracks of the search are 28 m apart. So the heights are known only along the
route that the drone has just flown.

With run folders the program measures the trees again from the pictures of those flights and compares them with the
truth. --show draws the measured points from two pictures in the middle of a flight, coloured by height.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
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
# Metres. The method is judged by the trees at most UNDER from the track that are taller than TALL.
UNDER, TALL = 3, 16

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


def pictures_from_above(folder: Path) -> list[tuple[Path, Pose]]:
    """The path and the pose of each picture taken at search altitude."""
    from vision.drone.finder import Poses, is_searching  # imported here because finder.py imports this file
    from vision.flights.measure import read_lines

    poses, altitude = Poses.of_flight(folder), json.loads((folder / "config.json").read_text())["altitude_m"]
    pictures = [(folder / frame["file"], poses.at(frame["time"])) for frame in read_lines(folder / "frames.jsonl")]
    return [(path, pose) for path, pose in pictures if is_searching(pose, altitude) and path.exists()]


def measured_again(folder: Path) -> tuple[int, int, float | None, float, list[tuple[float, float]]]:
    """The seed of the forest, the number of pictures, the tallest tree as measured and as it is, and for each tree
    right under the drone its height and what was measured there."""
    from vision.drone.finder import CAMERA as camera
    from vision.flights.run import WORLDS

    cv2.setNumThreads(1)
    pictures, treetops = pictures_from_above(folder), Treetops()
    for path, pose in pictures:
        treetops.look(camera, path, pose)
    config = json.loads((folder / "config.json").read_text())
    trees, tops = np.array(WORLDS[config["world"]](config)[1]["trees"]), treetops.tops()
    way, cells = np.array([(pose.north, pose.east) for _, pose in pictures]), (np.array(list(tops)) + 0.5) * CELL
    heights, under = np.array(list(tops.values())), []
    for north, east, height, _ in trees:
        near = np.abs(cells - (north, east)).max(axis=1) <= CELL * 0.75
        if np.hypot(*(way - (north, east)).T).min() <= UNDER:
            under.append((height, heights[near].max() if near.any() else 0.0))
    return config["seed"], len(pictures), max(tops.values(), default=None), trees[:, 2].max(), under


def show(folder: Path, out: Path) -> None:
    from vision.drone.finder import CAMERA as camera

    pictures = pictures_from_above(folder)
    path, pose = pictures[len(pictures) // 2]
    later_path, later = next(
        one
        for one in pictures[len(pictures) // 2 :]
        if np.hypot(one[1].north - pose.north, one[1].east - pose.east) >= BASE
    )
    grey, later_grey = (cv2.imread(str(one), cv2.IMREAD_REDUCED_GRAYSCALE_2) for one in (path, later_path))
    pixels, later_pixels = follow(camera, grey, later_grey, pose, later)
    height, apart = height_of(camera, pose, pixels, later, later_pixels)
    drawing, good = cv2.imread(str(path)), apart < MEET
    colours = (
        cv2.applyColorMap(np.clip(height[good] / 20 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_TURBO)
        .reshape(-1, 3)
        .tolist()
    )
    for u, v, colour in zip(2 * pixels[0][good], 2 * pixels[1][good], colours):
        cv2.circle(drawing, (int(u), int(v)), 6, colour, -1, cv2.LINE_AA)
    cv2.imwrite(str(out), drawing, [cv2.IMWRITE_JPEG_QUALITY, 88])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--show", type=Path)
    arguments = parser.parse_args()
    if arguments.show:
        show(arguments.folders[0], arguments.show)
        return
    print("| Forest | Pictures | The tallest tree as the drone measured it | As it is |\n|---|---|---|---|")
    with ProcessPoolExecutor(8) as pool:
        flights = list(pool.map(measured_again, arguments.folders))
    for seed, pictures, measured, true, _ in flights:
        print(f"| {seed} | {pictures} | {f'{measured:.1f} m' if measured else 'none seen'} | {true:.1f} m |")
    tall = np.array([tree for *_, trees in flights for tree in trees if tree[0] > TALL])
    if not len(tall):
        return
    middle, *low = np.percentile(tall[:, 1] - tall[:, 0], (50, 5, 1, 0))
    print(
        f"\n{len(tall)} trees over {TALL} m stood at most {UNDER} m from the way of the drone. "
        f"They were measured {-middle:.1f} m too low (median), one in 20 more than {-low[0]:.1f} m, "
        f"one in 100 more than {-low[1]:.1f} m, and the worst {-low[2]:.1f} m."
    )


if __name__ == "__main__":
    main()
