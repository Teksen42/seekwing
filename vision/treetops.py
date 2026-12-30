"""How tall are the trees under the drone? It has to know before it comes down to look at a find again.

    ~/drone-build/venv/bin/python vision/treetops.py <run folders>
    ~/drone-build/venv/bin/python vision/treetops.py --show docs/pictures/treetops.jpg <run folder>

When the drone moves 1 m, a treetop moves further in the picture than the ground does, because it is nearer. So small
corners in one picture are followed to where they are in a picture a little later, and the two rays meet at the height of the
leaf. It only takes the pictures and where the drone believed it was, no other instrument.

The top of a tall tree is in the picture only when the drone is nearly right above it. From 40 m a top 30 m up is seen no more than
4.7 m to each side, and the tracks of the search are 28 m apart. So this is only good for the way that the drone has just flown.

With run folders it measures the trees again from the pictures of those flights, and says how far that is from the truth. --show
draws the points of two pictures from the middle of a flight on the first of them, with a colour for how high they are.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from geometry import pixel_to_place, place_to_pixel

GUESS = 15.0  # metres up. Where to begin to look for a corner in the next picture: between the ground and the treetops.
BASE = 0.9  # metres between the two pictures. With 1.8 a top 30 m up moved so far that it was lost, and was measured 5 m too low.
CORNERS = 1500  # to follow in each picture
MEET = 0.25  # metres. If the rays pass further from each other than this, it was not the same leaf.
CELL = 4.0  # metres. A crown is 3 to 9 m across.
AGREE = 4  # points in a cell that must be that high, because a few are always wrong
UNDER, TALL = 3, 16  # metres. The trees to judge it by: right under the drone, and tall enough to be in its way


def height_of(camera, pose, pixels, later, later_pixels):
    """How high the two rays come nearest to each other, and how far apart they are there."""
    (north, east), (north_up, east_up) = (
        np.subtract(pixel_to_place(camera, pose, *pixels, height), pixel_to_place(camera, later, *later_pixels, height))
        for height in (0.0, 1.0)
    )
    by_north, by_east = north_up - north, east_up - east  # what the distance between them changes by for each metre up
    height = -(north * by_north + east * by_east) / (by_north**2 + by_east**2)
    return height, np.hypot(north + height * by_north, east + height * by_east)


def follow(camera, picture, later_picture, pose, later):
    """The pixels of some corners in one grey picture, and of the same ones in a later one."""
    corners = cv2.goodFeaturesToTrack(picture, CORNERS, 0.01, 5)
    if corners is None:
        return (np.empty(0),) * 2, (np.empty(0),) * 2
    # OpenCV calls the middle of the first pixel 0, and geometry.py calls it 0.5.
    start = (
        np.stack(
            place_to_pixel(camera, later, *pixel_to_place(camera, pose, *(corners[:, 0].T + 0.5), GUESS), GUESS), axis=1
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

    def __init__(self):
        self.last, self.heights, self.way = None, {}, set()

    def look(self, camera, path, pose):
        """The same as add, from the file with a picture that is twice as large. It is only read if it is to be used."""
        if self.has_moved(pose):
            self.add(camera, cv2.imread(str(path), cv2.IMREAD_REDUCED_GRAYSCALE_2), pose)

    def has_moved(self, pose):
        return self.last is None or np.hypot(self.last[1].north - pose.north, self.last[1].east - pose.east) >= BASE

    def add(self, camera, picture, pose):
        """One more grey picture. It is compared with the last one that was taken far enough away."""
        if not self.has_moved(pose):
            return
        if self.last:
            earlier, there = self.last
            pixels, later_pixels = follow(camera, earlier, picture, there, pose)
            height, apart = height_of(camera, there, pixels, pose, later_pixels)
            good = (apart < MEET) & (height < there.altitude)  # what is higher than the camera cannot be in the picture
            self.keep(*pixel_to_place(camera, there, *(some[good] for some in pixels), height[good]), height[good])
        self.last = picture, pose
        self.over(pose)

    def over(self, pose):
        self.way.add((int(pose.north // CELL), int(pose.east // CELL)))

    def keep(self, north, east, height):
        for cell, up in zip(
            zip((north // CELL).astype(int).tolist(), (east // CELL).astype(int).tolist()), height.tolist()
        ):
            self.heights.setdefault(cell, []).append(up)

    def tops(self):
        """The height that AGREE points reach, in each cell with that many."""
        return {
            cell: float(np.partition(some, -AGREE)[-AGREE]) for cell, some in self.heights.items() if len(some) >= AGREE
        }

    def tallest(self, place=(0.0, 0.0), within=np.inf):
        """Of all, or in the cells that begin at most this far north, south, east and west of a place. None if the drone was over one of
        them without measuring anything there, because then it does not know."""

        def near(cell):
            return np.abs((np.array(cell) + 0.5) * CELL - place).max() <= within + CELL / 2

        tops = self.tops()
        if any(near(cell) for cell in self.way - tops.keys()):
            return None
        return max((height for cell, height in tops.items() if near(cell)), default=None)


def pictures_from_above(folder):
    """The path and the pose of each picture that was taken at the height of the search."""
    from finder import Poses, is_searching  # here, because the finder needs this file
    from measure import read_lines

    poses, altitude = Poses(), json.loads((folder / "config.json").read_text())["altitude_m"]
    for line in read_lines(folder / "flight.jsonl"):
        if "q" in line:
            poses.add(line)
    pictures = [(folder / frame["file"], poses.at(frame["time"])) for frame in read_lines(folder / "frames.jsonl")]
    return [(path, pose) for path, pose in pictures if is_searching(pose, altitude) and path.exists()]


def measured_again(folder):
    """The forest, how many pictures there were, how tall the tallest tree is, and for each tree right under the drone how tall it is
    and what was measured there."""
    from finder import CAMERA as camera
    from run import WORLDS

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


def show(folder, out):
    from finder import CAMERA as camera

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


def main():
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
        f"\n{len(tall)} trees over {TALL} m stood at most {UNDER} m from the way of the drone. They were measured {-middle:.1f} m too low (median), one in 20 "
        f"more than {-low[0]:.1f} m, one in 100 more than {-low[1]:.1f} m, and the worst {-low[2]:.1f} m."
    )


if __name__ == "__main__":
    main()
