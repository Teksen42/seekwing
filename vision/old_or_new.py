"""Two trained models on the same forests, with a person or with a thing in them: may the new one take over?

python3 vision/old_or_new.py OLD-TUNING NEW-TUNING FOLDER

The tuning files are from compare_model.py and set the thresholds, and FOLDER is from unfamiliar.py. The rule was
written before the new model was trained: DECISIONS.md number 79. Its third part is about real photographs,
and those numbers are from model_on_real.py.
"""

import sys
from pathlib import Path

from scoring import difference
from table import read, use
from unfamiliar import CHANGES, DENSITY

PEOPLE = "usual", "person"
NEVER_SEEN = "sacks", "chair", "tent"  # by any of the models while they were trained
FEWER = 3  # persons in 100 forests that the new one may lose


def verdict(old, new):
    """In how many of 100 forests each was reported. One answer for each part of the rule."""
    return [*(new[somebody] >= old[somebody] - FEWER for somebody in PEOPLE),
            sum(new[thing] for thing in NEVER_SEEN) <= sum(old[thing] for thing in NEVER_SEEN) / 2]


def main(old, new, folder):
    names, key = [Path(path).stem for path in (old, new)], (DENSITY, "none")
    tuning, reported = {name: read(path) for name, path in zip(names, (old, new))}, {name: {} for name in names}
    print(f"Reported as a person, and other false alarms per hectare. Method A.\n\n| In the forest | {names[0]} | {names[1]} | Difference |\n|---|---|---|---|")
    for change in [change for change in CHANGES if (Path(folder) / f"{change}-{names[1]}.jsonl").exists()]:
        found, alarms = zip(*(use(tuning[name], read(Path(folder) / f"{change}-{name}.jsonl"))[key]["A"] for name in names))
        for name, one in zip(names, found):
            reported[name][change] = 100 * one.mean()
        print(f"| {change} | " + " | ".join(f"{100 * one.mean():.0f} %, {some:.1f}" for one, some in zip(found, alarms))
              + " | {:+.0f} ({:+.0f} to {:+.0f}) |".format(*(100 * x for x in difference(*reversed(found)))))
    for part, good in zip(("the usual person", "the stranger", "the things that none of them had seen"), verdict(*reported.values())):
        print(f"{'yes' if good else 'NO'}: {part}")


if __name__ == "__main__":
    main(*sys.argv[1:])
