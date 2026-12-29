"""The two limits for a new model, set in forests that have been seen: DECISIONS.md number 113 to 115.

    python3 vision/limits.py trained-upright:0.6:0.16 trained-varied docs/resultater/model/begge-trin/{nye,tredje,varieret-oeve}

After the names come the places of the results, without -soegning and -igen: the finds of the search are in the first, the
second looks at them in the other. Only forests that both models have seen are used. The limits are the two that report the
most persons without reporting more things than the old model does with its own. When several are as good, the highest
limit in the second look comes first, and then the highest in the search. At last the limit in the search goes up as long
as that costs at most one person: number 115.
"""

import json
import sys
from pathlib import Path

import numpy as np

from both_looks import COMES_BACK, THINGS, TOGETHER, not_looked_at, told
from closer import WEAKEST
from scoring import FOUND_WITHIN

PERSONS = TOGETHER + COMES_BACK
STEPS = range(round(100 * WEAKEST), 100)  # hundredths. Nobody has looked again at a find under WEAKEST.
SURE_STEPS = range(1, 100)


def common(old, new):
    return {forest["seed"] for forest in old} & {forest["seed"] for forest in new}


def reported(lines, limit, sure):
    """How many times one of them was reported after both looks. lines has the second looks for each kind of person or thing."""
    return sum(len(told(some, limit, sure)[0]) for some in lines.values())


def best(persons, things, allowed):
    """Persons, things, the limit in the search and the limit in the second look."""
    counts = [(reported(persons, limit / 100, sure / 100), sure / 100, limit / 100) for sure in SURE_STEPS for limit in STEPS
              if reported(things, limit / 100, sure / 100) <= allowed]
    found, sure, limit = max(counts)
    return found, reported(things, limit, sure), limit, sure


def higher(persons, limit, sure):
    """The highest limit in the search that reports at most one person fewer. The drone flies back to every find, so a low one costs time in the air."""
    least = reported(persons, limit, sure) - 1
    return max(step / 100 for step in STEPS if reported(persons, step / 100, sure) >= least)


def elsewhere(forests, limit):
    """How many finds of the search are not at the person or the thing."""
    return sum(find[0] > limit and find[1] > FOUND_WITHIN for forest in forests for find in forest["finds"]["A"])


def read(places, step, change, model):
    paths = [Path(f"{place}-{step}/{change}-{model}.jsonl") for place in places]
    return [json.loads(line) for path in paths if path.exists() for line in path.read_text().splitlines()]


def main(old, new, *places):
    old, old_limit, old_sure = old.split(":")
    limits, lines, others = {old: float(old_limit), new: WEAKEST}, {old: {}, new: {}}, {old: [], new: []}
    print(f"| In the forest | Forests | {old}, both looks |\n|---|---|---|")
    for change in PERSONS + THINGS:
        forests = {model: read(places, "soegning", change, model) for model in limits}
        seeds = common(*forests.values())
        for model, limit in limits.items():
            looked = [line for line in read(places, "igen", change, model) if line["seed"] in seeds]
            if missing := not_looked_at([forest for forest in forests[model] if forest["seed"] in seeds], looked, limit):
                sys.exit(f"{change} is not whole: {missing} finds of {model} were never looked at again")
            lines[model][change] = looked
            others[model] += [forest for forest in forests[model] if forest["seed"] in seeds]
        print(f"| {change} | {len(seeds)} | {len(told(lines[old][change], limits[old], float(old_sure))[0])} |")
    persons, things = ({model: {change: lines[model][change] for change in group} for model in limits} for group in (PERSONS, THINGS))
    allowed = reported(things[old], limits[old], float(old_sure))
    print()

    def show(model, at, sure):
        print(f"{model} {at} and {sure}: {reported(persons[model], at, sure)} persons and {reported(things[model], at, sure)} things, "
              f"and the search has {elsewhere(others[model], at)} finds at other places")

    show(old, limits[old], float(old_sure))
    _, _, limit, sure = best(persons[new], things[new], allowed)
    if round(100 * limit) in (STEPS[0], STEPS[-1]) or round(100 * sure) in (SURE_STEPS[0], SURE_STEPS[-1]):
        print("One of the next two limits is at the end of what was tried.")
    show(new, limit, sure)
    show(new, at := higher(persons[new], limit, sure), sure)
    print(", ".join(f"{change} {len(told(lines[new][change], at, sure)[0])}" for change in PERSONS + THINGS))


if __name__ == "__main__":
    main(*sys.argv[1:])
