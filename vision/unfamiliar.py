"""Are the trained models good at people, or only at our own figure on our own ground?
And do they know a person from a thing?

    ~/drone-build/venv-model/bin/python vision/unfamiliar.py --models ordinary ~/drone-data/model/trained-both/checkpoint_best_total.pth \\
        --seeds 1000-1099 --out ~/drone-data/model/unfamiliar
    python3 vision/table.py docs/results/model/tuning/trained-both.jsonl docs/results/model/unfamiliar/person-trained-both.jsonl

--changes says which of these to try:

"person" is another figure (things.stranger), and "place" is another ground and another sun. "usual" is the
usual person, for trying two models on the same new forests. "standing", "sitting" and "walking" are the usual person who does
not lie down, and the one who walks goes 1.3 m in a second. "fetched" is someone on their feet or sitting whom others
have made: a body with a face, hair and cloth, and not our shapes. "laid" is two of the same, lying down. In all the others there is no person at all, but
such a thing where the person would lie, and "found" in the table is then how often it was taken for one. Everything else is as in the comparison:
the same forests, places and trees. The thresholds must be the old ones. --rx lets RX look at the same pictures.
"""

import argparse
import json
import re
from functools import partial
from pathlib import Path

from compare import CAMERA, try_methods  # before NumPy, because it sets the number of threads

import numpy as np
from PIL import Image

from compare_model import Detector, finds_of, name_of, one_ahead
from compare_simulator import in_half_size, what_is_there
from evaluate import seeds_in
from forest import MODELS, forest
from geometry import Pose, place_to_pixel
from ground import make_ground
from missions import SPEED
from things import WALKS, chair, heap, person, rucksack, sacks, sitting, standing, stranger, tarpaulin, tent, walking
from visibility import along_the_line, for_each_seed, pictures_of
from worlds import GROUNDS, TEXTURES, texture

DENSITY = 300
FETCHED = {
    "woman": ("casual_female/meshes/casual_female.dae", 0),
    "man": ("standing_person/meshes/standing.dae", 0),  # both stand
    "dummy": ("rescue_randy_sitting/meshes/rescue_randy.dae", -0.624),
}  # sits, and is drawn that much above its place


def fetched(rng, north, east, glow=False):
    """One of three figures from Gazebo Fuel. No model is trained on them. They keep the clothes they came in."""
    who = list(FETCHED)[rng.integers(len(FETCHED))]
    mesh, up = FETCHED[who]
    return (
        f"""
        <visual name="person_body">
          <pose>{east:.3f} {north:.3f} {up} 0 0 {rng.uniform(0, 2 * np.pi):.3f}</pose>
          <geometry><mesh><uri>{MODELS / mesh}</uri></mesh></geometry>
        </visual>""",
        who,
    )


LAID = {
    "woman": (0.16, 0.25),
    "man": (0.11, 0.22),
}  # how far the back and the front are from the middle of the body, in metres


def laid(rng, north, east, glow=False):
    """The woman or the man of the three, lying on the back or the front with the arms as they were. No model is trained on them."""
    who, on_back, yaw = list(LAID)[rng.integers(len(LAID))], rng.random() < 0.5, rng.uniform(0, 2 * np.pi)
    way = 1 if on_back else -1  # both look to the south while they stand, and tip over to the north to lie on the back
    head_east, head_north = -way * np.sin(yaw), way * np.cos(yaw)
    return (
        f"""
        <visual name="person_body">
          <pose>{east - 0.85 * head_east:.3f} {north - 0.85 * head_north:.3f} {LAID[who][0 if on_back else 1]} {-way * np.pi / 2:.4f} 0 {yaw:.3f}</pose>
          <geometry><mesh><uri>{MODELS / FETCHED[who][0]}</uri></mesh></geometry>
        </visual>""",
        f"{who} on the {'back' if on_back else 'front'}",
    )


