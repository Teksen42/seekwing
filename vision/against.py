"""Finds how much the confidence in a bag should count against a person in the second look, and the limits that follow.

    python3 vision/against.py docs/results/model/both-steps/clue-practice-again,docs/results/model/both-steps/clue-again \\
        docs/results/model/both-steps/clue-practice-high docs/results/model/both-steps/clue-practice-wide \\
        trained-bags:0.58:0.28:0.61 0.26

All folders have the finds from the search, seen again by the model (closer.py). In the first ones the drone goes down
to 25 m, in the next it looks from higher up in a square of the same size, and in the last from higher up in a wider
square. After the name of the model come its limits before this rule: in the search, in the second look and for a bag in
the search. The last number is its limit in the second look from higher up.

For each weight the limit for a person is the lowest that gives no more false reports than before. The weight is the one
that then reports the most people from 25 m, and the middle one if several are equally good. It is kept for the wider
square from higher up, where only the limits are found again (docs/decisions.md numbers 142 and 143). The limit for a
bag there is chosen as in limits.py.
"""

import json
import sys
from pathlib import Path

from both_looks import STAY, THINGS, told
from higher import as_from
from limits import SURE_STEPS, best_for_bags

WEIGHTS = 0.0, 0.1, 0.2, 0.3, 0.4, 0.5


def counts(persons, things, sure, against, limit, bag_limit):
    """The people reported and the false reports. persons and things have the second looks for each kind."""
    people = [told(lines, limit, sure, bag_limit, against) for lines in persons.values()]
    wrong = [told(lines, limit, sure, bag_limit, against) for lines in things.values()]
    return sum(len(seeds) for seeds, _ in people), sum(n for _, n in people) + sum(len(s) + n for s, n in wrong)


def lowest(persons, things, allowed, against, limit, bag_limit):
    """The people reported, the false reports and the limit, for the lowest limit with no more false reports than
    allowed."""
    for sure in (step / 100 for step in SURE_STEPS):
        people, wrong = counts(persons, things, sure, against, limit, bag_limit)
        if wrong <= allowed:
            return people, wrong, sure


def best(found):
    most = max(people for people, _, _ in found.values())
    equal = sorted(against for against, (people, _, _) in found.items() if people == most)
    return equal[len(equal) // 2]


def read(folders, model, heights):
    """The second looks at people and at things, for each kind in each folder and from each height. The same forest number
    in two folders is not the same forest."""
    return tuple(
        {
            (folder, height, change): as_from(list(map(json.loads, path.read_text().splitlines())), height)
            for folder in folders
            for change in group
            if (path := Path(folder) / f"{change}-{model}.jsonl").exists()
            for height in heights
        }
        for group in (STAY, THINGS)
    )


def main(low, high, wide, model, before_high):
    name, *limits = model.split(":")
    limit, before, bag_limit = map(float, limits)
    chosen = None
    print("| From | Weight | Limit | Persons reported | False reports |\n|---|---|---|---|---|")
    for height, earlier, now, old in (("25", low, low, before), ("40", high, wide, float(before_high))):
        people, allowed = counts(*read(earlier.split(","), name, [height]), old, 0.0, limit, bag_limit)
        print(f"| {height} m | before | {old} | {people} | {allowed} |")
        persons, things = read(now.split(","), name, [height])
        found = {against: lowest(persons, things, allowed, against, limit, bag_limit) for against in WEIGHTS}
        chosen = best(found) if chosen is None else chosen
        for against, (people, wrong, sure) in found.items():
            print(f"| {height} m | {against}{' (chosen)' if against == chosen else ''} | {sure} | {people} | {wrong} |")
    seen = {change: lines for (_, _, change), lines in (persons | things).items()}
    rucksacks, others, bag_sure = best_for_bags([seen], limit, found[chosen][2], bag_limit, chosen)
    print(f"\nFor a bag from 40 m {bag_sure}: {rucksacks} rucksacks and {others} others")


if __name__ == "__main__":
    main(*sys.argv[1:])
