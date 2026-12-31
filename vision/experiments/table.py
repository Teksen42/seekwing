"""Turns the finds from compare.py, compare_simulator.py and compare_model.py into tables.

    python3 -m vision.experiments.table tuning.jsonl final.jsonl
    python3 -m vision.experiments.table tuning.jsonl final.jsonl --within 8
    python3 -m vision.experiments.table tuning.jsonl final.jsonl --leave-out bush

The threshold of each method is set on the first file and used on the second. It is the lowest one that gives at most
one false alarm per hectare searched. Each density and each kind of error has its own threshold, so the methods are
always compared at the same rate of false alarms.

A find is right if it is within 3 m of the person. When the drone's own position is wrong, the same person is reported
in several places, and the ones further away count as false alarms. --within shows how the result changes with a wider
limit.

--leave-out drops every find at one kind of thing, as if someone had looked at the picture and rejected it. That shows
how much of the result depends on the things that were put in the simulated forest.
"""

import argparse
import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from vision.experiments.compare import FIELD
from vision.flights.scoring import (
    FOUND_WITHIN,
    Finds,
    count,
    difference,
    difference_with_new_thresholds,
    threshold_for,
    wilson,
)

METHODS = ("A", "B", "C")
HECTARES = (FIELD.north[1] - FIELD.north[0]) * (FIELD.east[1] - FIELD.east[0]) / 10_000
ALLOWED_PER_HECTARE = 1.0
MAIN = (300, 400)  # trees per hectare. The mean of these two decides which method the drone uses.

Groups = dict[tuple[int, str], list[dict[str, Any]]]  # the lines for each density and kind of error


