"""The trained detector: RF-DETR Nano on tiles of a picture, and maps of its confidence for the search."""

import os
from collections.abc import Iterable, Sequence
from pathlib import Path

import numpy as np

KINDS = "person", "bag"  # the kinds of boxes, numbered from 1
TILE = 640  # pixels both ways. The model scales larger pictures down, and then a person is too small.
SMALL = 2  # full-size pixels per pixel of a map, both ways, the same as for RX
LEAST = 0.01  # confidence. Lower than any threshold that is used, so that the threshold can be chosen afterwards.
AT_ONCE = 24  # tiles in one batch on the graphics card

Boxes = tuple[list[np.ndarray], list[float]]  # left, top, right and bottom of each in pixels, and the confidences


def tile_corners(height: int, width: int) -> list[tuple[int, int]]:
    """The top and left of tiles that cover a picture. Each overlaps the next by about half."""

    def along(length: int) -> list[int]:
        steps = int(np.ceil((length - TILE) / (TILE // 2)))
        return [round(i * (length - TILE) / max(steps, 1)) for i in range(steps + 1)]

    return [(top, left) for top in along(height) for left in along(width)]


def confidence_map(shape: tuple[int, int], boxes: Iterable[np.ndarray], confidences: Sequence[float]) -> np.ndarray:
    """The confidence at each pixel of the small picture. The boxes are in pixels of the full-size one."""
    result = np.zeros(shape, np.float32)
    for (left, top, right, bottom), confidence in zip(boxes, confidences):
        rows = slice(int(top) // SMALL, int(np.ceil(bottom / SMALL)))
        columns = slice(int(left) // SMALL, int(np.ceil(right / SMALL)))
        result[rows, columns] = np.maximum(result[rows, columns], confidence)
    return result


def with_middles(
    boxes: list[np.ndarray] | np.ndarray, confidences: list[float]
) -> tuple[list[np.ndarray] | np.ndarray, list[float]]:
    """The boxes, and a smaller one in the middle of each with a slightly higher confidence. The confidence is the same
    all over a box, so without this the find would be at its first corner, half a metre from the person."""
    if not len(boxes):
        return boxes, confidences
    boxes = np.asarray(boxes, float)
    middle, quarter = (boxes[:, :2] + boxes[:, 2:]) / 2, (boxes[:, 2:] - boxes[:, :2]) / 8
    middles = np.hstack([middle - quarter, middle + quarter])
    return np.vstack([boxes, middles]), [*confidences, *(c + 0.001 for c in confidences)]


class Detector:
    """RF-DETR Nano on tiles that cover the whole picture."""

    def __init__(self, path: str | Path) -> None:
        """path is a model from train_model.py, or "ordinary" for the pretrained one, which has only seen COCO."""
        os.environ.setdefault("RF_HOME", str(Path.home() / "drone-data/model/downloaded"))
        import torch
        from rfdetr import RFDETRNano

        model = RFDETRNano(resolution=TILE) if path == "ordinary" else RFDETRNano.from_checkpoint(path)
        self.model = model.inference(compile=False, dtype=torch.float16)

    def found(self, pictures: list[np.ndarray]) -> list[dict[str, Boxes]]:
        """For each picture and each of KINDS the corners of every box, and the confidence in it.

        A model that was not trained on bags finds none. The tiles overlap, so the same person may have several boxes.
        """
        places = [
            (i, top, left) for i, picture in enumerate(pictures) for top, left in tile_corners(*picture.shape[:2])
        ]
        tiles = [np.ascontiguousarray(pictures[i][top : top + TILE, left : left + TILE]) for i, top, left in places]
        answers = self.model.predict(tiles, threshold=LEAST, batch=AT_ONCE, include_source_image=False)
        found: list[dict[str, Boxes]] = [{kind: ([], []) for kind in KINDS} for _ in pictures]
        for (i, top, left), answer in zip(places, answers):
            for kind, (boxes, confidences) in found[i].items():
                those = answer.data["class_name"] == kind
                boxes.extend(answer.xyxy[those] + (left, top, left, top))
                confidences.extend(answer.confidence[those])
        return found

    def persons(self, pictures: list[np.ndarray]) -> list[Boxes]:
        return [found["person"] for found in self.found(pictures)]

    def look(self, pictures: list[np.ndarray]) -> list[np.ndarray]:
        """A confidence map for people, in half size, for each full-size picture."""
        return maps_of("person", pictures, self.found(pictures))


def maps_of(kind: str, pictures: list[np.ndarray], found: list[dict[str, Boxes]]) -> list[np.ndarray]:
    return [
        confidence_map((picture.shape[0] // SMALL, picture.shape[1] // SMALL), *one[kind])
        for picture, one in zip(pictures, found)
    ]
