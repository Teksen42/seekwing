"""Measures how much of the person is visible between the trees.

    python3 -m vision.simulator.visibility --densities 0,100,200,300,400,600 --seeds 0-29 --out visible.jsonl

The person is drawn in one glowing colour, and the pixels with that colour are counted, with and without the trees. The
visible share is the first number divided by the second, for each picture.
"""

import argparse
import json
import sys
import tempfile
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import numpy as np

from vision.drone.geometry import Pose
from vision.simulator.forest import forest
from vision.simulator.simple_forest import fly
from vision.simulator.worlds import draw_textures, world


def for_each_seed[Seed, Result](
    work: Callable[[Seed], Result], seeds: Sequence[Seed], processes: int
) -> Iterator[Result]:
    """The result of work for each seed, in order. Gazebo leaks about 30 MB for every world it has shown, so each seed
    gets a new process. On a busy computer Gazebo sometimes sends no pictures, and then the seed is tried once more."""
    with ProcessPoolExecutor(processes, get_context("spawn"), max_tasks_per_child=1) as pool:
        jobs = [pool.submit(work, seed) for seed in seeds]
        for seed, job in zip(seeds, jobs):
            if job.exception():
                print(f"seed {seed} again after: {job.exception()}", file=sys.stderr)
                job = pool.submit(work, seed)
            yield job.result()


def along_the_line(seed: int, step: float) -> list[Pose]:
    """The pose of the camera at each picture, the same as over the drawn forests, so that the two can be compared."""
    return fly(np.random.default_rng([seed, 5]), step, nose_down=0)


def pictures_of(
    models: str, poses: list[Pose], seed: int, moved: dict[str, list[Pose]] | None = None, **around: Any
) -> Iterator[np.ndarray]:
    """Pictures of a world with these models. around is passed on to worlds.world."""
    from vision.simulator.rig import RIG, STEP, take_pictures  # imported here because it needs Gazebo

    draw_textures(seed)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "forest.sdf"
        path.write_text(world("forest", models, 0, STEP, RIG, **around))
        yield from take_pictures(path, poses, seed=seed, moved=moved)


def glowing(picture: np.ndarray) -> np.ndarray:
    """A mask of the pixels that show the person in the glowing colour."""
    red, green, blue = np.moveaxis(picture.astype(np.int16), 2, 0)
    # The camera noise has a standard deviation of 3 (grain.py), so a grey pixel never gets this far from grey.
    return (red > 128) & (blue > 128) & (green < 128) & (np.minimum(red, blue) - green > 32)


def person_in(seed: int, density: int, poses: list[Pose]) -> list[int]:
    """The number of pixels that show the person in each picture."""
    return [int(glowing(picture).sum()) for picture in pictures_of(forest(seed, density, glow=True)[0], poses, seed)]


def shares(alone: list[int], among_trees: list[int]) -> list[float | None]:
    """The visible share of the person in each picture, or None if half of the person is outside the picture."""
    whole = max(alone)
    return [seen / all_of_it if all_of_it > whole / 2 else None for all_of_it, seen in zip(alone, among_trees)]


def one_seed(seed: int, densities: list[int], step: float) -> list[dict[str, Any]]:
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


def main() -> None:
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
