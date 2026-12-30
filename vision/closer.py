"""Does it help to go back and look at a find again from lower down?

    ~/drone-build/venv-model/bin/python vision/closer.py --like docs/results/model/tuning/trained-things.jsonl \\
        --density 300 --altitudes 25,32,40 --out ~/drone-data/model/closer.jsonl
    python3 vision/closer.py --read docs/results/second-look/practice-forests-things.jsonl
    python3 vision/closer.py --show ~/drone-data/runs/2026-12-27_221452-forest-search-3 docs/pictures/second-look.jpg
    python3 vision/closer.py --sides docs/results/model/both-steps/clue-practice-again/rucksack-trained-bags.jsonl 2200 docs/pictures/rucksack-from-eight-sides.jpg

--like has the finds of the model in some forests, right and wrong. Each find is photographed again from nine
places around it, without flying, and the model that has seen both real and simulated people looks at every
picture. A line in the output is one find with how sure the model was in each of them, and where it saw it.
--show draws the finds of a flight that looked at them again: above as the search saw them, and below as they
were clearest from lower down.
--sides draws the rucksack of one forest from the eight places around it, with how sure the model was of a bag.
A model that knows bags also goes back to what it took for a bag, and "as_bag" is how sure it was of that.
--change is for finds from unfamiliar.py, where something else lies in the forest than the usual person.
"""

import argparse
import json
from pathlib import Path

from compare_model import Detector, one_ahead  # before NumPy, because it sets the number of threads

import numpy as np

from PIL import Image, ImageDraw

from figures import INK, PAPER, font
from finder import MODEL, TRAINED, Poses
from forest import forest
from geometry import Pose, place_to_pixel
from measure import read_lines
from model_pictures import KINDS
from scoring import FOUND_WITHIN
from second_look import AROUND, CAMERA, TILE, looked_from, surest, tile_at
from see_through import lighter
from things import person
from unfamiliar import CHANGES
from visibility import for_each_seed, pictures_of

# The order that around() gives, without the middle.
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
WEAKEST = 0.3  # finds down to here, because the practice forests have only 7 false alarms over the threshold


def around(north, east, altitude):
    return [Pose(north + a, east + b, altitude) for a in (-AROUND, 0, AROUND) for b in (-AROUND, 0, AROUND)]


def photograph(job):
    seed, density, poses, change = job
    return list(pictures_of(forest(seed, density, somebody=CHANGES[change] if change else person)[0], poses, seed))


def look_again(detector, pictures, poses, finds):
    """For each find how sure the model is of each of KINDS in each of its pictures. The pictures lie find after find."""
    each = len(poses) // len(finds)
    places = [find[2:4] for find in finds for _ in range(each)]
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


def table(lines, threshold):
    """How well each altitude parts the persons from the rest. The drone flies around a find and not over it, so
    the middle picture does not count."""
    print("| Altitude | Finds | Persons | Lowest person | Other finds | Highest of them |\n|---|---|---|---|---|---|")
    for altitude in sorted({altitude for line in lines for altitude in line["again"]}):
        for name, least in (("all", WEAKEST), ("over the threshold", threshold)):
            means = [
                (
                    float(
                        np.mean(
                            [
                                one[0] if isinstance(one, list) else one
                                for i, one in enumerate(line["again"][altitude])
                                if i != 4
                            ]
                        )
                    ),
                    line["find"][1] <= FOUND_WITHIN,
                )
                for line in lines
                if altitude in line["again"] and line["find"][0] > least
            ]
            person, other = (sorted(mean for mean, right in means if right == which) for which in (True, False))
            print(f"| {altitude} m | {name} | {len(person)} | {person[0]:.2f} | {len(other)} | {other[-1]:.2f} |")


def show(folder, path):
    poses, side, head, gap = Poses(), 230, 30, 8
    for line in read_lines(folder / "flight.jsonl"):
        if "q" in line:
            poses.add(line)
    taken = {frame["file"]: frame["time"] for frame in read_lines(folder / "frames.jsonl")}
    finds, answers = (
        read_lines(folder / "finds.jsonl"),
        sorted(read_lines(folder / "answers.jsonl"), key=lambda answer: answer["find"]),
    )
    sheet = Image.new("RGB", (len(answers) * (side + gap) - gap, 2 * (side + head)), PAPER)
    pen = ImageDraw.Draw(sheet)
    for column, answer in enumerate(answers):
        find = finds[answer["find"]]
        for row, (seen, words) in enumerate(
            (
                (find, f"40 m: {find['score']:.2f}"),
                (
                    answer,
                    f"{looked_from(folder, find['north'], find['east']):.0f} m: {answer['score']:.2f}, {'person' if answer['person'] else 'bag' if answer.get('bag') else 'no'}",
                ),
            )
        ):
            pose = poses.at(taken[seen["file"]])
            u, v = map(float, place_to_pixel(CAMERA, pose, find["north"], find["east"]))
            across = (
                4.4 * CAMERA.focal / pose.altitude
            )  # metres. At the edge of the picture the find is not in the middle
            left, top = np.clip((u - across / 2, v - across / 2), 0, (CAMERA.width - across, CAMERA.height - across))
            cut = lighter(Image.open(folder / seen["file"]).convert("RGB")).crop(
                tuple(round(x) for x in (left, top, left + across, top + across))
            )
            x, y = column * (side + gap), row * (side + head)
            pen.text((x, y + 5), words, INK, font(16))
            sheet.paste(cut.resize((side, side), Image.LANCZOS), (x, y + head))
    sheet.save(path, quality=92)


def show_sides(path, seed, out):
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


def main():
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
                    [pose for find, _ in finds for altitude in altitudes for pose in around(*find[2:4], altitude)],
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
