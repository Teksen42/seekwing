"""Chooses the search limit and the second-look limit for a new model, on practice forests.

    python3 -m vision.experiments.limits trained-upright:0.6:0.16 trained-varied \\
        docs/results/model/both-steps/{new,third,varied-practice}

The last arguments are result folders without their endings: -search has the finds, and -again the second looks at them.
Only forests that both models have seen are used. The limits are the two that report the most people without reporting
more things than the old model does. Ties go to the highest limit in the second look, and then to the highest in the
search. The limit in the search is then raised until a flight has at most one empty place to fly back to
(docs/decision-log.md numbers 113, 114 and 119).

A model that knows bags has two more limits (numbers 127 and 135). The one in the search is the lowest that gives at
most one empty place per flight. The one in the second look maximises the rucksacks reported as a bag minus everything
else reported as one, where each rucksack counts double.
"""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from vision.experiments.both_looks import (
    COMES_BACK,
    THINGS,
    TOGETHER,
    Line,
    gone_back_to,
    not_looked_at,
    told,
    told_bags,
)
from vision.experiments.closer import WEAKEST
from vision.experiments.compare import FIELD as PRACTICE
from vision.flights.scoring import FOUND_WITHIN
from vision.simulator.worlds import FIELD

PERSONS = TOGETHER + COMES_BACK
STEPS = range(round(100 * WEAKEST), 100)  # hundredths. closer.py took no second look at finds below WEAKEST.
SURE_STEPS = range(1, 100)


def common(old: list[Line], new: list[Line]) -> set[int]:
    return {forest["seed"] for forest in old} & {forest["seed"] for forest in new}


def reported(lines: dict[str, list[Line]], limit: float, sure: float, bag_limit: float = np.inf) -> int:
    """The number of reports as a person after both looks. lines has the second looks for each kind of person or
    thing."""
    return sum(len(told(some, limit, sure, bag_limit)[0]) for some in lines.values())


def best(
    persons: dict[str, list[Line]], things: dict[str, list[Line]], allowed: int, bag_limit: float = np.inf
) -> tuple[int, int, float, float]:
    """The best two limits. Returns the people and the things reported, the limit in the search and the limit in the
    second look. A find that the search takes for a bag has bag_limit in the search, but it counts here if the second
    look shows a person."""
    counts = []
    for limit in (step / 100 for step in STEPS):
        left = [
            {change: gone_back_to(some, limit, bag_limit) for change, some in lines.items()}
            for lines in (persons, things)
        ]
        for sure in (step / 100 for step in SURE_STEPS):
            found, wrong = (reported(some, limit, sure, bag_limit) for some in left)
            if wrong <= allowed:
                counts.append((found, sure, limit, wrong))
    found, sure, limit, wrong = max(counts)
    return found, wrong, limit, sure


def best_for_bags(
    seen: list[dict[str, list[Line]]], limit: float, sure: float, bag_limit: float
) -> tuple[int, int, float]:
    """The best limit for a bag in the second look. Returns the rucksacks reported as a bag, the other things and people
    reported as one, and the limit. seen has the lines for each kind of person or thing, once for each height."""

    def counts(bag_sure: float) -> tuple[int, int]:
        there = [
            (change, told_bags(some, limit, sure, bag_limit, bag_sure))
            for lines in seen
            for change, some in lines.items()
        ]
        right = sum(len(seeds) for change, (seeds, _) in there if change == "rucksack")
        return right, sum(len(seeds) + others for _, (seeds, others) in there) - right

    return max(
        ((*counts(step / 100), step / 100) for step in SURE_STEPS), key=lambda one: (2 * one[0] - one[1], one[2])
    )


def elsewhere(forests: list[Line], limit: float, method: str = "A") -> int:
    """How many finds in the search are at neither the person nor the thing."""
    return sum(
        find[0] > limit and find[1] > FOUND_WITHIN for forest in forests for find in forest["finds"].get(method, ())
    )


def visits(forests: list[Line], limit: float, method: str = "A") -> float:
    """How many such finds a flight would have, scaled up to the area that a flight covers. Each costs 40 to 50 seconds
    in the air."""
    return (
        elsewhere(forests, limit, method)
        / len(forests)
        * FIELD**2
        / float(np.ptp(PRACTICE.north) * np.ptp(PRACTICE.east))
    )


