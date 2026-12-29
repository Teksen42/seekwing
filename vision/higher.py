"""Do the limits of the second look hold where the trees are tall, and the drone looks from more than 25 m?

    python3 vision/higher.py docs/resultater/model/begge-trin/varieret-oeve-igen docs/resultater/model/begge-trin/spor-oeve-hoejt trained-varied:0.61:0.28

The first folder has the finds seen again from 25 m, and the second the same ones from higher up (closer.py --altitudes 33,40).
After the model come its limits, as in both_looks.py. Only forests in both folders count. The rule was written before the
numbers were there: DECISIONS.md number 133.
"""

import json
import sys
from pathlib import Path

from both_looks import told, told_bags

PERSONS = "usual", "standing", "sitting"
FEWER, MORE, FEWER_BAGS = 5, 2, 5  # persons of 150, rucksacks of 50 that are taken for a person, and rucksacks of 50 reported as a bag


def as_from(lines, height):
    """The same lines, as if the drone always looked again from this height."""
    return [line | {"again": {"25": line["again"][height]}, "as_bag": {"25": line["as_bag"][height]} if "as_bag" in line else {}} for line in lines]


def reported(lines, limits):
    """In how many forests what lay there was reported as a person, and in how many as a bag."""
    limit, sure, *bag = limits
    return len(told(lines, limit, sure, *bag[:1])[0]), len(told_bags(lines, limit, sure, *bag)[0]) if bag else 0


def good_enough(low, high):
    return high[0] >= low[0] - FEWER and high[1] <= low[1] + MORE and high[2] >= low[2] - FEWER_BAGS


def main(low, high, model):
    name, *limits = model.split(":")
    limits, seen = list(map(float, limits)), {}
    for change in (*PERSONS, "rucksack"):
        below, above = ([json.loads(line) for line in (Path(folder) / f"{change}-{name}.jsonl").read_text().splitlines()] for folder in (low, high))
        both = {line["seed"] for line in below} & {line["seed"] for line in above}
        for lines in (below, above):
            for height in lines[0]["again"]:
                seen.setdefault(height, {})[change] = reported(as_from([line for line in lines if line["seed"] in both], height), limits)
        print(f"{change}: {len(both)} forests with a find")
    print("\n| From | " + " | ".join(PERSONS) + " | Persons together | Rucksack as a person | Rucksack as a bag | Good enough |\n|" + "---|" * (len(PERSONS) + 5))
    counts = {height: (sum(there[person][0] for person in PERSONS), *there["rucksack"]) for height, there in seen.items()}
    for height, there in seen.items():
        print(f"| {height} m | " + " | ".join(str(there[person][0]) for person in PERSONS) + " | " + " | ".join(map(str, counts[height]))
              + f" | {'' if height == '25' else 'yes' if good_enough(counts['25'], counts[height]) else 'no'} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
