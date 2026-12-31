"""Finds how much the confidence in a bag should count against a person in the second look.

    python3 -m vision.experiments.against docs/results/model/both-steps/clue-practice-again,docs/results/model/both-steps/clue-again \\
        docs/results/model/both-steps/clue-practice-high trained-bags:0.58:0.28:0.61 0.26

The first folders have finds seen again from 25 m, and the last the same from higher up (closer.py). After the name of
the model come its limits before this rule: in the search, in the second look and for a bag in the search. The last
number is its limit in the second look from higher up.

For each weight the limit for a person is the lowest that gives no more false reports than before. The weight is the one
that then reports the most people from 25 m, and the middle one if several are equally good. It is kept from higher up,
where only the limit is found again (docs/decision-log.md number 142).
"""

import json
import sys
from pathlib import Path
from typing import cast

from vision.experiments.both_looks import STAY, THINGS, Line, told
from vision.experiments.higher import as_from, heights_in
from vision.experiments.limits import SURE_STEPS

WEIGHTS = 0.0, 0.1, 0.2, 0.3, 0.4, 0.5

Looks = dict[tuple[str, ...], list[Line]]  # for each folder or height, and each kind of person or thing


def counts(
    persons: Looks, things: Looks, sure: float, against: float, limit: float, bag_limit: float
) -> tuple[int, int]:
    """The people reported and the false reports. persons and things have the second looks for each kind."""
    people = [told(lines, limit, sure, bag_limit, against) for lines in persons.values()]
    wrong = [told(lines, limit, sure, bag_limit, against) for lines in things.values()]
    return sum(len(seeds) for seeds, _ in people), sum(n for _, n in people) + sum(len(s) + n for s, n in wrong)


def lowest(  # type: ignore[return]
    persons: Looks, things: Looks, allowed: int, against: float, limit: float, bag_limit: float
) -> tuple[int, int, float]:
    """The people reported, the false reports and the limit, for the lowest limit with no more false reports than
    allowed."""
    for sure in (step / 100 for step in SURE_STEPS):
        people, wrong = counts(persons, things, sure, against, limit, bag_limit)
        if wrong <= allowed:
            return people, wrong, sure


def best(found: dict[float, tuple[int, int, float]]) -> float:
    most = max(people for people, _, _ in found.values())
    equal = sorted(against for against, (people, _, _) in found.items() if people == most)
    return equal[len(equal) // 2]


def read(folders: list[str], model: str) -> tuple[Looks, Looks]:
    """The second looks for each kind in each folder. The same forest number in two folders is not the same forest."""
    return cast(
        tuple[Looks, Looks],
        tuple(
            {
                (folder, change): [json.loads(line) for line in path.read_text().splitlines()]
                for folder in folders
                for change in group
                if (path := Path(folder) / f"{change}-{model}.jsonl").exists()
            }
            for group in (STAY, THINGS)
        ),
    )


def main(low: str, high: str, model: str, before_high: str) -> None:
    name, *limits = model.split(":")
    limit, before, bag_limit = map(float, limits)
    seen = {"25 m": read(low.split(","), name)}
    above = read([high], name)
    heights = heights_in(above[0])
    seen["higher up"] = cast(
        tuple[Looks, Looks],
        tuple(
            {(height, *change): as_from(lines, height) for change, lines in group.items() for height in heights}
            for group in above
        ),
    )
    print("| From | Weight | Limit | Persons reported | False reports |\n|---|---|---|---|---|")
    chosen = None
    for place, old in (("25 m", before), ("higher up", float(before_high))):
        people, allowed = counts(*seen[place], old, 0.0, limit, bag_limit)
        print(f"| {place} | before | {old} | {people} | {allowed} |")
        found = {against: lowest(*seen[place], allowed, against, limit, bag_limit) for against in WEIGHTS}
        chosen = best(found) if chosen is None else chosen
        for against, (people, wrong, sure) in found.items():
            print(f"| {place} | {against}{' (chosen)' if against == chosen else ''} | {sure} | {people} | {wrong} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