def without(kind: str, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The same lines without the finds at this kind of thing. The kind is the last part of a find."""
    return [
        line
        | {"finds": {method: [find for find in finds if find[-1] != kind] for method, finds in line["finds"].items()}}
        for line in lines
    ]


def read(path: str | Path, leave_out: str | None = None) -> Groups:
    """The lines of a file, grouped by (density, error)."""
    with open(path, encoding="utf-8") as file:
        lines = [json.loads(line) for line in file]
    groups: Groups = {}
    for line in without(leave_out, lines) if leave_out else lines:
        groups.setdefault((line["density"], line["error"]), []).append(line)
    return groups


def allowed_in(forests: Sequence[Any]) -> int:
    """How many false alarms a method may give in all these forests together."""
    return int(ALLOWED_PER_HECTARE * HECTARES * len(forests))


def main_comparison(tuning: Groups, final: Groups, within: float) -> None:
    """Prints the mean over the densities in MAIN. The interval includes the uncertainty of the thresholds."""

    def of(groups: Groups, method: str) -> list[list[Finds]]:
        return [
            [line["finds"][method] for line in sorted(groups[density, "none"], key=lambda line: line["seed"])]
            for density in MAIN
        ]

    allowed = allowed_in(tuning[MAIN[0], "none"])
    print(
        f"\nThe main comparison: the mean of {MAIN[0]} and {MAIN[1]} trees per hectare, in percentage points. "
        "The thresholds are set again in every draw.\n"
    )
    print("| B - A | C - A | C - B |\n|---|---|---|")
    print(
        "| "
        + " | ".join(
            "{:+.0f} ({:+.0f} to {:+.0f})".format(
                *(
                    100 * x
                    for x in difference_with_new_thresholds(
                        [of(tuning, first), of(tuning, second)],
                        [of(final, first), of(final, second)],
                        allowed,
                        within=within,
                    )
                )
            )
            for first, second in (("B", "A"), ("C", "A"), ("C", "B"))
        )
        + " |"
    )


def thresholds(lines: list[dict[str, Any]], within: float) -> dict[str, float]:
    """The threshold of each method, set on these practice forests."""
    forests = {method: [line["finds"][method] for line in lines] for method in METHODS}
    return {method: threshold_for(finds, allowed_in(finds), within) for method, finds in forests.items()}


def false_alarms_by_kind(lines: list[dict[str, Any]], method: str, threshold: float, within: float) -> dict[str, int]:
    """The number of false alarms at each kind of thing on the ground. "" is where there is nothing."""
    return dict(
        Counter(
            kind
            for line in lines
            for score, metres, *_, kind in line["finds"][method]
            if score > threshold and metres > within
        )
    )


def use(
    tuning: Groups, final: Groups, within: float = FOUND_WITHIN
) -> dict[tuple[int, str], dict[str, tuple[np.ndarray, float]]]:
    """For each group and method: in which forests the person was found, and the false alarms per hectare."""
    results: dict[tuple[int, str], dict[str, tuple[np.ndarray, float]]] = {}
    for key, lines in final.items():
        results[key] = {}
        for method, threshold in thresholds(tuning[key], within).items():
            found, false_alarms = count([line["finds"][method] for line in lines], threshold, within)
            results[key][method] = found, false_alarms.sum() / (HECTARES * len(lines))
    return results


def percent(low: float, high: float) -> str:
    return f"{100 * low:.0f}-{100 * high:.0f}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("tuning")
    parser.add_argument("final")
    parser.add_argument("--within", type=float, default=FOUND_WITHIN, help="metres from the person that count as found")
    parser.add_argument("--leave-out", choices=("bush", "stone", "log"))
    arguments = parser.parse_args()
    tuning, final = (read(path, arguments.leave_out) for path in (arguments.tuning, arguments.final))
    results = use(tuning, final, arguments.within)

    print("Found, with the 95 % interval, and false alarms per hectare\n")
    print("| Trees | Error | Forests | Ground hidden | A | B | C | False alarms A / B / C |")
    print("|---|---|---|---|---|---|---|---|")
    for key, lines in final.items():
        # In the simulator only the visible share of the person is measured. The person lies in a random place, so the
        # mean over many forests is also the visible share of the ground.
        visible: list[Any] = [line.get("ground_visible", line["person_visible_mean"]) for line in lines]
        hidden = "-" if None in visible else f"{100 - 100 * np.mean(visible):.0f} %"
        shares = [
            f"{100 * found.mean():.0f} % ({percent(*wilson(found.sum(), len(found)))})"
            for found, _ in results[key].values()
        ]
        alarms = " / ".join(f"{rate:.1f}" for _, rate in results[key].values())
        print(f"| {key[0]} | {key[1]} | {len(lines)} | {hidden} | " + " | ".join(shares) + f" | {alarms} |")

    print("\nDifference in percentage points on the same forests, with the 95 % interval\n")
    print("| Trees | Error | B - A | C - A | C - B | Only B, not C | Only C, not B |")
    print("|---|---|---|---|---|---|---|")
    for key, methods in results.items():
        a, b, c = (methods[method][0] for method in METHODS)
        cells = [
            f"{100 * middle:+.0f} ({100 * low:+.0f} to {100 * high:+.0f})"
            for middle, low, high in (difference(b, a), difference(c, a), difference(c, b))
        ]
        print(f"| {key[0]} | {key[1]} | " + " | ".join(cells) + f" | {(b & ~c).sum()} | {(c & ~b).sum()} |")

    if all((density, "none") in groups for density in MAIN for groups in (tuning, final)):
        main_comparison(tuning, final, arguments.within)

    if all(
        len(find) == 5
        for lines in final.values()
        for line in lines
        for finds in line["finds"].values()
        for find in finds
    ):
        print("\nThe threshold of each method, and what its false alarms were\n")
        print(
            "| Trees | Error | Method | Threshold | Bush | Stone | Log | Nothing there |\n"
            "|---|---|---|---|---|---|---|---|"
        )
        for key, lines in final.items():
            for method, threshold in thresholds(tuning[key], arguments.within).items():
                kinds = false_alarms_by_kind(lines, method, threshold, arguments.within)
                print(
                    f"| {key[0]} | {key[1]} | {method} | {threshold:.4g} | "
                    + " | ".join(str(kinds.get(kind, 0)) for kind in ("bush", "stone", "log", ""))
                    + " |"
                )

    in_forest = [
        (line, [results[key][method][0][i] for method in METHODS])
        for key, lines in final.items()
        if key[0] > 0 and key[1] == "none"
        for i, line in enumerate(lines)
        if line["person_visible_best"] is not None
    ]
    if not in_forest:
        return
    for name, field in (
        ("the best picture shows", "person_visible_best"),
        ("the pictures show on average", "person_visible_mean"),
    ):
        print(f"\nBy how much of the person {name}, all densities above 0 together\n")
        print("| Visible | Forests | A | B | C |\n|---|---|---|---|---|")
        for low, high in ((0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.01)):
            rows = [found for line, found in in_forest if low <= line[field] < high]
            if rows:
                print(
                    f"| {percent(low, min(high, 1))} % | {len(rows)} | "
                    + " | ".join(f"{100 * share:.0f} %" for share in np.mean(rows, axis=0))
                    + " |"
                )

    print("\nBy the colour of the jacket, all densities above 0 together\n")
    print("| Jacket | Persons | Forests | A | B | C |\n|---|---|---|---|---|---|")
    for clothes in sorted({line["clothes"] for line, _ in in_forest}):
        rows = [found for line, found in in_forest if line["clothes"] == clothes]
        # A seed gives the same person at each density.
        persons = len({line["seed"] for line, _ in in_forest if line["clothes"] == clothes})
        print(
            f"| {clothes} | {persons} | {len(rows)} | "
            + " | ".join(f"{100 * share:.0f} %" for share in np.mean(rows, axis=0))
            + " |"
        )


if __name__ == "__main__":
    main()
