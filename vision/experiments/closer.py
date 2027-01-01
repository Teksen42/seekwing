"""Measures whether a second look from lower altitude separates people from false alarms.

    ~/drone-build/venv-model/bin/python -m vision.experiments.closer --like docs/results/model/tuning/trained-things.jsonl \\
        --density 300 --altitudes 25,32,40 --out ~/drone-data/model/closer.jsonl
    python3 -m vision.experiments.closer --read docs/results/second-look/practice-forests-things.jsonl
    python3 -m vision.experiments.closer --show ~/drone-data/runs/2026-12-27_221452-forest-search-3 docs/pictures/second-look.jpg
    python3 -m vision.experiments.closer --sides docs/results/model/both-steps/clue-practice-again/rucksack-trained-bags.jsonl \\
        2200 ~/drone-data/rucksack-from-eight-sides.jpg

--like has the finds of the model in some forests, right and wrong. Each find is photographed again from nine places
over and around it, without flying, and the model looks at every picture. Each line in the output is one find, with the
confidence in each picture and the position of the box. For a model that knows bags the finds include possible bags, and
"as_bag" is the confidence in a bag.

--change is for finds from unfamiliar.py, where something other than the usual person lies in the forest.
--show draws the finds of a flight with a second look: above the best picture from the search, and below the clearest
one from lower down. --sides draws the rucksack of one forest from the eight places around it, with the confidence in a
bag.
"""

import argparse
import json
from pathlib import Path
from typing import Any, cast

# Before NumPy, because it sets the number of threads.
from vision.experiments.compare_model import one_ahead

import numpy as np

from PIL import Image, ImageDraw

from vision.drone.detector import KINDS, Detector
from vision.film.figures import INK, PAPER, font
from vision.drone.finder import MODEL, TRAINED, Poses
from vision.simulator.forest import forest
from vision.drone.geometry import Place, Pose, place_to_pixel
from vision.flights.measure import read_lines
from vision.flights.scoring import FOUND_WITHIN
from vision.drone.second_look import AROUND, CAMERA, TILE, looked_from, surest, tile_at
from vision.flights.see_through import IN_PRINT, lighter
from vision.simulator.things import person
from vision.experiments.unfamiliar import CHANGES
from vision.simulator.visibility import for_each_seed, pictures_of

# The order of the places in around(), without the middle one.
SIDES = {
    0: "south-west",
    1: "south",
    2: "south-east",
    3: "west",
    5: "east",
    6: "north-west",
    7: "north",
    8: "north-east",
}
WEAKEST = 0.3  # the lowest score of a find. The practice forests have only 7 false alarms over the threshold itself.


def around(north: float, east: float, altitude: float) -> list[Pose]:
    return [Pose(north + a, east + b, altitude) for a in (-AROUND, 0, AROUND) for b in (-AROUND, 0, AROUND)]


def photograph(job: tuple[int, int, list[Pose], str | None]) -> list[np.ndarray]:
    seed, density, poses, change = job
    return list(pictures_of(forest(seed, density, somebody=CHANGES[change] if change else person)[0], poses, seed))


def look_again(
    detector: Detector, pictures: list[np.ndarray], poses: list[Pose], finds: list[Any]
) -> list[dict[str, list[tuple[float, Place | None]]]]:
    """For each find the confidence in each of KINDS in each of its pictures. The pictures are in the order of the
    finds."""
    each = len(poses) // len(finds)
    places: list[Place] = [find[2:4] for find in finds for _ in range(each)]
    corners = [tile_at(CAMERA, pose, *place) for pose, place in zip(poses, places)]
    tiles = [picture[top : top + TILE, left : left + TILE] for picture, (left, top) in zip(pictures, corners)]
    found = detector.found(tiles)
    sure = {
        kind: [
            surest(CAMERA, pose, *place, np.asarray(one[kind][0]).reshape(-1, 4) + (left, top, left, top), one[kind][1])
            for pose, place, (left, top), one in zip(poses, places, corners, found)
        ]
        for kind in KINDS
    }
    return [{kind: some[i * each : (i + 1) * each] for kind, some in sure.items()} for i in range(len(finds))]


def table(lines: list[dict[str, Any]], threshold: float) -> None:
    """How well each altitude separates the people from the rest. The picture from directly above is left out, because
    the drone flies around a find and not over it."""
    print("| Altitude | Finds | Persons | Lowest person | Other finds | Highest of them |\n|---|---|---|---|---|---|")
    for altitude in sorted({altitude for line in lines for altitude in line["again"]}):
        for name, least in (("all", WEAKEST), ("over the threshold", threshold)):
            means = []
            for line in lines:
                if altitude in line["again"] and line["find"][0] > least:
                    looks = [one[0] if isinstance(one, list) else one for one in line["again"][altitude]]
                    means.append((float(np.mean(looks[:4] + looks[5:])), line["find"][1] <= FOUND_WITHIN))
            person, other = (sorted(mean for mean, right in means if right == which) for which in (True, False))
            print(f"| {altitude} m | {name} | {len(person)} | {person[0]:.2f} | {len(other)} | {other[-1]:.2f} |")


