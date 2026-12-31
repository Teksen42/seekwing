"""Searches the pictures of recorded flights again, with a realistic GPS and compass error added to the drone's
position.

    python3 -m vision.experiments.again --out ~/drone-data/again.jsonl ~/drone-data/runs/*-forest-search-20*

The simulated GPS is 2 cm wrong and the simulated compass half a degree. Real ones are much worse. The pictures are the
same every time, so a difference in the finds can only come from the pose. With such a GPS the drone would also have
flown a metre or two beside its track, which is left out here.
"""

import argparse
import json
from collections.abc import Iterator
from concurrent.futures import Executor, ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any

# Before NumPy, because finder.py sets the number of threads.
from vision.drone.finder import AT_ONCE, SETTINGS, Poses, Search, is_searching, look_at_file

import numpy as np

from vision.flights.flight_log import read_log, true_poses
from vision.drone.geometry import Pose
from vision.flights.measure import judge_finds, read_lines
from vision.drone.poses import Frame
from vision.simulator.worlds import CAMERA_ABOVE_FEET

# The u-blox NEO-M9N, a common GPS for drones, has 2.0 m CEP: half of all positions are within that. That is
# 2.0 / 1.18 = 1.7 m on each axis.
# https://content.u-blox.com/sites/default/files/NEO-M9N-00B_DataSheet_UBX-19014285.pdf
GPS = 1.7
MEMORY = 120  # seconds before an error has mostly faded. This is an assumption, not a measurement.
COMPASS = 5  # degrees, the same during the whole flight
BELIEFS = ("true", "own", "gps", "compass", "gps and compass")


def drift(rng: np.random.Generator, time: np.ndarray, spread: float, memory: float) -> np.ndarray:
    """An error that drifts slowly around 0, like that of a GPS. One number for each time."""
    kept = np.exp(-np.diff(time) / memory)
    fresh = spread * np.sqrt(1 - kept**2)
    error = [rng.normal(0, spread)]
    for keep, new in zip(kept, fresh):
        error.append(keep * error[-1] + rng.normal(0, new))
    return np.array(error)


def believed(folder: Path, frames: list[Frame], seed: int) -> dict[str, list[Pose]]:
    """The pose of each picture, for each of BELIEFS."""
    own, truth = Poses.of_flight(folder), true_poses(read_log(folder / "flight.ulg"), CAMERA_ABOVE_FEET)
    time = np.array([frame["time"] for frame in frames])
    rng = np.random.default_rng([seed, 7])
    north, east = drift(rng, time, GPS, MEMORY), drift(rng, time, GPS, MEMORY)
    poses = {"true": [truth.at(moment) for moment in time], "own": [own.at(moment) for moment in time]}
    poses["gps"] = [replace(p, north=p.north + n, east=p.east + e) for p, n, e in zip(poses["own"], north, east)]
    for name, before in (("compass", "own"), ("gps and compass", "gps")):
        poses[name] = [replace(p, yaw=p.yaw + COMPASS) for p in poses[before]]
    return poses


def one_flight(folder: Path, pool: Executor) -> Iterator[dict[str, Any]]:
    config = json.loads((folder / "config.json").read_text())
    persons = json.loads((folder / "truth.json").read_text())["persons"]
    world, altitude = config["world"], config["altitude_m"]
    frames = read_lines(folder / "frames.jsonl")
    poses = believed(folder, frames, config["seed"])
    method, threshold, whole_person = SETTINGS[world]
    searches = {name: Search(method, threshold) for name in BELIEFS}
    flying = [i for i in range(len(frames)) if is_searching(poses["own"][i], altitude)]
    look = partial(look_at_file, altitude=altitude, whole_person=whole_person)
    for i, odd in zip(flying, pool.map(look, [folder / frames[i]["file"] for i in flying], chunksize=4)):
        for name, search in searches.items():
            search.add(odd, poses[name][i], frames[i]["file"])
    for name, search in searches.items():
        search.decide(search.candidates)
        found = judge_finds([find._asdict() for find in search.finds], persons)
        yield {"seed": config["seed"], "folder": folder.name, "belief": name} | found


def table(lines: list[dict[str, Any]]) -> None:
    print("| The drone believes | Found | Median error | False alarms per flight |\n|---|---|---|---|")
    for name in BELIEFS:
        some = [line for line in lines if line["belief"] == name]
        metres = [m for line in some for m in line["metres_wrong"] if m is not None]
        print(
            f"| {name} | {sum(line['found'] for line in some)} of {sum(line['persons'] for line in some)} | "
            f"{np.median(metres) if metres else float('nan'):.2f} m | "
            f"{np.mean([line['false_alarms'] for line in some]):.2f} |"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    lines = []
    with open(arguments.out, "w") as out, ProcessPoolExecutor(AT_ONCE) as pool:
        for folder in arguments.folders:
            for line in one_flight(folder, pool):
                lines.append(line)
                out.write(json.dumps(line) + "\n")
            out.flush()
    table(lines)


if __name__ == "__main__":
    main()
