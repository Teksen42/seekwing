"""Tries the finder on whole fields without flying, to choose its method and threshold.

    python3 vision/sweep.py --seeds 100-119 --out ~/drone-data/sweep.jsonl      (in the box)
    python3 vision/sweep.py --read ~/drone-data/sweep.jsonl

The movable camera goes along the search tracks of a flight. Every threshold is tried on the same
pictures. One line in the file is one field, one method and one threshold.
"""

import argparse
import json
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import batched
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from PIL import Image

from finder import APART, CAMERA, GRID, LEAST, SMALLER
from finding import look
from geometry import Pose
from ground_map import GroundMap
from scoring import FOUND_WITHIN
from tracks import parallel_tracks
from worlds import FIELD, draw_textures, field, world

ALTITUDE, SPACING = 40, 28
SAFE = get_context("spawn")  # a copy of a program where Gazebo's threads already run can get stuck
THRESHOLDS = (8, 10, 12, 15, 20, 25, 30, 40, 50, 70, 100, 150, 200)


def along_the_tracks(rng, step):
    """A picture for every step metres. A drone never hangs quite still, so neither does this."""
    turns = parallel_tracks(FIELD, FIELD, SPACING)
    return [Pose(north, east + rng.normal(0, 0.2), ALTITUDE + rng.normal(0, 0.2), *rng.normal(0, 1, 3))
            for (start, east), (end, _) in zip(turns[::2], turns[1::2])
            for north in np.arange(start, end + np.sign(end - start) / 2, np.sign(end - start) * step)]


def look_at(picture):
    """The same as the finder does with a picture from a flight."""
    return look(CAMERA, [np.asarray(Image.fromarray(picture).reduce(SMALLER))], ALTITUDE)[0]


def one_field(seed, step, jacket, pool):
    from rig import RIG, STEP, take_pictures  # needs Gazebo, and --read does not

    models, truth = field(seed, jacket)
    draw_textures(seed)
    poses = along_the_tracks(np.random.default_rng([seed, 1]), step)
    ground, finds = GroundMap(GRID), defaultdict(list)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "field.sdf"
        path.write_text(world("field", models, 0, STEP, RIG))
        looks = (odd for some in batched(take_pictures(path, poses), 40) for odd in pool.map(look_at, some))
        for odd, pose in zip(looks, poses):
            ground.add(CAMERA, odd, pose)
            for method in "AB":
                for threshold in THRESHOLDS:
                    earlier = finds[method, threshold]
                    # LEAST is for a picture per metre.
                    earlier += ground.new_finds(method, threshold, LEAST / step, APART, earlier)
    person = truth["persons"][0]
    for (method, threshold), places in finds.items():
        yield {"seed": seed, "jacket": person["jacket"], "method": method, "threshold": threshold,
               "metres": [round(float(np.hypot(north - person["north"], east - person["east"])), 2)
                          for _, north, east in places]}


def table(lines):
    print("method  threshold  found  false alarms per field  not found")
    groups = defaultdict(list)
    for line in lines:
        groups[line["method"], line["threshold"]].append(line)
    for (method, threshold), fields in sorted(groups.items()):
        missed = [line["jacket"] for line in fields if not any(m <= FOUND_WITHIN for m in line["metres"])]
        wrong = [sum(m > FOUND_WITHIN for m in line["metres"]) for line in fields]
        print(f"{method:6} {threshold:10} {len(fields) - len(missed):3} of {len(fields)} {np.mean(wrong):20.2f}"
              f"   {', '.join(sorted(missed))}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--read", type=Path)
    parser.add_argument("--seeds", help="first and last, such as 100-119")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jacket", help="the same for everyone")
    parser.add_argument("--step", type=float, default=2, help="metres between pictures")
    arguments = parser.parse_args()
    if not arguments.read:
        first, last = map(int, arguments.seeds.split("-"))
        with open(arguments.out, "w") as out, ProcessPoolExecutor(6, SAFE) as pool:
            for seed in range(first, last + 1):
                for line in one_field(seed, arguments.step, arguments.jacket, pool):
                    out.write(json.dumps(line) + "\n")
                out.flush()
    table(json.loads(line) for line in open(arguments.read or arguments.out))


if __name__ == "__main__":
    main()