def show(folder: Path, path: Path) -> None:
    poses, side, head, gap = Poses.of_flight(folder), 480, 48, 12
    taken = {frame["file"]: frame["time"] for frame in read_lines(folder / "frames.jsonl")}
    finds = read_lines(folder / "finds.jsonl")
    answers = sorted(read_lines(folder / "answers.jsonl"), key=lambda answer: answer["find"])
    sheet = Image.new("RGB", (len(answers) * (side + gap) - gap, 2 * (side + head)), INK)
    pen = ImageDraw.Draw(sheet)
    for column, answer in enumerate(answers):
        find = finds[answer["find"]]
        height = looked_from(folder, find["north"], find["east"])
        verdict = "person" if answer["person"] else "bag" if answer.get("bag") else "no"
        rows = (find, f"40 m: {find['score']:.2f}"), (answer, f"{height:.0f} m: {answer['score']:.2f}, {verdict}")
        for row, (seen, words) in enumerate(rows):
            pose = poses.at(taken[seen["file"]])
            u, v = map(float, place_to_pixel(CAMERA, pose, find["north"], find["east"]))
            across = 4.4 * CAMERA.focal / pose.altitude  # 4.4 m in pixels
            # Near the edge of the picture the find is not in the middle of the cut.
            left, top = np.clip((u - across / 2, v - across / 2), 0, (CAMERA.width - across, CAMERA.height - across))
            cut = lighter(Image.open(folder / seen["file"]).convert("RGB"), IN_PRINT).crop(
                tuple(round(x) for x in (left, top, left + across, top + across))
            )
            x, y = column * (side + gap), row * (side + head)
            pen.text((x + 8, y + 8), words, PAPER, font(26))
            sheet.paste(cut.resize((side, side), Image.LANCZOS), (x, y + head))
    sheet.save(path, quality=92)


def show_sides(path: Path, seed: int, out: str) -> None:
    line = next(line for line in read_lines(path) if line["seed"] == seed and line["find"][1] <= FOUND_WITHIN)
    ((altitude, sure),) = line["as_bag"].items()
    north, east = line["find"][2:4]
    poses, side, head, gap = around(north, east, int(altitude)), 230, 30, 8
    pictures = photograph((seed, line["density"], poses, "rucksack"))
    sheet = Image.new("RGB", (4 * (side + gap) - gap, 2 * (side + head + gap) - gap), PAPER)
    pen, half = ImageDraw.Draw(sheet), 2.2 * CAMERA.focal / int(altitude)
    for place, i in enumerate((6, 7, 8, 3, 5, 0, 1, 2)):  # from the north-west, row by row
        u, v = map(float, place_to_pixel(CAMERA, poses[i], north, east))
        cut = lighter(Image.fromarray(np.asarray(pictures[i]))).crop(
            tuple(round(x) for x in (u - half, v - half, u + half, v + half))
        )
        x, y = place % 4 * (side + gap), place // 4 * (side + head + gap)
        pen.text((x, y + 5), f"{SIDES[i]}: {sure[i]:.2f}", INK, font(16))
        sheet.paste(cut.resize((side, side), Image.LANCZOS), (x, y + head))
    sheet.save(out, quality=92)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--read", type=Path, help="look at nothing, but show what is in this file")
    parser.add_argument(
        "--threshold", type=float, default=TRAINED[1], help="of the model that the finds in --read are from"
    )
    parser.add_argument("--show", nargs=2, type=Path, metavar=("RUN", "PICTURE"))
    parser.add_argument("--sides", nargs=3, metavar=("FILE", "SEED", "PICTURE"))
    parser.add_argument("--like", type=Path)
    parser.add_argument("--density", type=int)
    parser.add_argument("--altitudes")
    parser.add_argument("--model", type=Path, default=MODEL, help="the one that looks again")
    parser.add_argument(
        "--weakest", type=float, default=WEAKEST, help="leave out the finds that the search was less sure of"
    )
    parser.add_argument("--change", choices=[change for change in CHANGES if change != "place"])
    parser.add_argument("--out", type=Path)
    arguments = parser.parse_args()
    if arguments.read:
        table([json.loads(line) for line in arguments.read.read_text().splitlines()], arguments.threshold)
        return
    if arguments.show:
        show(*arguments.show)
        return
    if arguments.sides:
    if None in (arguments.like, arguments.density, arguments.altitudes, arguments.out):
        parser.error(
            "looking again needs --like, --density, --altitudes and --out. The others are --read, --show and --sides"
        )
        show_sides(Path(arguments.sides[0]), int(arguments.sides[1]), arguments.sides[2])
        return
    altitudes = list(map(int, arguments.altitudes.split(",")))
    lines = [
        line
        for line in map(json.loads, arguments.like.read_text().splitlines())
        if line["density"] == arguments.density
    ]
    detector, jobs = Detector(arguments.model), []
    for line in lines:
        finds = [
            (find, kind)
            for kind, method in zip(KINDS, ("A", "bag"))
            for find in line["finds"].get(method, ())
            if find[0] > arguments.weakest
        ]
        if finds:
            jobs.append(
                (
                    line["seed"],
                    finds,
                    [
                        pose
                        for find, _ in finds
                        for altitude in altitudes
                        for pose in around(*cast(Place, find[2:4]), altitude)
                    ],
                )
            )
    shots = one_ahead(
        lambda job: next(for_each_seed(photograph, [job], 1)),
        [(seed, arguments.density, poses, arguments.change) for seed, _, poses in jobs],
    )
    with open(arguments.out, "w") as out:
        for (seed, finds, poses), pictures in zip(jobs, shots):
            for (find, kind), sure in zip(finds, look_again(detector, pictures, poses, [find for find, _ in finds])):
                again = {
                    altitude: [(round(one, 3), where) for one, where in sure["person"][i * 9 : (i + 1) * 9]]
                    for i, altitude in enumerate(altitudes)
                }
                as_bag = {
                    altitude: [round(one, 3) for one, _ in sure["bag"][i * 9 : (i + 1) * 9]]
                    for i, altitude in enumerate(altitudes)
                }
                out.write(
                    json.dumps(
                        {
                            "seed": seed,
                            "density": arguments.density,
                            "kind": kind,
                            "find": find,
                            "again": again,
                            "as_bag": as_bag,
                        }
                    )
                    + "\n"
                )
            out.flush()


if __name__ == "__main__":
    main()
