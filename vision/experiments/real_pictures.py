"""Compares methods A, B and C on real pictures of a real forest.

    python3 -m vision.experiments.real_pictures --out ~/drone-data/real.jsonl
    python3 -m vision.experiments.real_pictures --show SET8 docs/pictures/real-forest.png

The pictures are by Nathan, Kurmi, Schedl and Bimber (https://zenodo.org/records/5680949, CC BY, article:
https://arxiv.org/abs/2111.06959). Each of the 20 sets has ten pictures taken at the same moment by ten cameras 1 m
apart, and one combined picture made by the authors. The camera positions are not published, so each picture is aligned
with the authors' combined picture. Everything after that is done by this program.

The people were marked by hand (docs/results/real-persons.json), and so was a lamp that the authors put on the ground.
The lamp is ignored, because there would be none in a search.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # see compare.py

import cv2
import numpy as np

from vision import PROJECT
from vision.drone.finding import PERSON_WIDTH, average_nearby, oddness

SETS = Path.home() / "drone-data/aos/sets/data"
MARKED = PROJECT / "docs/results/real-persons.json"
SIZE = 1024  # pixels, both ways
SMALLER = 2  # as in finder.py
DARK = 80  # mean brightness. The sets are either 40-47 or 113-133, so none is near the limit.
# Degrees that each camera is turned relative to the middle one, C4. They are the same in all sets, and were found by
# trying every second degree from -14 to 14.
TURNED = (-2, 0, -2, 0, 0, -4, 0, -2, -2, -2)
LEAST = 4  # pictures that must cover a place for it to count
FOUND_WITHIN, APART = 1.0, 1.5  # metres
MOST = 25  # finds saved for each set


def read(path: Path) -> np.ndarray:
    """Reads a picture. A few sets were cropped by hand and are a little smaller, so they are scaled to the full
    size."""
    picture = cv2.imread(str(path))
    if picture.shape[:2] != (SIZE, SIZE):
        picture = cv2.resize(picture, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
    return picture.astype(np.float32)


def details(picture: np.ndarray) -> np.ndarray:
    """The fine texture, with the same contrast everywhere, so that light and shade do not decide the fit."""
    grey = cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    grey = grey - cv2.GaussianBlur(grey, (0, 0), 8)
    return grey / (np.sqrt(cv2.GaussianBlur(grey * grey, (0, 0), 20)) + 3)


def fit(picture: np.ndarray, combined: np.ndarray, turned: float) -> np.ndarray:
    """The 3 x 3 matrix from a pixel in the combined picture to the same place in this one.

    A Fourier transform first gives the shift with the best match, over all shifts at once. OpenCV then adjusts all
    eight parameters from there.
    """
    turn = cv2.getRotationMatrix2D((SIZE / 2, SIZE / 2), turned, 1)
    straight = cv2.warpAffine(picture, turn, (SIZE, SIZE), borderValue=picture.mean(axis=(0, 1)).tolist())
    room = (2 * SIZE, 2 * SIZE)
    agree = np.fft.irfft2(np.fft.rfft2(details(combined), room) * np.conj(np.fft.rfft2(details(straight), room)))
    down, right = (int(i) - (2 * SIZE if i > SIZE else 0) for i in np.unravel_index(np.argmax(agree), room))
    forwards = np.vstack([turn, [0, 0, 1]])
    forwards[:2, 2] += right, down

    half = np.diag([0.5, 0.5, 1])  # converts to half size, which is accurate enough and faster
    small = [cv2.resize(details(p), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) for p in (combined, picture)]
    guess = np.linalg.inv(half @ forwards @ np.linalg.inv(half)).astype(np.float32)
    enough = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-6)
    _, matrix = cv2.findTransformECC(*small, guess / guess[2, 2], cv2.MOTION_HOMOGRAPHY, enough, None, 3)
    return np.linalg.inv(half) @ matrix @ half


def seen_from_the_middle(values: np.ndarray, matrix: np.ndarray, size: int) -> np.ndarray:
    return cv2.warpPerspective(values, matrix, (size, size), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)


def score_maps(
    pictures: list[np.ndarray], matrices: list[np.ndarray], scale: float
) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray]:
    """The same three methods as finding.search, with a matrix for each picture instead of a pose. scale is in pixels
    per metre."""
    size, window = pictures[0].shape[0], round(PERSON_WIDTH * scale)
    strongest, total, times = (np.zeros((size, size)) for _ in range(3))
    colours = np.zeros((size, size, 3))
    for picture, matrix in zip(pictures, matrices, strict=True):
        inside = seen_from_the_middle(np.ones((size, size), np.float32), matrix, size) > 0.99
        odd = seen_from_the_middle(oddness(picture, 1 / scale).astype(np.float32), matrix, size)
        score = average_nearby(odd * inside, window)
        strongest = np.maximum(strongest, score)
        total += score
        times += inside
        colours += seen_from_the_middle(picture, matrix, size) * inside[..., None]
    combined = colours / np.maximum(times, 1)[..., None]
    maps = {
        "A": strongest,
        "B": total / np.maximum(times, 1),
        "C": average_nearby(oddness(combined, 1 / scale), window),
    }
    return {method: np.where(times >= LEAST, score, -np.inf) for method, score in maps.items()}, times, combined


def judge(
    score: np.ndarray, people: list[np.ndarray], leave_out: list[np.ndarray], scale: float
) -> list[tuple[float, int | None]]:
    """The finds in falling order: (score, index of the person or None). Positions are (right, down) in pixels.

    leave_out has the places that count neither as found nor as a false alarm: the lamp, and people who are in too few
    pictures.
    """
    left, finds, seen = score.copy(), [], set()
    down, right = np.indices(score.shape)

    def near(place: np.ndarray | tuple[np.integer, np.integer], metres: float) -> np.ndarray:
        return np.hypot(right - place[0], down - place[1]) < metres * scale

    for place in leave_out:
        left[near(place, APART)] = -np.inf
    for _ in range(MOST):
        y, x = np.unravel_index(np.argmax(left), left.shape)
        if left[y, x] == -np.inf:
            break
        strength = float(left[y, x])
        left[near((x, y), APART)] = -np.inf
        away = [np.hypot(x - person[0], y - person[1]) / scale for person in people]
        who = int(np.argmin(away)) if away and min(away) < FOUND_WITHIN else None
        if who is None and away and min(away) < APART or who in seen:
            continue  # the edge of a person is neither a new person nor a false alarm
        seen |= {who} - {None}
        finds.append((round(strength, 2), who))
    return finds


def pixels_per_metre(matrices: list[np.ndarray]) -> float:
    """The scale, from how far the ground moves in the picture between neighbouring cameras, which are 1 m apart."""
    middle = np.array([matrix @ [SIZE / 2, SIZE / 2, 1] for matrix in matrices])
    right, down = (np.polyfit(range(len(matrices)), middle[:, i] / middle[:, 2], 1)[0] for i in (0, 1))
    return float(np.hypot(right, down))


def smaller(picture: np.ndarray) -> np.ndarray:
    return cv2.resize(picture, None, fx=1 / SMALLER, fy=1 / SMALLER, interpolation=cv2.INTER_AREA)


def prepare(name: str) -> tuple[list[np.ndarray], list[np.ndarray], np.ndarray, float]:
    """The ten pictures and the authors' combined one in half size, the matrices, and pixels per metre."""
    folder = SETS / name
    combined = read(next(path for path in folder.iterdir() if path.stem.lower() == "integral"))
    pictures = [read(folder / f"C{i}.png") for i in range(10)]
    half = np.diag([1 / SMALLER, 1 / SMALLER, 1])
    matrices = [fit(picture, combined, turned) for picture, turned in zip(pictures, TURNED)]
    return (
        [smaller(picture) for picture in pictures],
        [half @ matrix @ np.linalg.inv(half) for matrix in matrices],
        smaller(combined),
        pixels_per_metre(matrices) / SMALLER,
    )


