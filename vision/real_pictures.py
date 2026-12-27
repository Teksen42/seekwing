"""Methods A, B and C on real pictures over a real forest.

    python3 vision/real_pictures.py --out ~/drone-data/real.jsonl
    python3 vision/real_pictures.py --show SET8 docs/billeder/rigtig-skov.png

The pictures are by Nathan, Kurmi, Schedl and Bimber (https://zenodo.org/records/5680949, CC BY 4.0,
article: https://arxiv.org/abs/2111.06959). Each of the 20 sets is ten pictures taken at the same
moment by ten cameras 1 m apart, and one combined picture made by the authors. It does not say
where the cameras were, so each picture is moved until it fits the authors' combined picture.
Everything after that is our own.

The people were marked by hand (docs/resultater/rigtige-personer.json), and so was a lamp that the
authors put on the ground. The lamp is left out: a search has none.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # see compare.py

import cv2
import numpy as np

from finding import PERSON_WIDTH, average_nearby, oddness

SETS = Path.home() / "drone-data/aos/sets/data"
MARKED = Path(__file__).parents[1] / "docs/resultater/rigtige-personer.json"
SIZE = 1024  # pixels, both ways
SMALLER = 2  # as in finder.py
# Not given in the article. A person's shoulders are about 25 pixels wide in the full picture.
PIXELS_PER_METRE = 50 / SMALLER
# Degrees each camera is turned from the middle one, C4. The same in all sets, found by trying every
# second degree from -14 to 14.
TURNED = (-2, 0, -2, 0, 0, -4, 0, -2, -2, -2)
LEAST = 4  # pictures that must reach a place
FOUND_WITHIN, APART = 1.0, 1.5  # metres
MOST = 25  # finds in each set


def read(path):
    """A few sets were cut by hand and are a little smaller. They are stretched back."""
    picture = cv2.imread(str(path))
    if picture.shape[:2] != (SIZE, SIZE):
        picture = cv2.resize(picture, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC)
    return picture.astype(np.float32)


def details(picture):
    """Only the fine pattern, equally strong everywhere, so that light and shade do not decide the fit."""
    grey = cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY)
    grey = grey - cv2.GaussianBlur(grey, (0, 0), 8)
    return grey / (np.sqrt(cv2.GaussianBlur(grey * grey, (0, 0), 20)) + 3)


def fit(picture, combined, turned):
    """The 3 x 3 matrix from a pixel in the combined picture to the same place in this one.

    First the shift where the two patterns agree best, for all shifts at once with a Fourier
    transform. Then OpenCV adjusts all eight numbers from there.
    """
    turn = cv2.getRotationMatrix2D((SIZE / 2, SIZE / 2), turned, 1)
    straight = cv2.warpAffine(picture, turn, (SIZE, SIZE), borderValue=picture.mean(axis=(0, 1)).tolist())
    room = (2 * SIZE, 2 * SIZE)
    agree = np.fft.irfft2(np.fft.rfft2(details(combined), room) * np.conj(np.fft.rfft2(details(straight), room)))
    down, right = (int(i) - (2 * SIZE if i > SIZE else 0) for i in np.unravel_index(np.argmax(agree), room))
    forwards = np.vstack([turn, [0, 0, 1]])
    forwards[:2, 2] += right, down

    half = np.diag([0.5, 0.5, 1])  # half size is enough, and faster
    small = [cv2.resize(details(p), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) for p in (combined, picture)]
    guess = np.linalg.inv(half @ forwards @ np.linalg.inv(half)).astype(np.float32)
    enough = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-6)
    _, matrix = cv2.findTransformECC(*small, guess / guess[2, 2], cv2.MOTION_HOMOGRAPHY, enough, None, 3)
    return np.linalg.inv(half) @ matrix @ half


def seen_from_the_middle(values, matrix, size):
    return cv2.warpPerspective(values, matrix, (size, size), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)


def score_maps(pictures, matrices):
    """The same three methods as finding.search, with a matrix for each picture instead of a pose."""
    size, window = pictures[0].shape[0], round(PERSON_WIDTH * PIXELS_PER_METRE)
    strongest, total, times = (np.zeros((size, size)) for _ in range(3))
    colours = np.zeros((size, size, 3))
    for picture, matrix in zip(pictures, matrices, strict=True):
        inside = seen_from_the_middle(np.ones((size, size), np.float32), matrix, size) > 0.99
        odd = seen_from_the_middle(oddness(picture, 1 / PIXELS_PER_METRE).astype(np.float32), matrix, size)
        score = average_nearby(odd * inside, window)
        strongest = np.maximum(strongest, score)
        total += score
        times += inside
        colours += seen_from_the_middle(picture, matrix, size) * inside[..., None]
    combined = colours / np.maximum(times, 1)[..., None]
    maps = {"A": strongest, "B": total / np.maximum(times, 1),
            "C": average_nearby(oddness(combined, 1 / PIXELS_PER_METRE), window)}
    return {method: np.where(times >= LEAST, score, -np.inf) for method, score in maps.items()}, times, combined


def judge(score, people, lamp):
    """The finds from the strongest: (score, number of the person or None). Pixels and people are (right, down)."""
    left, finds, seen = score.copy(), [], set()
    down, right = np.indices(score.shape)
    def near(place, metres):
        return np.hypot(right - place[0], down - place[1]) < metres * PIXELS_PER_METRE
    left[near(lamp, APART)] = -np.inf
    for _ in range(MOST):
        y, x = np.unravel_index(np.argmax(left), left.shape)
        if left[y, x] == -np.inf:
            break
        strength = float(left[y, x])
        left[near((x, y), APART)] = -np.inf
        away = [np.hypot(x - person[0], y - person[1]) / PIXELS_PER_METRE for person in people]
        who = int(np.argmin(away)) if away and min(away) < FOUND_WITHIN else None
        if who is None and away and min(away) < APART or who in seen:
            continue  # the edge of a person is neither a new person nor a false alarm
        seen |= {who} - {None}
        finds.append((round(strength, 2), who))
    return finds


def smaller(picture):
    return cv2.resize(picture, None, fx=1 / SMALLER, fy=1 / SMALLER, interpolation=cv2.INTER_AREA)


def prepare(name):
    """The ten pictures and the authors' combined one in half size, and the matrices that belong to them."""
    folder = SETS / name
    combined = read(next(path for path in folder.iterdir() if path.stem.lower() == "integral"))
    pictures = [read(folder / f"C{i}.png") for i in range(10)]
    half = np.diag([1 / SMALLER, 1 / SMALLER, 1])
    matrices = [half @ fit(picture, combined, turned) @ np.linalg.inv(half) for picture, turned in zip(pictures, TURNED)]
    return [smaller(picture) for picture in pictures], matrices, smaller(combined)


