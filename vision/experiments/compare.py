"""Runs methods A, B and C on many drawn forests and saves what each of them finds.

    python3 -m vision.experiments.compare --densities 0,300 --seeds 0-19 --out ~/drone-data/finds.jsonl

The camera moves 48 m north at a height of 40 m and takes a picture every two metres. The person lies in the middle
field of 20 x 37 m, where each place is in about 14 pictures. Each line in the output is one forest, and table.py turns
the lines into results.
"""

import argparse
import json
import os
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any

# NumPy starts one thread per core in every process, which made two processes slower than one. Must be set before NumPy
# is loaded.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

from vision.drone.finding import Grid, look, peaks, search
from vision.drone.geometry import Camera, Place, Pose
from vision.experiments.lining_up import line_up
from vision.simulator.simple_forest import draw, make_forest

CAMERA = Camera(width=640, height=480, fov_deg=50)  # half the width and height of the drone's camera, for speed
FIELD = Grid(north=(-10, 10), east=(-18.5, 18.5), cell=0.06)
ALTITUDE = 40.0
APART = 3.0  # metres between two finds

# The errors in the drone's own pose: metres that are new in each picture, degrees that are new in each picture, and
# metres that are the same in all pictures.
ERRORS = {
    "none": (0, 0, 0),
    "position 0.1 m": (0.1, 0, 0),
    "position 0.25 m": (0.25, 0, 0),
    "position 0.5 m": (0.5, 0, 0),
    "position 1 m": (1, 0, 0),
    "position 2 m": (2, 0, 0),
    "tilt 0.5 deg": (0, 0.5, 0),
    "tilt 1 deg": (0, 1, 0),
    "tilt 2 deg": (0, 2, 0),
    "same 2 m in all": (0, 0, 2),
}


def fly(rng: np.random.Generator, step: float, nose_down: float) -> list[Pose]:
    """The true pose at each picture. A drone is never completely still, so there is some random movement."""
    # With the nose down the camera looks backwards, so the line starts further ahead.
    ahead = ALTITUDE * np.tan(np.radians(nose_down))
    return [
        Pose(
            north + rng.normal(0, 0.2),
            rng.normal(0, 0.2),
            ALTITUDE + rng.normal(0, 0.2),
            roll=rng.normal(0, 1),
            pitch=rng.normal(-nose_down, 1),
            yaw=rng.normal(0, 1),
        )
        for north in np.arange(-24, 24.1, step) + ahead
    ]


def believed(poses: list[Pose], error: tuple[float, float, float], rng: np.random.Generator) -> list[Pose]:
    """The same poses as a drone with imperfect instruments would report them."""
    metres, degrees, same = error
    angle = rng.uniform(0, 2 * np.pi)
    return [
        replace(
            p,
            north=p.north + rng.normal(0, metres) + same * np.cos(angle),
            east=p.east + rng.normal(0, metres) + same * np.sin(angle),
            roll=p.roll + rng.normal(0, degrees),
            pitch=p.pitch + rng.normal(0, degrees),
        )
        for p in poses
    ]


def try_methods(
    pictures: list[np.ndarray], poses: list[Pose], seed: int, errors: list[str], lined_up: bool, person: Place | None
) -> Iterator[tuple[str, dict[str, list[tuple[float, float, float, float]]]]]:
    """The finds of each method, for each kind of error: score, metres from the person, north and east."""
    looks = look(CAMERA, pictures, ALTITUDE)
    tries = [(name, believed(poses, ERRORS[name], np.random.default_rng([seed, 6]))) for name in errors]
    if lined_up:
        tries += [
            (name + ", lined up", line_up(CAMERA, pictures, poses_we_have, ALTITUDE)) for name, poses_we_have in tries
        ]
    for name, poses_we_have in tries:
        scores, _ = search(CAMERA, pictures, looks, poses_we_have, FIELD)
        yield name, {method: strongest(score, person) for method, score in scores.items()}


def strongest(score: np.ndarray, person: Place | None, digits: int = 2) -> list[tuple[float, float, float, float]]:
    """The five highest finds in a map. If nobody is there, person is None and every find is infinitely far away."""
    return [
        (
            round(strength, digits),
            round(float(np.hypot(north - person[0], east - person[1])), 2) if person else np.inf,
            round(north, 2),
            round(east, 2),
        )
        for strength, north, east in peaks(score, FIELD, APART, most=5)
    ]


def one_forest(
    job: tuple[int, int],
    errors: list[str],
    step: float,
    nose_down: float,
    leaf_share: float,
    pale_share: float,
    person: bool,
    lined_up: bool,
) -> list[dict[str, Any]]:
    seed, density = job
    forest = make_forest(seed, density, leaf_share, pale_share, person)
    rng = np.random.default_rng([seed, 5])
    poses = fly(rng, step, nose_down)
    shots = [draw(forest, CAMERA, pose, rng) for pose in poses]
    whole = max(shot.person_pixels for shot in shots)
    shares = [shot.person_visible / shot.person_pixels for shot in shots if whole and shot.person_pixels > whole / 2]
    return [
        {
            "seed": seed,
            "density": density,
            "error": name,
            "clothes": forest.clothes,
            "ground_visible": round(float(np.mean([shot.ground_visible for shot in shots])), 3),
            "person_visible_mean": round(float(np.mean(shares)), 3) if shares else None,
            "person_visible_best": round(max(shares), 3) if shares else None,
            "finds": finds,
        }
        for name, finds in try_methods(
            [shot.picture for shot in shots], poses, seed, errors, lined_up, forest.person_place
        )
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--densities", required=True, help="trees per hectare, such as 0,100,200")
    parser.add_argument("--seeds", required=True, help="first and last, such as 0-199")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--errors", default="none", help='"all", or names from ERRORS with commas')
    parser.add_argument("--step", type=float, default=2.0, help="metres between pictures")
    parser.add_argument("--nose-down", type=float, default=0.0, help="degrees the drone leans forward")
    parser.add_argument("--leaf-share", type=float, default=0.4, help="how dense the crowns are")
    parser.add_argument("--pale-share", type=float, default=0.0, help="clumps of nearly white leaves")
    parser.add_argument("--no-person", action="store_true")
    parser.add_argument(
        "--line-up", action="store_true", help="also try with the pictures moved into place after each other"
    )
    parser.add_argument("--processes", type=int, default=3)
    arguments = parser.parse_args()
    first, last = map(int, arguments.seeds.split("-"))
    jobs = [(seed, int(density)) for density in arguments.densities.split(",") for seed in range(first, last + 1)]
    work = partial(
        one_forest,
        errors=list(ERRORS) if arguments.errors == "all" else arguments.errors.split(","),
        step=arguments.step,
        nose_down=arguments.nose_down,
        leaf_share=arguments.leaf_share,
        pale_share=arguments.pale_share,
        person=not arguments.no_person,
        lined_up=arguments.line_up,
    )
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    with (
        open(arguments.out, "w", encoding="utf-8", newline="\n") as out,
        ProcessPoolExecutor(arguments.processes) as pool,
    ):
        for lines in pool.map(work, jobs):
            for line in lines:
                out.write(json.dumps(line) + "\n")
            out.flush()


if __name__ == "__main__":
    main()
