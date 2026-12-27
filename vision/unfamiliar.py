"""Are the trained models good at people, or only at our own figure on our own ground?

    ~/drone-build/venv-model/bin/python vision/unfamiliar.py --models ordinary ~/drone-data/model/trained-both/checkpoint_best_total.pth \\
        --seeds 1000-1099 --out ~/drone-data/model/unfamiliar
    python3 vision/table.py docs/resultater/model/tuning/trained-both.jsonl docs/resultater/model/unfamiliar/person-trained-both.jsonl

The same forests, places and trees as in the comparison, but one thing at a time is new to every model:
"person" is another figure (things.stranger), and "place" is another ground and another sun. The thresholds
must be the old ones. RX looks at the same pictures.
"""

import argparse
import json
from functools import partial
from pathlib import Path

from compare import try_methods  # before NumPy, because it sets the number of threads

import numpy as np
from PIL import Image

from compare_model import Detector, finds_of, name_of, one_ahead
from compare_simulator import in_half_size, what_is_there
from evaluate import seeds_in
from forest import forest
from ground import make_ground
from things import person, stranger
from visibility import along_the_line, for_each_seed, pictures_of
from worlds import GROUNDS, TEXTURES, texture

DENSITY = 300
SUN = (-0.6, 0.2, -0.6)  # lower, and from the other side
TINT = (0.8, 1.05, 0.9)  # darker and with more moss than the ground the models know


def other_ground(seed):
    path = TEXTURES / f"other-forest-floor-{seed % GROUNDS}.png"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        picture = make_ground("forest floor", GROUNDS + seed % GROUNDS) * np.array(TINT)
        Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8)).save(path)
    return path


def forest_with(change, seed):
    return forest(seed, DENSITY, somebody=stranger if change == "person" else person)


def photograph(job):
    change, seed = job
    models, around = forest_with(change, seed)[0], {}
    if change == "place":
        models, around = models.replace(str(texture("forest floor", seed)), str(other_ground(seed))), {"sun_to": SUN}
    return list(pictures_of(models, along_the_line(seed, 1.0), seed, **around))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--seeds", type=seeds_in, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    detectors = {name_of(model): Detector(model) for model in arguments.models}
    arguments.out.mkdir(parents=True)
    jobs = [(change, seed) for change in ("person", "place") for seed in arguments.seeds]
    for (change, seed), pictures in zip(jobs, one_ahead(lambda job: next(for_each_seed(photograph, [job], 1)), jobs)):
        truth, poses = forest_with(change, seed)[1], along_the_line(seed, 1.0)
        somebody = truth["persons"][0]
        place = somebody["north"], somebody["east"]
        looks = {name: partial(finds_of, detector, pictures, poses, place) for name, detector in detectors.items()}
        looks["rx"] = lambda: dict(try_methods([in_half_size(picture) for picture in pictures], poses, seed, ["none"], False, place))["none"]
        for name, find in looks.items():
            finds = {method: [(*one, what_is_there(truth["things"], *one[2:])) for one in some] for method, some in find().items()}
            with open(arguments.out / f"{change}-{name}.jsonl", "a") as out:
                out.write(json.dumps({"seed": seed, "density": DENSITY, "error": "none", "clothes": somebody["jacket"],
                                      "person_visible_mean": None, "person_visible_best": None, "finds": finds}) + "\n")


if __name__ == "__main__":
    main()
