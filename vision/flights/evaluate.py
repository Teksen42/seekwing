"""Flies the same search over many seeds and counts what was found.

scripts/evaluate --world field --seeds 0-19 --at-once 2
scripts/evaluate --world forest --density 300 --seeds 2000-2029 --problem wind
python3 -m vision.flights.evaluate --read docs/results/flights/open-field.jsonl     (only counts, one row for each file)
"""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from typing import Any

import numpy as np

from vision import PROJECT
from vision.files import RUNS
from vision.flights.measure import Result
from vision.flights.run import LEFT
from vision.flights.scoring import wilson

NAMES = {"rucksack": "a rucksack", "sacks": "rubbish sacks", "chair": "a folding chair", "tent": "a tent"}
TRIES = 3  # per seed. Only a flight that was disturbed by a busy computer is flown again.


def seeds_in(text: str) -> list[int]:
    """0-3,7 is 0, 1, 2, 3 and 7."""
    parts = [part.split("-") for part in text.split(",")]
    return [seed for part in parts for seed in range(int(part[0]), int(part[-1]) + 1)]


def finds_of(flight: Result) -> dict[str, Any]:
    """The finds of a flight, or an empty result if it failed."""
    persons = flight.get("config", {}).get("persons", 1)
    return flight.get("finds") or {
        "persons": persons,
        "found": 0,
        "metres_wrong": [None] * persons,
        "false_alarms": 0,
        "jackets": ["?"] * persons,
        "found_after_s": [None] * persons,
    }


def fly(seed: int, world: str, words: list[str], numbers: Queue[int]) -> list[Result]:
    """Flies one seed with a free PX4 instance number, and returns every try: its result and its configuration.

    words are the extra arguments for run.py.
    """
    number, flown = numbers.get(), []
    run = [sys.executable, "-m", "vision.flights.run", "--world", world, "--mission", "search"]
    run += ["--seed", str(seed), "--number", str(number), *words]
    try:
        for tries in range(1, TRIES + 1):
            before = set(RUNS.glob(f"*-{world}-search-{seed}"))
            done = subprocess.run(run, capture_output=True, text=True, cwd=PROJECT)
            new = set(RUNS.glob(f"*-{world}-search-{seed}")) - before
            if not new:  # without this, an old folder could be taken for this flight
                raise RuntimeError(f"Seed {seed} was never flown: {done.stderr[-500:]}")
            (folder,) = new
            path = folder / "result.json"
            result = (
                json.loads(path.read_text())
                if path.exists()
                else {
                    "passed": False,
                    "landed": False,
                    "disturbed": False,
                    "wrong": [f"no result: {done.stderr[-500:]}"],
                }
            )
            print(
                f"seed {seed}: {'ok' if result['passed'] else 'NOT PASSED ' + str(result.get('wrong'))}, "
                f"finds {result.get('finds')}",
                flush=True,
            )
            flown.append(
                {
                    "seed": seed,
                    "tries": tries,
                    "folder": folder.name,
                    "config": json.loads((folder / "config.json").read_text()),
                }
                | result
            )
            if not result.get("disturbed"):
                break
        return flown
    finally:
        numbers.put(number)


def summary(results: list[Result]) -> dict[str, Any]:
    """The combined numbers of several flights. In a flight that failed, the person counts as not found."""
    finds = [finds_of(result) for result in results]
    persons, found = sum(f["persons"] for f in finds), sum(f["found"] for f in finds)
    metres = [m for f in finds for m in f["metres_wrong"] if m is not None]
    seconds = [s for f in finds for s in f["found_after_s"] if s is not None]
    low, high = wilson(found, persons)
    return {
        "flights": len(results),
        "passed": sum(result["passed"] for result in results),
        "landed": sum(result.get("landed", False) for result in results),
        "found": f"{found} of {persons} ({100 * low:.0f}-{100 * high:.0f} %)",
        "median_metres_wrong": round(float(np.median(metres)), 2) if metres else None,
        "largest_metres_wrong": max(metres, default=None),
        "median_seconds_to_find": float(np.median(seconds)) if seconds else None,
        "false_alarms": sum(f["false_alarms"] for f in finds),
        "most_false_alarms_in_a_flight": max((f["false_alarms"] for f in finds), default=0),
        "jackets_not_found": sorted(
            jacket for f in finds for jacket, m in zip(f["jackets"], f["metres_wrong"]) if m is None
        ),
    }


def counted(flights: list[Result]) -> tuple[list[Result], list[int]]:
    """The flights that count, in the order of their seeds, and the seeds that have none. A disturbed flight says
    nothing about the search, so for each seed the first flight that was not disturbed counts."""
    good: dict[int, Result] = {}
    for flight in flights:
        if not flight.get("disturbed"):
            good.setdefault(flight["seed"], flight)
    return [good[seed] for seed in sorted(good)], sorted({flight["seed"] for flight in flights} - set(good))


