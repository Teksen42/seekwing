"""Makes training pictures for a detector in the simulator, with a box around the person or the bag.

    python3 -m vision.training.model_pictures --seeds 300-599 --out ~/drone-data/model/simulated
    python3 -m vision.training.model_pictures --seeds 600-899 --who things --out ~/drone-data/model/things
    python3 -m vision.training.model_pictures --seeds 300-599 --who upright --out ~/drone-data/model/upright
    python3 -m vision.training.model_pictures --seeds 300-599 --who anybody --altitudes 40 25 --out ~/drone-data/model/anybody
    python3 -m vision.training.model_pictures --seeds 600-899 --who bags --altitudes 40 25 --out ~/drone-data/model/bags
    python3 -m vision.training.model_pictures --seeds 300-599 --who known --altitudes 25 --out ~/drone-data/model/known
    python3 -m vision.training.model_pictures --seeds 600-899 --who seats --altitudes 40 25 --out ~/drone-data/model/seats

Each forest is photographed twice from the same places: as it is, and with the person in a glowing colour. The second
set shows which pixels are the person, even between the leaves. Every tenth seed is kept for validation. The files have
the COCO format, which RF-DETR reads.

With "things" there is no person. A rucksack, a tarpaulin or an odd thing lies where the person would. The rucksack has
a box that says "bag", because its owner may be near. The others have no box, so that the model learns to ignore them.
With "seats" it is a chair, a stool or a table on thin legs, also without a box. Most of it can be hidden, because it is
between the leaves that the colour of the cloth looks like a jacket.
With "upright" the person stands, sits or walks. With "anybody" and "bags" no two are the same. The altitudes are those
of the search, 40 m, and of the second look, 25 m.
"""

import argparse
import json
from collections.abc import Sequence
from functools import partial
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from vision.drone.detector import KINDS, TILE
from vision.drone.geometry import Pose
from vision.drone.second_look import AROUND, LOWER
from vision.simulator.forest import Maker, forest
from vision.simulator.things import (
    any_bag,
    any_seat,
    anybody,
    odd_thing,
    person,
    rucksack,
    sitting,
    standing,
    tarpaulin,
    walking,
)
from vision.simulator.visibility import along_the_line, for_each_seed, glowing, pictures_of
from vision.simulator.worlds import HEIGHT, WIDTH

DENSITIES = (0, 100, 200, 300, 400, 600)
STEP = 4.0  # metres between pictures. Closer together they are almost identical.
THINGS = (rucksack, tarpaulin, odd_thing, odd_thing)  # half are odd things, because no two of those are the same
# Who or what can be there, and the pixels of it that must be visible: about a quarter of a person lying down, or half
# of the head and shoulders of a person directly below the drone.
WHO: dict[str, tuple[tuple[Maker, ...], int]] = {
    "person": ((person,), 150),
    "things": (THINGS, 150),
    "upright": ((standing, sitting, walking), 60),
    "anybody": ((anybody,), 60),
    "bags": ((any_bag, rucksack, any_bag, odd_thing, any_bag, tarpaulin, odd_thing), 150),
    "seats": ((any_seat,), 40),
    "known": ((person, standing, sitting, walking), 60),
}
NOBODY = "things", "bags", "seats"  # these pictures have no person
BAGS = rucksack, any_bag  # the only things that have a box
SEARCH = 40  # metres
LOWER_PICTURES = 4  # from the 8 places that closer.py looks from. Not all 8, because they show the same person.
WITHOUT = 3  # the most pictures without a visible person from each forest

Box = tuple[int, int, int, int]  # left, top, width and height in pixels
Picture = tuple[str, str, list[Box]]  # its name, the kind of its boxes, and the boxes


def box_around(mask: np.ndarray) -> Box:
    """Left, top, width and height of the pixels in the mask."""
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    left, top = int(columns[0]), int(rows[0])
    return left, top, int(columns[-1]) - left + 1, int(rows[-1]) - top + 1


def tile_with(rng: np.random.Generator, box: Sequence[int], size: tuple[int, int] = (WIDTH, HEIGHT)) -> tuple[int, ...]:
    """The left and top of a random tile of the picture that contains the whole box."""
    return tuple(
        int(rng.integers(max(start + length - TILE, 0), min(start, whole - TILE) + 1))
        for start, length, whole in ((box[0], box[2], size[0]), (box[1], box[3], size[1]))
    )


