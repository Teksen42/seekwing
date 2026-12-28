"""Pictures from the simulator with a box around the person, to train a detector on.

    python3 vision/model_pictures.py --seeds 300-599 --out ~/drone-data/model/simulated
    python3 vision/model_pictures.py --seeds 600-899 --who things --out ~/drone-data/model/things
    python3 vision/model_pictures.py --seeds 300-599 --who upright --out ~/drone-data/model/upright

Each forest is photographed twice from the same places: as it is, and with a person who glows. The
second set says which pixels are the person, also between the leaves. Every tenth seed is kept for
checking the training. The files are laid out the way COCO does it, which is what RF-DETR reads.

With "things" there is no person. A rucksack, a tarpaulin or an odd thing lies in the same kind of place, and its
pictures have no box, so that the model learns that these are nobody. With "upright" the person stands, sits or walks.
"""

import argparse
import json
from functools import partial
from pathlib import Path

import numpy as np
from PIL import Image

from forest import forest
from things import odd_thing, person, rucksack, sitting, standing, tarpaulin, walking
from visibility import along_the_line, for_each_seed, glowing, pictures_of
from worlds import HEIGHT, WIDTH

TILE = 640  # pixels both ways. The model makes larger pictures smaller, and then a person is too small.
DENSITIES = (0, 100, 200, 300, 400, 600)
STEP = 4.0  # metres between pictures. Closer together they are nearly the same picture.
THINGS = (rucksack, tarpaulin, odd_thing, odd_thing)  # half of them are odd, because no two of those are the same
WHO = {  # who or what can lie or stand there, and the pixels of it that must show: about a quarter of someone who lies down, and half of the
    # head and shoulders of someone who stands right under the drone
    "person": ((person,), 150), "things": (THINGS, 150), "upright": ((standing, sitting, walking), 60)}
WITHOUT = 3  # pictures from each forest where nobody can be seen


def box_around(mask):
    """Left, top, width and height."""
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    left, top = int(columns[0]), int(rows[0])
    return left, top, int(columns[-1]) - left + 1, int(rows[-1]) - top + 1


def tile_with(rng, box, size=(WIDTH, HEIGHT)):
    """The left and top of a random part of the picture that holds all of the box."""
    return tuple(int(rng.integers(max(start + length - TILE, 0), min(start, whole - TILE) + 1))
                 for start, length, whole in ((box[0], box[2], size[0]), (box[1], box[3], size[1])))


def as_coco(pictures):
    """Each picture is its name and the boxes in it. https://cocodataset.org/#format-data"""
    people = [(number, box) for number, (_, boxes) in enumerate(pictures, 1) for box in boxes]
    return {
        "categories": [{"id": 1, "name": "person"}],
        "images": [{"id": number, "file_name": name, "width": TILE, "height": TILE} for number, (name, _) in enumerate(pictures, 1)],
        "annotations": [{"id": i, "image_id": number, "category_id": 1, "bbox": list(box), "area": box[2] * box[3], "iscrowd": 0}
                        for i, (number, box) in enumerate(people, 1)],
    }


def one_seed(seed, folder, who="person"):
    """Saves the pictures of one forest. Returns the name of each and the boxes in it, which is one or none."""
    rng = np.random.default_rng([seed, 9])
    density = int(rng.choice(DENSITIES))
    kinds, least = WHO[who]
    poses, somebody = along_the_line(seed, STEP), kinds[seed % len(kinds)]
    masks = [glowing(picture) for picture in pictures_of(forest(seed, density, glow=True, somebody=somebody)[0], poses, seed)]
    saved, without = [], 0
    for i, (picture, mask) in enumerate(zip(pictures_of(forest(seed, density, somebody=somebody)[0], poses, seed), masks)):
        if mask.sum() >= least:
            box = box_around(mask)
        elif mask.any() or who != "person" or without == WITHOUT:  # a person who can hardly be seen is neither one nor the other
            continue
        else:
            box, without = None, without + 1
        left, top = tile_with(rng, box or (*rng.integers((WIDTH, HEIGHT)), 0, 0))
        name = f"{'upright-' if who == 'upright' else ''}{seed}-{density}-{i}.jpg"
        Image.fromarray(picture[top:top + TILE, left:left + TILE]).save(folder / name, quality=95, subsampling=0)
        saved.append((name, [(box[0] - left, box[1] - top, *box[2:])] if box and who != "things" else []))
    return saved


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", required=True, help="first and last, such as 300-599")
    parser.add_argument("--who", choices=WHO, default="person")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--processes", type=int, default=2)
    arguments = parser.parse_args()
    first, last = map(int, arguments.seeds.split("-"))
    for name, seeds in (("train", [seed for seed in range(first, last + 1) if seed % 10]),
                        ("valid", [seed for seed in range(first, last + 1) if not seed % 10])):
        folder = arguments.out / name
        folder.mkdir(parents=True)
        pictures = [picture for some in for_each_seed(partial(one_seed, folder=folder, who=arguments.who), seeds, arguments.processes) for picture in some]
        (folder / "_annotations.coco.json").write_text(json.dumps(as_coco(pictures)))
        print(f"{name}: {len(pictures)} pictures, {sum(bool(boxes) for _, boxes in pictures)} with a person")


if __name__ == "__main__":
    main()
