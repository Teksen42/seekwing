"""Flies the same search over many seeds and counts what was found.

scripts/evaluate --world field --seeds 0-19 --at-once 2
scripts/evaluate --world forest --density 300 --seeds 2000-2029 --at-once 2 --problem wind
"""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue

import numpy as np

from run import RUNS
from scoring import wilson

TRIES = 3  # only for a flight that was disturbed because the computer was busy


def fly(seed, world, words, numbers):
    """Flies one seed with a drone number that nobody else uses, and returns its result.

    words is what run.py must be told besides the world and the seed.
    """
    number = numbers.get()
    try:
        for _ in range(TRIES):
            subprocess.run([sys.executable, str(Path(__file__).with_name("run.py")), "--world", world, "--mission", "search",
                            "--seed", str(seed), "--number", str(number), *words], capture_output=True)
            folder = max(RUNS.glob(f"*-{world}-search-{seed}"))
            path = folder / "result.json"
            result = json.loads(path.read_text()) if path.exists() else {"passed": False, "landed": False}
            if not result.get("disturbed"):
                break
        print(f"seed {seed}: {'ok' if result['passed'] else 'NOT PASSED ' + str(result.get('wrong'))}, finds {result.get('finds')}", flush=True)
        return {"seed": seed, "folder": folder.name} | result
    finally:
        numbers.put(number)


def summary(results):
    """The numbers for the documents. A flight that failed counts as a person who was not found."""
    finds = [result.get("finds", {"persons": 1, "found": 0, "metres_wrong": [None], "false_alarms": 0, "jackets": ["?"], "found_after_s": [None]})
             for result in results]
    persons, found = sum(f["persons"] for f in finds), sum(f["found"] for f in finds)
    metres = [m for f in finds for m in f["metres_wrong"] if m is not None]
    seconds = [s for f in finds for s in f["found_after_s"] if s is not None]
    low, high = wilson(found, persons)
    return {
        "flights": len(results), "passed": sum(result["passed"] for result in results),
        "landed": sum(result.get("landed", False) for result in results),
        "found": f"{found} of {persons} ({100 * low:.0f}-{100 * high:.0f} %)",
        "median_metres_wrong": round(float(np.median(metres)), 2) if metres else None,
        "largest_metres_wrong": max(metres, default=None),
        "median_seconds_to_find": float(np.median(seconds)) if seconds else None,
        "false_alarms": sum(f["false_alarms"] for f in finds),
        "most_false_alarms_in_a_flight": max(f["false_alarms"] for f in finds),
        "jackets_not_found": sorted(jacket for f in finds for jacket, m in zip(f["jackets"], f["metres_wrong"]) if m is None),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--world", required=True)
    parser.add_argument("--seeds", required=True, help="first and last, such as 0-19")
    parser.add_argument("--at-once", type=int, default=1, help="flights at the same time")
    parser.add_argument("--out", type=Path, help="one line of JSON for each flight")
    arguments, words = parser.parse_known_args()  # the rest is for run.py
    first, last = map(int, arguments.seeds.split("-"))
    numbers = Queue()
    for number in range(arguments.at_once):
        numbers.put(number)
    with ThreadPoolExecutor(arguments.at_once) as pool:
        results = list(pool.map(lambda seed: fly(seed, arguments.world, words, numbers), range(first, last + 1)))
    if arguments.out:
        arguments.out.write_text("".join(json.dumps(result) + "\n" for result in results))
    print(json.dumps(summary(results), indent=2))


if __name__ == "__main__":
    main()
