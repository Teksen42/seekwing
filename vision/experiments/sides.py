"""Repeats the second look on saved pictures, and measures the confidence from each side of a find.

    python3 -m vision.experiments.sides --out docs/results/second-look/sides.jsonl ~/drone-data/runs/*-forest-search-20[345]?
    python3 -m vision.experiments.sides --limit 0.2 --read docs/results/second-look/sides.jsonl

It checks two things. The same pictures should give the same answers as in the air. And the first version of the rule
gave an answer as soon as a find was out of the picture, when it had been seen from little more than one side
(docs/decision-log.md number 77). Most pictures far from the finds have been deleted, so a find can have a few pictures
fewer here than in the air.
"""

import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Before NumPy, because finder.py sets the number of threads.
from vision.drone.finder import ROUTE_FLOWN, LookCloser, Poses, trained_eyes

import numpy as np

from vision.flights.measure import read_lines
from vision.flights.scoring import FOUND_WITHIN
from vision.drone.second_look import SURE, SecondLook, looked_from, sees

ONE_SIDE = 25  # pictures. The first version of the rule gave an answer after this many.


def quarters(scores: list[float]) -> list[float]:
    """The mean score of each quarter of the pictures, in the order they were taken."""
    size = len(scores) // 4
    return [round(float(np.mean(scores[i * size : (i + 1) * size if i < 3 else None])), 2) for i in range(4)]


def judge_again(folder: Path, look_closer: LookCloser) -> list[dict[str, Any]]:
    """One row for each find that got a second look."""
    poses, lines = Poses.of_flight(folder), read_lines(folder / "flight.jsonl")
    start = next(line["time"] for line in lines if line.get("event") == ROUTE_FLOWN)
    finds = read_lines(folder / "finds.jsonl")
    person = json.loads((folder / "truth.json").read_text())["persons"][0]
    places = [(find["north"], find["east"]) for find in finds]
    look, one_side = SecondLook(places, lower=[looked_from(folder, *place) for place in places]), {}
    again = []
    for frame in read_lines(folder / "frames.jsonl"):
        pose = poses.at(frame["time"])
        if frame["time"] <= start:
            continue
        if (folder / frame["file"]).exists():
            again += look.add(pose, frame["file"], lambda file, corner: look_closer(folder / file, corner))
        for i, seen in enumerate(look.seen):
            if i not in one_side and len(seen) >= ONE_SIDE and not sees(pose, *look.places[i]):
                one_side[i] = round(float(np.mean([score for score, _, _ in seen])), 3)
    again = {answer["find"]: answer for answer in again + look.decide()}
    rows = []
    for answer in read_lines(folder / "answers.jsonl"):
        i = answer["find"]
        rows.append(
            {
                "seed": json.loads((folder / "config.json").read_text())["seed"],
                "find": i,
                "is_person": bool(
                    np.hypot(finds[i]["north"] - person["north"], finds[i]["east"] - person["east"]) <= FOUND_WITHIN
                ),
                "in_the_air": answer["score"],
                "again": again[i]["score"],
                "pictures": [answer["pictures"], again[i]["pictures"]],
                "one_side": one_side.get(i, again[i]["score"]),
                "quarters": quarters([score for score, _, _ in look.seen[i]]),
            }
        )
    return rows


def summary(rows: list[dict[str, Any]], limit: float) -> dict[str, Any]:
    def seeds(chosen: Callable[[dict[str, Any]], bool]) -> list[int]:
        return [row["seed"] for row in rows if chosen(row)]

    return {
        "finds": len(rows),
        "other_answers": seeds(lambda row: (row["in_the_air"] > limit) != (row["again"] > limit)),
        "largest_change": round(max(abs(row["in_the_air"] - row["again"]) for row in rows), 3),
        "persons_lost_from_one_side": seeds(lambda row: row["is_person"] and row["one_side"] <= limit),
        "others_kept_from_one_side": seeds(lambda row: not row["is_person"] and row["one_side"] > limit),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", type=Path, nargs="*")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--read", type=Path)
    parser.add_argument("--limit", type=float, default=SURE, help="that the flights were judged by")
    if not arguments.read and not (arguments.folders and arguments.out):
        parser.error("looking again needs run folders and --out. Use --read to see what is already in a file")
    arguments = parser.parse_args()
    if arguments.out:
        _, look_closer = trained_eyes()
        with arguments.out.open("w") as out:
            for folder in arguments.folders:
                for row in judge_again(folder, look_closer):
                    out.write(json.dumps(row) + "\n")
                    out.flush()
    rows = read_lines(arguments.out or arguments.read)
    print(json.dumps(summary(rows, arguments.limit), indent=1))
    for row in sorted((row for row in rows if row["is_person"]), key=lambda row: row["in_the_air"])[:5]:
        print(
            f"seed {row['seed']}: {row['in_the_air']:.2f} in the air, {row['one_side']:.2f} from one side, "
            f"quarters {row['quarters']}"
        )


if __name__ == "__main__":
    main()
