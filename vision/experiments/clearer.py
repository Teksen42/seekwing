"""Tests whether the model finds people better in the pictures without leaves (see_through.py) than in the originals.

    python3 -m vision.experiments.clearer lay <folder> <run folders>       the persons, without leaves and as the plain mean
    ~/drone-build/venv-model/bin/python -m vision.experiments.clearer look <folder> --out clearer.jsonl
    python3 -m vision.experiments.clearer read docs/results/second-look/without-leaves.jsonl

From each flight it uses the person, and the highest-scoring find that was not a person. The trained model looks at
every picture from the second look, at their mean and at the one without leaves, all at the same scale.
"""

import argparse
import json
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from vision.drone.detector import Detector
from vision.drone.finder import MODEL
from vision.drone.poses import Poses
from vision.drone.second_look import CAMERA, LOWER, TILE, Answer, surest, tile_at
from vision.flights.measure import read_lines
from vision.flights.scoring import FOUND_WITHIN
from vision.flights.see_through import AROUND, of_a_find, without_leaves


def chosen(folder: Path) -> list[tuple[Answer, bool]]:
    """The finds to compare, and whether each is the person: the one at the person, and the highest-scoring other
    one."""
    persons = json.loads((folder / "truth.json").read_text())["persons"]
    right: list[Answer]
    others: list[Answer]
    right, others = [], []
    for answer in read_lines(folder / "answers.jsonl"):
        near = any(
            np.hypot(answer["north"] - one["north"], answer["east"] - one["east"]) <= FOUND_WITHIN for one in persons
        )
        (right if near else others).append(answer)
    finds = [(answer, True) for answer in right[:1]]
    if others:
        finds.append((max(others, key=lambda one: one["score"]), False))
    return finds


def lay(out: Path, folders: list[Path]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for folder in folders:
        poses, frames = Poses.of_flight(folder), read_lines(folder / "frames.jsonl")
        for answer, person in chosen(folder):
            laid = of_a_find(folder, poses, frames, answer["north"], answer["east"])
            name = f"{folder.name}-{answer['find']}"
            for kind, picture in (("mean", laid.mean(axis=0)), ("clear", without_leaves(laid))):
                Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8)).save(out / f"{name}-{kind}.png")
            (out / f"{name}.json").write_text(
                json.dumps(
                    {"folder": str(folder), "person": person, "pictures": len(laid)}
                    | {key: answer[key] for key in ("find", "north", "east", "score")}
                )
            )
            print(name, person, len(laid), flush=True)


def as_from_the_drone(picture: np.ndarray) -> np.ndarray:
    """The picture at the scale of the camera at LOWER, in the middle of a tile. The rest of the tile is filled by
    mirroring the picture at its edges."""
    side = round(2 * AROUND * CAMERA.focal / LOWER)
    small = cv2.resize(picture, (side, side), interpolation=cv2.INTER_AREA)
    before = (TILE - side) // 2
    return cv2.copyMakeBorder(small, before, TILE - side - before, before, TILE - side - before, cv2.BORDER_REFLECT)


def in_the_middle(boxes: Iterable[np.ndarray], confidences: Sequence[float]) -> float:
    """The highest confidence of a box within 1.5 m of the middle."""
    near = 1.5 * CAMERA.focal / LOWER
    return max(
        (
            float(confidence)
            for (left, top, right, bottom), confidence in zip(boxes, confidences)
            if np.hypot((left + right - TILE) / 2, (top + bottom - TILE) / 2) <= near
        ),
        default=0.0,
    )


def look(folder: Path, out: Path) -> None:
    detector = Detector(MODEL)
    with open(out, "w") as file:
        for path in sorted(folder.glob("*.json")):
            about = json.loads(path.read_text())
            run, place = Path(about["folder"]), (about["north"], about["east"])
            poses, singles = Poses.of_flight(run), []
            for frame in read_lines(run / "frames.jsonl"):
                pose = poses.at(frame["time"])
                if (
                    abs(pose.altitude - LOWER) > 2
                    or np.hypot(pose.north - place[0], pose.east - place[1]) > 9
                    or not (run / frame["file"]).exists()
                ):
                    continue
                left, top = tile_at(CAMERA, pose, *place)
                boxes, confidences = detector.persons(
                    [
                        np.asarray(
                            Image.open(run / frame["file"]).convert("RGB").crop((left, top, left + TILE, top + TILE))
                        )
                    ]
                )[0]
                singles.append(
                    surest(
                        CAMERA, pose, *place, [np.asarray(box) + np.tile((left, top), 2) for box in boxes], confidences
                    )[0]
                )
            combined = {
                kind: in_the_middle(
                    *detector.persons(
                        [as_from_the_drone(np.asarray(Image.open(path.with_name(f"{path.stem}-{kind}.png"))))]
                    )[0]
                )
                for kind in ("mean", "clear")
            }
            file.write(
                json.dumps(
                    {
                        "flight": run.name,
                        "find": about["find"],
                        "person": about["person"],
                        "pictures": [round(one, 3) for one in singles],
                    }
                    | {kind: round(one, 3) for kind, one in combined.items()}
                )
                + "\n"
            )
            file.flush()


def table(lines: list[dict[str, Any]]) -> None:
    """The confidence in the people and in the other finds, and how many people score higher than every other find."""
    ways = (
        ("each picture, and the mean of the answers", lambda line: float(np.mean(line["pictures"]))),
        ("the mean of the pictures", lambda line: line["mean"]),
        ("without leaves", lambda line: line["clear"]),
    )
    print(
        "| Looked at | Lowest person | Median person | Highest other find | Persons above every other find |\n"
        "|---|---|---|---|---|"
    )
    for name, sure in ways:
        persons, others = (sorted(sure(line) for line in lines if line["person"] == which) for which in (True, False))
        print(
            f"| {name} | {persons[0]:.2f} | {np.median(persons):.2f} | {others[-1]:.2f} "
            f"| {sum(one > others[-1] for one in persons)} of {len(persons)} |"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=("lay", "look", "read"))
    parser.add_argument("folder", type=Path, help="or the file to read")
    parser.add_argument("runs", type=Path, nargs="*")
    parser.add_argument("--out", type=Path)
    arguments = parser.parse_args()
    if arguments.what == "lay":
        lay(arguments.folder, arguments.runs)
    elif arguments.what == "read":
        table(read_lines(arguments.folder))
    elif arguments.out:
        look(arguments.folder, arguments.out)
    else:
        parser.error("say where to write with --out")


if __name__ == "__main__":
    main()