def as_coco(pictures: list[Picture]) -> dict[str, list[dict[str, Any]]]:
    """The annotations in COCO format (https://cocodataset.org/#format-data). Each picture is its name, the kind of its
    boxes, and the boxes."""
    boxed = [
        (number, KINDS.index(kind) + 1, box) for number, (_, kind, boxes) in enumerate(pictures, 1) for box in boxes
    ]
    return {
        "categories": [{"id": number, "name": kind} for number, kind in enumerate(KINDS, 1)],
        "images": [
            {"id": number, "file_name": name, "width": TILE, "height": TILE}
            for number, (name, *_) in enumerate(pictures, 1)
        ],
        "annotations": [
            {"id": i, "image_id": number, "category_id": kind, "bbox": list(box), "area": box[2] * box[3], "iscrowd": 0}
            for i, (number, kind, box) in enumerate(boxed, 1)
        ],
    }


def around_somebody(rng: np.random.Generator, north: float, east: float) -> list[Pose]:
    """The poses of some of the pictures that the drone takes on its way around a find in the second look."""
    ring = [(a, b) for a in (-AROUND, 0, AROUND) for b in (-AROUND, 0, AROUND) if a or b]
    return [Pose(north + ring[i][0], east + ring[i][1], LOWER) for i in rng.permutation(len(ring))[:LOWER_PICTURES]]


def one_seed(seed: int, folder: Path, who: str = "person", altitudes: Sequence[int] = (SEARCH,)) -> list[Picture]:
    """Saves the pictures of one forest. Returns the name of each, the kind of its boxes, and a list of at most one
    box."""
    rng = np.random.default_rng([seed, 9])
    density = int(rng.choice(DENSITIES))
    kinds, least = WHO[who]
    somebody, saved = kinds[seed % len(kinds)], []
    kind, boxed = ("bag", somebody in BAGS) if who in NOBODY else ("person", True)
    glows, truth = forest(seed, density, glow=True, somebody=somebody)
    place = truth["persons"][0]
    shots = [
        (altitude, i, pose)
        for altitude in altitudes
        for i, pose in enumerate(
            along_the_line(seed, STEP) if altitude == SEARCH else around_somebody(rng, place["north"], place["east"])
        )
    ]
    poses, without = [pose for *_, pose in shots], 0
    masks = [glowing(picture) for picture in pictures_of(glows, poses, seed)]
    for (altitude, i, _), picture, mask in zip(
        shots, pictures_of(forest(seed, density, somebody=somebody)[0], poses, seed), masks
    ):
        if mask.sum() >= least * (SEARCH / altitude) ** 2:
            box = box_around(mask)
        elif mask.any() or who != "person" or without == WITHOUT:
            # A person who is barely visible is neither a positive nor a negative example.
            continue
        else:
            box, without = None, without + 1
        left, top = tile_with(rng, box or (*rng.integers((WIDTH, HEIGHT)), 0, 0))
        group = "" if who in ("person", "things") else f"{who}-"
        height = "" if altitude == SEARCH else f"-{altitude}"
        name = f"{group}{seed}-{density}{height}-{i}.jpg"
        Image.fromarray(picture[top : top + TILE, left : left + TILE]).save(folder / name, quality=95, subsampling=0)
        saved.append((name, kind, [(box[0] - left, box[1] - top, *box[2:])] if box and boxed else []))
    return saved


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", required=True, help="first and last, such as 300-599")
    parser.add_argument("--who", choices=WHO, default="person")
    parser.add_argument("--altitudes", nargs="+", type=int, choices=(SEARCH, LOWER), default=[SEARCH])
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--processes", type=int, default=2)
    arguments = parser.parse_args()
    first, last = map(int, arguments.seeds.split("-"))
    for name, seeds in (
        ("train", [seed for seed in range(first, last + 1) if seed % 10]),
        ("valid", [seed for seed in range(first, last + 1) if not seed % 10]),
    ):
        folder = arguments.out / name
        folder.mkdir(parents=True)
        pictures = [
            picture
            for some in for_each_seed(
                partial(one_seed, folder=folder, who=arguments.who, altitudes=arguments.altitudes),
                seeds,
                arguments.processes,
            )
            for picture in some
        ]
        (folder / "_annotations.coco.json").write_text(json.dumps(as_coco(pictures)))
        print(f"{name}: {len(pictures)} pictures, {sum(bool(boxes) for *_, boxes in pictures)} with a box")


if __name__ == "__main__":
    main()