def few_visits(forests: list[Line], most: float = 1, method: str = "A") -> float:
    """The lowest limit in the search that gives at most this many empty places to fly back to per flight."""
    return next(step / 100 for step in STEPS if visits(forests, step / 100, method) <= most)


def read(places: Sequence[str], step: str, change: str, model: str) -> list[Any]:
    paths = [Path(f"{place}-{step}/{change}-{model}.jsonl") for place in places]
    return [json.loads(line) for path in paths if path.exists() for line in path.read_text().splitlines()]


def main(old: str, new: str, *places: str) -> None:
    old, old_limit, old_sure = old.split(":")
    lines: dict[str, dict[str, list[Line]]]
    others: dict[str, list[Line]]
    limits, lines, others, all_seeds = {old: float(old_limit), new: WEAKEST}, {old: {}, new: {}}, {old: [], new: []}, {}
    print(f"| In the forest | Forests | {old}, both looks |\n|---|---|---|")
    for change in PERSONS + THINGS:
        forests = {model: read(places, "search", change, model) for model in limits}
        seeds = all_seeds[change] = common(*forests.values())
        for model, limit in limits.items():
            looked = [line for line in read(places, "again", change, model) if line["seed"] in seeds]
            if missing := not_looked_at(
                [forest for forest in forests[model] if forest["seed"] in seeds], looked, limit
            ):
                sys.exit(f"{change} is not whole: {missing} finds of {model} were never looked at again")
            lines[model][change] = looked
            others[model] += [forest for forest in forests[model] if forest["seed"] in seeds]
        print(f"| {change} | {len(seeds)} | {len(told(lines[old][change], limits[old], float(old_sure))[0])} |")
    persons, things = (
        {model: {change: lines[model][change] for change in group} for model in limits} for group in (PERSONS, THINGS)
    )
    allowed = reported(things[old], limits[old], float(old_sure))
    print()
    bag_at = (
        few_visits(others[new], method="bag") if any("bag" in forest["finds"] for forest in others[new]) else np.inf
    )

    def show(model: str, at: float, sure: float, bag_limit: float = np.inf) -> None:
        print(
            f"{model} {at} and {sure}: {reported(persons[model], at, sure, bag_limit)} persons "
            f"and {reported(things[model], at, sure, bag_limit)} things, "
            f"and {visits(others[model], at):.1f} places with nothing to fly back to on a flight"
        )

    show(old, limits[old], float(old_sure))
    _, _, limit, sure = best(persons[new], things[new], allowed, bag_at)
    if round(100 * limit) in (STEPS[0], STEPS[-1]) or round(100 * sure) in (SURE_STEPS[0], SURE_STEPS[-1]):
        print("One of the next two limits is at the end of what was tried.")
    show(new, limit, sure, bag_at)
    show(new, at := max(limit, few_visits(others[new])), sure, bag_at)
    print(", ".join(f"{change} {len(told(lines[new][change], at, sure, bag_at)[0])}" for change in PERSONS + THINGS))
    if bag_at < np.inf:
        for change in PERSONS + THINGS:
            if missing := not_looked_at(
                [forest for forest in read(places, "search", change, new) if forest["seed"] in all_seeds[change]],
                lines[new][change],
                at,
                bag_at,
            ):
                sys.exit(f"{change} is not whole: {missing} bags were never looked at again")
        right, wrong, bag_sure = best_for_bags([lines[new]], at, sure, bag_at)
        if round(100 * bag_at) == STEPS[0] or round(100 * bag_sure) in (SURE_STEPS[0], SURE_STEPS[-1]):
            print("One of the next two limits is at the end of what was tried.")
        print(
            f"As a bag {bag_at} and {bag_sure}: {right} rucksacks and {wrong} others, "
            f"and {visits(others[new], bag_at, 'bag'):.1f} places with nothing to fly back to on a flight"
        )
        print(
            ", ".join(
                f"{change} {len(told_bags(lines[new][change], at, sure, bag_at, bag_sure)[0])}"
                for change in PERSONS + THINGS
            )
        )


if __name__ == "__main__":
    main(*sys.argv[1:])
