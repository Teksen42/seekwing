"""What is left after the search and the second look together? That is what the drone tells people.

    python3 vision/both_looks.py SEARCH AGAIN trained-things:0.5229:0.1 trained-upright:0.4661:0.14

SEARCH is a folder from unfamiliar.py and AGAIN one with the finds of the same forests from closer.py, both with files
called CHANGE-MODEL.jsonl. After each model stand its limit in the search and its limit in the second look. Someone
who walks is gone when the drone comes back, so for them only the search counts, and walkers.py does the rest. The
rules for whether the second model may take over were written before the new forests were opened: DECISIONS.md number 105,
and number 110, where the three who come with their own yes or no in 105 count together. With "laid" it is number 113. If the
second model knows bags, it has two more limits after its name, for a bag in the search and in the second look, and it is number 125.
"""

import json
import sys
from pathlib import Path

import numpy as np

from finder import APART
from scoring import FOUND_WITHIN, count, difference
from second_look import clearest
from old_or_new import FEWER, PEOPLE, THINGS
from unfamiliar import CHANGES

MORE = 10  # times in 500 forests that the new one may report a thing when the old one does not
TOGETHER = "usual", "person", "fetched"
FEWER_TOGETHER = 5  # times in 300 forests
COMES_BACK = "standing", "sitting"  # those who do not lie down and are still there at the second look
KNOWN = (
    "usual",
    "standing",
    "sitting",
    "fetched",
    "laid",
)  # those who must not be found less often when the stranger is found more often
FEWER_KNOWN = 8  # times in 500 forests
STAY = (*KNOWN, "person")
MORE_THINGS = 5  # times in 400 forests that the new one may report the four things that are no rucksack
BAGS = 80  # times in 100 forests that it must report the rucksack as a bag
PARTS_BAGS = "everybody who stays", "the things", "the rucksack as a bag", "those who walk, in the search"
PARTS_VARIED = "the stranger", "everybody else together", "the things", "those who walk, in the search"
PARTS = (
    "those who stand and sit",
    "the usual person",
    "the stranger",
    "persons made by others",
    "the things",
    "those who walk, in the search",
)


def from_the_sides(looks):
    """How sure the model was in each picture. The drone flies around a find and not over it, so the middle one does not count."""
    return [one[0] if isinstance(one, list) else one for i, one in enumerate(looks["25"]) if i != 4]


def all_around(looks):
    return np.mean(from_the_sides(looks))


def flown_to(line, limit, bag_limit):
    """If the drone goes back to this find. The finds of a search for bags have a limit of their own."""
    return line["find"][0] > (bag_limit if line.get("kind") == "bag" else limit)


def where_it_should_be(lines):
    """The seeds of the finds at the person, or at the thing in their place, and how many finds were elsewhere."""
    return {line["seed"] for line in lines if line["find"][1] <= FOUND_WITHIN}, sum(
        line["find"][1] > FOUND_WITHIN for line in lines
    )


def gone_back_to(lines, limit, bag_limit):
    """The finds that the drone looks at again. A bag right beside a find that may be a person is no find of its own (bags_alone in finder.py)."""
    there = [line for line in lines if flown_to(line, limit, bag_limit)]
    persons = [(line["seed"], *line["find"][2:4]) for line in there if line.get("kind") != "bag"]
    return [
        line
        for line in there
        if line.get("kind") != "bag"
        or all(
            seed != line["seed"] or np.hypot(north - line["find"][2], east - line["find"][3]) >= APART
            for seed, north, east in persons
        )
    ]


def told(lines, limit, sure, bag_limit=np.inf):
    """Where a person was reported after both looks."""
    return where_it_should_be(
        [line for line in gone_back_to(lines, limit, bag_limit) if all_around(line["again"]) > sure]
    )


def told_bags(lines, limit, sure, bag_limit, bag_sure):
    """The same for a bag. What the model takes for a person is never one."""
    return where_it_should_be(
        [
            line
            for line in gone_back_to(lines, limit, bag_limit)
            if all_around(line["again"]) <= sure and clearest(from_the_sides(line["as_bag"])) > bag_sure
        ]
    )


def not_looked_at(forests, lines, limit, bag_limit=np.inf):
    """How many finds of the search over the limit have no line from the second look."""
    looked_at = {(line["seed"], *line["find"][:4]) for line in lines}
    return sum(
        find[0] > over and (forest["seed"], *find[:4]) not in looked_at
        for forest in forests
        for method, over in (("A", limit), ("bag", bag_limit))
        for find in forest["finds"].get(method, ())
    )


def verdict(old, new, low):
    """In how many of 100 forests each was reported. low is the lower end of the interval for how many more of COMES_BACK the new one reports."""
    kept = {somebody: new[somebody] >= old[somebody] - FEWER for somebody in ("usual", "person", "fetched", "walking")}
    return [
        low > 0,
        kept["usual"],
        kept["person"],
        kept["fetched"],
        sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE,
        kept["walking"],
    ]