def lamp_moves(pictures: list[np.ndarray], matrices: list[np.ndarray], lamp: np.ndarray, scale: float) -> list[float]:
    """The error of the alignment: metres from the lamp in each picture to the median of them all. Pictures in which it
    is hidden are left out."""
    places, half = [], round(scale)
    x, y = (max(round(float(value)), half) for value in lamp)
    for picture, matrix in zip(pictures, matrices):
        light = seen_from_the_middle(picture, matrix, len(picture)).min(axis=2)[
            y - half : y + half, x - half : x + half
        ]
        if light.max() > 150:  # the lamp is white, and nothing else in the forest is
            down, right = np.nonzero(light > 0.8 * light.max())
            places.append((right.mean(), down.mean()))
    if len(places) < 3:
        return []
    return list(np.hypot(*(np.array(places) - np.median(places, axis=0)).T) / scale)


def one_set(name: str, marked: dict[str, Any]) -> dict[str, Any]:
    pictures, matrices, theirs, scale = prepare(name)
    maps, times, ours = score_maps(pictures, matrices, scale)
    everywhere = times >= 8
    agree = np.corrcoef(details(ours.astype(np.float32))[everywhere], details(theirs)[everywhere])[0, 1]
    people = [np.array(person) / SMALLER for person in marked["people"]]
    within = [times[min(int(y), SIZE // SMALLER - 1), int(x)] >= LEAST for x, y in people]
    lamp = np.array(marked["lamp"]) / SMALLER
    leave_out = [lamp] + [person for person, inside in zip(people, within) if not inside]
    people = [person for person, inside in zip(people, within) if inside]
    return {
        "set": name,
        "dark": bool(pictures[4].mean() < DARK),
        "pixels_per_metre": round(scale * SMALLER, 1),
        "people": len(people),
        "outside": within.count(False),
        "fits_theirs": round(float(agree), 3),
        "lamp_moves_m": [round(float(metres), 2) for metres in lamp_moves(pictures, matrices, lamp, scale)],
        "finds": {method: judge(score, people, leave_out, scale) for method, score in maps.items()},
    }


def found_at(lines: list[dict[str, Any]], method: str, false_alarms: int) -> int:
    """The number of people found with the lowest threshold that gives at most this many false alarms."""
    finds = sorted(((score, who is not None) for line in lines for score, who in line["finds"][method]), reverse=True)
    wrong = found = 0
    for _, right in finds:
        wrong += not right
        if wrong > false_alarms:
            break
        found += right
    return found


def table(lines: list[dict[str, Any]]) -> None:
    moves = [metres for line in lines for metres in line["lamp_moves_m"]]
    print(
        f"Pixels per metre: {min(line['pixels_per_metre'] for line in lines)} "
        f"to {max(line['pixels_per_metre'] for line in lines)}"
    )
    print(
        f"The lamp moves {np.median(moves):.2f} m in the middle and {np.percentile(moves, 90):.2f} m at 90 % "
        f"({len(moves)} pictures)"
    )
    for name, some in (
        ("all", lines),
        ("dark", [line for line in lines if line["dark"]]),
        ("bright", [line for line in lines if not line["dark"]]),
    ):
        print(
            f"\n{name}: {len(some)} sets, {sum(line['people'] for line in some)} people in at least {LEAST} pictures\n"
        )
        print("| False alarms in all | A | B | C |\n|---|---|---|---|")
        for allowed in (0, 1, 2, 5, 10, 20):
            print(
                f"| at most {allowed} | " + " | ".join(str(found_at(some, method, allowed)) for method in "ABC") + " |"
            )


def show(name: str, marked: dict[str, Any], path: str) -> None:
    """Draws the middle picture beside all ten combined, a little brighter, with a ring around each person."""
    from PIL import Image, ImageDraw

    from vision.film.figures import INK, PAPER, font

    pictures, matrices, _, scale = prepare(name)
    _, _, ours = score_maps(pictures, matrices, scale)
    side, head, gap = SIZE // SMALLER, 40, 16
    sheet = Image.new("RGB", (2 * side + gap, side + head), PAPER)
    pen = ImageDraw.Draw(sheet)
    for i, (text, picture) in enumerate((("One picture", pictures[4]), ("Ten pictures combined", ours))):
        x = i * (side + gap)
        pen.text((x, 8), text, INK, font(19))
        sheet.paste(Image.fromarray(np.clip(1.6 * picture[..., ::-1], 0, 255).astype(np.uint8)), (x, head))
        for right, down in np.array(marked["people"]) / SMALLER:
            pen.ellipse((x + right - 22, head + down - 22, x + right + 22, head + down + 22), None, PAPER, 2)
    sheet.save(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--show", nargs=2, metavar=("SET", "PICTURE"))
    arguments = parser.parse_args()
    if not arguments.out:
        parser.error("say where to write with --out")
    marked = json.loads(MARKED.read_text())
    if arguments.show:
        name, path = arguments.show
        show(name, marked[name], path)
        return
    with ProcessPoolExecutor(2) as pool:
        lines = list(pool.map(one_set, marked, marked.values()))
    arguments.out.write_text("".join(json.dumps(line) + "\n" for line in lines))
    table(lines)


if __name__ == "__main__":
    main()
