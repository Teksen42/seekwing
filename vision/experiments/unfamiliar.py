"""Tests whether the trained models recognise people in general, or only the figure and the ground they were trained on,
and whether they can tell a person from a thing.

    ~/drone-build/venv-model/bin/python -m vision.experiments.unfamiliar \\
        --models ordinary ~/drone-data/model/trained-both/checkpoint_best_total.pth \\
        --seeds 1000-1099 --out ~/drone-data/model/unfamiliar
    python3 -m vision.experiments.table docs/results/model/tuning/trained-both.jsonl \\
        docs/results/model/unfamiliar/person-trained-both.jsonl

--changes says which of these to test:

- "usual": the usual person, to compare two models on the same new forests.
- "standing", "sitting", "walking": the usual person in another posture. The one who walks moves at 1.3 m/s.
- "person": another figure (things.stranger).
- "fetched": one of three figures made by others, on their feet or sitting, with a face, hair and cloth.
- "laid": two of those three, lying down.
- "place": another ground and another sun.
- The rest are things that lie where the person would. "Found" in the table then means taken for a person.

Everything else is as in compare_model.py: the same forests, places and trees. The thresholds must be the ones that were
set there. --rx also runs RX on the same pictures.
"""

import argparse
import json
import re
from collections.abc import Callable
from functools import partial
from pathlib import Path

# Before NumPy, because compare.py sets the number of threads.
from vision.experiments.compare import CAMERA, try_methods

import numpy as np
from PIL import Image

from vision.experiments.compare_model import finds_of, name_of, one_ahead
from vision.experiments.compare_simulator import in_half_size, what_is_there
from vision.drone.detector import Detector
from vision.flights.evaluate import seeds_in
from vision.simulator.forest import MODELS, Maker, forest
from vision.drone.geometry import Place, Pose, place_to_pixel
from vision.simulator.ground import make_ground
from vision.flights.missions import SPEED
from vision.simulator.things import (
    WALKS,
    Truth,
    chair,
    heap,
    person,
    rucksack,
    sacks,
    sitting,
    standing,
    stranger,
    tarpaulin,
    tent,
    walking,
)
from vision.simulator.visibility import along_the_line, for_each_seed, pictures_of
from vision.simulator.worlds import GROUNDS, TEXTURES, texture

DENSITY = 300
# The mesh, and how much to raise it, in metres. The woman and the man stand. The dummy sits, and its mesh starts about
# 0.62 m above the origin.
FETCHED = {
    "woman": ("casual_female/meshes/casual_female.dae", 0),
    "man": ("standing_person/meshes/standing.dae", 0),
    "dummy": ("rescue_randy_sitting/meshes/rescue_randy.dae", -0.624),
}


def fetched(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """One of three figures from Gazebo Fuel, in their original clothes. No model is trained on them."""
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


# Metres from the middle of the body to the back and to the front.
LAID = {"woman": (0.16, 0.25), "man": (0.11, 0.22)}


def laid(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """The woman or the man of the three, lying on the back or the front, with the arms as when they stood. No model is
    trained on them."""
    who, on_back, yaw = list(LAID)[rng.integers(len(LAID))], rng.random() < 0.5, rng.uniform(0, 2 * np.pi)
    way = 1 if on_back else -1  # both meshes face south, so they are tipped north to lie on their back
    head_east, head_north = -way * np.sin(yaw), way * np.cos(yaw)
    east, north, up = east - 0.85 * head_east, north - 0.85 * head_north, LAID[who][0 if on_back else 1]
    return (
        f"""
        <visual name="person_body">
          <pose>{east:.3f} {north:.3f} {up} {-way * np.pi / 2:.4f} 0 {yaw:.3f}</pose>
          <geometry><mesh><uri>{MODELS / FETCHED[who][0]}</uri></mesh></geometry>
        </visual>""",
        f"{who} on the {'back' if on_back else 'front'}",
    )


CHANGES: dict[str, Maker] = {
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
TINT = (0.8, 1.05, 0.9)  # darker and with more moss than the ground the models were trained on


def other_ground(seed: int) -> Path:
    path = TEXTURES / f"other-forest-floor-{seed % GROUNDS}.png"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        picture = make_ground("forest floor", GROUNDS + seed % GROUNDS) * np.array(TINT)
        Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8)).save(path)
    return path


def forest_with(change: str, seed: int) -> tuple[str, Truth]:
    return forest(seed, DENSITY, somebody=CHANGES[change])


def walk(models: str, along: list[Pose]) -> list[Place]:
    """The path of a person who walks: metres north and east of their place at each picture. They walk in the direction
    of their body, and reach their place when the drone does. Trees are ignored."""
    # Radians from east towards north.
    heading = float(
        re.search(r'name="person_body">\s*<pose>(.*?)</pose>', models)[1].split()[-1]  # type: ignore[index]
    )
    gone = [WALKS * pose.north / SPEED for pose in along]
    return [(metres * np.sin(heading), metres * np.cos(heading)) for metres in gone]


def away_from_walker(
    looks: list[np.ndarray], poses: list[Pose], place: Place, steps: list[Place], north: float, east: float
) -> float:
    """Metres from a find to where the walking person was in the picture in which the find was clearest."""

    def score(odd: np.ndarray, pose: Pose) -> float:
        u, v = place_to_pixel(CAMERA, pose, north, east)
        return float(odd[int(v), int(u)]) if 0 <= u < CAMERA.width and 0 <= v < CAMERA.height else 0.0

    step = steps[int(np.argmax([score(odd, pose) for odd, pose in zip(looks, poses)]))]
    return round(float(np.hypot(north - place[0] - step[0], east - place[1] - step[1])), 2)


def photograph(job: tuple[str, int]) -> list[np.ndarray]:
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


def main() -> None:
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
        looks: dict[str, Callable[..., dict[str, list[tuple[float, float, float, float]]]]]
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
