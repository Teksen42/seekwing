"""Measures how often walkers.py recognises a walking person, and how often it takes someone or something else for one.

    ~/drone-build/venv-model/bin/python -m vision.experiments.try_walkers take walking standing --seeds 100-129 \\
        --out ~/drone-data/walkers
    python3 -m vision.experiments.try_walkers read docs/results/model/walking/*.jsonl
    python3 -m vision.experiments.try_walkers flights ~/drone-data/runs/*
    ~/drone-build/venv-model/bin/python -m vision.experiments.try_walkers again FLIGHT-FOLDER ... \\
        --out ~/drone-data/walkers-flights

"take" moves the camera once over a person and writes the model's boxes in each picture, as places on the ground.
"again" writes the same from the pictures of flights, including the low-confidence boxes. "read" judges both.
"flights" looks for walkers in the boxes that the drone saved on flights where nobody walks, so all it finds are wrong.
"""

import argparse
import json
from collections.abc import Iterable, Sequence
from itertools import batched
from pathlib import Path
from typing import Any

# Before NumPy, because it sets the number of threads.
from vision.experiments.compare_model import one_ahead

import numpy as np
from PIL import Image

from vision.drone.detector import Detector
from vision.flights.evaluate import seeds_in
from vision.drone.finder import MODEL, TRAINED, Poses, is_searching, middle_on_the_ground
from vision.drone.geometry import Pose, pixel_to_place
from vision.flights.measure import read_lines
from vision.flights.missions import SPEED
from vision.flights.scoring import FOUND_WITHIN
from vision.drone.second_look import CAMERA
from vision.experiments.unfamiliar import CHANGES, forest_with, photograph, walk
from vision.simulator.visibility import along_the_line, for_each_seed
from vision.drone.walkers import PICTURES, Walkers

WEAKEST = 0.2  # the lowest confidence of a box that is written
IN_MEMORY = 16  # pictures at a time


def on_the_ground(pose: Pose, boxes: Iterable[np.ndarray], confidences: Sequence[float]) -> list[list[float]]:
    """The middle of each box over WEAKEST: north, east and confidence."""
    return [
        [
            *(round(float(x), 2) for x in pixel_to_place(CAMERA, pose, (left + right) / 2, (top + bottom) / 2)),
            round(float(one), 3),
        ]
        for (left, top, right, bottom), one in zip(boxes, confidences)
        if one >= WEAKEST
    ]


def again(folders: list[Path], out: Path) -> None:
    """Writes a line for each picture from the search of these flights that has a box. On each flight there must be one
    person, who does not walk."""
    detector = Detector(MODEL)
    out.mkdir(parents=True)
    with open(out / "flights.jsonl", "a") as file:
        for folder in folders:
            config = json.loads((folder / "config.json").read_text())
            (person,) = json.loads((folder / "truth.json").read_text())["persons"]
            poses = Poses.of_flight(folder)
            frames = [(frame, poses.at(frame["time"])) for frame in read_lines(folder / "frames.jsonl")]
            for some in batched(
                [(frame, pose) for frame, pose in frames if is_searching(pose, config["altitude_m"])], IN_MEMORY
            ):
                pictures = [np.asarray(Image.open(folder / frame["file"]).convert("RGB")) for frame, _ in some]
                for (frame, pose), found in zip(some, detector.persons(pictures)):
                    if boxes := on_the_ground(pose, *found):
                        file.write(
                            json.dumps(
                                {
                                    "seed": config["seed"],
                                    "time": frame["time"],
                                    "person": [person["north"], person["east"]],
                                    "boxes": boxes,
                                }
                            )
                            + "\n"
                        )
            print(folder.name, flush=True)


def take(changes: list[str], seeds: list[int], out: Path) -> None:
    detector = Detector(MODEL)
    jobs = [(change, seed) for change in changes for seed in seeds]
    out.mkdir(parents=True)
    for (change, seed), pictures in zip(jobs, one_ahead(lambda job: next(for_each_seed(photograph, [job], 1)), jobs)):
        (models, truth), poses = forest_with(change, seed), along_the_line(seed, 1.0)
        person = truth["persons"][0]
        steps = walk(models, poses) if change == "walking" else [(0, 0)] * len(poses)
        with open(out / f"{change}.jsonl", "a") as file:
            for pose, step, found in zip(poses, steps, detector.persons(pictures)):
                file.write(
                    json.dumps(
                        {
                            "seed": seed,
                            "time": pose.north / SPEED,
                            "person": [round(person["north"] + step[0], 2), round(person["east"] + step[1], 2)],
                            "boxes": on_the_ground(pose, *found),
                        }
                    )
                    + "\n"
                )


