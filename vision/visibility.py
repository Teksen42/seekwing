"""How much of the person can be seen between the trees.

    python3 vision/visibility.py --densities 0,100,200,300,400,600 --seeds 0-29 --out visible.jsonl

The person glows in one colour, and the pixels with that colour are counted. The same is done
without the trees. The share is the one divided by the other, picture by picture.
"""

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np

from forest import forest
from geometry import Pose
from worlds import draw_textures, world

ALTITUDE, LINE = 40.0, (-24.0, 24.0)  # metres above the ground, and from where to where the camera goes north


def along_the_line(seed, step=1.0):
    """The camera of a drone that never hangs quite still: the same as fly() in compare.py."""
    rng = np.random.default_rng([seed, 5])
    return [Pose(north + rng.normal(0, 0.2), rng.normal(0, 0.2), ALTITUDE + rng.normal(0, 0.2), *rng.normal(0, 1, 3))
            for north in np.arange(LINE[0], LINE[1] + step / 2, step)]


def pictures_of(models, poses, seed):
    from rig import RIG, STEP, take_pictures  # needs Gazebo

    draw_textures(seed)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "forest.sdf"
        path.write_text(world("forest", models, 0, STEP, RIG))
        yield from take_pictures(path, poses, seed=seed)


def glowing_pixels(picture):
    red, green, blue = np.moveaxis(picture.astype(int), 2, 0)
    return int(((red > 128) & (blue > 128) & (green < 128)).sum())


def visible_shares(seed, density, poses):
    """For each picture the share of the person that is seen, or None if it is half out of the picture."""
    alone, among_trees = ([glowing_pixels(picture) for picture in pictures_of(forest(seed, number, glow=True)[0], poses, seed)]
                          for number in (0, density))
    return shares(alone, among_trees)


def shares(alone, among_trees):
    whole = max(alone)
    return [seen / all_of_it if all_of_it > whole / 2 else None for all_of_it, seen in zip(alone, among_trees)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--densities", required=True, help="trees per hectare, such as 0,100,200")
    parser.add_argument("--seeds", required=True, help="first and last, such as 0-29")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--step", type=float, default=2.0, help="metres between pictures")
    arguments = parser.parse_args()
    first, last = map(int, arguments.seeds.split("-"))
    with open(arguments.out, "w") as out:
        for density in map(int, arguments.densities.split(",")):
            for seed in range(first, last + 1):
                seen = [share for share in visible_shares(seed, density, along_the_line(seed, arguments.step))
                        if share is not None]
                out.write(json.dumps({"seed": seed, "density": density, "pictures": len(seen),
                                      "mean": round(float(np.mean(seen)), 3), "best": round(max(seen), 3),
                                      "shares": [round(share, 3) for share in seen]}) + "\n")
                out.flush()


if __name__ == "__main__":
    main()
