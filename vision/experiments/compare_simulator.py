"""Compares methods A, B and C on forests in the simulator, with the same rules as compare.py uses for drawn forests.

    scripts/compare --densities 0,100,200,300,400,600 --seeds 1000-1099 --out ~/drone-data/final.jsonl
    scripts/compare --densities 300 --seeds 7-7 --show docs/pictures/forest.png

The camera is moved along a line of 48 m at a height of 40 m and takes a picture every metre. The person lies in the
middle field of 20 x 37 m, where each place is in about 28 pictures. Each line in the output is one forest and one kind
of error, and table.py turns the lines into results.
"""

import argparse
import json
from functools import partial
from pathlib import Path
from typing import Any

# Before NumPy, because compare.py sets the number of threads.
from vision.experiments.compare import ALTITUDE, CAMERA, ERRORS, FIELD, try_methods

import numpy as np
from PIL import Image

from vision.film.figures import beside_each_other, on_the_field
from vision.drone.finding import look, search
from vision.simulator.forest import forest
from vision.simulator.things import Thing
from vision.simulator.visibility import along_the_line, for_each_seed, person_in, pictures_of, shares
from vision.simulator.worlds import WIDTH

# Metres from the middle of a thing to a find that still belongs to it.
REACH = {"stone": 1.0, "bush": 1.3, "log": 2.6}
LOOK_AT = 4  # the visible share of the person is measured only in every fourth picture, to save time


def in_half_size(picture: np.ndarray) -> np.ndarray:
    """Halves a picture as finder.py does, so that it matches compare.CAMERA."""
    return np.asarray(Image.fromarray(picture).reduce(WIDTH // CAMERA.width))


def what_is_there(things: list[Thing], north: float, east: float) -> str:
    """The kind of the nearest thing on the ground at this place, or "". It explains the false alarms."""
    away = [(float(np.hypot(thing["north"] - north, thing["east"] - east)), thing["kind"]) for thing in things]
    return min(((metres, kind) for metres, kind in away if metres <= REACH[kind]), default=(0, ""))[1]


def one_seed(
    seed: int, densities: list[int], errors: list[str], step: float, lined_up: bool, persons: int = 1
) -> list[dict[str, Any]]:
    poses = along_the_line(seed, step)
    alone: list[int]  # only used when there is a person
    alone = person_in(seed, 0, poses[::LOOK_AT]) if persons else None  # type: ignore[assignment]
    lines = []
    for density in densities:
        models, truth = forest(seed, density, persons=persons)
        about, place = {"clothes": None, "person_visible_mean": None, "person_visible_best": None}, None
        if persons:
            person = truth["persons"][0]
            place = person["north"], person["east"]
            seen = [
                share
                for share in shares(alone, person_in(seed, density, poses[::LOOK_AT]) if density else alone)
                if share is not None
            ]
            about = {
                "clothes": person["jacket"],
                "person_visible_mean": round(float(np.mean(seen)), 3),
                "person_visible_best": round(max(seen), 3),
            }
        pictures = [in_half_size(picture) for picture in pictures_of(models, poses, seed)]
        for name, finds in try_methods(pictures, poses, seed, errors, lined_up, place):
            finds = {
                method: [(*find, what_is_there(truth["things"], *find[2:])) for find in some]
                for method, some in finds.items()
            }
            lines.append({"seed": seed, "density": density, "error": name} | about | {"finds": finds})
    return lines


def show(path: str, seed: int, density: int) -> None:
    """Draws a typical picture of the person, all the pictures combined, and the same place without trees."""
    poses = along_the_line(seed, 1.0)
    models, truth = forest(seed, density)
    person = truth["persons"][0]
    seen = {
        i: share
        for i, share in enumerate(shares(person_in(seed, 0, poses), person_in(seed, density, poses)))
        if share is not None
    }
    typical = sorted(seen, key=seen.get)[len(seen) // 2]  # type: ignore[arg-type]
    pictures = [in_half_size(picture) for picture in pictures_of(models, poses, seed)]
    bare = in_half_size(next(iter(pictures_of(forest(seed, 0)[0], [poses[typical]], seed))))
    _, combined = search(CAMERA, pictures, look(CAMERA, pictures, ALTITUDE), poses, FIELD)
    beside_each_other(
        path,
        (person["north"], person["east"]),
        (
            (
                f"One picture. Person {100 * seen[typical]:.0f} % visible",
                on_the_field(pictures[typical], poses[typical]),
            ),
            (f"{len(seen)} pictures of the place combined", combined),
            ("The same place without trees", on_the_field(bare, poses[typical])),
        ),
    )
    print(
        f"seed {seed}, {density} trees per hectare, {person['jacket']} jacket, visible in the {len(seen)} pictures: "
        f"{min(seen.values()):.0%} to {max(seen.values()):.0%}, typical {seen[typical]:.0%}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--densities", required=True, help="trees per hectare, such as 0,100,200")
    parser.add_argument("--seeds", required=True, help="first and last, such as 0-199")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--show", metavar="PICTURE", help="only draw the first forest and stop")
    parser.add_argument("--errors", default="none", help="names from ERRORS in compare.py with commas")
    parser.add_argument("--step", type=float, default=1.0, help="metres between pictures")
    parser.add_argument("--processes", type=int, default=2)
    parser.add_argument("--no-person", action="store_true", help="only false alarms are possible")
    parser.add_argument(
        "--line-up", action="store_true", help="also try with the pictures moved into place after each other"
    )
    arguments = parser.parse_args()
    first, last = map(int, arguments.seeds.split("-"))
    if arguments.show:
        show(arguments.show, first, int(arguments.densities.split(",")[0]))
    if not arguments.out:
        parser.error("comparing the methods needs --out. Use --show to only draw the first forest")
        return
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    work = partial(
        one_seed,
        densities=list(map(int, arguments.densities.split(","))),
        errors=list(ERRORS) if arguments.errors == "all" else arguments.errors.split(","),
        step=arguments.step,
        lined_up=arguments.line_up,
        persons=0 if arguments.no_person else 1,
    )
    with open(arguments.out, "w") as out:
        for lines in for_each_seed(work, range(first, last + 1), arguments.processes):
            out.write("".join(json.dumps(line) + "\n" for line in lines))
            out.flush()


if __name__ == "__main__":
    main()