def judge(pictures: list[dict[str, Any]], threshold: float) -> tuple[int, int, int]:
    """For one forest: the number of pictures with a box at the person, the walkers that are the person, and the walkers
    that are not."""
    walkers, seen = Walkers(), 0
    for picture in pictures:
        boxes = [tuple(box[:2]) for box in picture["boxes"] if box[2] > threshold]
        seen += any(np.hypot(*np.subtract(box, picture["person"])) <= FOUND_WITHIN for box in boxes)
        walkers.add(picture["time"], boxes)
    where = {picture["time"]: picture["person"] for picture in pictures}
    right = sum(np.hypot(*np.subtract(one.way[-1], where[one.last])) <= FOUND_WITHIN for one in walkers.found)
    return seen, right, len(walkers.found) - right


def read(paths: list[Path], threshold: float) -> None:
    print(
        f"| The person | Forests | In a box at all | In {PICTURES} pictures or more "
        "| Known as someone who walks | Wrong walkers |\n|---|---|---|---|---|---|"
    )
    for path in paths:
        forests: dict[int, list[dict[str, Any]]] = {}
        for line in read_lines(path):
            forests.setdefault(line["seed"], []).append(line)
        seen, right, wrong = np.array([judge(pictures, threshold) for pictures in forests.values()]).T
        print(
            f"| {path.stem} | {len(forests)} | {(seen > 0).sum()} | {(seen >= PICTURES).sum()} "
            f"| {(right > 0).sum()} | {wrong.sum()} |"
        )


def flights(folders: list[Path]) -> None:
    flown, boxes, at_nobody, found = 0, 0, 0, 0
    for folder in folders:
        config = json.loads((folder / "config.json").read_text())
        if not (folder / "seen.jsonl").exists() or not config.get("lower_m") or config.get("who") == "walking":
            continue
        poses, walkers = Poses.of_flight(folder), Walkers()
        persons = json.loads((folder / "truth.json").read_text())["persons"]
        for line in read_lines(folder / "seen.jsonl"):
            pose = poses.at(line["time"])
            if abs(pose.altitude - config["altitude_m"]) < 2:
                places = [middle_on_the_ground(pose, box) for box in line.get("weaker", line["boxes"])]
                walkers.add(line["time"], places)
                boxes += len(places)
                at_nobody += sum(
                    all(np.hypot(place[0] - one["north"], place[1] - one["east"]) > FOUND_WITHIN for one in persons)
                    for place in places
                )
        flown, found = flown + 1, found + len(walkers.found)
    print(f"{flown} flights where nobody walks, {boxes} boxes, {at_nobody} of them not at a person, {found} walkers")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=("take", "again", "read", "flights"))
    parser.add_argument("which", nargs="+", help="what the person does, files or flights")
    parser.add_argument("--seeds", type=seeds_in)
    parser.add_argument("--threshold", type=float, default=TRAINED[1])
    parser.add_argument("--out", type=Path)
    arguments = parser.parse_args()
    if arguments.what == "take":
        unknown = [what for what in arguments.which if what not in CHANGES]
        if unknown:
        if not arguments.seeds or not arguments.out:
            parser.error("take needs both --seeds and --out")
            parser.error(f"take does not know {', '.join(unknown)}. Choose from: {', '.join(CHANGES)}")
        take(arguments.which, arguments.seeds, arguments.out)
        if not arguments.out:
            parser.error("again needs --out")
    elif arguments.what == "again":
        again(list(map(Path, arguments.which)), arguments.out)
    elif arguments.what == "read":
        read(list(map(Path, arguments.which)), arguments.threshold)
    else:
        flights(list(map(Path, arguments.which)))


if __name__ == "__main__":
    main()
