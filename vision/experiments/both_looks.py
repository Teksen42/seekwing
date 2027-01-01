"""Compares two trained models on what the drone finally reports, after the search and the second look.

    python3 -m vision.experiments.both_looks SEARCH AGAIN trained-things:0.5229:0.1 trained-upright:0.4661:0.14

SEARCH (from unfamiliar.py) and AGAIN (from closer.py) are folders with files called CHANGE-MODEL.jsonl for the same
forests. After the name of each model come its limits: one for the search and one for the second look, and for a model
that knows bags the same two for a bag. A fifth number is how much of the confidence in a bag counts against a person
(against.py). AGAIN:40 takes the second looks from 40 m, if the files have them, and not from 25 m. A person who walks
has left by the second look, so for them only the search counts, and walkers.py is responsible for the rest.

The rules for replacing a model were fixed before the measurements, in docs/decision-log.md. Number 105 is the first one.
Number 110 counts three of its requirements together. Number 113 is used when "laid" has been measured, and number 125
when the second model knows bags.
"""

import json
import sys
from pathlib import Path
from typing import Any, cast

import numpy as np

from vision.drone.finder import APART
from vision.drone.second_look import clearest, like_a_person
from vision.experiments.old_or_new import FEWER, PEOPLE, THINGS
from vision.experiments.unfamiliar import CHANGES
from vision.flights.scoring import FOUND_WITHIN, count, difference

MORE = 10  # more reports of the five things that the new model may give in 500 forests
TOGETHER = "usual", "person", "fetched"
FEWER_TOGETHER = 5  # fewer reports of TOGETHER that it may give in 300 forests
COMES_BACK = "standing", "sitting"  # do not lie down, and are still there at the second look
# Those who may not be found less often because "person", the stranger, is found more often.
KNOWN = "usual", "standing", "sitting", "fetched", "laid"
FEWER_KNOWN = 8  # fewer reports of KNOWN that the new model may give in 500 forests
STAY = (*KNOWN, "person")
MORE_THINGS = 5  # more reports of the four things other than the rucksack that it may give in 400 forests
BAGS = 80  # forests out of 100 in which it must report the rucksack as a bag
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

Line = dict[str, Any]  # of a file from unfamiliar.py, one forest, or from closer.py, one find


def from_the_sides(looks: dict[str, list[Any]]) -> list[float]:
    """The confidence in each picture. The one from directly above is left out, because the drone flies around a find
    and not over it."""
    return [one[0] if isinstance(one, list) else one for i, one in enumerate(looks["25"]) if i != 4]


def all_around(looks: dict[str, list[Any]]) -> float:
    return np.mean(from_the_sides(looks))


def as_a_bag(line: Line) -> float:
    return clearest(from_the_sides(line["as_bag"])) if line.get("as_bag") else 0.0


def as_a_person(line: Line, against: float) -> float:
    return like_a_person(all_around(line["again"]), as_a_bag(line), against)


def flown_to(line: Line, limit: float, bag_limit: float) -> bool:
    """Whether the drone goes back to this find. Bags have a limit of their own."""
    return line["find"][0] > (bag_limit if line.get("kind") == "bag" else limit)


def where_it_should_be(lines: list[Line]) -> tuple[set[int], int]:
    """The seeds of the finds at the person, or at the thing in their place, and the number of finds elsewhere."""
    seeds = {line["seed"] for line in lines if line["find"][1] <= FOUND_WITHIN}
    return seeds, sum(line["find"][1] > FOUND_WITHIN for line in lines)


def gone_back_to(lines: list[Line], limit: float, bag_limit: float) -> list[Line]:
    """The finds that the drone looks at again. A bag right beside a possible person is not a find of its own
    (bags_alone in finder.py)."""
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


def told(
    lines: list[Line], limit: float, sure: float, bag_limit: float = np.inf, against: float = 0.0
) -> tuple[set[int], int]:
    """The seeds where a person was reported at the right place after both looks, and the number of reports
    elsewhere."""
    return where_it_should_be(
        [line for line in gone_back_to(lines, limit, bag_limit) if as_a_person(line, against) > sure]
    )


def told_bags(
    lines: list[Line], limit: float, sure: float, bag_limit: float, bag_sure: float, against: float = 0.0
) -> tuple[set[int], int]:
    """The same for a bag. A find that the model takes for a person is never reported as a bag."""
    return where_it_should_be(
        [
            line
            for line in gone_back_to(lines, limit, bag_limit)
            if as_a_person(line, against) <= sure and as_a_bag(line) > bag_sure
        ]
    )


def not_looked_at(forests: list[Line], lines: list[Line], limit: float, bag_limit: float = np.inf) -> int:
    """How many finds over the limit in the search have no line from the second look."""
    looked_at = {(line["seed"], *line["find"][:4]) for line in lines}
    return sum(
        find[0] > over and (forest["seed"], *find[:4]) not in looked_at
        for forest in forests
        for method, over in (("A", limit), ("bag", bag_limit))
        for find in forest["finds"].get(method, ())
    )


