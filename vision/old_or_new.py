"""Two trained models on the same forests, with a person or with a thing in them: may the new one take over?

python3 vision/old_or_new.py OLD-TUNING NEW-TUNING FOLDER ...

The tuning files are from compare_model.py and set the thresholds, and each FOLDER is from unfamiliar.py. The rules were
written before the new model was trained: DECISIONS.md number 79, and numbers 95 and 100 if there are people who do
not lie down. The last part of 79 and 95 is about real photographs, and those numbers are from model_on_real.py.
"""

import sys
from functools import partial
from pathlib import Path

import numpy as np

from scoring import difference
from table import read, use
from unfamiliar import CHANGES, DENSITY

PEOPLE = "usual", "person"
NEVER_SEEN = "sacks", "chair", "tent"  # by any of the models while they were trained
FEWER = 3  # persons in 100 forests that the new one may lose
UPRIGHT = "standing", "sitting", "walking"
THINGS = "rucksack", "tarpaulin", *NEVER_SEEN
MORE = 15  # times in 500 forests that the new one may take a thing for a person when the old one does not


def verdict(old, new):
    """In how many of 100 forests each was reported. One answer for each part of the rule."""
    return [
        *(new[somebody] >= old[somebody] - FEWER for somebody in PEOPLE),
        sum(new[thing] for thing in NEVER_SEEN) <= sum(old[thing] for thing in NEVER_SEEN) / 2,
    ]


def verdict_upright(old, new, low):
    """The same for numbers 95 and 100. low is the lower end of the interval for how many more of those who do not lie down it finds."""
    return [
        low > 0,
        *(new[somebody] >= old[somebody] - FEWER for somebody in PEOPLE),
        sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE,
        new["fetched"] >= old["fetched"] - FEWER,
    ]


def main(old, new, *folders):
    names, key = [Path(path).stem for path in (old, new)], (DENSITY, "none")
    tuning, reported, upright = (
        {name: read(path) for name, path in zip(names, (old, new))},
        {name: {} for name in names},
        [],
    )
    print(
        f"Reported as a person, and other false alarms per hectare. Method A.\n\n| In the forest | {names[0]} | {names[1]} | Difference |\n|---|---|---|---|"
    )
    for change, folder in [
        (change, Path(folder))
        for change in CHANGES
        for folder in folders
        if (Path(folder) / f"{change}-{names[1]}.jsonl").exists()
    ]:
        found, alarms = zip(*(use(tuning[name], read(folder / f"{change}-{name}.jsonl"))[key]["A"] for name in names))
        for name, one in zip(names, found):
            reported[name][change] = round(100 * one.mean(), 6)  # 100 * 0.29 is a little less than 29
        print(
            f"| {change} | "
            + " | ".join(f"{100 * one.mean():.0f} %, {some:.1f}" for one, some in zip(found, alarms))
            + " | {:+.0f} ({:+.0f} to {:+.0f}) |".format(*(100 * x for x in difference(*reversed(found))))
        )
        if change in UPRIGHT:
            upright.append(found)
    parts = ["the usual person", "the stranger", "the things that none of them had seen"]
    good_at = verdict
    if upright:  # the three are in the same forests, so a forest counts once, with the mean of them
        mean, low, high = difference(*(np.mean([found[which] for found in upright], axis=0) for which in (1, 0)))
        print(f"| {', '.join(UPRIGHT)} | | | {100 * mean:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) |")
        parts, good_at = (
            ["those who do not lie down", "the usual person", "the stranger", "the things", "persons made by others"],
            partial(verdict_upright, low=low),
        )
    for part, good in zip(parts, good_at(*reported.values())):
        print(f"{'yes' if good else 'NO'}: {part}")


if __name__ == "__main__":
    main(*sys.argv[1:])
