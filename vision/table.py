"""Turn the finds from compare.py into results.

    python3 vision/table.py tuning.jsonl final.jsonl
    python3 vision/table.py tuning.jsonl final.jsonl --within 8

The threshold of each method is set on the first file and used on the second. It is the lowest
one that gives at most one false alarm per hectare searched. Each density and each kind of error
gets its own threshold, so the methods are always compared at the same rate of false alarms.

The rule is that a find is right within 3 m of the person. When the drone is wrong about its own
position, the same person is reported in several places, and the ones further away count as false
alarms. --within shows what is left of the result with a wider limit.
"""

import argparse
import json

import numpy as np

from compare import FIELD
from scoring import FOUND_WITHIN, count, difference, threshold_for, wilson

METHODS = ("A", "B", "C")
HECTARES = (FIELD.north[1] - FIELD.north[0]) * (FIELD.east[1] - FIELD.east[0]) / 10_000
ALLOWED_PER_HECTARE = 1.0


def read(path):
    """Lines grouped by (density, error)."""
    groups = {}
    with open(path, encoding="utf-8") as file:
        for line in map(json.loads, file):
            groups.setdefault((line["density"], line["error"]), []).append(line)
    return groups


def use(tuning, final, within=FOUND_WITHIN):
    """For each group: which forests each method solved, and its false alarms per hectare."""
    results = {}
    for key, lines in final.items():
        results[key] = {}
        for method in METHODS:
            practice = [line["finds"][method] for line in tuning[key]]
            allowed = int(ALLOWED_PER_HECTARE * HECTARES * len(practice))
            threshold = threshold_for(practice, allowed, within)
            found, false_alarms = count([line["finds"][method] for line in lines], threshold, within)
            results[key][method] = found, false_alarms.sum() / (HECTARES * len(lines))
    return results


def percent(low, high):
    return f"{100 * low:.0f}-{100 * high:.0f}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("tuning")
    parser.add_argument("final")
    parser.add_argument("--within", type=float, default=FOUND_WITHIN,
                        help="metres from the person that count as found")
    arguments = parser.parse_args()
    tuning, final = read(arguments.tuning), read(arguments.final)
    results = use(tuning, final, arguments.within)

    print("Found, with the 95 % interval, and false alarms per hectare\n")
    print("| Trees | Error | Forests | Ground hidden | A | B | C | False alarms A / B / C |")
    print("|---|---|---|---|---|---|---|---|")
    for key, lines in final.items():
        # In the simulator only the person is measured. The person lies in a random place, so the
        # mean over many forests is how much can be seen of the ground.
        hidden = 1 - np.mean([line.get("ground_visible", line["person_visible_mean"]) for line in lines])
        shares = [f"{100 * found.mean():.0f} % ({percent(*wilson(found.sum(), len(found)))})"
                  for found, _ in results[key].values()]
        alarms = " / ".join(f"{rate:.1f}" for _, rate in results[key].values())
        print(f"| {key[0]} | {key[1]} | {len(lines)} | {100 * hidden:.0f} % | "
              + " | ".join(shares) + f" | {alarms} |")

    print("\nDifference in percentage points on the same forests, with the 95 % interval\n")
    print("| Trees | Error | B - A | C - A | C - B | Only B, not C | Only C, not B |")
    print("|---|---|---|---|---|---|---|")
    for key, methods in results.items():
        a, b, c = (methods[method][0] for method in METHODS)
        cells = [f"{100 * middle:+.0f} ({100 * low:+.0f} to {100 * high:+.0f})"
                 for middle, low, high in (difference(b, a), difference(c, a), difference(c, b))]
        print(f"| {key[0]} | {key[1]} | " + " | ".join(cells)
              + f" | {(b & ~c).sum()} | {(c & ~b).sum()} |")

    in_forest = [(line, [results[key][method][0][i] for method in METHODS])
                 for key, lines in final.items() if key[0] > 0 and key[1] == "none"
                 for i, line in enumerate(lines) if line["person_visible_best"] is not None]
    if not in_forest:
        return
    print("\nBy how much of the person the best picture shows, all densities above 0 together\n")
    print("| Best view | Forests | A | B | C |\n|---|---|---|---|---|")
    for low, high in ((0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.01)):
        rows = [found for line, found in in_forest if low <= line["person_visible_best"] < high]
        if rows:
            print(f"| {percent(low, min(high, 1))} % | {len(rows)} | "
                  + " | ".join(f"{100 * share:.0f} %" for share in np.mean(rows, axis=0)) + " |")

    print("\nBy the colour of the jacket, all densities above 0 together\n")
    print("| Jacket | Forests | A | B | C |\n|---|---|---|---|---|")
    for clothes in sorted({line["clothes"] for line, _ in in_forest}):
        rows = [found for line, found in in_forest if line["clothes"] == clothes]
        print(f"| {clothes} | {len(rows)} | "
              + " | ".join(f"{100 * share:.0f} %" for share in np.mean(rows, axis=0)) + " |")


if __name__ == "__main__":
    main()
