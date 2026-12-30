"""Pictures from the simulator with a box around the person, to train a detector on.

    python3 vision/model_pictures.py --seeds 300-599 --out ~/drone-data/model/simulated
    python3 vision/model_pictures.py --seeds 600-899 --who things --out ~/drone-data/model/things
    python3 vision/model_pictures.py --seeds 300-599 --who upright --out ~/drone-data/model/upright
    python3 vision/model_pictures.py --seeds 300-599 --who anybody --altitudes 40 25 --out ~/drone-data/model/anybody
    python3 vision/model_pictures.py --seeds 600-899 --who bags --altitudes 40 25 --out ~/drone-data/model/bags
    python3 vision/model_pictures.py --seeds 300-599 --who known --altitudes 25 --out ~/drone-data/model/known

Each forest is photographed twice from the same places: as it is, and with a person who glows. The
second set says which pixels are the person, also between the leaves. Every tenth seed is kept for
checking the training. The files are laid out the way COCO does it, which is what RF-DETR reads.

With "things" there is no person. A rucksack, a tarpaulin or an odd thing lies in the same kind of place. The rucksack
has a box that says "bag", because its owner may be near, and the others have none, so that the model learns that these
are nobody. With "upright" the person stands, sits or walks.
With "anybody" and "bags" no two are the same. 40 m is the height of the search, and 25 m that of the second look.
"""

import argparse
import json
from functools import partial
from pathlib import Path

import numpy as np
from PIL import Image

from forest import forest
from geometry import Pose
from second_look import AROUND, LOWER
from things import any_bag, anybody, odd_thing, person, rucksack, sitting, standing, tarpaulin, walking
from visibility import along_the_line, for_each_seed, glowing, pictures_of
from worlds import HEIGHT, WIDTH

TILE = 640  # pixels both ways. The model makes larger pictures smaller, and then a person is too small.
DENSITIES = (0, 100, 200, 300, 400, 600)
STEP = 4.0  # metres between pictures. Closer together they are nearly the same picture.
THINGS = (rucksack, tarpaulin, odd_thing, odd_thing)  # half of them are odd, because no two of those are the same
WHO = {  # who or what can lie or stand there, and the pixels of it that must show: about a quarter of someone who lies down, and half of the
    # head and shoulders of someone who stands right under the drone
    "person": ((person,), 150),
    "things": (THINGS, 150),
    "upright": ((standing, sitting, walking), 60),
    "anybody": ((anybody,), 60),
    "bags": ((any_bag, rucksack, any_bag, odd_thing, any_bag, tarpaulin, odd_thing), 150),
    "known": ((person, standing, sitting, walking), 60),
}
NOBODY = "things", "bags"  # their pictures have no person
BAGS = rucksack, any_bag  # and only these of them have a box
KINDS = "person", "bag"  # of boxes, numbered from 1
SEARCH = 40  # metres
LOWER_PICTURES = 4  # of the 8 places that closer.py looks from. They all show the same person.
WITHOUT = 3  # pictures from each forest where nobody can be seen


def box_around(mask):
    """Left, top, width and height."""
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    left, top = int(columns[0]), int(rows[0])
    return left, top, int(columns[-1]) - left + 1, int(rows[-1]) - top + 1


def tile_with(rng, box, size=(WIDTH, HEIGHT)):
    """The left and top of a random part of the picture that holds all of the box."""
    return tuple(
        int(rng.integers(max(start + length - TILE, 0), min(start, whole - TILE) + 1))
        for start, length, whole in ((box[0], box[2], size[0]), (box[1], box[3], size[1]))
    )


def as_coco(pictures):
    """Each picture is its name, the kind of its boxes, and the boxes. https://cocodataset.org/#format-data"""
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


def around_somebody(rng, north, east):
    """Where the drone is at some of its pictures when it flies around them in the second look."""
    ring = [(a, b) for a in (-AROUND, 0, AROUND) for b in (-AROUND, 0, AROUND) if a or b]
    return [Pose(north + ring[i][0], east + ring[i][1], LOWER) for i in rng.permutation(len(ring))[:LOWER_PICTURES]]


def one_seed(seed, folder, who="person", altitudes=(SEARCH,)):
    """Saves the pictures of one forest. Returns the name of each, what is in it, and the boxes, which is one or none."""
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
        elif (
            mask.any() or who != "person" or without == WITHOUT
        ):  # a person who can hardly be seen is neither one nor the other
            continue
        else:
            box, without = None, without + 1
        left, top = tile_with(rng, box or (*rng.integers((WIDTH, HEIGHT)), 0, 0))
        name = f"{'' if who in ('person', 'things') else who + '-'}{seed}-{density}{'' if altitude == SEARCH else f'-{altitude}'}-{i}.jpg"
        Image.fromarray(picture[top : top + TILE, left : left + TILE]).save(folder / name, quality=95, subsampling=0)
        saved.append((name, kind, [(box[0] - left, box[1] - top, *box[2:])] if box and boxed else []))
    return saved


def main():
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
