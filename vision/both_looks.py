"""What is left after the search and the second look together? That is what the drone tells people.

    python3 vision/both_looks.py SEARCH AGAIN trained-things:0.5229:0.1 trained-upright:0.4661:0.1

SEARCH is a folder from unfamiliar.py and AGAIN one with the finds of the same forests from closer.py, both with files
called CHANGE-MODEL.jsonl. After each model stand its limit in the search and its limit in the second look. Someone
who walks is gone when the drone comes back, so for them only the search counts, and walkers.py does the rest.
"""

import json
import sys
from pathlib import Path

import numpy as np

from scoring import FOUND_WITHIN, count, difference
from unfamiliar import CHANGES


def told(lines, limit, sure):
    """The seeds where the person, or the thing in their place, was reported after both looks, and how many other finds were."""
    left = [line for line in lines if line["find"][0] > limit
            and np.mean([one[0] for i, one in enumerate(line["again"]["25"]) if i != 4]) > sure]  # the drone flies around it and not over it
    return {line["seed"] for line in left if line["find"][1] <= FOUND_WITHIN}, sum(line["find"][1] > FOUND_WITHIN for line in left)


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def main(search, again, *models):
    models = [(name, float(limit), float(sure)) for name, limit, sure in (model.split(":") for model in models)]
    print("Out of how many forests it was reported in: after the search, and after the second look too (other finds that were left).\n")
    print("| In the forest | Forests | " + " | ".join(f"{name}, search | both" for name, *_ in models) + " | Difference, both |\n|" + "---|" * (3 + 2 * len(models)))
    for change in CHANGES:
        paths = [(Path(search) / f"{change}-{name}.jsonl", Path(again) / f"{change}-{name}.jsonl") for name, *_ in models]
        if not all(path.exists() and (change == "walking" or second.exists()) for path, second in paths):
            continue
        cells, found = [], []
        for (path, second), (_, limit, sure) in zip(paths, models):
            forests = read(path)
            by_search, _ = count([forest["finds"]["A"] for forest in forests], limit)
            if change == "walking":
                found.append(by_search)
                cells += [str(by_search.sum()), "-"]
                continue
            seeds, others = told(read(second), limit, sure)
            found.append(np.array([forest["seed"] in seeds for forest in forests]))
            cells += [str(by_search.sum()), f"{len(seeds)} ({others})"]
        apart = "{:+.0f} ({:+.0f} to {:+.0f}) %".format(*(100 * x for x in difference(*reversed(found)))) if len(found) == 2 else ""
        print(f"| {change} | {len(forests)} | " + " | ".join(cells) + f" | {apart} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