def verdict(old: dict[str, int], new: dict[str, int], low: float) -> list[bool]:
    """The answer to each part of number 105. old and new have the number of forests out of 100 in which each was
    reported. low is the lower end of the interval for how many more of COMES_BACK the new model reports."""
    kept = {somebody: new[somebody] >= old[somebody] - FEWER for somebody in ("usual", "person", "fetched", "walking")}
    return [
        low > 0,
        kept["usual"],
        kept["person"],
        kept["fetched"],
        sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE,
        kept["walking"],
    ]


def together(old: dict[str, int], new: dict[str, int]) -> bool:
    return sum(new[somebody] for somebody in TOGETHER) >= sum(old[somebody] for somebody in TOGETHER) - FEWER_TOGETHER


def verdict_varied(old: dict[str, int], new: dict[str, int], low: float) -> list[bool]:
    """The same for number 113, for a model trained on many more people. low is the lower end of the interval for how
    much more often the new model reports the stranger."""
    return [
        low > 0,
        sum(new[somebody] for somebody in KNOWN) >= sum(old[somebody] for somebody in KNOWN) - FEWER_KNOWN,
        sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE,
        new["walking"] >= old["walking"] - FEWER,
    ]


def verdict_bags(old: dict[str, int], new: dict[str, int], bags: dict[str, int]) -> list[bool]:
    """The same for number 125, for a model that knows bags. bags has the number of forests out of 100 in which it
    reported each as a bag."""
    others = [thing for thing in THINGS if thing != "rucksack"]
    return [
        sum(new[somebody] for somebody in STAY) >= sum(old[somebody] for somebody in STAY) - FEWER_KNOWN,
        new["rucksack"] <= old["rucksack"]
        and sum(new[thing] for thing in others) <= sum(old[thing] for thing in others) + MORE_THINGS,
        bags["rucksack"] >= BAGS,
        new["walking"] >= old["walking"] - FEWER,
    ]


def read(path: Path) -> list[Any]:
    return [json.loads(line) for line in path.read_text().splitlines()]


def as_from(lines: list[Line], height: str) -> list[Line]:
    """The same lines, as if the drone always looked again from this height."""
    return [
        line
        | {"again": {"25": line["again"][height]}, "as_bag": {"25": line["as_bag"][height]} if "as_bag" in line else {}}
        for line in lines
    ]


def main(search: str, again: str, *models: str) -> None:
    again, _, height = again.partition(":")
    models = cast(
        list[tuple[Any, ...]],
        [(name, *map(float, limits)) for name, *limits in (model.split(":") for model in models)],
    )
    print(
        "Out of how many forests it was reported in: after the search, "
        "and after the second look too (other finds that were left).\n"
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
            lines = as_from(read(second), height or "25")
            if missing := not_looked_at(forests, lines, limit, *bag[:1]):
                sys.exit(f"{second} is not whole: {missing} finds were never looked at again")
            seeds, others = told(lines, limit, sure, *bag[:1], *bag[2:])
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
    if set(STAY + THINGS) <= set(reported):
        for group, kinds in (("people", STAY), ("things", THINGS)):
            print(
                f"The {len(kinds)} kinds of {group}: {sum(old[kind] for kind in kinds)} and {sum(new[kind] for kind in kinds)}"
            )
    # The rules are for replacing a model, and not for the same model with other limits.
    a_verdict = len({name for name, *_ in models}) == 2 and all(len(found[0]) == 100 for found in reported.values())
    if a_verdict and "rucksack" in as_bag:
        print()
        for part, good in zip(
            PARTS_BAGS, verdict_bags(old, new, {change: len(seeds) for change, (seeds, _) in as_bag.items()})
        ):
            print(f"{'yes' if good else 'NO'}: {part}")
        print("The fifth part, real photos, is not in these files: vision/experiments/model_on_real.py")
    elif a_verdict and "laid" in reported:
        low = difference(*reversed(reported["person"]))[1]
        print()
        for part, good in zip(PARTS_VARIED, verdict_varied(old, new, low)):
            print(f"{'yes' if good else 'NO'}: {part}")
        print("The fifth part, real photos, is not in these files: vision/experiments/model_on_real.py")
    elif a_verdict and set(PEOPLE + COMES_BACK + THINGS + ("fetched", "walking")) <= set(reported):
        # Both are in the same forests, so each forest counts once, with the mean of the two.
        mean, low, high = difference(
            *(  # type: ignore[arg-type]
                np.mean([reported[somebody][which] for somebody in COMES_BACK], axis=0) for which in (1, 0)
            )
        )
        print(f"\n{' and '.join(COMES_BACK)}: {100 * mean:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) %")
        for part, good in zip(PARTS, verdict(old, new, low)):
            print(f"{'yes' if good else 'NO'}: {part}")
        print(
            f"{'yes' if together(old, new) else 'NO'}: "
            "the usual person, the stranger and persons made by others together (number 110)"
        )


if __name__ == "__main__":
    main(*sys.argv[1:])
