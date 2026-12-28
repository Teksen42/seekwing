"""What is left after the search and the second look together? That is what the drone tells people.

    python3 vision/both_looks.py SEARCH AGAIN trained-things:0.5229:0.1 trained-upright:0.4661:0.14

SEARCH is a folder from unfamiliar.py and AGAIN one with the finds of the same forests from closer.py, both with files
called CHANGE-MODEL.jsonl. After each model stand its limit in the search and its limit in the second look. Someone
who walks is gone when the drone comes back, so for them only the search counts, and walkers.py does the rest. The
rules for whether the second model may take over were written before the new forests were opened: DECISIONS.md number 105,
and number 110, where the three who come with their own yes or no in 105 count together. With "laid" it is number 113.
"""

import json
import sys
from pathlib import Path

import numpy as np

from scoring import FOUND_WITHIN, count, difference
from old_or_new import FEWER, PEOPLE, THINGS
from unfamiliar import CHANGES

MORE = 10  # times in 500 forests that the new one may report a thing when the old one does not
TOGETHER = "usual", "person", "fetched"
FEWER_TOGETHER = 5  # times in 300 forests
COMES_BACK = "standing", "sitting"  # those who do not lie down and are still there at the second look
KNOWN = "usual", "standing", "sitting", "fetched", "laid"  # those who must not be found less often when the stranger is found more often
FEWER_KNOWN = 8  # times in 500 forests
PARTS_VARIED = "the stranger", "everybody else together", "the things", "those who walk, in the search"
PARTS = "those who stand and sit", "the usual person", "the stranger", "persons made by others", "the things", "those who walk, in the search"


def told(lines, limit, sure):
    """The seeds where the person, or the thing in their place, was reported after both looks, and how many other finds were."""
    left = [line for line in lines if line["find"][0] > limit
            and np.mean([one[0] for i, one in enumerate(line["again"]["25"]) if i != 4]) > sure]  # the drone flies around it and not over it
    return {line["seed"] for line in left if line["find"][1] <= FOUND_WITHIN}, sum(line["find"][1] > FOUND_WITHIN for line in left)


def not_looked_at(forests, lines, limit):
    """How many finds of the search over the limit have no line from the second look."""
    looked_at = {(line["seed"], *line["find"][:4]) for line in lines}
    return sum(find[0] > limit and (forest["seed"], *find[:4]) not in looked_at for forest in forests for find in forest["finds"]["A"])


def verdict(old, new, low):
    """In how many of 100 forests each was reported. low is the lower end of the interval for how many more of COMES_BACK the new one reports."""
    kept = {somebody: new[somebody] >= old[somebody] - FEWER for somebody in ("usual", "person", "fetched", "walking")}
    return [low > 0, kept["usual"], kept["person"], kept["fetched"],
            sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE, kept["walking"]]


def together(old, new):
    return sum(new[somebody] for somebody in TOGETHER) >= sum(old[somebody] for somebody in TOGETHER) - FEWER_TOGETHER


def verdict_varied(old, new, low):
    """Number 113, for a model that has practised on many more people. low is the lower end of the interval for how many more of the stranger it reports."""
    return [low > 0, sum(new[somebody] for somebody in KNOWN) >= sum(old[somebody] for somebody in KNOWN) - FEWER_KNOWN,
            sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE, new["walking"] >= old["walking"] - FEWER]


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main(search, again, *models):
    models = [(name, float(limit), float(sure)) for name, limit, sure in (model.split(":") for model in models)]
    print("Out of how many forests it was reported in: after the search, and after the second look too (other finds that were left).\n")
    print("| In the forest | Forests | " + " | ".join(f"{name}, search | both" for name, *_ in models) + " | Difference, both |\n|" + "---|" * (3 + 2 * len(models)))
    reported = {}
    for change in CHANGES:
        paths = [(Path(search) / f"{change}-{name}.jsonl", Path(again) / f"{change}-{name}.jsonl") for name, *_ in models]
        needed = [path for pair in paths for path in (pair[:1] if change == "walking" else pair)]
        if not any(path.exists() for path in needed):
            continue
        if missing := [str(path) for path in needed if not path.exists()]:
            sys.exit(f"{change} is not whole: {', '.join(missing)} is missing")
        cells, found = [], []
        for (path, second), (_, limit, sure) in zip(paths, models):
            forests = read(path)
            by_search, _ = count([forest["finds"]["A"] for forest in forests], limit)
            if change == "walking":
                found.append(by_search)
                cells += [str(by_search.sum()), "-"]
                continue
            lines = read(second)
            if missing := not_looked_at(forests, lines, limit):
                sys.exit(f"{second} is not whole: {missing} finds were never looked at again")
            seeds, others = told(lines, limit, sure)
            found.append(np.array([forest["seed"] in seeds for forest in forests]))
            cells += [str(by_search.sum()), f"{len(seeds)} ({others})"]
        reported[change] = found
        apart = "{:+.0f} ({:+.0f} to {:+.0f}) %".format(*(100 * x for x in difference(*reversed(found)))) if len(found) == 2 else ""
        print(f"| {change} | {len(forests)} | " + " | ".join(cells) + f" | {apart} |")
    old, new = ({change: int(found[which].sum()) for change, found in reported.items()} for which in (0, -1))
    if len(models) == 2 and len(forests) == 100 and "laid" in reported:
        low = difference(*reversed(reported["person"]))[1]
        print()
        for part, good in zip(PARTS_VARIED, verdict_varied(old, new, low)):
            print(f"{'yes' if good else 'NO'}: {part}")
        print("The fifth part, real photos, is not in these files: vision/model_on_real.py")
    elif len(models) == 2 and len(forests) == 100 and set(PEOPLE + COMES_BACK + THINGS + ("fetched", "walking")) <= set(reported):
        # The same forests with each of them, so a forest counts once, with the mean of them.
        mean, low, high = difference(*(np.mean([reported[somebody][which] for somebody in COMES_BACK], axis=0) for which in (1, 0)))
        print(f"\n{' and '.join(COMES_BACK)}: {100 * mean:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) %")
        for part, good in zip(PARTS, verdict(old, new, low)):
            print(f"{'yes' if good else 'NO'}: {part}")
        print(f"{'yes' if together(old, new) else 'NO'}: the usual person, the stranger and persons made by others together (number 110)")


if __name__ == "__main__":
    main(*sys.argv[1:])
