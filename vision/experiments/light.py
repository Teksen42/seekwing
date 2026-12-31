"""Two measurements of light on the pictures of recorded flights.

    python3 -m vision.experiments.light jackets    how light a white jacket is in the shade and in the sun
    python3 -m vision.experiments.light dim        how darkness and camera noise change the score of a bush and a stone

The flights must still be in ~/drone-data/runs.
"""

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from vision import PROJECT
from vision.drone.finder import (
    CAMERA,
    SMALLER,
    Poses,
    look_for_people,
)  # before NumPy, because it sets the number of threads

import numpy as np
from PIL import Image

from vision.experiments.compare_simulator import what_is_there
from vision.flights.evaluate import counted
from vision.drone.finding import PERSON_WIDTH, average_nearby
from vision.drone.geometry import place_to_pixel
from vision.simulator.grain import SPREAD
from vision.flights.measure import read_lines
from vision.flights.missions import ALTITUDE
from vision.flights.run import RUNS
from vision.flights.scoring import FOUND_WITHIN
from vision.simulator.things import Truth

RESULTS = PROJECT / "docs/results/flights"
# The people with a white jacket: the seed of the forest, and which of its people. The first two were missed.
WHITE = (2000, 2), (2001, 2), (2001, 0), (2008, 0)
ABOUT = 16  # pixels to each side of a person, in half size
LIGHTEST = 60  # the number of full-size pixels that count as the lightest part
HEIGHT = ALTITUDE["forest"]


def flights(name: str) -> Iterator[tuple[int, Path, Truth, Poses, dict[str, float]]]:
    for flight in counted(read_lines(RESULTS / f"{name}.jsonl"))[0]:
        folder = RUNS / flight["folder"]
        poses = Poses.of_flight(folder)
        times = {frame["file"]: frame["time"] for frame in read_lines(folder / "frames.jsonl")}
        yield flight["seed"], folder, json.loads((folder / "truth.json").read_text()), poses, times


def score_near(picture: Image.Image, u: int, v: int, about: int) -> float:
    """The highest score of method A near a pixel of the small picture."""
    odd = look_for_people(picture, HEIGHT, whole_person=False)
    score = average_nearby(odd, round(PERSON_WIDTH / (HEIGHT / CAMERA.focal)))
    return score[max(v - about, 0) : v + about + 1, max(u - about, 0) : u + about + 1].max()


def jackets() -> None:
    for seed, folder, truth, poses, times in flights("three-persons"):
        for person in (truth["persons"][k] for s, k in WHITE if s == seed):
            best: tuple[float, Any, Any] = 0, None, None
            for file, time in times.items():
                pose = poses.at(time)
                u, v = place_to_pixel(CAMERA, pose, person["north"], person["east"])  # NaN behind the camera
                if (
                    pose.altitude > HEIGHT - 3
                    and ABOUT <= u < CAMERA.width - ABOUT
                    and ABOUT <= v < CAMERA.height - ABOUT
                ):
                    u, v = int(u), int(v)
                    picture = Image.open(folder / file).convert("RGB")
                    box = [SMALLER * at for at in (u - ABOUT, v - ABOUT, u + ABOUT, v + ABOUT)]
                    best = max(best, (score_near(picture, u, v, ABOUT), file, box), key=lambda one: one[0])
            score, file, box = best
            around = np.asarray(Image.open(folder / file).convert("RGB").crop(box)).reshape(-1, 3)
            light = np.sort(around.min(axis=1))[-LIGHTEST:].mean()
            print(f"seed {seed}: highest score {score:.0f}, the lightest part is {light:.0f} of 255, {file}")


def dim(darker: float = 0.42, most: int = 24) -> None:
    """darker is the factor on a pixel value for a quarter of the light. It is not 0.25, because pixel values are not
    linear in light."""
    rows: dict[str, list[list[float]]]
    rng, rows = np.random.default_rng(1), {"bush": [], "stone": []}
    for seed, folder, truth, poses, times in flights("forest"):
        for find in read_lines(folder / "finds.jsonl") if seed < 2010 else []:
            near = [
                np.hypot(find["north"] - person["north"], find["east"] - person["east"]) for person in truth["persons"]
            ]
            kind = what_is_there(truth["things"], find["north"], find["east"])
            if min(near) <= FOUND_WITHIN or kind not in rows or len(rows[kind]) == most:
                continue
            u, v = map(int, place_to_pixel(CAMERA, poses.at(times[find["file"]]), find["north"], find["east"]))
            picture = np.asarray(Image.open(folder / find["file"]).convert("RGB")).astype(float)
            noise = rng.normal(0, SPREAD * np.sqrt(1 - darker**2), picture.shape)
            rows[kind].append(
                [
                    score_near(Image.fromarray(np.clip(one, 0, 255).astype(np.uint8)), u, v, 6)
                    for one in (picture, picture * darker, picture * darker + noise)
                ]
            )
    for kind, scores in rows.items():
        as_it_is, darker_only, with_noise = np.median(scores, axis=0)
        print(
            f"{len(scores)} pictures of a {kind}: {as_it_is:.0f} as it is, {darker_only:.0f} when darker, "
            f"{with_noise:.0f} with the camera's noise too"
        )


if __name__ == "__main__":
    {"jackets": jackets, "dim": dim}[sys.argv[1]]()