def together(old, new):
    return sum(new[somebody] for somebody in TOGETHER) >= sum(old[somebody] for somebody in TOGETHER) - FEWER_TOGETHER


def verdict_varied(old, new, low):
    """Number 113, for a model that has practised on many more people. low is the lower end of the interval for how many more of the stranger it reports."""
    return [
        low > 0,
        sum(new[somebody] for somebody in KNOWN) >= sum(old[somebody] for somebody in KNOWN) - FEWER_KNOWN,
        sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE,
        new["walking"] >= old["walking"] - FEWER,
    ]


def verdict_bags(old, new, bags):
    """Number 125, for a model that has a name for a bag. bags is in how many of 100 forests it reported each as a bag."""
    others = [thing for thing in THINGS if thing != "rucksack"]
    return [
        sum(new[somebody] for somebody in STAY) >= sum(old[somebody] for somebody in STAY) - FEWER_KNOWN,
        new["rucksack"] <= old["rucksack"]
        and sum(new[thing] for thing in others) <= sum(old[thing] for thing in others) + MORE_THINGS,
        bags["rucksack"] >= BAGS,
        new["walking"] >= old["walking"] - FEWER,
    ]


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main(search, again, *models):
    models = [(name, *map(float, limits)) for name, *limits in (model.split(":") for model in models)]
    print(
        "Out of how many forests it was reported in: after the search, and after the second look too (other finds that were left).\n"
    )
    print(
        "| In the forest | Forests | "
        + " | ".join(f"{name}, search | both" for name, *_ in models)
        + " | Difference, both |\n|"
        + "---|" * (3 + 2 * len(models))
    )
    reported, as_bag = {}, {}
    for change in CHANGES:
        paths = [
            (Path(search) / f"{change}-{name}.jsonl", Path(again) / f"{change}-{name}.jsonl") for name, *_ in models
        ]
        needed = [path for pair in paths for path in (pair[:1] if change == "walking" else pair)]
        if not any(path.exists() for path in needed):
            continue
        if missing := [str(path) for path in needed if not path.exists()]:
            sys.exit(f"{change} is not whole: {', '.join(missing)} is missing")
        cells, found = [], []
        for (path, second), (_, limit, sure, *bag) in zip(paths, models):
            forests = read(path)
            by_search, _ = count([forest["finds"]["A"] for forest in forests], limit)
            if change == "walking":
                found.append(by_search)
                cells += [str(by_search.sum()), "-"]
                continue
            lines = read(second)
            if missing := not_looked_at(forests, lines, limit, *bag[:1]):
                sys.exit(f"{second} is not whole: {missing} finds were never looked at again")
            seeds, others = told(lines, limit, sure, *bag[:1])
            if bag:
                as_bag[change] = told_bags(lines, limit, sure, *bag)
            found.append(np.array([forest["seed"] in seeds for forest in forests]))
            cells += [str(by_search.sum()), f"{len(seeds)} ({others})"]
        reported[change] = found
        apart = (
            "{:+.0f} ({:+.0f} to {:+.0f}) %".format(*(100 * x for x in difference(*reversed(found))))
            if len(found) == 2
            else ""
        )
        print(f"| {change} | {len(forests)} | " + " | ".join(cells) + f" | {apart} |")
    old, new = ({change: int(found[which].sum()) for change, found in reported.items()} for which in (0, -1))
    if as_bag:
        print(
            "\nAs a bag: "
            + ", ".join(f"{change} {len(seeds)} ({others})" for change, (seeds, others) in as_bag.items())
        )
    a_verdict = len(models) == 2 and all(len(found[0]) == 100 for found in reported.values())
    if a_verdict and "rucksack" in as_bag:
        print()
        for part, good in zip(
            PARTS_BAGS, verdict_bags(old, new, {change: len(seeds) for change, (seeds, _) in as_bag.items()})
        ):
            print(f"{'yes' if good else 'NO'}: {part}")
        print("The fifth part, real photos, is not in these files: vision/model_on_real.py")
    elif a_verdict and "laid" in reported:
        low = difference(*reversed(reported["person"]))[1]
        print()
        for part, good in zip(PARTS_VARIED, verdict_varied(old, new, low)):
            print(f"{'yes' if good else 'NO'}: {part}")
        print("The fifth part, real photos, is not in these files: vision/model_on_real.py")
    elif a_verdict and set(PEOPLE + COMES_BACK + THINGS + ("fetched", "walking")) <= set(reported):
        # The same forests with each of them, so a forest counts once, with the mean of them.
        mean, low, high = difference(
            *(np.mean([reported[somebody][which] for somebody in COMES_BACK], axis=0) for which in (1, 0))
        )
        print(f"\n{' and '.join(COMES_BACK)}: {100 * mean:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) %")
        for part, good in zip(PARTS, verdict(old, new, low)):
            print(f"{'yes' if good else 'NO'}: {part}")
        print(
            f"{'yes' if together(old, new) else 'NO'}: the usual person, the stranger and persons made by others together (number 110)"
        )


if __name__ == "__main__":
    main(*sys.argv[1:])