CHANGES = {
    "person": stranger,
    "place": person,
    "heap": heap,
    "rucksack": rucksack,
    "tarpaulin": tarpaulin,
    "sacks": sacks,
    "chair": chair,
    "tent": tent,
    "usual": person,
    "standing": standing,
    "sitting": sitting,
    "walking": walking,
    "fetched": fetched,
    "laid": laid,
}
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
    return forest(seed, DENSITY, somebody=CHANGES[change])


def walk(models, along):
    """Where someone who walks is at each picture, as metres north and east from their place. They get to it when the drone does, and
    go the way their body points. They go straight through the trees."""
    heading = float(
        re.search(r'name="person_body">\s*<pose>(.*?)</pose>', models)[1].split()[-1]
    )  # from east towards north
    gone = [WALKS * pose.north / SPEED for pose in along]
    return [(metres * np.sin(heading), metres * np.cos(heading)) for metres in gone]


def away_from_walker(looks, poses, place, steps, north, east):
    """Metres from a find to where the one who walks was in the picture where the find was clearest."""

    def score(odd, pose):
        u, v = place_to_pixel(CAMERA, pose, north, east)
        return float(odd[int(v), int(u)]) if 0 <= u < CAMERA.width and 0 <= v < CAMERA.height else 0.0

    step = steps[int(np.argmax([score(odd, pose) for odd, pose in zip(looks, poses)]))]
    return round(float(np.hypot(north - place[0] - step[0], east - place[1] - step[1])), 2)


def photograph(job):
    change, seed = job
    models, around = forest_with(change, seed)[0], {}
    if change == "walking":
        steps = walk(models, along_the_line(seed, 1.0))
        around["moved"] = {"person": [Pose(north, east, 0, yaw=90) for north, east in steps]}
        models = models.replace(
            '<model name="person">\n      <static>true</static>\n      <link name="link">',
            '<model name="person">\n      <link name="link"><gravity>false</gravity>',
        )
    if change == "place":
        models, around = models.replace(str(texture("forest floor", seed)), str(other_ground(seed))), {"sun_to": SUN}
    return list(pictures_of(models, along_the_line(seed, 1.0), seed, **around))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--changes", nargs="+", choices=CHANGES, default=["person", "place"])
    parser.add_argument("--rx", action="store_true")
    parser.add_argument("--seeds", type=seeds_in, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.rx and "walking" in arguments.changes:
        parser.error("--rx cannot say in which picture it saw somebody who walks")
    detectors = {name_of(model): Detector(model) for model in arguments.models}
    arguments.out.mkdir(parents=True)
    jobs = [(change, seed) for change in arguments.changes for seed in arguments.seeds]
    for (change, seed), pictures in zip(jobs, one_ahead(lambda job: next(for_each_seed(photograph, [job], 1)), jobs)):
        truth, poses = forest_with(change, seed)[1], along_the_line(seed, 1.0)
        somebody = truth["persons"][0]
        place = somebody["north"], somebody["east"]
        looks = {name: partial(finds_of, detector, pictures, poses, place) for name, detector in detectors.items()}
        if arguments.rx:
            looks["rx"] = lambda: dict(
                try_methods([in_half_size(picture) for picture in pictures], poses, seed, ["none"], False, place)
            )["none"]
        steps = walk(forest_with(change, seed)[0], poses) if change == "walking" else None
        for name, find in looks.items():
            if steps:
                odd = detectors[name].look(pictures)
                finds = {
                    method: [
                        (score, away_from_walker(odd, poses, place, steps, north, east), north, east)
                        for score, _, north, east in some
                    ]
                    for method, some in find(looks=odd).items()
                }
            else:
                finds = find()
            finds = {
                method: [(*one, what_is_there(truth["things"], *one[2:])) for one in some]
                for method, some in finds.items()
            }
            with open(arguments.out / f"{change}-{name}.jsonl", "a") as out:
                out.write(
                    json.dumps(
                        {
                            "seed": seed,
                            "density": DENSITY,
                            "error": "none",
                            "clothes": somebody["jacket"],
                            "person_visible_mean": None,
                            "person_visible_best": None,
                            "finds": finds,
                        }
                    )
                    + "\n"
                )


if __name__ == "__main__":
    main()
