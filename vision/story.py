"""The film about the project, in less than a minute.

    bash scripts/make-film

Everything in it comes from flights that were flown. outside.py has drawn the scenes that are seen from outside, and
the rest is what the drone's own camera and its own programs gave. The orange boxes are the ones it drew itself.
Between the pictures are numbers. Each is a line of the voice that starts there. WORDS has what it says, and
that is also what the picture says while it lasts.
"""

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from evaluate import counted
from figures import INK, MUTED, PAPER
from film import HEIGHT, ORANGE, RATE, WIDTH, Film, Pen, film_file, pixels
from forest import SEARCH, forest
from geometry import place_to_pixel
from measure import read_lines
from outside import soft
from run import LEFT
from second_look import CAMERA
from see_through import LIGHTER, blend, lighter, of_a_find, votes
from worlds import FIELD

RESULTS = Path(__file__).parent.parent / "docs/resultater"
VOICE = Path(__file__).parent.parent / "docs/billeder/stemme"
WORDS = {  # what is said in 01.mp3 and so on, in two rows
    1: ("Someone is missing in this forest.", "A drone takes off to look for them."),
    2: ("It flies by itself, and a model we trained", "looks for people in every picture."),
    3: ("The orange boxes are its own. It draws one", "wherever it thinks it sees a person."),
    4: ("When it has been over the whole forest,", "it goes lower to check the places it marked."),
    5: ("Here, there are leaves in the way", "in most of the pictures."),
    6: ("But the leaves move from picture to picture,", "and someone who lies still doesn't."),
    7: ("So we put all the pictures together,", "and the leaves disappear."),
    8: ("There they are.", ""),
    9: ("We tried it in 30 forests, with one person missing in each.", "It found all 30."),
    10: ("Then it flies home, and lands by itself.", ""),
}
WAIT = 0  # stands between pictures as a line does: stay here until the voice is done
BREATH = 0.35  # seconds between two lines of the voice
BAND = 116  # how high the dark band with a caption is
FADE = 10  # pictures from one scene to the next
SKY = "#7cc4ff"  # the route on the dark map
FASTER = 3  # how much faster than the flight the search is shown, and half of that when the person comes into view
WIDE = CAMERA.width, CAMERA.width * HEIGHT / WIDTH  # the part of the camera's picture that fills the film, in its own pixels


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
        return picture if number > end or line == WAIT else caption(picture.copy(), *WORDS[line])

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


def caption(picture, first, second):
    """Two rows at the bottom, on a dark band."""
    below = picture.crop(pixels(0, HEIGHT - BAND, WIDTH, HEIGHT))
    picture.paste(Image.blend(below, Image.new("RGB", below.size, INK), 0.72), pixels(0, HEIGHT - BAND))
    pen = Pen(picture)
    for row, words in enumerate((first, second)):
        pen.text((44, HEIGHT - 58 + (row - (1 if second else 0.5)) * 42), words, PAPER, 29)
    return picture


def from_outside(folder, times=1.0):
    """times is how much lighter. Where the sky is in the picture, it has to stay as it is."""
    for path in sorted(folder.glob("*.jpg")):
        picture = Image.open(path).convert("RGB").resize(pixels(WIDTH, HEIGHT), Image.LANCZOS)
        yield picture if times == 1 else lighter(picture, times)


