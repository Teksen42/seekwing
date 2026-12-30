"""Methods A, B and C with a trained detector instead of RX, in the same forests.

    ~/drone-build/venv-model/bin/python vision/compare_model.py --models ordinary ~/drone-data/model/trained-real/checkpoint_best_total.pth \\
        --like docs/results/forest-final.jsonl --densities 300,400 --out ~/drone-data/model/final

"ordinary" is the model as it comes, before any more training. A trained one has the name of its folder.
--like is the output of compare_simulator.py. Every line with these densities is done again with the
same pictures and the same rules. Only the finds are new. There is one file for each model in the folder
--out, and table.py turns the lines into results.
"""

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare import CAMERA, FIELD, strongest  # before NumPy, because it sets the number of threads

import numpy as np

from compare_simulator import in_half_size, what_is_there
from finding import PERSON_WIDTH, average_nearby, search
from forest import forest
from model_pictures import KINDS, TILE
from visibility import along_the_line, for_each_seed, pictures_of

SMALL = 2  # full-size pixels on each pixel of a map, the same as for RX
LEAST = 0.01  # confidence. Lower than any threshold that will be used, so that table.py can choose.
AT_ONCE = 24  # tiles for the graphics card


def corners(height, width):
    """The top and left of tiles that cover a picture. Each lies about half over the next one."""

    def along(length):
        steps = int(np.ceil((length - TILE) / (TILE // 2)))
        return [round(i * (length - TILE) / max(steps, 1)) for i in range(steps + 1)]

    return [(top, left) for top in along(height) for left in along(width)]


def confidence_map(shape, boxes, confidences):
    """How sure the model is of a person at each pixel of the small picture. The boxes are in the full one."""
    result = np.zeros(shape, np.float32)
    for (left, top, right, bottom), confidence in zip(boxes, confidences):
        rows, columns = (
            slice(int(top) // SMALL, int(np.ceil(bottom / SMALL))),
            slice(int(left) // SMALL, int(np.ceil(right / SMALL))),
        )
        result[rows, columns] = np.maximum(result[rows, columns], confidence)
    return result


def with_middles(boxes, confidences):
    """The boxes, and a smaller one in the middle of each that is a hair more certain. A box is flat, and
    without this the find would be at its first corner, half a metre from the person."""
    if not len(boxes):
        return boxes, confidences
    boxes = np.asarray(boxes, float)
    middle, quarter = (boxes[:, :2] + boxes[:, 2:]) / 2, (boxes[:, 2:] - boxes[:, :2]) / 8
    return np.vstack([boxes, np.hstack([middle - quarter, middle + quarter])]), [
        *confidences,
        *(c + 0.001 for c in confidences),
    ]


class Detector:
    def __init__(self, path):
        """path is a model from train_model.py, or "ordinary" for the one that has only seen ordinary photographs."""
        os.environ.setdefault("RF_HOME", str(Path.home() / "drone-data/model/downloaded"))
        import torch
        from rfdetr import RFDETRNano

        model = RFDETRNano(resolution=TILE) if path == "ordinary" else RFDETRNano.from_checkpoint(path)
        self.model = model.inference(compile=False, dtype=torch.float16)

    def found(self, pictures):
        """For each picture and each of KINDS the corners of every box, and how sure the model is of each. A model that
        was never told about bags finds none.

        The tiles lie over each other, so the same one may come more than once.
        """
        places = [(i, top, left) for i, picture in enumerate(pictures) for top, left in corners(*picture.shape[:2])]
        tiles = [np.ascontiguousarray(pictures[i][top : top + TILE, left : left + TILE]) for i, top, left in places]
        answers = self.model.predict(tiles, threshold=LEAST, batch=AT_ONCE, include_source_image=False)
        found = [{kind: ([], []) for kind in KINDS} for _ in pictures]
        for (i, top, left), answer in zip(places, answers):
            for kind, (boxes, confidences) in found[i].items():
                those = answer.data["class_name"] == kind
                boxes.extend(answer.xyxy[those] + (left, top, left, top))
                confidences.extend(answer.confidence[those])
        return found

    def persons(self, pictures):
        return [found["person"] for found in self.found(pictures)]

    def look(self, pictures):
        """A confidence map for persons in half size for each full-size picture."""
        return maps_of("person", pictures, self.found(pictures))


def maps_of(kind, pictures, found):
    return [
        confidence_map((picture.shape[0] // SMALL, picture.shape[1] // SMALL), *one[kind])
        for picture, one in zip(pictures, found)
    ]


def name_of(model):
    """ "ordinary", or the folder where the training ended."""
    return Path(model).parent.name or model


def photograph(job):
    seed, density = job
    return list(pictures_of(forest(seed, density)[0], along_the_line(seed, 1.0), seed))


def one_ahead(work, jobs):
    """What work gives for each job, in order. The next one is made while the caller uses this one."""
    with ThreadPoolExecutor(1) as ahead:
        coming = None
        for job in [*jobs, None]:
            ready, coming = coming, ahead.submit(work, job) if job is not None else None
            if ready:
                yield ready.result()


def finds_of(detector, pictures, poses, person, looks=None):
    """The same as compare.try_methods, but the detector looks and not RX. looks is what it gave for the pictures, if it is known.
    Under "bag" are the places that method A finds when it looks for bags, if there are any."""
    small, bags = [in_half_size(picture) for picture in pictures], []
    if looks is None:
        found = detector.found(pictures)
        looks, bags = (maps_of(kind, pictures, found) for kind in KINDS)
    scores, combined = search(CAMERA, small, looks, poses, FIELD)
    enlarged = np.clip(combined, 0, 255).astype(np.uint8).repeat(SMALL, axis=0).repeat(SMALL, axis=1)
    scores["C"] = average_nearby(detector.look([enlarged])[0], round(PERSON_WIDTH / FIELD.cell))
    if any(odd.any() for odd in bags):
        scores["bag"] = search(CAMERA, small, bags, poses, FIELD)[0]["A"]
    return {method: strongest(score, person, digits=4) for method, score in scores.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--like", type=Path, required=True)
    parser.add_argument("--densities", required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    densities = list(map(int, arguments.densities.split(",")))
    lines = [line for line in map(json.loads, arguments.like.read_text().splitlines()) if line["density"] in densities]
    detectors = {name_of(model): Detector(model) for model in arguments.models}
    arguments.out.mkdir(parents=True)
    forests = [(line["seed"], line["density"]) for line in lines]
    for line, pictures in zip(lines, one_ahead(lambda job: next(for_each_seed(photograph, [job], 1)), forests)):
        seed, density = line["seed"], line["density"]
        truth = forest(seed, density)[1]
        person = truth["persons"][0]
        for name, detector in detectors.items():
            finds = finds_of(detector, pictures, along_the_line(seed, 1.0), (person["north"], person["east"]))
            finds = {
                method: [(*find, what_is_there(truth["things"], *find[2:])) for find in some]
                for method, some in finds.items()
            }
            with open(arguments.out / f"{name}.jsonl", "a") as out:
                out.write(json.dumps(line | {"finds": finds}) + "\n")


if __name__ == "__main__":
    main()
