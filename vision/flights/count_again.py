"""Counts flights again with the limits that the drone has now, from the numbers it saved in the second look.

    python3 -m vision.flights.count_again --out docs/results/second-look/answers-bags.jsonl FLIGHT-FOLDER ...
    python3 -m vision.flights.count_again docs/results/second-look/answers-bags.jsonl

The limits only decide the last answer about a find, and not where the drone flies. So the answers can be worked out
again without flying (docs/decision-log.md number 142).
"""

import argparse
import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from vision.flights.measure import metres_from, read_lines
from vision.flights.scoring import FOUND_WITHIN
from vision.drone.second_look import AGAINST, HIGH, SURE, SURE_BAG, SURE_BAG_HIGH, SURE_HIGH, like_a_person, looked_from


def answers_of(folder: Path) -> Iterator[dict[str, Any]]:
    """One line for each find that the drone looked at again: which person lies there, if any, and what it saw."""
    truth, config = json.loads((folder / "truth.json").read_text()), json.loads((folder / "config.json").read_text())
    times = {frame["file"]: frame["time"] for frame in read_lines(folder / "frames.jsonl")}
    finds = read_lines(folder / "finds.jsonl")
    for answer in read_lines(folder / "answers.jsonl"):
        find = finds[answer["find"]]
        metres = [metres_from(person, find, times) for person in truth["persons"]]
        nearest = min(range(len(metres)), key=metres.__getitem__)
        yield {
            "seed": config["seed"],
            "find": answer["find"],
            "person": nearest if metres[nearest] <= FOUND_WITHIN else None,
            "height": looked_from(folder, find["north"], find["east"]),
            "score": answer["score"],
            "as_bag": answer["as_bag"],
            "walked": "walked" in answer,
            "reported": "person" if answer["person"] else "bag" if answer["bag"] else "nothing",
        }


def judged(line: dict[str, Any]) -> str:
    """What the drone would report now."""
    sure, sure_bag = (SURE_HIGH, SURE_BAG_HIGH) if line["height"] > HIGH else (SURE, SURE_BAG)
    if like_a_person(line["score"], line["as_bag"], AGAINST) > sure:
        return "person"
    if line["as_bag"] > sure_bag:
        return "bag"
    return "person" if line["walked"] else "nothing"


def count(lines: list[dict[str, Any]], answer: Callable[[dict[str, Any]], str]) -> tuple[int, int]:
    """The people who are reported, and the reports of a person where there is none."""
    persons = [(line["seed"], line["person"]) for line in lines if answer(line) == "person"]
    return len({one for one in persons if one[1] is not None}), sum(person is None for _, person in persons)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    arguments = parser.parse_args()
    if arguments.out:
        lines = (line for folder in arguments.paths for line in answers_of(folder))
        arguments.out.write_text("".join(json.dumps(line) + "\n" for line in lines))
        return
    lines = [line for path in arguments.paths for line in read_lines(path)]
    for name, answer in (("As they were flown", lambda line: line["reported"]), ("With the limits now", judged)):
        found, wrong = count(lines, answer)
        print(f"{name}: {found} people found and {wrong} false alarms")
    for line in lines:
        if judged(line) != line["reported"]:
            where = "a person" if line["person"] is not None else "no person"
            print(
                f"Forest {line['seed']}, find {line['find']}, with {where} there: {line['reported']} -> {judged(line)} "
                f"({line['score']} as a person and {line['as_bag']} as a bag, from {line['height']:.0f} m)"
            )


if __name__ == "__main__":
    main()