def before_second_look(flights: list[Result]) -> list[Result]:
    """The same flights with the finds from when the search was over. They are not quite the same as flights without a
    second look, which go on searching on the way home."""
    return [
        flight | {"finds": flight["second_look"]["finds_before"]} if "second_look" in flight else flight
        for flight in flights
    ]


def second_look(flights: list[Result]) -> dict[str, Any]:
    """What the second look changed, over all the flights that had one."""
    flights = [flight for flight in flights if "second_look" in flight]
    looks = [flight["second_look"] for flight in flights]
    return {
        "asked": sum(look["asked"] for look in looks),
        "answers": sum(look["answers"] for look in looks),
        "walked": sum(look.get("walked", 0) for look in looks),
        "persons_lost": [
            flight["seed"]
            for look, flight in zip(looks, flights)
            if finds_of(flight)["found"] < look["finds_before"]["found"]
        ],
        # A crashed flight has no finds left, which must not count in favour of the second look.
        "alarms_gone": sum(
            look["finds_before"]["false_alarms"] - flight["finds"]["false_alarms"]
            for look, flight in zip(looks, flights)
            if "finds" in flight
        ),
        "seconds_in_air": float(np.median([flight["seconds_in_air"] for flight in flights])),
    }


def second_search(flights: list[Result]) -> dict[str, Any]:
    """What the flights that searched once more reported. A drone only does so when nobody has been found, so all of it
    comes from the second search."""
    finds = [finds_of(flight) for flight in flights if flight.get("searched_again")]
    return {"flights": len(finds)} | {key: sum(one[key] for one in finds) for key in ("found", "false_alarms")}


def left_behind(flights: list[Result]) -> dict[str, tuple[int, ...]]:
    """For each kind of thing left in the forest: how many flights could have taken it for a person, and how many did,
    first in the search and then after the second look. "nothing" has the number of finds at neither a person nor a
    thing. A flight that never landed is left out, because it is unknown which finds it would have kept."""
    flights = [flight for flight in flights if flight.get("config", {}).get("left") and "finds" in flight]
    versions = [[flight["finds"] for flight in some] for some in (before_second_look(flights), flights)]
    return (
        {
            thing.__name__: (
                len(flights),
                *(sum(thing.__name__ in finds["taken"] for finds in some) for some in versions),
            )
            for thing in LEFT
        }
        | {"nothing": (len(flights), *(sum(finds["at_nothing"] for finds in some) for some in versions))}
        if flights
        else {}
    )


def bags_of(flights: list[Result]) -> dict[str, int]:
    """How many rucksacks lay in the forests, how many of them were reported as a bag, and how many other places were
    too."""
    each = [flight.get("second_look", {}).get("bags", {}) for flight in flights]
    return {key: sum(one.get(key, 0) for one in each) for key in ("lay", "found", "elsewhere")}


def forest_by_forest(rows: dict[str, list[Result]]) -> list[tuple[int, str, list[str]]]:
    """For each seed that is in more than one row: the jacket, and "found/people" in each row. rows maps a name to its
    flights."""
    by_seed = [{flight["seed"]: finds_of(flight) for flight in flights} for flights in rows.values()]
    shared = [seed for seed in sorted(set().union(*by_seed)) if sum(seed in row for row in by_seed) > 1]
    return [
        (
            seed,
            next(row[seed]["jackets"][0] for row in by_seed if seed in row),
            [f"{row[seed]['found']}/{row[seed]['persons']}" if seed in row else "" for row in by_seed],
        )
        for seed in shared
    ]


def walked_or_not(flights: list[Result]) -> str:
    """The end of the sentence about finds that were kept because of movement."""
    if flights[0]["config"].get("who") != "walking":
        return ", but nobody walked."
    each = [len(some) for flight in flights for some in finds_of(flight).get("finds_of_each", []) if some]
    if not each:
        return ", but nobody was found."
    return f". The same person was found {sum(each) / len(each):.1f} times on average."


def with_digits(value: float | None, digits: int) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def print_rows(name: str, flights: list[Result]) -> None:
    """The row for a file of flights. Flights with a second look have two: before it and after."""
    versions = {name: flights}
    if any("second_look" in flight for flight in flights):
        versions = {
            f"{name}, finds from the search": before_second_look(flights),
            f"{name}, after the second look": flights,
        }
    for version, some in versions.items():
        got = summary(some)
        print(
            f"| {version} | {got['flights']} | {got['landed']} | {got['found']} "
            f"| {with_digits(got['median_metres_wrong'], 2)} m | {with_digits(got['largest_metres_wrong'], 2)} m "
            f"| {with_digits(got['false_alarms'] / got['flights'], 2)} "
            f"| {with_digits(got['median_seconds_to_find'], 0)} s |"
        )


def print_second_look(name: str, flights: list[Result]) -> None:
    if not any("second_look" in flight for flight in flights):
        return
    got = second_look(flights)
    print(
        f"{name}: {got['answers']} of {got['asked']} finds were seen again, "
        f"and {got['alarms_gone']} false alarms were turned down. "
        f"Persons lost by it: {', '.join(f'seed {seed}' for seed in got['persons_lost']) or 'none'}. "
        f"The flights took {got['seconds_in_air']:.0f} s (median)."
        + (
            f" {got['walked']} finds were kept because somebody seemed to walk there{walked_or_not(flights)}"
            if got["walked"]
            else ""
        )
    )


