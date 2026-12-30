"""The pictures of a flight once more, with other beliefs about where the drone was.

    python3 vision/again.py --out ~/drone-data/again.jsonl ~/drone-data/runs/*-forest-search-20*

The simulated GPS is 2 cm wrong and the simulated compass half a degree. Real ones are much worse, so
here an error is added to what the drone believed. The pictures are the same every time, so a
difference in the finds can only come from the pose. The drone would also have flown a metre or two
beside its track with such a GPS. That is left out.
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path

from finder import (
    AT_ONCE,
    SETTINGS,
    Poses,
    Search,
    is_searching,
    look_at_file,
)  # before NumPy, because it sets the number of threads

import numpy as np

from flight_log import read_log, true_poses
from measure import judge_finds, read_lines
from worlds import CAMERA_ABOVE_FEET

# The maker of a common GPS for drones writes 2.0 m CEP: half of all positions are within that. It is
# 2.0 / 1.18 = 1.7 m each way.
# https://content.u-blox.com/sites/default/files/NEO-M9N-00B_DataSheet_UBX-19014285.pdf
# How fast the error wanders is our own guess.
GPS, MEMORY = 1.7, 120  # metres, and seconds before an error is mostly forgotten
COMPASS = 5  # degrees, the same all the way
BELIEFS = ("true", "own", "gps", "compass", "gps and compass")


def drift(rng, time, spread, memory):
    """An error that wanders slowly around 0, as that of a GPS does. One number for each time."""
    kept = np.exp(-np.diff(time) / memory)
    fresh = spread * np.sqrt(1 - kept**2)
    error = [rng.normal(0, spread)]
    for keep, new in zip(kept, fresh):
        error.append(keep * error[-1] + rng.normal(0, new))
    return np.array(error)


def believed(folder, frames, seed):
    """For each belief one pose for each picture."""
    own, truth = Poses(), true_poses(read_log(folder / "flight.ulg"), CAMERA_ABOVE_FEET)
    for line in read_lines(folder / "flight.jsonl"):
        if "q" in line:
            own.add(line)
    time = np.array([frame["time"] for frame in frames])
    rng = np.random.default_rng([seed, 7])
    north, east = drift(rng, time, GPS, MEMORY), drift(rng, time, GPS, MEMORY)
    poses = {"true": [truth.at(moment) for moment in time], "own": [own.at(moment) for moment in time]}
    poses["gps"] = [replace(p, north=p.north + n, east=p.east + e) for p, n, e in zip(poses["own"], north, east)]
    for name, before in (("compass", "own"), ("gps and compass", "gps")):
        poses[name] = [replace(p, yaw=p.yaw + COMPASS) for p in poses[before]]
    return poses


def one_flight(folder, pool):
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


def table(lines):
    print("| The drone believes | Found | Median error | False alarms per flight |\n|---|---|---|---|")
    for name in BELIEFS:
        some = [line for line in lines if line["belief"] == name]
        metres = [m for line in some for m in line["metres_wrong"] if m is not None]
        print(
            f"| {name} | {sum(line['found'] for line in some)} of {sum(line['persons'] for line in some)} | "
            f"{np.median(metres) if metres else float('nan'):.2f} m | {np.mean([line['false_alarms'] for line in some]):.2f} |"
        )


def main():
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
