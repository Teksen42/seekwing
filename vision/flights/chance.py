"""Calculates how often a find with a given score is a person.

    python3 -m vision.flights.chance --out docs/results/second-look/finds-varied.jsonl FLIGHT-FOLDER ...
    python3 -m vision.flights.chance --read docs/results/second-look/finds-varied.jsonl --fit 2510-2524

A detector score is not a probability: a score of 0.7 does not mean a 70 % chance of a person. The curve is fitted to
the finds of some flights and tested on the others (Platt scaling,
https://scikit-learn.org/stable/modules/calibration.html). ground/src/flight.ts has the two numbers of the curve for
each model. They apply only to finds. The score of a find is the highest of about 28 pictures, while a box in one
picture has only its own, so there the same score means more.
"""

import argparse
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np

from vision.flights.evaluate import seeds_in
from vision.flights.measure import LOOKING_AGAIN, metres_from, read_lines
from vision.flights.scoring import FOUND_WITHIN


def chance(score: float | list[float] | np.ndarray, slope: float, start: float) -> float | np.ndarray:
    return 1 / (1 + np.exp(-(slope * np.asarray(score) + start)))


def curve(scores: list[float] | np.ndarray, persons: list[bool] | np.ndarray) -> tuple[float, ...]:
    """The slope and the start of the curve. The targets are not quite 0 and 1, because otherwise a few finds could make
    the curve infinitely steep."""
    persons = np.asarray(persons, bool)
    x, yes, no = np.column_stack((scores, np.ones(len(persons)))), persons.sum(), (~persons).sum()
    target, at = np.where(persons, (yes + 1) / (yes + 2), 1 / (no + 2)), np.zeros(2)

    def loss(at: np.ndarray) -> float:
        return np.sum(np.logaddexp(0, x @ at) - target * (x @ at))

    for _ in range(100):  # Newton's method
        now = chance(scores, *at)
        step = np.linalg.lstsq((x.T * (now * (1 - now))) @ x, x.T @ (now - target), rcond=None)[0]
        while loss(at - step) > loss(at) and np.abs(step).max() > 1e-9:
            step = step / 2
        at = at - step
    return tuple(map(float, at))


def finds_of(folder: Path) -> Iterator[dict[str, Any]]:
    """One line for each find: its scores from the search and the second look, the time of the answer, and what lies
    there."""
    truth, config = json.loads((folder / "truth.json").read_text()), json.loads((folder / "config.json").read_text())
    answers = {answer["find"]: answer for answer in read_lines(folder / "answers.jsonl")}
    begun = next(line["time"] for line in read_lines(folder / "flight.jsonl") if line.get("event") in LOOKING_AGAIN)
    times = {frame["file"]: frame["time"] for frame in read_lines(folder / "frames.jsonl")}
    for i, find in enumerate(read_lines(folder / "finds.jsonl")):
        if find.get("kind") == "bag":
            continue  # its score is the confidence in a bag, not in a person
        metres = min(metres_from(person, find, times) for person in truth["persons"])
        thing = next(
            (
                f"{left['colour']} {left['kind']}"
                for left in truth.get("left", [])
                if metres_from(left, find, times) <= FOUND_WITHIN
            ),
            None,
        )
        yield {
            "seed": config["seed"],
            "find": i,
            "north": find["north"],
            "east": find["east"],
            "score": find["score"],
            "again": answers[i]["score"],
            "answered_s": round(answers[i]["time"] - begun, 1),
            "person": bool(metres <= FOUND_WITHIN),
            "thing": thing,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folders", nargs="*", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--read", type=Path)
    parser.add_argument("--fit", type=seeds_in, help="the seeds the curve is fitted to")
    arguments = parser.parse_args()
    if arguments.out:
        arguments.out.write_text(
            "".join(json.dumps(line) + "\n" for folder in arguments.folders for line in finds_of(folder))
        )
        return
    if not arguments.read or not arguments.fit:
        parser.error("say where to write with --out, or what to count with --read and --fit")
    finds = read_lines(arguments.read)
    fitted, tried = [[find for find in finds if (find["seed"] in arguments.fit) == inside] for inside in (True, False)]
    slope, start = curve([find["score"] for find in fitted], [find["person"] for find in fitted])
    print(f"{len(fitted)} finds give the curve 1 / (1 + exp(-({slope:.1f} x score {start:+.1f})))\n")
    print(
        "| Score | Chance from the curve | Persons in the flights it is fitted to | Persons in the others |\n"
        "|---|---|---|---|"
    )
    edges = (0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 1)
    for low, high in zip(edges, edges[1:]):
        shares = [[find["person"] for find in group if low <= find["score"] < high] for group in (fitted, tried)]
        print(
            f"| {low} to {high} | {chance(low, slope, start):.1%} to {chance(high, slope, start):.1%} | "
            + " | ".join(f"{sum(share)} of {len(share)}" for share in shares)
            + " |"
        )
    for name, find_score in (
        ("the curve", lambda find: chance(find["score"], slope, start)),
        ("the score itself", lambda find: find["score"]),
    ):
        expected = sum(find_score(find) for find in tried)
        wrong = np.mean([(find_score(find) - find["person"]) ** 2 for find in tried])
        print(
            f"\nIn the others {name} expects {expected:.1f} persons of {len(tried)} finds, "
            f"and there were {sum(find['person'] for find in tried)}. Mean squared error {wrong:.3f}."
        )


if __name__ == "__main__":
    main()