def one_set(name, marked):
    pictures, matrices, theirs = prepare(name)
    maps, times, ours = score_maps(pictures, matrices)
    everywhere = times >= 8
    agree = np.corrcoef(details(ours.astype(np.float32))[everywhere], details(theirs)[everywhere])[0, 1]
    people = [np.array(person) / SMALLER for person in marked["people"]]
    within = [times[min(int(y), SIZE // SMALLER - 1), int(x)] >= LEAST for x, y in people]
    people = [person for person, inside in zip(people, within) if inside]
    return {"set": name, "people": len(people), "outside": within.count(False), "fits_theirs": round(float(agree), 3),
            "finds": {method: judge(score, people, np.array(marked["lamp"]) / SMALLER) for method, score in maps.items()}}


def found_at(lines, method, false_alarms):
    """How many people are found with the lowest threshold that lets at most this many false alarms through."""
    finds = sorted(((score, who is not None) for line in lines for score, who in line["finds"][method]), reverse=True)
    wrong = found = 0
    for _, right in finds:
        wrong += not right
        if wrong > false_alarms:
            break
        found += right
    return found


def show(name, marked, path):
    """The middle picture beside all ten laid together, with a ring around each person. A little brighter."""
    from PIL import Image, ImageDraw

    from figures import INK, PAPER, font

    pictures, matrices, _ = prepare(name)
    _, _, ours = score_maps(pictures, matrices)
    side, head, gap = SIZE // SMALLER, 40, 16
    sheet = Image.new("RGB", (2 * side + gap, side + head), PAPER)
    pen = ImageDraw.Draw(sheet)
    for i, (text, picture) in enumerate((("Ét billede", pictures[4]), ("Ti billeder lagt sammen", ours))):
        x = i * (side + gap)
        pen.text((x, 8), text, INK, font(19))
        sheet.paste(Image.fromarray(np.clip(1.6 * picture[..., ::-1], 0, 255).astype(np.uint8)), (x, head))
        for right, down in np.array(marked["people"]) / SMALLER:
            pen.ellipse((x + right - 22, head + down - 22, x + right + 22, head + down + 22), None, PAPER, 2)
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--show", nargs=2, metavar=("SET", "PICTURE"))
    arguments = parser.parse_args()
    marked = json.loads(MARKED.read_text())
    if arguments.show:
        name, path = arguments.show
        show(name, marked[name], path)
        return
    with ProcessPoolExecutor(4) as pool:
        lines = list(pool.map(one_set, marked, marked.values()))
    arguments.out.write_text("".join(json.dumps(line) + "\n" for line in lines))
    print(f"Our combined picture against theirs: {min(line['fits_theirs'] for line in lines)} to "
          f"{max(line['fits_theirs'] for line in lines)}, where 1 is the same pattern")
    print(f"People in at least {LEAST} pictures: {sum(line['people'] for line in lines)}\n")
    print("| False alarms in all 20 sets | A | B | C |\n|---|---|---|---|")
    for allowed in (0, 1, 2, 5, 10, 20):
        print(f"| at most {allowed} | " + " | ".join(str(found_at(lines, method, allowed)) for method in "ABC") + " |")


if __name__ == "__main__":
    main()
