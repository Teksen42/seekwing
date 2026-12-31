"""Draws the figures in docs/.

python3 -m vision.film.figures idea --seed 31 --density 300 docs/pictures/the-idea.png
python3 -m vision.film.figures density tuning.jsonl final.jsonl out.png
python3 -m vision.film.figures errors tuning.jsonl final.jsonl out.png
python3 -m vision.film.figures visible visible.jsonl out.png
"""

import argparse
import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vision.experiments.compare import ALTITUDE, CAMERA, FIELD, fly
from vision.drone.finding import look, search
from vision.flights.flight_log import Track
from vision.drone.geometry import Place, Pose, place_to_pixel
from vision.flights.scoring import wilson
from vision.simulator.simple_forest import draw, make_forest
from vision.experiments.table import METHODS, read, use

INK, MUTED, LINES, PAPER = "#191919", "#666666", "#e2e2e2", "#ffffff"
COLOURS = {"A": "#6b6b6b", "B": "#257de0", "C": "#f47230"}
NAMES = {"A": "A: each picture alone", "B": "B: finds added up", "C": "C: pictures on top of each other"}


def font(size: float) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("segoeui.ttf", "DejaVuSans.ttf"):  # the fonts on Windows and on Ubuntu
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def shares_by(
    title: str, below: str, x_title: str, positions: Sequence[float], names: list[str]
) -> tuple[Image.Image, ImageDraw.ImageDraw, Callable[[float], float], Callable[[float], float]]:
    """An empty chart from 0 to 100 %. Everything is drawn at double size, and save_half halves it."""
    width, height, left, right, top, bottom = 1640, 1040, 130, 60, 190, 150
    picture = Image.new("RGB", (width, height), PAPER)
    pen = ImageDraw.Draw(picture)
    span = max(positions) - min(positions)

    def x_of(position: float) -> float:
        return left + 40 + (position - min(positions)) / span * (width - left - right - 80)

    def y_of(share: float) -> float:
        return height - bottom - share * (height - top - bottom)

    pen.text((left - 90, 28), title, INK, font(36))
    pen.text((left - 90, 78), below, MUTED, font(24))
    for share in (0, 0.2, 0.4, 0.6, 0.8, 1):
        pen.line((left, y_of(share), width - right, y_of(share)), LINES, 2)
        pen.text((left - 16, y_of(share)), f"{100 * share:.0f} %", MUTED, font(24), anchor="rm")
    for position, name in zip(positions, names):
        pen.text((x_of(position), height - bottom + 18), name, MUTED, font(24), anchor="ma")
    pen.text(((left + width - right) / 2, height - 70), x_title, MUTED, font(26), anchor="ma")
    return picture, pen, x_of, y_of


