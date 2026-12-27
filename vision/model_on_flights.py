"""The pictures of flights once more, with a trained detector in place of RX.

    ~/drone-build/venv-model/bin/python vision/model_on_flights.py ~/drone-data/model/trained-both/checkpoint_best_total.pth 0.6543 \\
        ~/drone-data/runs/*-forest-search-20* --out ~/drone-data/model/flights.jsonl

The number is the threshold of method A for this model, from table.py and the practice forests. Everything
after the detector is what the drone uses: its own position, the map and the rules for a find. It is done
after the flight, so it says nothing about whether the model could keep up in the air.
"""

import argparse
import json
from itertools import batched
from pathlib import Path

from finder import CAMERA, Poses, Search, is_searching  # before NumPy, because it sets the number of threads

import numpy as np
from PIL import Image

from compare_model import Detector, confidence_map, name_of
from measure import judge_finds, read_lines

IN_MEMORY = 16  # pictures at a time


def with_middles(boxes, confidences):
    """The boxes, and a smaller one in the middle of each that is a hair more certain. A box is flat, and
    without this the find would be at its first corner, half a metre from the person."""
    if not len(boxes):
        return boxes, confidences
    boxes = np.asarray(boxes, float)
    middle, quarter = (boxes[:, :2] + boxes[:, 2:]) / 2, (boxes[:, 2:] - boxes[:, :2]) / 8
    return np.vstack([boxes, np.hstack([middle - quarter, middle + quarter])]), [*confidences, *(c + 0.001 for c in confidences)]


def finds_in(folder, detector, threshold):
    altitude = json.loads((folder / "config.json").read_text())["altitude_m"]
    poses, search = Poses(), Search("A", threshold)
    for line in read_lines(folder / "flight.jsonl"):
        if "q" in line:
            poses.add(line)
    frames = [(frame["file"], poses.at(frame["time"])) for frame in read_lines(folder / "frames.jsonl")]
    for some in batched([(file, pose) for file, pose in frames if is_searching(pose, altitude)], IN_MEMORY):
        pictures = [np.asarray(Image.open(folder / file).convert("RGB")) for file, _ in some]
        for (file, pose), found in zip(some, detector.persons(pictures)):
            search.add(confidence_map((CAMERA.height, CAMERA.width), *with_middles(*found)), pose, file)
    search.decide(search.candidates)
    return [find._asdict() for find in search.finds]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model")
    parser.add_argument("threshold", type=float)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    detector, lines = Detector(arguments.model), []
    with open(arguments.out, "w") as out:
        for folder in arguments.folders:
            persons = json.loads((folder / "truth.json").read_text())["persons"]
            finds = finds_in(folder, detector, arguments.threshold)
            lines.append({"seed": json.loads((folder / "config.json").read_text())["seed"], "folder": folder.name,
                          "model": name_of(arguments.model), "finds": judge_finds(finds, persons)})
            out.write(json.dumps(lines[-1]) + "\n")
            out.flush()
    judged = [line["finds"] for line in lines]
    metres = [m for finds in judged for m in finds["metres_wrong"] if m is not None]
    print(f"{sum(f['found'] for f in judged)} of {sum(f['persons'] for f in judged)} found, median {np.median(metres):.2f} m wrong, "
          f"{np.mean([f['false_alarms'] for f in judged]):.2f} false alarms per flight, {len(lines)} flights")


if __name__ == "__main__":
    main()
