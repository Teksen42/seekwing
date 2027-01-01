"""Checks whether the limits of the second look, set at 25 m, also hold from 33 and 40 m, and finds separate ones if
not.

    python3 -m vision.experiments.higher docs/results/model/both-steps/clue-practice-again \\
        docs/results/model/both-steps/clue-practice-high trained-bags:0.58:0.28:0.61:0.78

The first folder has the finds seen again from 25 m, and the second the same finds from higher up (closer.py --altitudes
33,40). After the name of the model come its limits, as in both_looks.py. Only forests in both folders count.

The rule was fixed before the measurements: docs/decision-log.md numbers 133 and 136. If the limits do not hold, the
greater heights get one separate limit together. For a person it is the one that reports the most people, with no more
false reports at each height, on average, than from 25 m. For a bag it is chosen as in limits.py.
"""

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from vision.experiments.both_looks import THINGS, Line, as_from, told, told_bags
from vision.experiments.limits import SURE_STEPS, best_for_bags

PERSONS = "usual", "standing", "sitting"
# How much worse than from 25 m the results may be.
FEWER = 5  # people reported, out of 150
MORE = 2  # rucksacks taken for a person, out of 50
FEWER_BAGS = 5  # rucksacks reported as a bag, out of 50


def reported(lines: list[Line], limits: Sequence[float]) -> tuple[int, int]:
    """The number of forests in which the person or thing was reported as a person, and as a bag."""
    limit, sure, *bag = limits
    return len(told(lines, limit, sure, *bag[:1])[0]), len(told_bags(lines, limit, sure, *bag)[0]) if bag else 0


def heights_in(finds: Mapping[Any, list[Line]]) -> list[str]:
    return sorted({height for lines in finds.values() for line in lines for height in line["again"]})


def own_bag_limit(high: dict[str, list[Line]], limits: Sequence[float], sure: float) -> tuple[int, int, float]:
    """The best limit for a bag in the second look, over all the heights in high together. Returns the rucksacks
    reported as a bag, the other things reported as one, and the limit. sure is the limit for a person at these
    heights."""
    limit, _, bag_limit, _ = limits
    return best_for_bags(
        [{change: as_from(lines, height) for change, lines in high.items()} for height in heights_in(high)],
        limit,
        sure,
        bag_limit,
    )


def own_limit(
    low: dict[str, list[Line]], high: dict[str, list[Line]], limits: Sequence[float]
) -> tuple[int, int, float]:
    """The best limit for a person in the second look, over all the heights in high together. Returns the people
    reported, the false reports, and the limit."""
    limit, sure, *bag = limits
    heights = heights_in(high)

    def persons_and_wrong(finds: dict[str, list[Line]], height: str, sure: float) -> np.ndarray:
        there = {change: told(as_from(lines, height), limit, sure, *bag[:1]) for change, lines in finds.items()}
        persons = sum(len(seeds) for change, (seeds, _) in there.items() if change in PERSONS)
        return np.array([persons, sum(len(seeds) + others for seeds, others in there.values()) - persons])

    allowed = len(heights) * persons_and_wrong(low, "25", sure)[1]
    counts: list[Any] = [
        (
            *map(int, sum(persons_and_wrong(high, height, step / 100) for height in heights)),  # type: ignore[arg-type]
            step / 100,
        )
        for step in SURE_STEPS
    ]
    return max((one for one in counts if one[1] <= allowed), key=lambda one: (one[0], one[2]))


def good_enough(low: tuple[int, int, int], high: tuple[int, int, int]) -> bool:
    return high[0] >= low[0] - FEWER and high[1] <= low[1] + MORE and high[2] >= low[2] - FEWER_BAGS


def main(low: str, high: str, model: str) -> None:
    name, *numbers = model.split(":")
    limits = list(map(float, numbers))
    # For each height and each of PERSONS and THINGS: in how many forests it was reported as a person, and as a bag.
    seen: dict[str, dict[str, tuple[int, int]]] = {}
    finds: tuple[dict[str, list[Line]], dict[str, list[Line]]] = {}, {}  # from 25 m, and from higher up
    for change in (*PERSONS, *THINGS):
        below, above = (
            [json.loads(line) for line in (Path(folder) / f"{change}-{name}.jsonl").read_text().splitlines()]
            for folder in (low, high)
        )
        both = {line["seed"] for line in below} & {line["seed"] for line in above}
        for lines, kept in zip((below, above), finds):
            kept[change] = [line for line in lines if line["seed"] in both]
            for height in lines[0]["again"]:
                seen.setdefault(height, {})[change] = reported(as_from(kept[change], height), limits)
        print(f"{change}: {len(both)} forests with a find")
    print(
        "\n| From | "
        + " | ".join(PERSONS)
        + " | Persons together | Rucksack as a person | Rucksack as a bag "
        + "| The other things as a person | Good enough |\n|"
        + "---|" * (len(PERSONS) + 6)
    )
    counts = {
        height: (sum(there[person][0] for person in PERSONS), *there["rucksack"]) for height, there in seen.items()
    }
    good = {height: good_enough(counts["25"], count) for height, count in counts.items()}
    for height, there in seen.items():
        others = sum(there[thing][0] for thing in THINGS if thing != "rucksack")
        print(
            f"| {height} m | "
            + " | ".join(str(there[person][0]) for person in PERSONS)
            + " | "
            + " | ".join(map(str, counts[height]))
            + f" | {others} | {'' if height == '25' else 'yes' if good[height] else 'no'} |"
        )
    if not all(good.values()):
        persons, wrong, sure = own_limit(*finds, limits)
        print(
            f"\nFrom higher than 25 m the limit for a person is {sure}: "
            f"{persons} persons and {wrong} wrong from all these heights together"
        )
        if len(limits) > 2:
            rucksacks, wrong, bag_sure = own_bag_limit(finds[1], limits, sure)
            print(f"and for a bag {bag_sure}: {rucksacks} rucksacks and {wrong} others")


if __name__ == "__main__":
    main(*sys.argv[1:])
