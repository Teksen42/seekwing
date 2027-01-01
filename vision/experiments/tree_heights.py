"""Compares the heights of the trees as the drone measures them (treetops.py) with the true ones.

    ~/drone-build/venv/bin/python -m vision.experiments.tree_heights <run folders>
    ~/drone-build/venv/bin/python -m vision.experiments.tree_heights --show docs/pictures/treetops.jpg <run folder>

It measures the trees again from the pictures of recorded flights. --show draws the measured points from two pictures in
the middle of a flight, coloured by height.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from vision.drone.finder import is_searching
from vision.drone.geometry import Pose
from vision.drone.poses import CAMERA, Poses
from vision.drone.treetops import BASE, CELL, MEET, Treetops, follow, height_of
from vision.flights.measure import read_lines
from vision.flights.run import WORLDS

# Metres. The method is judged by the trees at most UNDER from the track that are taller than TALL.
UNDER, TALL = 3, 16


def pictures_from_above(folder: Path) -> list[tuple[Path, Pose]]:
    """The path and the pose of each picture taken at search altitude."""
    poses, altitude = Poses.of_flight(folder), json.loads((folder / "config.json").read_text())["altitude_m"]
    pictures = [(folder / frame["file"], poses.at(frame["time"])) for frame in read_lines(folder / "frames.jsonl")]
    return [(path, pose) for path, pose in pictures if is_searching(pose, altitude) and path.exists()]


def measured_again(folder: Path) -> tuple[int, int, float | None, float, list[tuple[float, float]]]:
    """The seed of the forest, the number of pictures, the tallest tree as measured and as it is, and for each tree
    right under the drone its height and what was measured there."""
    cv2.setNumThreads(1)
    pictures, treetops = pictures_from_above(folder), Treetops()
    for path, pose in pictures:
        treetops.look(CAMERA, path, pose)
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
    pictures = pictures_from_above(folder)
    path, pose = pictures[len(pictures) // 2]
    later_path, later = next(
        one
        for one in pictures[len(pictures) // 2 :]
        if np.hypot(one[1].north - pose.north, one[1].east - pose.east) >= BASE
    )
    grey, later_grey = (cv2.imread(str(one), cv2.IMREAD_REDUCED_GRAYSCALE_2) for one in (path, later_path))
    pixels, later_pixels = follow(CAMERA, grey, later_grey, pose, later)
    height, apart = height_of(CAMERA, pose, pixels, later, later_pixels)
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