class Eye:
    """What the drone's camera saw during the search, with the boxes that the drone drew in it."""

    def __init__(self, film):
        self.film, self.times = film, np.array([frame["time"] for frame in film.frames])
        self.boxes = {line["file"]: line["boxes"] for line in read_lines(film.folder / "seen.jsonl")}
        self.name, self.photo = None, None

    def clearest(self, person):
        """The picture where the drone was surest of a box around this person, and the box. Not at the edge of the picture, because
        then the film cannot go closer to it."""
        best = 0, None, None
        for frame in self.film.frames:
            pose = self.film.poses.at(frame["time"])
            if pose.altitude < self.film.config["altitude_m"] - 3:
                continue
            u, v = place_to_pixel(CAMERA, pose, person["north"], person["east"])
            for left, top, width, height, sure in self.boxes.get(frame["file"], []):
                near = abs(left + width / 2 - u / CAMERA.width) < 0.05 and abs(top + height / 2 - v / CAMERA.height) < 0.05
                if near and sure > best[0] and 0.12 < left + width / 2 < 0.88 and 0.3 < top + height / 2 < 0.7:
                    best = sure, frame, (left, top, width, height)
        return best[1:]

    def at(self, time, closer=0.0, box=None):
        """The camera gives 4 pictures a second and the film shows 30, so between two of them the nearest one is slid along
        the ground. closer goes from 0, the whole picture, to 1, close up on the box."""
        frame = self.film.frames[int(np.argmin(np.abs(self.times - time)))]
        if frame["file"] != self.name:
            self.name, self.photo = frame["file"], lighter(Image.open(self.film.folder / frame["file"]).convert("RGB"))
        there, now = self.film.poses.at(frame["time"]), self.film.poses.at(time)
        slid = np.subtract(place_to_pixel(CAMERA, there, now.north, now.east), place_to_pixel(CAMERA, there, there.north, there.east))
        middle, size = np.array([CAMERA.width / 2, CAMERA.height / 2]) + slid, 1.0
        if box:
            target = np.array([(box[0] + box[2] / 2) * CAMERA.width, (box[1] + box[3] / 2) * CAMERA.height])
            middle, size = middle + closer * (target - middle), 1 / (1 + 3 * closer)
        width, height = size * WIDE[0], size * WIDE[1]
        left, top = np.clip(middle[0] - width / 2, 0, CAMERA.width - width), np.clip(middle[1] - height / 2, 0, CAMERA.height - height)
        across, down = pixels(WIDTH, HEIGHT)
        view = self.photo.transform((across, down), Image.AFFINE, (width / across, 0, left, 0, height / down, top), Image.BICUBIC)
        pen = Pen(view)
        for x, y, wide, high, _ in self.boxes.get(frame["file"], []):
            x, y, wide, high = ((one * whole - start) * WIDTH / width for one, whole, start in (
                (x, CAMERA.width, left), (y, CAMERA.height, top), (wide, CAMERA.width, 0), (high, CAMERA.height, 0)))
            pen.box((x - 6, y - 6, x + wide + 6, y + high + 6), None, ORANGE, 3)
        return view


def the_search(film):
    """From a while before the drone sees the person, and closer to the box it draws."""
    eye = Eye(film)
    frame, box = eye.clearest(film.persons[0])
    slow, fast = np.arange(-4, 0, FASTER / 2 / RATE), np.arange(-18, -4, FASTER / RATE)  # seconds of the flight
    for i, before in enumerate([*fast, *slow]):
        if i == 2 * RATE:
            yield 3
        yield eye.at(frame["time"] + before)
    for i in range(3 * RATE):
        yield eye.at(frame["time"], float(soft(min(1, i / (1.5 * RATE)))), box)
    yield WAIT


