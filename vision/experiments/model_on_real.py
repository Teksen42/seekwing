"""Tests detectors on photographs of real people in a place that none of them was trained on.

    ~/drone-build/venv-model/bin/python -m vision.experiments.model_on_real ~/drone-data/model/downloaded/sard/SARD-fixed.zip \\
        ordinary ~/drone-data/model/trained-real/checkpoint_best_total.pth

"ordinary" is the pretrained RF-DETR Nano, trained on ordinary photographs (COCO) and nothing else. The place is the
quarry in SARD (see sard.py). The pictures are frames from films and look much alike, so this is one place and not
hundreds of independent measurements.
"""

import sys
import zipfile
from collections.abc import Sequence
from itertools import batched

import numpy as np
from PIL import Image

from vision.drone.detector import Detector
from vision.experiments.compare_model import name_of
from vision.training.model_pictures import Box
from vision.training.sard import QUARRY, persons_in

FALSE_ALARMS = (0.1, 0.5, 1.0)  # allowed per picture, on average


def middle_in(box: Sequence[float], x1: float, y1: float, x2: float, y2: float) -> bool:
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return x1 <= x <= x2 and y1 <= y <= y2


def once_each(boxes: list[np.ndarray], confidences: list[float]) -> list[tuple[float, tuple[float, ...]]]:
    """(confidence, box) in falling order. A box with its middle inside one with higher confidence is the same person,
    and is dropped."""
    kept: list[tuple[float, tuple[float, ...]]] = []
    for i in np.argsort(confidences)[::-1]:
        box = tuple(float(x) for x in boxes[i])
        if not any(middle_in(box, *other) for _, other in kept):
            kept.append((float(confidences[i]), box))
    return kept


def judge(finds: list[tuple[float, tuple[float, ...]]], persons: list[Box]) -> tuple[list[float], list[float]]:
    """The highest confidence at each person, 0 if there is no box, and the confidence of each false alarm."""
    best, wrong = [0.0] * len(persons), []
    for confidence, box in finds:
        hits = [
            i
            for i, (left, top, width, height) in enumerate(persons)
            if middle_in(box, left, top, left + width, top + height)
        ]
        for i in hits:
            best[i] = max(best[i], confidence)
        if not hits:
            wrong.append(confidence)
    return best, wrong


def share_found(best: list[float], wrong: list[float], allowed: int) -> float:
    """The share of the people found with the lowest threshold that gives at most this many false alarms."""
    wrong = sorted(wrong, reverse=True)
    threshold = wrong[allowed] if allowed < len(wrong) else 0
    return float(np.mean(np.array(best) > threshold))


def main(path: str, *models: str) -> None:
    with zipfile.ZipFile(path) as package:
        names = set(package.namelist())
        numbers = [number for number in QUARRY if f"SARD/gss{number}.xml" in names]
        persons = [persons_in(package.read(f"SARD/gss{number}.xml")) for number in numbers]
        print(f"{len(numbers)} pictures with {sum(map(len, persons))} persons")
        print(
            "| Model | "
            + " | ".join(f"{allowed} false alarms per picture" for allowed in FALSE_ALARMS)
            + " |\n|"
            + "---|" * (len(FALSE_ALARMS) + 1)
        )
        for model in models:
            detector, best, wrong = Detector(model), [], []
            for some in batched(zip(numbers, persons), 8):
                pictures = [
                    np.asarray(Image.open(package.open(f"SARD/gss{number}.jpg")).convert("RGB")) for number, _ in some
                ]
                for found, (_, there) in zip(detector.persons(pictures), some):
                    right, false = judge(once_each(*found), there)
                    best += right
                    wrong += false
            print(
                f"| {name_of(model)} | "
                + " | ".join(
                    f"{share_found(best, wrong, round(allowed * len(numbers))):.1%}" for allowed in FALSE_ALARMS
                )
                + " |"
            )


if __name__ == "__main__":
    main(*sys.argv[1:])
