"""The film about the project, in about a minute.

    bash scripts/make-film

Everything in it comes from flights that were flown and results that were counted. outside.py has drawn
the scenes that are seen from outside. The text is Danish, because the documents are.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from evaluate import counted, summary
from figures import COLOURS, INK, LINES, MUTED, PAPER, font
from film import HEIGHT, RATE, SIZE, WIDTH, Film, danish, film_file
from finder import CAMERA, SMALLER
from finding import Grid, look, search
from table import read, use

RESULTS = Path(__file__).parent.parent / "docs/resultater"
JACKETS = {"red": "rød", "yellow": "gul", "white": "hvid", "blue": "blå", "green": "grøn", "brown": "brun", "black": "sort", "grey": "grå"}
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
    band = Image.new("RGB", (WIDTH, 116), INK)
    picture.paste(Image.blend(picture.crop((0, HEIGHT - 116, WIDTH, HEIGHT)), band, 0.72), (0, HEIGHT - 116))
    pen = ImageDraw.Draw(picture)
    pen.text((44, HEIGHT - 98), text, PAPER, font(31))
    pen.text((44, HEIGHT - 50), small, "#d0d0d0", font(21))
    return picture


def from_outside(folder, *captions):
    """The pictures in the folder. Each caption gets the same share of the time."""
    paths = sorted(folder.glob("*.jpg"))
    for path, words in zip(paths, spread(captions, len(paths))):
        yield caption(Image.open(path).convert("RGB"), *words)


def the_search(film, dive):
    """What the drone sees, and a dive to the person when the drone finds one."""
    def after(k):
        if film.right[k]:
            metres = min(np.hypot(film.finds[k]["north"] - person["north"], film.finds[k]["east"] - person["east"]) for person in film.persons)
            yield from from_outside(dive, ("Her ligger personen.", f"Dronen meldte et sted {danish(metres, 2)} meter derfra."))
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
        picture = Image.new("RGB", SIZE, PAPER)
        pen = ImageDraw.Draw(picture)
        pen.text((44, 30), "Tre måder at lede på", INK, font(34))
        pen.text((44, 80), f"Det samme sted på jorden, set {n + 1} gange, mens dronen flyver forbi", MUTED, font(21))
        for i, (method, words, view) in enumerate((
                ("A", "Se på ét billede ad gangen", one),
                ("B", "Læg de svage spor sammen", np.repeat(np.clip(traces / brightest, 0, 1)[..., None] * 255, 3, axis=2)),
                ("C", "Læg billederne sammen først", together))):
            x = 44 + i * 408
            picture.paste(Image.fromarray(view[::-1].astype(np.uint8)).resize((376, 376)), (x, 132))
            pen.text((x, 522), words, INK, font(21))
            if with_numbers:
                share = counts[method][0].mean()
                pen.rectangle((x, 562, x + 376, 572), LINES)
                pen.rectangle((x, 562, x + 376 * share, 572), COLOURS[method])
                pen.text((x, 584), f"fandt {100 * share:.0f} %", INK, font(31))
        if with_numbers:
            pen.text((44, 652), f"Personer fundet i {len(counts['A'][0])} simulerede skove med 300 træer pr. hektar. De tre må give lige mange falske alarmer.", MUTED, font(21))
        return picture

    yield from (sheet(n, False) for n in spread(range(len(steps)), 5 * RATE))
    yield from [sheet(len(steps) - 1, True)] * (4 * RATE)


def side_by_side(rows, seed, number=6 * RATE):
    """The same forest on four flights, from 9 seconds before the first person is found to 9 after."""
    parts = []
    for name, words, runs in rows:
        flights, _ = counted([json.loads(line) for line in (RESULTS / f"ture/{name}.jsonl").read_text().splitlines()])
        folder = next(flight["folder"] for flight in flights if flight["seed"] == seed)
        got = [flight["finds"] for flight in flights if flight["seed"] < 2010]
        film = Film(runs / folder, 1)
        person = film.persons[0]
        middle = min(film.frames, key=lambda frame: distance(film.poses.at(frame["time"]), person))["time"]
        parts.append((film, words, f"fandt {sum(f['found'] for f in got)} af {sum(f['persons'] for f in got)}",
                      [frame for frame in film.frames if abs(frame["time"] - middle) <= 9]))

    def cell(film, words, result, frame):
        view = film.picture(frame, []).crop((0, 90, 960, 630)).resize((WIDTH // 2, HEIGHT // 2), Image.LANCZOS)
        pen = ImageDraw.Draw(view)
        pen.text((20, 14), words, PAPER, font(24), stroke_width=2, stroke_fill=INK)
        pen.text((20, HEIGHT // 2 - 46), result, PAPER, font(24), stroke_width=2, stroke_fill=INK)
        return view

    for i in range(number):
        picture = Image.new("RGB", SIZE, PAPER)
        for k, (film, words, result, frames) in enumerate(parts):
            picture.paste(cell(film, words, result, frames[i * len(frames) // number]), (k % 2 * WIDTH // 2, k // 2 * HEIGHT // 2))
        pen = ImageDraw.Draw(picture)
        pen.line((WIDTH // 2, 0, WIDTH // 2, HEIGHT), PAPER, 4)
        pen.line((0, HEIGHT // 2, WIDTH, HEIGHT // 2), PAPER, 4)
        yield picture


def distance(pose, place):
    return float(np.hypot(pose.north - place["north"], pose.east - place["east"]))


def ending(land):
    flights, _ = counted([json.loads(line) for line in (RESULTS / "ture/skov.jsonl").read_text().splitlines()])
    got = summary(flights)
    found = {flight["finds"]["jackets"][0] for flight in flights if flight["finds"]["found"]}
    missed = {flight["finds"]["jackets"][0] for flight in flights if not flight["finds"]["found"]}
    assert not found & missed  # or the last sentence is wrong
    yield from from_outside(
        land,
        (f"{got['flights']} ture over {got['flights']} skove. {got['landed']} landede. {got['found'].split()[0]} fandt personen.",
         f"Typisk {danish(got['median_metres_wrong'], 2)} m forkert, og {danish(got['false_alarms'] / got['flights'])} falske alarmer pr. tur."),
        (f"Alle med {in_words(found)} jakke. Ingen med {in_words(missed)}.",
         "Dronen leder efter farver, der skiller sig ud. Alt er simuleret."))


def in_words(jackets):
    *most, last = (JACKETS[jacket] for jacket in JACKETS if jacket in jackets)
    return f"{', '.join(most)} eller {last}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flight", type=Path, help="the flight to follow")
    parser.add_argument("scenes", type=Path, help="the folder with the pictures from outside")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    runs, film = arguments.flight.parent, Film(arguments.flight, 12)
    rows = [("skov", "Almindeligt vejr", runs), ("vind", "Vind på 8 m/s", runs), ("svagt-lys", "Svagt lys", runs),
            ("tre-personer", "Tre personer", runs)]
    film_file(arguments.out, joined([
        from_outside(arguments.scenes / "take_off", ("En person er blevet væk i skoven.", "En drone letter for at lede. Alt her er simuleret.")),
        from_outside(arguments.scenes / "follow", ("Den flyver selv, 40 meter over jorden.", "Fire billeder i sekundet i ti minutter.")),
        the_search(film, arguments.scenes / "dive"),
        three_ways(film, film.persons[0]),
        side_by_side(rows, film.config["seed"]),
        ending(arguments.scenes / "land"),
    ]))


if __name__ == "__main__":
    main()
