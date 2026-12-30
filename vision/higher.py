"""Do the limits of the second look hold where the trees are tall, and the drone looks from more than 25 m? If not, what is better there?

    python3 vision/higher.py docs/results/model/both-steps/varied-practice-again docs/results/model/both-steps/clue-practice-high trained-varied:0.61:0.28

The first folder has the finds seen again from 25 m, and the second the same ones from higher up (closer.py --altitudes 33,40).
After the model come its limits, as in both_looks.py. Only forests in both folders count. The rule was written before the
numbers were there: DECISIONS.md number 133 and 136. If the limits do not hold, all the greater heights together get their own. For a
person it is the one that reports most of them, with no more taken for a person by mistake than from 25 m, counted once for each height.
For a bag it is chosen as in limits.py.
"""

import json
import sys
from pathlib import Path

import numpy as np

from both_looks import THINGS, told, told_bags
from limits import SURE_STEPS, best_for_bags

PERSONS = "usual", "standing", "sitting"
FEWER, MORE, FEWER_BAGS = (
    5,
    2,
    5,
)  # persons of 150, rucksacks of 50 that are taken for a person, and rucksacks of 50 reported as a bag


def as_from(lines, height):
    """The same lines, as if the drone always looked again from this height."""
    return [
        line
        | {"again": {"25": line["again"][height]}, "as_bag": {"25": line["as_bag"][height]} if "as_bag" in line else {}}
        for line in lines
    ]


def reported(lines, limits):
    """In how many forests what lay there was reported as a person, and in how many as a bag."""
    limit, sure, *bag = limits
    return len(told(lines, limit, sure, *bag[:1])[0]), len(told_bags(lines, limit, sure, *bag)[0]) if bag else 0


def heights_in(finds):
    return sorted({height for lines in finds.values() for line in lines for height in line["again"]})


def own_bag_limit(high, limits, sure):
    """Rucksacks reported as a bag, what else was, and the limit for a bag in the second look from the heights in high together.
    sure is the limit for a person there."""
    limit, _, bag_limit, _ = limits
    return best_for_bags(
        [{change: as_from(lines, height) for change, lines in high.items()} for height in heights_in(high)],
        limit,
        sure,
        bag_limit,
    )


def own_limit(low, high, limits):
    """Persons, what was wrongly taken for one, and the limit for a person in the second look from the heights in high together."""
    limit, sure, *bag = limits
    heights = heights_in(high)

    def persons_and_wrong(finds, height, sure):
        there = {change: told(as_from(lines, height), limit, sure, *bag[:1]) for change, lines in finds.items()}
        persons = sum(len(seeds) for change, (seeds, _) in there.items() if change in PERSONS)
        return np.array([persons, sum(len(seeds) + others for seeds, others in there.values()) - persons])

    allowed = len(heights) * persons_and_wrong(low, "25", sure)[1]
    counts = [
        (*map(int, sum(persons_and_wrong(high, height, step / 100) for height in heights)), step / 100)
        for step in SURE_STEPS
    ]
    return max((one for one in counts if one[1] <= allowed), key=lambda one: (one[0], one[2]))


def good_enough(low, high):
    return high[0] >= low[0] - FEWER and high[1] <= low[1] + MORE and high[2] >= low[2] - FEWER_BAGS


def main(low, high, model):
    name, *limits = model.split(":")
    limits, seen, finds = list(map(float, limits)), {}, ({}, {})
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
        + " | Persons together | Rucksack as a person | Rucksack as a bag | The other things as a person | Good enough |\n|"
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
            f"\nFrom higher than 25 m the limit for a person is {sure}: {persons} persons and {wrong} wrong from all these heights together"
        )
        if len(limits) > 2:
            rucksacks, wrong, bag_sure = own_bag_limit(finds[1], limits, sure)
            print(f"and for a bag {bag_sure}: {rucksacks} rucksacks and {wrong} others")


if __name__ == "__main__":
    main(*sys.argv[1:])
