"""Runs the finder on whole fields or forests without flying, to choose its method and threshold.

    python3 -m vision.experiments.sweep --seeds 100-119 --out ~/drone-data/sweep.jsonl      (in the box)
    python3 -m vision.experiments.sweep --density 300 --seeds 200-219 --out ~/drone-data/sweep-300.jsonl
    python3 -m vision.experiments.sweep --read ~/drone-data/sweep.jsonl

The camera in rig.py is moved along the search tracks of a flight. Every threshold is tried on the same pictures. Each
line in the file is one field, one method and one threshold.
"""

import argparse
import json
import tempfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from concurrent.futures import Executor, ProcessPoolExecutor
from functools import partial
from itertools import batched
from multiprocessing import get_context
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from vision.drone.finder import GRID, LEAST, SETTINGS, Search, look_for_people
from vision.drone.geometry import Pose
from vision.drone.ground_map import GroundMap
from vision.drone.poses import CAMERA
from vision.flights.missions import ALTITUDE, SPACING
from vision.flights.scoring import FOUND_WITHIN
from vision.flights.tracks import parallel_tracks
from vision.simulator.forest import SEARCH, forest
from vision.simulator.worlds import FIELD, draw_textures, field, world

HEIGHT = ALTITUDE["forest"]  # the same as over the open field
SAFE = get_context("spawn")  # fork can deadlock once Gazebo's threads are running
THRESHOLDS = (10, 15, 25, 35, 50, 70, 100, 140, 200, 280, 400)


def along_the_tracks(rng: np.random.Generator, step: float) -> list[Pose]:
    """The pose of a picture every step metres. A drone is never completely still, so there is some random movement."""
    turns = parallel_tracks(FIELD, FIELD, SPACING)
    return [
        Pose(north, east + rng.normal(0, 0.2), HEIGHT + rng.normal(0, 0.2), *rng.normal(0, 1, 3))
        for (start, east), (end, _) in zip(turns[::2], turns[1::2])
        for north in np.arange(start, end + np.sign(end - start) / 2, np.sign(end - start) * step)
    ]


def look_at(picture: np.ndarray, whole_person: bool) -> np.ndarray:
    """Does the same as the finder does with a picture from a flight."""
    return look_for_people(Image.fromarray(picture), HEIGHT, whole_person)


def one_field(
    seed: int, density: int | None, step: float, jacket: str | None, pool: Executor
) -> Iterator[dict[str, Any]]:
    """One line for each method and threshold on one field or forest. density is None for the open field."""
    from vision.simulator.rig import RIG, STEP, take_pictures  # needs Gazebo, which --read does not

    models, truth = field(seed, jacket) if density is None else forest(seed, density, SEARCH)
    *_, whole_person = SETTINGS["field" if density is None else "forest"]
    draw_textures(seed)
    poses = along_the_tracks(np.random.default_rng([seed, 1]), step)
    ground = GroundMap(GRID)
    # LEAST assumes a picture every metre.
    searches = [Search(method, threshold, LEAST / step, ground) for method in "AB" for threshold in THRESHOLDS]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "field.sdf"
        path.write_text(world("field", models, 0, STEP, RIG))
        looks = (
            odd
            for some in batched(take_pictures(path, poses, seed=seed), 40)
            for odd in pool.map(partial(look_at, whole_person=whole_person), some)
        )
        for odd, pose in zip(looks, poses):
            ground.add(CAMERA, odd, pose)
            for search in searches:
                search.after(pose)
    person = truth["persons"][0]
    for search in searches:
        search.decide(search.candidates)
        method, threshold, *_ = search.rules
        yield {
            "seed": seed,
            "density": density,
            "jacket": person["jacket"],
            "method": method,
            "threshold": threshold,
            "metres": [
                round(float(np.hypot(find.north - person["north"], find.east - person["east"])), 2)
                for find in search.finds
            ],
        }


def table(lines: Iterable[dict[str, Any]]) -> None:
    print("method  threshold  found  false alarms per field  not found")
    groups = defaultdict(list)
    for line in lines:
        groups[line["method"], line["threshold"]].append(line)
    for (method, threshold), fields in sorted(groups.items()):
        missed = [line["jacket"] for line in fields if not any(m <= FOUND_WITHIN for m in line["metres"])]
        wrong = [sum(m > FOUND_WITHIN for m in line["metres"]) for line in fields]
        print(
            f"{method:6} {threshold:10} {len(fields) - len(missed):3} of {len(fields)} {np.mean(wrong):20.2f}"
            f"   {', '.join(sorted(missed))}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--read", type=Path)
    parser.add_argument("--seeds", help="first and last, such as 100-119")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jacket", help="the same for everyone on the open field")
    parser.add_argument("--density", type=int, help="trees per hectare. Without it, the open field")
    parser.add_argument("--step", type=float, default=4, help="metres between pictures")
    arguments = parser.parse_args()
    if not arguments.read:
        if not arguments.seeds or not arguments.out:
            parser.error("searching needs both --seeds and --out. Use --read to count what is already in a file")
        first, last = map(int, arguments.seeds.split("-"))
        with open(arguments.out, "w") as out, ProcessPoolExecutor(4, SAFE) as pool:
            for seed in range(first, last + 1):
                for line in one_field(seed, arguments.density, arguments.step, arguments.jacket, pool):
                    out.write(json.dumps(line) + "\n")
                out.flush()
    table(json.loads(line) for line in open(arguments.read or arguments.out))


if __name__ == "__main__":
    main()
