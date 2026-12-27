"""The film about the project, in about a minute.

    bash scripts/make-film

Everything in it comes from flights that were flown and results that were counted. outside.py has drawn
the scenes that are seen from outside. film.py has the layout, and what a place in it means.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from evaluate import counted, summary
from figures import COLOURS, INK, LINES, MUTED, PAPER
from film import HEIGHT, RATE, WIDTH, Film, Pen, empty, film_file, pixels
from finder import CAMERA, SMALLER
from finding import Grid, look, search
from geometry import place_to_pixel
from table import read, use

RESULTS = Path(__file__).parent.parent / "docs/resultater"
JACKETS = "red", "yellow", "white", "blue", "green", "brown", "black", "grey"
BAND = 116  # how high the dark band with a caption is
FADE = 10  # pictures from one scene to the next
AROUND, CELL = 4.0, 0.0215  # metres around the person in the scene with the three ways, and metres in a pixel


def joined(scenes):
    last = None
    for scene in scenes:
        before = last
        for i, picture in enumerate(scene):
            last = Image.blend(before, picture, (i + 1) / (FADE + 1)) if before and i < FADE else picture
            yield last


def spread(things, number):
    """Each thing again and again, so that together they fill number places."""
    return (things[i * len(things) // number] for i in range(number))


def caption(picture, text, small=""):
    """Two lines at the bottom, on a dark band."""
    below = picture.crop(pixels(0, HEIGHT - BAND, WIDTH, HEIGHT))
    picture.paste(Image.blend(below, Image.new("RGB", below.size, INK), 0.72), pixels(0, HEIGHT - BAND))
    pen = Pen(picture)
    pen.text((44, HEIGHT - 104), text, PAPER, 31)
    pen.text((44, HEIGHT - 53), small, "#d0d0d0", 21)
    return picture


def from_outside(folder, *captions):
    """The pictures in the folder. Each caption gets the same share of the time."""
    paths = sorted(folder.glob("*.jpg"))
    for path, words in zip(paths, spread(captions, len(paths))):
        yield caption(Image.open(path).convert("RGB").resize(pixels(WIDTH, HEIGHT), Image.LANCZOS), *words)


def the_search(film, dive):
    """What the drone sees, and a dive to the person when the drone finds one."""
    def after(k):
        if film.right[k]:
            metres = min(np.hypot(film.finds[k]["north"] - person["north"], film.finds[k]["east"] - person["east"]) for person in film.persons)
            yield from from_outside(dive, ("Here is the person.", f"The drone reported a place {metres:.2f} metres away. This is an easy one: red, and out in the open."))
    yield from film.pictures(hold=lambda right: RATE if right else RATE // 2, after=after)


def three_ways(film, person):
    """The place of the person, picture by picture: A looks at one, B adds the traces, C adds the pictures."""
    grid = Grid((person["north"] - AROUND, person["north"] + AROUND), (person["east"] - AROUND, person["east"] + AROUND), CELL)
    seen = []
    for frame in film.frames:
        pose = film.poses.at(frame["time"])
        if pose.altitude > 39 and abs(pose.north - person["north"]) < 8 and abs(pose.east - person["east"]) < 14:
            picture = np.asarray(Image.open(film.folder / frame["file"]).reduce(SMALLER))
            seen.append((picture, look(CAMERA, [picture], pose.altitude)[0], pose))
    steps = []
    for n in range(1, len(seen) + 1):
        one = search(CAMERA, *zip(seen[n - 1]), grid)[1]
        scores, together = search(CAMERA, *zip(*seen[:n]), grid)
        steps.append((one, scores["B"], together))
    brightest = steps[-1][1].max()
    # A is right if one picture is enough, so the last thing to see is the picture where the person was clearest.
    best = max(range(len(seen)), key=lambda n: search(CAMERA, *zip(seen[n]), grid)[0]["A"].max())
    counts = use(read(RESULTS / "skov-justering.jsonl"), read(RESULTS / "skov-maaling.jsonl"))[300, "none"]

    def sheet(n, with_numbers):
        one, traces, together = steps[n]
        if with_numbers:
            one = steps[best][0]
        picture = empty()
        pen = Pen(picture)
        pen.text((44, 24), "Three ways to search", INK, 34)
        pen.text((44, 78), f"The same spot on the ground, seen {n + 1} times while the drone flies past", MUTED, 21)
        for i, (method, words, view) in enumerate((
                ("A", "Look at one picture at a time", one),
                ("B", "Add up the weak traces", np.repeat(np.clip(traces / brightest, 0, 1)[..., None] * 255, 3, axis=2)),
                ("C", "Combine the pictures first", together))):
            x = 44 + i * 408
            picture.paste(Image.fromarray(view[::-1].astype(np.uint8)).resize(pixels(376, 376), Image.LANCZOS), pixels(x, 132))
            pen.text((x, 516), words, INK, 21)
            if with_numbers:
                share = counts[method][0].mean()
                pen.box((x, 562, x + 376, 572), LINES)
                pen.box((x, 562, x + 376 * share, 572), COLOURS[method])
                pen.text((x, 578), f"found {100 * share:.0f} %", INK, 31)
        if with_numbers:
            pen.text((44, 652), f"Persons found in {len(counts['A'][0])} simulated forests with 300 trees per hectare. Each limit was set for one false alarm per hectare.", MUTED, 21)
        return picture

    yield from (sheet(n, False) for n in spread(range(len(steps)), 5 * RATE))
    yield from [sheet(len(steps) - 1, True)] * (4 * RATE)


def side_by_side(rows, seed, number=6 * RATE):
    """The same forest on four flights, from 9 seconds before the first person is found to 9 after."""
    parts = []
    for name, words, runs in rows:
        flights = flown(name)
        folder = next(flight["folder"] for flight in flights if flight["seed"] == seed)
        got = [flight["finds"] for flight in flights if flight["seed"] < 2010]
        film = Film(runs / folder, 1)
        person = film.persons[0]
        middle = min(film.frames, key=lambda frame: distance(film.poses.at(frame["time"]), person))["time"]
        parts.append((film, words, f"found {sum(f['found'] for f in got)} of {sum(f['persons'] for f in got)}",
                      [frame for frame in film.frames if abs(frame["time"] - middle) <= 9]))

    def cell(film, words, result, frame):
        view = film.picture(frame, []).crop(pixels(0, 90, 960, 630)).resize(pixels(WIDTH / 2, HEIGHT / 2), Image.LANCZOS)
        pen = Pen(view)
        pen.text((20, 10), words, PAPER, 24, edge=2)
        pen.text((20, HEIGHT / 2 - 50), result, PAPER, 24, edge=2)
        return view

    for i in range(number):
        picture = empty()
        for k, (film, words, result, frames) in enumerate(parts):
            picture.paste(cell(film, words, result, frames[i * len(frames) // number]), pixels(k % 2 * WIDTH / 2, k // 2 * HEIGHT / 2))
        pen = Pen(picture)
        pen.line([(WIDTH / 2, 0), (WIDTH / 2, HEIGHT)], PAPER, 4)
        pen.line([(0, HEIGHT / 2), (WIDTH, HEIGHT / 2)], PAPER, 4)
        yield picture


def everybody(runs, across=10):
    """The person in each forest, first with those that the colours gave away, then with those that the model found."""
    assert [flight["seed"] for flight in flown("skov")] == [flight["seed"] for flight in flown("skov-model")]
    colours, model = ([flight["finds"]["found"] > 0 for flight in flown(name)] for name in ("skov", "skov-model"))
    views = [portrait(runs / flight["folder"]) for flight in flown("skov-model")]
    side = (WIDTH - 88 + 8) / across - 8

    def sheet(shown, found, words):
        picture = empty()
        pen = Pen(picture)
        pen.text((44, 24), f"The same {len(views)} forests, one person in each", INK, 34)
        pen.text((44, 78), "Each in the clearest picture from before the trained model reported the person. The faded ones were not found.", MUTED, 21)
        for k, view in enumerate(views[:shown]):
            x, y = 44 + k % across * (side + 8), 132 + k // across * (side + 8)
            seen = view.resize(pixels(side, side), Image.LANCZOS)
            picture.paste(seen if found[k] else Image.blend(seen, Image.new("RGB", seen.size, PAPER), 0.75), pixels(x, y))
        if words:
            pen.text((44, 550), f"{words}: found {sum(found)} of {len(found)}", INK, 40)
        return picture

    yield from (sheet(n + 1, [True] * len(views), "") for n in spread(range(len(views)), 2 * RATE))
    yield from [sheet(len(views), colours, "Looking for odd colours")] * (3 * RATE)
    yield from [sheet(len(views), model, "A trained model")] * (4 * RATE)


def portrait(folder):
    """The person in the picture that the find points at, or in the one where the drone was closest to it."""
    film = Film(folder, 1)
    person, = film.persons
    if any(film.right):
        file = film.finds[film.right.index(True)]["file"]
    else:
        file = min(film.frames, key=lambda frame: distance(film.poses.at(frame["time"]), person))["file"]
    time = next(frame["time"] for frame in film.frames if frame["file"] == file)
    u, v = (SMALLER * pixel for pixel in place_to_pixel(CAMERA, film.poses.at(time), person["north"], person["east"]))
    picture = Image.open(folder / file).convert("RGB")
    left, top = (round(np.clip(at - 40, 0, length - 80)) for at, length in zip((u, v), picture.size))
    return picture.crop((left, top, left + 80, top + 80))


def flown(name):
    return counted([json.loads(line) for line in (RESULTS / f"ture/{name}.jsonl").read_text().splitlines()])[0]


def distance(pose, place):
    return float(np.hypot(pose.north - place["north"], pose.east - place["east"]))


def ending(land):
    flights = flown("skov")
    got, model = summary(flights), summary(flown("skov-model"))
    found = {flight["finds"]["jackets"][0] for flight in flights if flight["finds"]["found"]}
    missed = {flight["finds"]["jackets"][0] for flight in flights if not flight["finds"]["found"]}
    assert not found & missed  # or the last sentence is wrong
    yield from from_outside(
        land,
        (f"By colour: {got['found'].split()[0]} of {got['flights']} found, and {got['false_alarms'] / got['flights']:.1f} false alarms per flight.",
         f"Every {in_words(found)} jacket, and no {in_words(missed)} one."),
        (f"With the model: {model['found'].split()[0]} of {model['flights']} found, and {model['false_alarms'] / model['flights']:.1f} false alarms per flight.",
         "In simulated forests like the ones it was trained in. How well it does in a real forest is not measured."))


def in_words(jackets):
    *most, last = (jacket for jacket in JACKETS if jacket in jackets)
    return f"{', '.join(most)} or {last}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flight", type=Path, help="the flight to follow")
    parser.add_argument("scenes", type=Path, help="the folder with the pictures from outside")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    runs, film = arguments.flight.parent, Film(arguments.flight, 12)
    rows = [("skov", "Ordinary weather", runs), ("vind", "Wind, 8 m/s", runs), ("svagt-lys", "Dim light", runs),
            ("tre-personer", "Three persons", runs)]
    film_file(arguments.out, joined([
        from_outside(arguments.scenes / "take_off", ("A person is missing in the forest.", "A drone takes off to search. Everything here is simulated.")),
        from_outside(arguments.scenes / "follow", ("It flies by itself, 40 metres above the ground.", "Four pictures a second for ten minutes.")),
        the_search(film, arguments.scenes / "dive"),
        three_ways(film, film.persons[0]),
        side_by_side(rows, film.config["seed"]),
        everybody(runs),
        ending(arguments.scenes / "land"),
    ]))


if __name__ == "__main__":
    main()
