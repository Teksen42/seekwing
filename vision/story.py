"""The film about the project, in about a minute and a half.

    bash scripts/make-film

Everything in it comes from flights that were flown and results that were counted. outside.py has drawn
the scenes that are seen from outside. film.py has the layout, and what a place in it means.
Between the pictures are numbers. Each is a line of the voice that starts there. WORDS has what it says, and
that is also what the picture says while it lasts.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from evaluate import counted, summary
from figures import COLOURS, INK, LINES, MUTED, PAPER
from film import HEIGHT, RATE, VIEW, WIDTH, Film, Pen, empty, film_file, pixels
from finder import CAMERA, SMALLER
from finding import Grid, look, search
from geometry import place_to_pixel
from measure import judge_finds
from table import read, use

RESULTS = Path(__file__).parent.parent / "docs/resultater"
VOICE = Path(__file__).parent.parent / "docs/billeder/stemme"
WORDS = {  # what is said in 01.mp3 and so on, in two rows
    1: ("Someone is missing in this forest.", "A drone takes off to look for them."),
    2: ("It flies a fixed route on its own, 40 metres up,", "taking 4 pictures a second."),
    3: ("This is what its camera sees,", "15 times faster."),
    4: ("It marks anything with an odd colour,", "so bushes and stones get marked too."),
    5: ("The map on the right shows", "where it has been."),
    6: ("There's the person.", "A red jacket, out in the open. That was an easy one."),
    7: ("It goes back and forth until it has covered the whole forest.", "In real time that takes about 10 minutes."),
    8: ("1 person found, and 9 false alarms.", ""),
    9: ("We tried 3 ways to search.", ""),
    10: ("Looking at one picture at a time found the most people.", ""),
    11: ("Same forest, 4 flights: normal weather, wind,", "dim light, and 3 people missing."),
    12: ("In wind and dim light, the drone", "found just as many."),
    13: ("30 forests, one person in each.", ""),
    14: ("Searching by colour found 16.", ""),
    15: ("A model we trained to spot people found all 30.", ""),
    16: ("When it's done, the drone flies home", "and lands by itself."),
}
BESIDE_THE_MAP = 3, 4, 5, 7, 8  # their band is only as wide as the camera picture
ON_A_SHEET = 9, 10, 13, 14, 15  # the sheet has the words itself
WAIT = 0  # stands between pictures as a line does: stay here until the voice is done
BREATH = 0.4  # seconds between two lines of the voice
JACKETS = "red", "yellow", "white", "blue", "green", "brown", "black", "grey"
BAND = 116  # how high the dark band with a caption is
FADE = 10  # pictures from one scene to the next
AROUND, CELL = 4.0, 0.0215  # metres around the person in the scene with the three ways, and metres in a pixel


def joined(scenes):
    last = None
    for scene in scenes:
        before, i = last, 0
        for picture in scene:
            if isinstance(picture, int):  # a line of the voice
                yield picture
                continue
            last = Image.blend(before, picture, (i + 1) / (FADE + 1)) if before and i < FADE else picture
            i += 1
            yield last


def told(pictures, lengths, starts):
    """The pictures, each kept until the voice is ready for the next line, with the words on them while they are said.
    lengths has the seconds of each line. starts gets the second where each one begins."""
    number, line, end = 0, WAIT, 0

    def shown(picture):
        nonlocal number
        number += 1
        if number > end or line == WAIT or line in ON_A_SHEET:
            return picture
        return caption(picture.copy(), *WORDS[line], VIEW.width if line in BESIDE_THE_MAP else WIDTH)

    last = None
    for picture in pictures:
        if isinstance(picture, int):
            while number < end:
                yield shown(last)
            if picture != WAIT:
                line, starts[picture] = picture, number / RATE
                end = number + round((lengths[line] + BREATH) * RATE)
        else:
            last = picture
            yield shown(last)
    while number < end:
        yield shown(last)


def seconds(file):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file]))


def add_voice(silent, out, starts, lengths):
    files = [VOICE / f"{line:02d}.mp3" for line in starts]
    late = "".join(f"[{i}]adelay={round(1000 * start)}:all=1[v{i}];" for i, start in enumerate(starts.values(), 1))
    together = "".join(f"[v{i}]" for i in range(1, len(files) + 1))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, *(word for file in files for word in ("-i", file)),
                    "-filter_complex", f"{late}{together}amix={len(files)}:normalize=0,apad[voice]", "-map", "0:v", "-map", "[voice]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", out], check=True)
    for line, start in starts.items():
        print(f"{start:5.1f} to {start + lengths[line]:5.1f} s: {said(line)}")


def said(line, *numbers):
    """The words of a line. They are recorded, so the numbers in them must still be the ones that were counted."""
    words = " ".join(WORDS[line]).strip()
    assert all(str(number) in words.replace(".", "").split() for number in numbers), (words, numbers)
    return words


def spread(things, number):
    """Each thing again and again, so that together they fill number places."""
    return (things[i * len(things) // number] for i in range(number))


def caption(picture, first, second, width=WIDTH):
    """Two rows at the bottom, on a dark band."""
    below = picture.crop(pixels(0, HEIGHT - BAND, width, HEIGHT))
    picture.paste(Image.blend(below, Image.new("RGB", below.size, INK), 0.72), pixels(0, HEIGHT - BAND))
    pen = Pen(picture)
    for row, words in enumerate((first, second)):
        pen.text((44, HEIGHT - 58 + (row - (1 if second else 0.5)) * 42), words, PAPER, 29)
    return picture


def from_outside(folder):
    for path in sorted(folder.glob("*.jpg")):
        yield Image.open(path).convert("RGB").resize(pixels(WIDTH, HEIGHT), Image.LANCZOS)


def front(folder):
    """The picture in README.md. GitHub cannot play the film there, so it says what a click does."""
    pictures = list(from_outside(folder))
    picture = caption(pictures[len(pictures) // 2], "", "")
    pen, x, y = Pen(picture), 92, HEIGHT - BAND / 2
    pen.circle(x, y, 36, PAPER, PAPER, 1)
    pen.pen.polygon([pixels(x - 11, y - 18), pixels(x - 11, y + 18), pixels(x + 20, y)], INK)
    pen.text((156, HEIGHT - 100), "Click to download and view the video", PAPER, 34)
    pen.text((156, HEIGHT - 48), "A drone searches a forest for a missing person.", "#d0d0d0", 21)
    return picture.resize((WIDTH, HEIGHT), Image.LANCZOS)


def the_search(film, dive):
    """What the drone sees, and a dive to the person when the drone finds one."""
    def after(k):
        if k is None:
            yield 8
        elif film.right[k]:
            yield 6
            yield from from_outside(dive)
            yield WAIT
        elif k == 0:
            yield 4
            yield WAIT
            yield 5
        elif k == len(film.finds) - 1:
            yield 7
    result = judge_finds(film.finds, film.persons)
    said(8, sum(k is not None for k in result["first_find"]), result["false_alarms"])
    yield 3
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
    assert max("ABC", key=lambda method: counts[method][0].mean()) == "A"  # or line 10 is wrong

    def sheet(n, with_numbers):
        one, traces, together = steps[n]
        if with_numbers:
            one = steps[best][0]
        picture = empty()
        pen = Pen(picture)
        pen.text((44, 24), said(10 if with_numbers else 9), INK, 34)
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
            pen.text((44, 652), f"Persons found in {len(counts['A'][0])} forests with 300 trees per hectare. Each limit was set for one false alarm per hectare.", MUTED, 21)
        return picture

    yield from (sheet(n, False) for n in spread(range(len(steps)), 5 * RATE))
    yield 10
    yield from [sheet(len(steps) - 1, True)] * (4 * RATE)


def side_by_side(rows, seed, number=11 * RATE):
    """The same forest on four flights, from 15 seconds before the drone is at the first person to 15 after."""
    parts, found = [], []
    for name, words, runs in rows:
        flights = flown(name)
        folder = next(flight["folder"] for flight in flights if flight["seed"] == seed)
        got = [flight["finds"] for flight in flights if flight["seed"] < 2010]
        film = Film(runs / folder, 1)
        person = film.persons[0]
        middle = min(film.frames, key=lambda frame: distance(film.poses.at(frame["time"]), person))["time"]
        found.append(sum(f["found"] for f in got))
        parts.append((film, f"{words}: found {found[-1]} of {sum(f['persons'] for f in got)}",
                      [frame for frame in film.frames if abs(frame["time"] - middle) <= 15]))
    assert found[0] == found[1] == found[2]  # or line 12 is wrong

    def cell(film, words, frame):
        view = film.picture(frame, []).crop(pixels(0, 90, 960, 630)).resize(pixels(WIDTH / 2, HEIGHT / 2), Image.LANCZOS)
        Pen(view).text((20, 10), words, PAPER, 24, edge=2)
        return view

    for i in range(number):
        if i == 2 * number // 3:
            yield 12
        picture = empty()
        for k, (film, words, frames) in enumerate(parts):
            picture.paste(cell(film, words, frames[i * len(frames) // number]), pixels(k % 2 * WIDTH / 2, k // 2 * HEIGHT / 2))
        pen = Pen(picture)
        pen.line([(WIDTH / 2, 0), (WIDTH / 2, HEIGHT)], PAPER, 4)
        pen.line([(0, HEIGHT / 2), (WIDTH, HEIGHT / 2)], PAPER, 4)
        yield picture


def everybody(runs, across=10):
    """The person in each forest, first with those that the colours gave away, then with those that the model found."""
    assert [flight["seed"] for flight in flown("skov")] == [flight["seed"] for flight in flown("skov-model")]
    colours, model = ([flight["finds"]["found"] > 0 for flight in flown(name)] for name in ("skov", "skov-model"))
    views = [portrait(runs / flight["folder"]) for flight in flown("skov-model")]
    alarms = [f"{summary(flown(name))['false_alarms'] / len(views):.1f} false alarms per flight." for name in ("skov", "skov-model")]
    jackets = [flight["finds"]["jackets"][0] for flight in flown("skov")]
    seen, missed = ({jacket for jacket, found in zip(jackets, colours) if found == right} for right in (True, False))
    assert not seen & missed  # or the sentence about them is wrong
    side = (WIDTH - 88 + 8) / across - 8

    def sheet(shown, found, words="", small=""):
        picture = empty()
        pen = Pen(picture)
        pen.text((44, 24), said(13, len(views)), INK, 34)
        for k, view in enumerate(views[:shown]):
            x, y = 44 + k % across * (side + 8), 100 + k // across * (side + 8)
            person = view.resize(pixels(side, side), Image.LANCZOS)
            picture.paste(person if found[k] else Image.blend(person, Image.new("RGB", person.size, PAPER), 0.75), pixels(x, y))
        pen.text((44, 520), words, INK, 40)
        pen.text((44, 586), small, MUTED, 21)
        return picture

    yield from (sheet(n + 1, [True] * len(views)) for n in spread(range(len(views)), 2 * RATE))
    yield 14
    yield from [sheet(len(views), colours, said(14, sum(colours)), f"Every {in_words(seen)} jacket, and no {in_words(missed)} one. {alarms[0]}")] * (4 * RATE)
    yield 15
    yield from [sheet(len(views), model, said(15, sum(model)), alarms[1])] * (4 * RATE)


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


def in_words(jackets):
    *most, last = (jacket for jacket in JACKETS if jacket in jackets)
    return f"{', '.join(most)} or {last}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flight", type=Path, help="the flight to follow")
    parser.add_argument("scenes", type=Path, help="the folder with the pictures from outside")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    # Every second picture is 15 times faster than the flight. With fewer the drone seems to jump from place to place.
    runs, film = arguments.flight.parent, Film(arguments.flight, 2)
    rows = [("skov", "Normal weather", runs), ("vind", "Wind", runs), ("svagt-lys", "Dim light", runs),
            ("tre-personer", "3 people missing", runs)]
    lengths = {line: seconds(VOICE / f"{line:02d}.mp3") for line in WORDS}
    starts, silent = {}, arguments.out.with_suffix(".silent.mp4")
    film_file(silent, told(joined([
        [1], from_outside(arguments.scenes / "take_off"),
        [2], from_outside(arguments.scenes / "follow"),
        the_search(film, arguments.scenes / "dive"),
        [9], three_ways(film, film.persons[0]),
        [11], side_by_side(rows, film.config["seed"]),
        [13], everybody(runs),
        [16], from_outside(arguments.scenes / "land"),
    ]), lengths, starts))
    add_voice(silent, arguments.out, starts, lengths)
    silent.unlink()
    front(arguments.scenes / "follow").save(arguments.out.with_suffix(".jpg"), quality=88)


if __name__ == "__main__":
    main()