def print_second_search(name: str, flights: list[Result]) -> None:
    got = second_search(flights)
    if got["flights"]:
        print(
            f"{name}: {got['flights']} flights had found nobody and searched once more. "
            f"That gave {got['found']} people and {got['false_alarms']} false alarms."
        )


def print_left_behind(name: str, flights: list[Result]) -> None:
    for kind, (lay, before, after) in left_behind(flights).items():
        if kind == "nothing":
            print(
                f"{name}: {before} other false alarms in the {lay} forests after the search "
                f"and {after} after the second look."
            )
        else:
            print(
                f"{name}: {NAMES[kind]} lay in {lay} forests and was taken for a person in {before} by the search "
                f"and in {after} after the second look."
            )


def print_bags(name: str, flights: list[Result]) -> None:
    lay, found, elsewhere = bags_of(flights).values()
    if lay or found or elsewhere:
        print(
            f"{name}: {lay} rucksacks lay in the forests, {found} were reported as a bag, "
            f"and {elsewhere} other places were reported as a bag too."
        )


def print_heights(name: str, flights: list[Result]) -> None:
    """How high the drone was during the second look, where the trees were measured."""
    looks = [flight["second_look"] for flight in flights if "over_the_trees_m" in flight.get("second_look", {})]
    if looks:
        heights = [look[end] for look in looks for end in ("lower_m", "highest_m")]
        room = min(look["over_the_trees_m"] for look in looks)
        print(
            f"{name}: the drone chose to look again from {min(heights):.1f}-{max(heights):.1f} m "
            f"and was at least {room:.1f} m over every tree on the way."
        )


def print_forest_by_forest(rows: dict[str, list[Result]]) -> None:
    print(
        "\nForest by forest: found/persons\n\n| Seed | Jacket | "
        + " | ".join(rows)
        + " |\n|"
        + "---|" * (len(rows) + 2)
    )
    for seed, jacket, cells in forest_by_forest(rows):
        print(f"| {seed} | {jacket} | " + " | ".join(cells) + " |")


def table(files: list[Path]) -> None:
    """One row for each file of flights, and below the table what else there is to say about them. A file where no
    flight counts has no row, and is named below."""
    print(
        "| Flights | Number | Landed | Found (95 % limits) | Error, median | Error, largest "
        "| False alarms per flight | Time to the find, median |"
    )
    print("|---|---|---|---|---|---|---|---|")
    rows, missing, disturbed = {}, {}, {}
    for path in files:
        lines = [json.loads(line) for line in path.read_text().splitlines()]
        flights, missing[path.stem] = counted(lines)
        disturbed[path.stem] = [str(line["seed"]) for line in lines if line.get("disturbed")]
        if flights:
            rows[path.stem] = flights
            print_rows(path.stem, flights)
    print()
    for name, flights in rows.items():
        print_second_look(name, flights)
        print_second_search(name, flights)
    for name, flights in rows.items():
        print_left_behind(name, flights)
    for name, flights in rows.items():
        print_bags(name, flights)
        print_heights(name, flights)
    for name, seeds in disturbed.items():
        if seeds:
            print(f"{name}: {len(seeds)} disturbed flights are not counted (seed {', '.join(seeds)}).")
    for name, seeds in missing.items():
        if name not in rows:
            print(f"{name}: no flights count.")
        elif seeds:
            print(f"{name}: seed {', '.join(map(str, seeds))} has no flight that counts.")
    forests = {name: flights for name, flights in rows.items() if flights[0]["config"]["world"] == "forest"}
    if len(forests) > 1:
        print_forest_by_forest(forests)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--read", type=Path, nargs="+", help="fly nothing, but count the flights in these files")
    parser.add_argument("--world")
    parser.add_argument("--seeds", help="such as 0-19 or 2,7,10-19")
    parser.add_argument("--at-once", type=int, default=1, help="flights at the same time")
    parser.add_argument("--out", type=Path, help="add one line of JSON for each flight")
    arguments, words = parser.parse_known_args()  # the rest is for run.py
    if arguments.read:
        table(arguments.read)
        return
    if not arguments.world or not arguments.seeds:
        parser.error("flying needs both --world and --seeds. Use --read to count flights that are already in a file")
    numbers: Queue[int] = Queue()
    for number in range(arguments.at_once):
        numbers.put(number)
    results = []
    with ThreadPoolExecutor(arguments.at_once) as pool:
        for flown in pool.map(lambda seed: fly(seed, arguments.world, words, numbers), seeds_in(arguments.seeds)):
            results += flown
            if arguments.out:
                # After every seed, so that nothing is lost if the rest is stopped.
                with open(arguments.out, "a") as out:
                    out.writelines(json.dumps(result) + "\n" for result in flown)
    print(json.dumps(summary(counted(results)[0]), indent=2))


if __name__ == "__main__":
    main()
