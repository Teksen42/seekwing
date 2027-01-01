"""Decides whether a new trained model replaces the old one, from results on the same forests.

    python3 -m vision.experiments.old_or_new OLD-TUNING NEW-TUNING FOLDER ...

The tuning files are from compare_model.py and set the thresholds. Each FOLDER is from unfamiliar.py. The rules were
fixed before the new model was trained: docs/decision-log.md number 79, and numbers 95 and 100 if some of the people do not
lie down. The last part of 79 and 95 is about real photographs and is measured by model_on_real.py.
"""

import sys
from functools import partial
from pathlib import Path

import numpy as np

from vision.experiments.table import read, use
from vision.experiments.unfamiliar import CHANGES, DENSITY
from vision.flights.scoring import difference

PEOPLE = "usual", "person"
NEVER_SEEN = "sacks", "chair", "tent"  # not in the training pictures of any model
FEWER = 3  # fewer people that the new model may find, in 100 forests
UPRIGHT = "standing", "sitting", "walking"
THINGS = "rucksack", "tarpaulin", *NEVER_SEEN
MORE = 15  # more things that the new model may take for a person, in 500 forests


def verdict(old: dict[str, float], new: dict[str, float]) -> list[bool]:
    """The answer to each part of number 79. old and new have the number of forests out of 100 in which each was
    reported."""
    return [
        *(new[somebody] >= old[somebody] - FEWER for somebody in PEOPLE),
        sum(new[thing] for thing in NEVER_SEEN) <= sum(old[thing] for thing in NEVER_SEEN) / 2,
    ]


def verdict_upright(old: dict[str, float], new: dict[str, float], low: float) -> list[bool]:
    """The same for numbers 95 and 100. low is the lower end of the interval for how many more of the people in UPRIGHT
    the new model finds."""
    return [
        low > 0,
        *(new[somebody] >= old[somebody] - FEWER for somebody in PEOPLE),
        sum(new[thing] for thing in THINGS) <= sum(old[thing] for thing in THINGS) + MORE,
        new["fetched"] >= old["fetched"] - FEWER,
    ]


def main(old: str, new: str, *folders: str) -> None:
    names, key = [Path(path).stem for path in (old, new)], (DENSITY, "none")
    tuning = {name: read(path) for name, path in zip(names, (old, new))}
    reported: dict[str, dict[str, float]]
    reported, upright = {name: {} for name in names}, []
    print(
        "Reported as a person, and other false alarms per hectare. Method A.\n\n"
        f"| In the forest | {names[0]} | {names[1]} | Difference |\n|---|---|---|---|"
    )
    for change, folder in [
        (change, Path(folder))
        for change in CHANGES
        for folder in folders
        if (Path(folder) / f"{change}-{names[1]}.jsonl").exists()
    ]:
        found, alarms = zip(*(use(tuning[name], read(folder / f"{change}-{name}.jsonl"))[key]["A"] for name in names))
        for name, one in zip(names, found):
            reported[name][change] = round(100 * one.mean(), 6)  # rounded, because 100 * 0.29 is 28.999...
        print(
            f"| {change} | "
            + " | ".join(f"{100 * one.mean():.0f} %, {some:.1f}" for one, some in zip(found, alarms))
            + " | {:+.0f} ({:+.0f} to {:+.0f}) |".format(*(100 * x for x in difference(*reversed(found))))
        )
        if change in UPRIGHT:
            upright.append(found)
    parts = ["the usual person", "the stranger", "the things that none of them had seen"]
    good_at = verdict
    if upright:  # all three are in the same forests, so each forest counts once, with their mean
        mean, low, high = difference(
            *(np.mean([found[which] for found in upright], axis=0) for which in (1, 0))  # type: ignore[arg-type]
        )
        print(f"| {', '.join(UPRIGHT)} | | | {100 * mean:+.1f} ({100 * low:+.1f} to {100 * high:+.1f}) |")
        parts, good_at = (
            ["those who do not lie down", "the usual person", "the stranger", "the things", "persons made by others"],
            partial(verdict_upright, low=low),
        )
    for part, good in zip(parts, good_at(*reported.values())):
        print(f"{'yes' if good else 'NO'}: {part}")


if __name__ == "__main__":
    main(*sys.argv[1:])
