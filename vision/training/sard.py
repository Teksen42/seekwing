"""Cuts photographs of real people seen from a drone into tiles like those from model_pictures.py.

    python3 -m vision.training.sard ~/drone-data/model/downloaded/sard/SARD-fixed.zip ~/drone-data/model/real

SARD by Sasa Sambolek and Marina Ivasic-Kos, CC BY 4.0: https://zenodo.org/records/24034563
Actors lie, sit, stand and walk on roads, in grass and in the shade of trees. The pictures are frames from films, so
neighbouring ones are almost identical. They are therefore divided into training and validation in whole stretches.
"""

import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from PIL import Image

from vision.drone.detector import TILE
from vision.training.model_pictures import Box, as_coco, tile_with

# The numbers of the pictures from two of the places, found by looking at them. No picture from the quarry is used in
# training, so that the model can be tested in a place it has not seen.
QUARRY, BY_THE_ROAD = range(1, 288), range(1882, 2105)
SHOWS = 1 / 3  # the least share of a person that must be inside the tile for them to count


def persons_in(xml: str | bytes) -> list[Box]:
    """Left, top, width and height of the box around each person."""
    sides = [
        [int(float(box.findtext(side))) for side in ("xmin", "ymin", "xmax", "ymax")]  # type: ignore[arg-type]
        for box in ElementTree.fromstring(xml).iter("bndbox")
    ]
    return [(left, top, right - left, bottom - top) for left, top, right, bottom in sides]


def boxes_in(left: int, top: int, boxes: list[Box]) -> list[Box]:
    """The boxes inside the tile with this corner, relative to it and cut at its edges."""
    seen = []
    for x, y, width, height in boxes:
        x1, y1, x2, y2 = max(x - left, 0), max(y - top, 0), min(x - left + width, TILE), min(y - top + height, TILE)
        if x2 > x1 and y2 > y1 and (x2 - x1) * (y2 - y1) >= SHOWS * width * height:
            seen.append((x1, y1, x2 - x1, y2 - y1))
    return seen


def tiles_from(picture: Image.Image, boxes: list[Box], rng: np.random.Generator, empty: bool) -> list[tuple[int, ...]]:
    """The corner of one tile with a random person. With empty also one without anybody, if 20 tries find one."""
    tiles = [tile_with(rng, boxes[rng.integers(len(boxes))], picture.size)]
    if empty:
        for _ in range(20):
            corner = tile_with(rng, (*rng.integers(picture.size), 0, 0), picture.size)
            if not any(
                x < corner[0] + TILE and corner[0] < x + width and y < corner[1] + TILE and corner[1] < y + height
                for x, y, width, height in boxes
            ):
                tiles.append(corner)
                break
    return tiles


def main(path: str, out: str) -> None:
    rng = np.random.default_rng(1)
    with zipfile.ZipFile(path) as package:
        numbers = sorted(
            int(Path(name).stem[3:])
            for name in package.namelist()
            if name.startswith("SARD/") and name.endswith(".xml")
        )
        for part in ("train", "valid"):
            folder = Path(out) / part
            folder.mkdir(parents=True)
            pictures = []
            for number in numbers:
                if number in QUARRY or (number in BY_THE_ROAD) != (part == "valid"):
                    continue
                boxes = persons_in(package.read(f"SARD/gss{number}.xml"))
                with package.open(f"SARD/gss{number}.jpg") as file:
                    picture = Image.open(file).convert("RGB")
                for i, (left, top) in enumerate(tiles_from(picture, boxes, rng, empty=number % 4 == 0)):
                    name = f"sard-{number}-{i}.jpg"
                    picture.crop((left, top, left + TILE, top + TILE)).save(folder / name, quality=95, subsampling=0)
                    pictures.append((name, "person", boxes_in(left, top, boxes)))
            (folder / "_annotations.coco.json").write_text(json.dumps(as_coco(pictures)))
            print(f"{part}: {len(pictures)} pictures, {sum(bool(boxes) for *_, boxes in pictures)} with a person")


if __name__ == "__main__":
    main(*sys.argv[1:])
