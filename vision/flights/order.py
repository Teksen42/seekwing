"""Calculates how soon the drone is back at the person if it visits the nearest find first, or the highest-scoring one.

    python3 -m vision.flights.order docs/results/second-look/finds.jsonl docs/results/second-look/finds-things.jsonl

A flight tries only one order, so both are calculated from the positions of the finds. The time per find is fitted to
the flights in the first file, so they must have flown to the nearest find first. The flights in the two files above
did, and those in finds-varied.jsonl flew to the highest score first. chance.py --out writes the files.
"""

import argparse
from collections.abc import Callable
from itertools import groupby
from math import hypot
from pathlib import Path
from typing import Any

import numpy as np

from vision.drone.geometry import Place
from vision.drone.second_look import AROUND
from vision.flights.measure import read_lines
from vision.flights.missions import SPACING
from vision.flights.tracks import parallel_tracks
from vision.simulator.worlds import FIELD

END = parallel_tracks(FIELD, FIELD, SPACING)[-1]  # where the search is over, (0, 198)


def metres_between(a: Place, b: Place) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


def corners_in_order(at: Place, find: dict[str, Any]) -> list[Place]:
    """The four corners around a find in the order that flight/route.cpp flies them, from the nearest one."""
    north, east = find["north"], find["east"]
    square = [
        (north - AROUND, east - AROUND),
        (north - AROUND, east + AROUND),
        (north + AROUND, east + AROUND),
        (north + AROUND, east - AROUND),
    ]
    first = min(range(4), key=lambda i: metres_between(at, square[i]))
    return square[first:] + square[:first]


def nearest(at: Place, left: list[int], finds: list[dict[str, Any]]) -> int:
    return min(left, key=lambda i: metres_between(at, (finds[i]["north"], finds[i]["east"])))


def surest(at: Place, left: list[int], finds: list[dict[str, Any]]) -> int:
    return max(left, key=lambda i: finds[i]["score"])


def legs(
    finds: list[dict[str, Any]], choose: Callable[[Place, list[int], list[dict[str, Any]]], int]
) -> tuple[list[int], list[float], float]:
    """The order in which the finds are visited, the metres flown to each of them, and the metres home from the last."""
    at, left, order, metres = END, list(range(len(finds))), [], []
    while left:
        i = choose(at, left, finds)
        square = corners_in_order(at, finds[i])
        metres.append(metres_between(at, square[0]))
        order.append(i)
        left.remove(i)
        at = square[-1]
    return order, metres, metres_between(at, (0, 0))


def flights_in(file: Path) -> list[list[dict[str, Any]]]:
    return [list(finds) for _, finds in groupby(read_lines(file), key=lambda find: find["seed"])]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path)
    files = {file: flights_in(file) for file in parser.parse_args().files}

    metres, seconds = [], []
    for finds in next(iter(files.values())):
        order, flown, _ = legs(finds, nearest)
        answered = [finds[i]["answered_s"] for i in order]
        metres += flown[1:]
        seconds += np.diff(answered).tolist()
    per_metre, a_find = np.polyfit(metres, seconds, 1)
    off = np.std(np.polyval((per_metre, a_find), metres) - seconds)
    print(
        f"One more find takes {a_find:.1f} s and {per_metre:.3f} s for each metre to it, "
        f"give or take {off:.1f} s ({len(metres)} finds)."
    )

    for file, flights in files.items():
        same = [
            sum(
                legs(finds, choose)[0] == sorted(range(len(finds)), key=lambda i: finds[i]["answered_s"])
                for finds in flights
            )
            for choose in (nearest, surest)
        ]
        flown = np.mean([find["answered_s"] for finds in flights for find in finds if find["person"]])
        print(
            f"\n{file.name}: {len(flights)} flights, {sum(map(len, flights))} finds. "
            f"{same[0]} of them flew to the nearest first, all the way, and {same[1]} to the surest. "
            f"They answered at the person after {flown:.0f} s on average.\n"
        )
        print(
            "| First to | The person is looked at first "
            "| Seconds until the answer at the person: mean, median, longest "
            "| The whole second look and home: mean, longest |\n|---|---|---|---|"
        )
        for name, choose in (("the nearest", nearest), ("the surest", surest)):
            place, wait, whole = [], [], []
            for finds in flights:
                order, flown, home = legs(finds, choose)
                after = np.cumsum([a_find + per_metre * leg for leg in flown])
                place += [i for i, find in enumerate(order) if finds[find]["person"]]
                wait += [after[i] for i, find in enumerate(order) if finds[find]["person"]]
                whole.append(after[-1] + per_metre * home)
            print(
                f"| {name} | {place.count(0)} of {len(place)} "
                f"| {np.mean(wait):.0f}, {np.median(wait):.0f}, {max(wait):.0f} "
                f"| {np.mean(whole):.0f}, {max(whole):.0f} |"
            )


if __name__ == "__main__":
    main()