def the_map(film, number=round(2.5 * RATE)):
    """The route as it grows over the trees, and a dot at each place that the drone marked."""
    config, side, top, left = film.config, 560, 24, (WIDTH - 560) / 2
    def on(north, east):
        return left + east / FIELD * side, top + (1 - north / FIELD) * side
    ground = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
    pen = Pen(ground)
    for tree in trees_of(config):
        if 0 <= tree[0] <= FIELD and 0 <= tree[1] <= FIELD:
            pen.circle(*on(*tree), 4.5, "#3f5a34", "#2f4527", 1)
    pen.box((left, top, left + side, top + side), None, MUTED, 1)
    over = film.place[:, 2] > config["altitude_m"] - 1
    flown, times = film.place[over][::5], film.time[over][::5]
    for i in range(number + RATE // 2):
        gone = max(2, round(len(flown) * min(1, i / number)))
        picture = ground.copy()
        pen = Pen(picture)
        pen.line([on(north, east) for north, east, _ in flown[:gone]], SKY, 3)
        for find in film.finds:
            if find["time"] <= times[gone - 1]:
                pen.circle(*on(find["north"], find["east"]), 11, ORANGE, PAPER, 2)
        pen.circle(*on(*flown[gone - 1][:2]), 8, PAPER, INK, 2)
        yield picture


def trees_of(config):
    models = forest(config["seed"], config["density"], SEARCH, config["persons"], left=LEFT if config.get("left") else ())[0]
    places = {tuple(map(float, part.split("<pose>")[1].split()[:2]))[::-1] for part in models.split('<model name="trees">')[1].split("<visual")[1:]}
    return sorted(places)


def through_the_leaves(film):
    """The pictures from the second look, one after the other, and what is left when more and more of them are put together."""
    answer = next(answer for answer in read_lines(film.folder / "answers.jsonl") if answer["person"])
    laid = of_a_find(film.folder, film.poses, film.frames, answer["north"], answer["east"])
    together = [blend(laid[:n], votes(laid[:n])) for n in range(1, len(laid) + 1)]

    def panel(picture, x, y, side):
        sheet.paste(lighter(picture).resize(pixels(side, side), Image.LANCZOS), pixels(x, y))

    size, sheet = 584, None
    for i in range(4 * RATE):  # eight pictures a second
        sheet = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        panel(laid[(i * 8 // RATE) % len(laid)], (WIDTH - size) / 2, 10, size)
        yield sheet
    yield 6
    side = 500
    for i in range(8 * RATE):
        n = min(len(laid), 1 + i * len(laid) // (7 * RATE))
        if n > len(laid) // 2 and (i == 0 or 1 + (i - 1) * len(laid) // (7 * RATE) <= len(laid) // 2):
            yield 7
        sheet = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        pen = Pen(sheet)
        for x, words, picture in ((100, "One picture", laid[n - 1]), (680, f"{n} pictures put together" if n > 1 else "", together[n - 1])):
            pen.text((x, 18), words, PAPER, 26)
            panel(picture, x, 62, side)
        yield sheet
    yield 8
    for i in range(round(2.5 * RATE)):
        share = float(soft(min(1, i / RATE)))
        sheet = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        now = side + share * (size - side)
        panel(together[-1], 680 + share * ((WIDTH - size) / 2 - 680), 62 + share * (10 - 62), now)
        yield sheet


def everybody(runs, across=10):
    """The person in each of the 30 forests, in the picture where the drone was surest."""
    flights = flown("ting")
    said(9, sum(flight["finds"]["found"] for flight in flights))
    said(9, len(flights))
    assert all(flight["finds"]["persons"] == 1 for flight in flights)
    views, side = [portrait(runs / flight["folder"]) for flight in flights], (WIDTH - 88 + 8) / across - 8
    picture = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
    for i in range(round(5.5 * RATE)):
        k, rest = divmod(i, 4)
        if rest == 0 and k < len(views):
            picture = picture.copy()
            picture.paste(views[k].resize(pixels(side, side), Image.LANCZOS), pixels(44 + k % across * (side + 8), 120 + k // across * (side + 8)))
        yield picture


def portrait(folder):
    """The person in the picture that the answer from the second look points at."""
    film = Film(folder, 1)
    person, = film.persons
    answer = min((answer for answer in read_lines(folder / "answers.jsonl") if answer["person"]),
                 key=lambda answer: np.hypot(answer["north"] - person["north"], answer["east"] - person["east"]))
    pose = film.poses.at(next(frame["time"] for frame in film.frames if frame["file"] == answer["file"]))
    u, v = place_to_pixel(CAMERA, pose, person["north"], person["east"])
    picture = Image.open(folder / answer["file"]).convert("RGB")
    left, top = (round(np.clip(at - 70, 0, length - 140)) for at, length in zip((float(u), float(v)), picture.size))
    return lighter(picture.crop((left, top, left + 140, top + 140)))


def flown(name):
    return counted([json.loads(line) for line in (RESULTS / f"ture/{name}.jsonl").read_text().splitlines()])[0]


def front(picture):
    """The picture in README.md. GitHub cannot play the film there, so it says what a click does."""
    picture = caption(picture.copy(), "", "")
    pen, x, y = Pen(picture), 92, HEIGHT - BAND / 2
    pen.circle(x, y, 36, PAPER, PAPER, 1)
    pen.pen.polygon([pixels(x - 11, y - 18), pixels(x - 11, y + 18), pixels(x + 20, y)], INK)
    pen.text((156, HEIGHT - 100), "Click to download and view the video", PAPER, 34)
    pen.text((156, HEIGHT - 48), "A drone searches a forest for a missing person.", "#d0d0d0", 21)
    return picture.resize((WIDTH, HEIGHT), Image.LANCZOS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flight", type=Path, help="the flight to follow")
    parser.add_argument("scenes", type=Path, help="the folder with the pictures from outside")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    film, scenes = Film(arguments.flight, 1), arguments.scenes
    lengths = {line: seconds(VOICE / f"{line:02d}.mp3") for line in WORDS}
    starts, silent = {}, arguments.out.with_suffix(".silent.mp4")
    film_file(silent, told(joined([
        [1], from_outside(scenes / "take_off"),
        [2], from_outside(scenes / "follow"),
        the_search(film),
        [4], the_map(film), from_outside(scenes / "descend", LIGHTER),
        [5], through_the_leaves(film),
        from_outside(scenes / "dive", LIGHTER),
        [9], everybody(arguments.flight.parent),
        [10], from_outside(scenes / "land"),
    ]), lengths, starts))
    add_voice(silent, arguments.out, starts, lengths)
    silent.unlink()
    pictures = list(from_outside(scenes / "follow"))
    front(pictures[len(pictures) // 2]).save(arguments.out.with_suffix(".jpg"), quality=88)


if __name__ == "__main__":
    main()
