"""How much of the person can be seen between the trees.

    python3 vision/visibility.py --densities 0,100,200,300,400,600 --seeds 0-29 --out visible.jsonl

The person glows in one colour, and the pixels with that colour are counted. The same is done
without the trees. The share is the one divided by the other, picture by picture.
"""

import argparse
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from compare import fly
from forest import forest
from worlds import draw_textures, world


def for_each_seed(work, seeds, processes):
    """What work gives for each seed, in order. Gazebo keeps some memory from every world it has shown,
    about 30 MB, so each seed gets a new process. On a busy computer Gazebo sometimes gives no pictures,
    and then the seed is tried once more."""
    with ProcessPoolExecutor(processes, get_context("spawn"), max_tasks_per_child=1) as pool:
        jobs = [pool.submit(work, seed) for seed in seeds]
        for seed, job in zip(seeds, jobs):
            if job.exception():
                print(f"seed {seed} again after: {job.exception()}", file=sys.stderr)
                job = pool.submit(work, seed)
            yield job.result()


def along_the_line(seed, step):
    """The camera at each picture. The same as over the drawn forests, so that the two can be compared."""
    return fly(np.random.default_rng([seed, 5]), step, nose_down=0)


def pictures_of(models, poses, seed, moved={}, **around):
    from rig import RIG, STEP, take_pictures  # needs Gazebo

    draw_textures(seed)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "forest.sdf"
        path.write_text(world("forest", models, 0, STEP, RIG, **around))
        yield from take_pictures(path, poses, seed=seed, moved=moved)


def glowing(picture):
    """The pixels that show a person who glows."""
    red, green, blue = np.moveaxis(picture.astype(np.int16), 2, 0)
    # The camera has noise of 3 (grain.py), so a grey pixel never comes this far from grey.
    return (red > 128) & (blue > 128) & (green < 128) & (np.minimum(red, blue) - green > 32)


def person_in(seed, density, poses):
    """How many pixels of the person each picture shows."""
    return [int(glowing(picture).sum()) for picture in pictures_of(forest(seed, density, glow=True)[0], poses, seed)]


def shares(alone, among_trees):
    """For each picture the share of the person that is seen, or None if it is half out of the picture."""
    whole = max(alone)
    return [seen / all_of_it if all_of_it > whole / 2 else None for all_of_it, seen in zip(alone, among_trees)]


def one_seed(seed, densities, step):
    poses = along_the_line(seed, step)
    alone = person_in(seed, 0, poses)
    lines = []
    for density in densities:
        seen = [
            share for share in shares(alone, person_in(seed, density, poses) if density else alone) if share is not None
        ]
        lines.append(
            {
                "seed": seed,
                "density": density,
                "pictures": len(seen),
                "mean": round(float(np.mean(seen)), 3),
                "best": round(max(seen), 3),
                "shares": [round(share, 3) for share in seen],
            }
        )
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--densities", required=True, help="trees per hectare, such as 0,100,200")
    parser.add_argument("--seeds", required=True, help="first and last, such as 0-29")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--step", type=float, default=2.0, help="metres between pictures")
    parser.add_argument("--processes", type=int, default=2)
    arguments = parser.parse_args()
    first, last = map(int, arguments.seeds.split("-"))
    densities = list(map(int, arguments.densities.split(",")))

    with open(arguments.out, "w") as out:
        for lines in for_each_seed(
            partial(one_seed, densities=densities, step=arguments.step), range(first, last + 1), arguments.processes
        ):
            out.write("".join(json.dumps(line) + "\n" for line in lines))
            out.flush()


if __name__ == "__main__":
    main()
