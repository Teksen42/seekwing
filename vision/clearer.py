"""Is the picture without leaves (see_through.py) any better than the pictures it is made of?

    python3 vision/clearer.py lay <folder> <run folders>       the persons, without leaves and as the plain mean
    ~/drone-build/venv-model/bin/python vision/clearer.py look <folder> --out clearer.jsonl
    python3 vision/clearer.py read docs/results/second-look/without-leaves.jsonl

Of each flight it takes the person, and the find that was surest of those that were no person. Then the trained model looks at every
picture from the second look, at the mean of them and at the one without leaves, all in the same scale.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from finder import MODEL, Poses
from measure import read_lines
from scoring import FOUND_WITHIN
from second_look import CAMERA, LOWER, TILE, surest, tile_at
from see_through import AROUND, of_a_find, without_leaves


def chosen(folder):
    """The answers to try: the one at the person, and the surest of the others."""
    persons = json.loads((folder / "truth.json").read_text())["persons"]
    right, others = [], []
    for answer in read_lines(folder / "answers.jsonl"):
        near = any(
            np.hypot(answer["north"] - one["north"], answer["east"] - one["east"]) <= FOUND_WITHIN for one in persons
        )
        (right if near else others).append(answer)
    return [(answer, True) for answer in right[:1]] + [(max(others, key=lambda one: one["score"]), False)] * bool(
        others
    )


def poses_of(folder):
    poses = Poses()
    for line in read_lines(folder / "flight.jsonl"):
        if "q" in line:
            poses.add(line)
    return poses


def lay(out, folders):
    out.mkdir(parents=True, exist_ok=True)
    for folder in folders:
        poses, frames = poses_of(folder), read_lines(folder / "frames.jsonl")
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


def as_from_the_drone(picture):
    """In the scale the camera has at LOWER, in the middle of a tile. Around it is its own edge, mirrored."""
    side = round(2 * AROUND * CAMERA.focal / LOWER)
    small = cv2.resize(picture, (side, side), interpolation=cv2.INTER_AREA)
    before = (TILE - side) // 2
    return cv2.copyMakeBorder(small, before, TILE - side - before, before, TILE - side - before, cv2.BORDER_REFLECT)


def in_the_middle(boxes, confidences):
    """The surest box within 1.5 m of the middle."""
    near = 1.5 * CAMERA.focal / LOWER
    return max(
        (
            float(confidence)
            for (left, top, right, bottom), confidence in zip(boxes, confidences)
            if np.hypot((left + right - TILE) / 2, (top + bottom - TILE) / 2) <= near
        ),
        default=0.0,
    )


def look(folder, out):
    from compare_model import Detector

    detector = Detector(MODEL)
    with open(out, "w") as file:
        for path in sorted(folder.glob("*.json")):
            about = json.loads(path.read_text())
            run, place = Path(about["folder"]), (about["north"], about["east"])
            poses, singles = poses_of(run), []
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


def table(lines):
    """How sure the model is of the persons and of the other finds, and how many persons come out above every other find."""
    ways = (
        ("each picture, and the mean of the answers", lambda line: float(np.mean(line["pictures"]))),
        ("the mean of the pictures", lambda line: line["mean"]),
        ("without leaves", lambda line: line["clear"]),
    )
    print(
        "| Looked at | Lowest person | Median person | Highest other find | Persons above every other find |\n|---|---|---|---|---|"
    )
    for name, sure in ways:
        persons, others = (sorted(sure(line) for line in lines if line["person"] == which) for which in (True, False))
        print(
            f"| {name} | {persons[0]:.2f} | {np.median(persons):.2f} | {others[-1]:.2f} | {sum(one > others[-1] for one in persons)} of {len(persons)} |"
        )


def main():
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
    else:
        look(arguments.folder, arguments.out)


if __name__ == "__main__":
    main()