def save_half(picture: Image.Image, path: str) -> None:
    picture.resize((picture.width // 2, picture.height // 2), Image.LANCZOS).save(path)


def chart(
    path: str,
    title: str,
    below: str,
    x_title: str,
    positions: Sequence[float],
    names: list[str],
    results: list[dict[str, tuple[np.ndarray, float]]],
) -> None:
    """Draws the share found, with one line per method and the 95 % intervals."""
    picture, pen, x_of, y_of = shares_by(title, below, x_title, positions, names)
    x = 40
    for method in METHODS:
        pen.line((x, 146, x + 44, 146), COLOURS[method], 6)
        pen.text((x + 58, 130), NAMES[method], INK, font(26))
        x += 110 + pen.textlength(NAMES[method], font(26))
    for offset, method in zip((-9, 0, 9), METHODS):  # side by side, so that the intervals do not overlap
        points = []
        for position, result in zip(positions, results):
            found, _ = result[method]
            low, high = wilson(found.sum(), len(found))
            x = x_of(position) + offset
            pen.line((x, y_of(low), x, y_of(high)), COLOURS[method], 3)
            points.append((x, y_of(found.mean())))
        pen.line(points, COLOURS[method], 5, joint="curve")
        for x, y in points:
            pen.ellipse((x - 10, y - 10, x + 10, y + 10), COLOURS[method], PAPER, 3)
    save_half(picture, path)


def visible(path: str, lines: list[dict[str, Any]]) -> None:
    """Draws how much of the person the camera sees. Each dot is one forest, and the line is the mean."""
    forests: dict[int, list[float]] = {}
    for line in lines:
        forests.setdefault(line["density"], []).append(line["mean"])
    densities = sorted(forests)
    picture, pen, x_of, y_of = shares_by(
        "How much of the person the camera sees",
        "Each dot is a forest: the mean of all pictures of the person. "
        f"{len(forests[densities[0]])} forests at each density. Simulated.",
        "Trees per hectare",
        densities,
        [str(density) for density in densities],
    )
    for density in densities:
        for i, share in enumerate(forests[density]):
            x, y = x_of(density) + (i % 5 - 2) * 9, y_of(share)  # a little apart, so that the dots can be counted
            pen.ellipse((x - 7, y - 7, x + 7, y + 7), "#a9c9f1", PAPER, 2)
    means = [(x_of(density), y_of(np.mean(forests[density]))) for density in densities]
    pen.line(means, COLOURS["B"], 5, joint="curve")
    for density, (x, y) in zip(densities, means):
        pen.ellipse((x - 10, y - 10, x + 10, y + 10), COLOURS["B"], PAPER, 3)
        pen.text((x + 34, y - 30), f"{100 * np.mean(forests[density]):.0f} %", INK, font(26), anchor="lm")
    save_half(picture, path)


def on_the_field(picture: np.ndarray, pose: Pose) -> np.ndarray:
    """The part of a picture that shows compare.FIELD, as seen from directly above."""
    u, v = place_to_pixel(CAMERA, pose, *FIELD.places())
    return picture[np.clip(v, 0, CAMERA.height - 1).astype(int), np.clip(u, 0, CAMERA.width - 1).astype(int)]


def beside_each_other(path: str, place: Place, panels: Sequence[tuple[str, np.ndarray]]) -> None:
    """Draws the 11 x 9 m around a place from each picture of compare.FIELD, with a ring around the place."""
    north, east = place
    row = int(np.clip((north - FIELD.north[0] - 4.5) / FIELD.cell, 0, FIELD.shape[0] - 150))
    column = int(np.clip((east - FIELD.east[0] - 5.5) / FIELD.cell, 0, FIELD.shape[1] - 183))
    centre = ((east - FIELD.east[0]) / FIELD.cell - column, (north - FIELD.north[0]) / FIELD.cell - row)
    scale, gap, head = 2, 20, 44
    wide, tall = 183 * scale, 150 * scale
    sheet = Image.new("RGB", (3 * wide + 2 * gap, tall + head), PAPER)
    pen = ImageDraw.Draw(sheet)
    for i, (text, picture) in enumerate(panels):
        cut = np.clip(picture[row : row + 150, column : column + 183], 0, 255).astype(np.uint8)
        # The rows go north, and north is up in the figure.
        shown = Image.fromarray(cut[::-1]).resize((wide, tall), Image.LANCZOS)
        x = i * (wide + gap)
        sheet.paste(shown, (x, head))
        u, v = x + centre[0] * scale, head + tall - centre[1] * scale
        pen.ellipse((u - 36, v - 36, u + 36, v + 36), None, PAPER, 2)
        pen.text((x, 10), text, INK, font(19))
    sheet.save(path)


def idea(path: str, seed: int, density: int) -> None:
    """Draws one picture, all the pictures combined, and the same place without trees."""
    forest = make_forest(seed, density)
    rng = np.random.default_rng([seed, 5])
    poses = fly(rng, step=2.0, nose_down=0.0)
    shots = [draw(forest, CAMERA, pose, rng) for pose in poses]
    pictures = [shot.picture for shot in shots]
    _, combined = search(CAMERA, pictures, look(CAMERA, pictures, ALTITUDE), poses, FIELD)

    whole = max(shot.person_pixels for shot in shots)
    seen = {
        i: shot.person_visible / shot.person_pixels for i, shot in enumerate(shots) if shot.person_pixels > whole / 2
    }
    typical = sorted(seen, key=seen.get)[len(seen) // 2]
    bare = draw(make_forest(seed, 0), CAMERA, poses[typical], np.random.default_rng(0)).picture

    beside_each_other(
        path,
        forest.person_place,
        (
            (
                f"One picture, person {100 * seen[typical]:.0f} % visible",
                on_the_field(shots[typical].picture, poses[typical]),
            ),
            (f"{len(seen)} pictures of the place combined", combined),
            ("The same place without trees", on_the_field(bare, poses[typical])),
        ),
    )
    print(
        f"seed {seed}, {density} trees per hectare, {forest.clothes} jacket, "
        f"visible in the {len(seen)} pictures: {min(seen.values()):.0%} to {max(seen.values()):.0%}, "
        f"typical {seen[typical]:.0%}"
    )


def draw_route(path: Path, flight: Track, corners: Sequence[Place]) -> None:
    """Draws the flight from above, north up, with the lines it should follow."""
    size, margin, top = 1400, 150, 170
    wanted = np.array(corners, dtype=float)
    low = np.minimum(wanted.min(axis=0), [flight.north.min(), flight.east.min()]) - 3
    high = np.maximum(wanted.max(axis=0), [flight.north.max(), flight.east.max()]) + 3
    scale = (size - 2 * margin) / (high - low).max()
    picture = Image.new("RGB", (size, size + top - margin), PAPER)
    pen = ImageDraw.Draw(picture)

    def on_page(north: np.ndarray, east: np.ndarray) -> list[tuple[float, float]]:
        return [(margin + (e - low[1]) * scale, top + (high[0] - n) * scale) for n, e in zip(north, east)]

    pen.text((60, 28), "The route from above", INK, font(36))
    pen.line((60, 104, 104, 104), MUTED, 3)
    pen.text((118, 88), "the plan", INK, font(26))
    pen.line((260, 104, 304, 104), COLOURS["B"], 6)
    pen.text((318, 88), "true position of the drone", INK, font(26))
    pen.line(on_page(*wanted.T), MUTED, 3)
    pen.line(on_page(flight.north, flight.east), COLOURS["B"], 5, joint="curve")
    for (north, east), (x, y) in zip(corners[:-1], on_page(*wanted[:-1].T)):
        pen.ellipse((x - 8, y - 8, x + 8, y + 8), PAPER, INK, 3)
        if len(corners) > 6:  # no room for the labels
            continue
        above = north > wanted[:, 0].mean()
        pen.text(
            (x, y + (-22 if above else 22)),
            f"{north:.0f} m north, {east:.0f} m east",
            MUTED,
            font(24),
            anchor="mb" if above else "ma",
        )
    picture.resize((picture.width // 2, picture.height // 2), Image.LANCZOS).save(path)


def draw_coverage(path: Path, pictures: np.ndarray, track: Track) -> None:
    """Draws how many pictures each square metre of the field is in, north up. Places in no picture are orange."""
    size, margin, top = 1400, 150, 170
    scale = (size - 2 * margin) / max(pictures.shape)
    most = pictures.max()
    share = pictures[::-1, :, None] / most  # row 0 is the south edge
    low, high = np.array([222, 235, 250]), np.array([37, 90, 165])
    colours = np.where(pictures[::-1, :, None] > 0, low + share * (high - low), [244, 114, 48])
    field = Image.fromarray(colours.astype(np.uint8)).resize(
        (round(pictures.shape[1] * scale), round(pictures.shape[0] * scale)), Image.NEAREST
    )
    picture = Image.new("RGB", (size, size + top - margin), PAPER)
    picture.paste(field, (margin, top))
    pen = ImageDraw.Draw(picture)
    pen.text((60, 28), "How many pictures each place is in", INK, font(36))
    x = 60
    for colour, text in ((COLOURS["C"], "not seen"), (tuple(low), "1"), (tuple(high), f"{most}")):
        pen.rectangle((x, 92, x + 32, 116), colour)
        pen.text((x + 44, 88), text, INK, font(26))
        x += 84 + pen.textlength(text, font(26))
    pen.line((x, 104, x + 44, 104), INK, 3)
    pen.text((x + 58, 88), "true way of the drone", INK, font(26))
    pen.line(
        [
            (margin + east * scale, top + (pictures.shape[0] - north) * scale)
            for north, east in zip(track.north, track.east)
        ],
        INK,
        3,
    )
    pen.text(
        (margin, top + field.height + 14),
        f"The field is {pictures.shape[1]} m wide and {pictures.shape[0]} m long. North is up.",
        MUTED,
        font(24),
    )
    picture.resize((picture.width // 2, picture.height // 2), Image.LANCZOS).save(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    kinds = parser.add_subparsers(dest="kind", required=True)
    one = kinds.add_parser("idea")
    one.add_argument("--seed", type=int, required=True)
    one.add_argument("--density", type=int, required=True)
    one.add_argument("out")
    for name in ("density", "errors"):
        kind = kinds.add_parser(name)
        kind.add_argument("tuning")
        kind.add_argument("final")
        kind.add_argument("out")
    one = kinds.add_parser("visible")
    one.add_argument("lines")
    one.add_argument("out")
    arguments = parser.parse_args()
    if arguments.kind == "idea":
        idea(arguments.out, arguments.seed, arguments.density)
        return
    if arguments.kind == "visible":
        with open(arguments.lines) as file:
            visible(arguments.out, [json.loads(line) for line in file])
        return
    final = read(arguments.final)
    results = use(read(arguments.tuning), final)
    forests = len(next(iter(results.values()))["A"][0])
    # Only the drawn forests have the visible share of the ground.
    drawn = "ground_visible" in next(iter(final.values()))[0]
    below = (
        f"{forests} {'drawn' if drawn else 'simulated'} forests at each point. The upright lines are 95 % intervals. "
        "The limit was set in other forests."
    )
    if arguments.kind == "density":
        keys = [key for key in results if key[1] == "none"]
        chart(
            arguments.out,
            "Share of persons found as the forest gets denser",
            below,
            "Trees per hectare",
            [key[0] for key in keys],
            [str(key[0]) for key in keys],
            [results[key] for key in keys],
        )
    else:
        keys = [key for key in results if key[1] == "none" or key[1].startswith("position")]
        names = ["0" if key[1] == "none" else key[1].split()[1] for key in keys]
        chart(
            arguments.out,
            f"When the drone is wrong about its position ({keys[0][0]} trees per hectare)",
            below,
            "Error in metres, new for each picture (standard deviation). The steps are not equal.",
            list(range(len(keys))),
            names,
            [results[key] for key in keys],
        )


if __name__ == "__main__":
    main()
