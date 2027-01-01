"""Makes the film about the project, which lasts about a minute.

    bash scripts/make-film

Everything in it comes from recorded flights. outside.py renders the scenes seen from outside, and the rest is from the
drone's own camera and programs. The orange boxes are the ones the drone saved during the flight.

A scene yields pictures and integers. An integer starts that line of the voice-over. WORDS has its text, which is also
the caption.
"""

import argparse
import json
import subprocess
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from typing import cast

import numpy as np
from PIL import Image, ImageDraw

from vision import PROJECT
from vision.flights.evaluate import counted
from vision.film.figures import INK, MUTED, PAPER
from vision.film.film import HEIGHT, ORANGE, RATE, WIDTH, Film, Pen, film_file, h264, pixels
from vision.drone.finder import ROUTE_FLOWN, Config
from vision.drone.geometry import Place, place_to_pixel
from vision.flights.measure import Result, read_lines
from vision.film.outside import soft
from vision.drone.poses import Frame
from vision.flights.run import with_somebody
from vision.drone.second_look import AROUND, CAMERA, Answer
from vision.flights.see_through import LIGHTER, blend, lighter, of_a_find, votes
from vision.simulator.things import Thing
from vision.simulator.worlds import FIELD

RESULTS = PROJECT / "docs/results"
VOICE = PROJECT / "docs/pictures/voice"
# The text of 01.mp3 and so on, in two rows.
WORDS = {
    1: ("Someone is missing in this forest.", "A drone takes off to look for them."),
    2: ("It flies by itself, and a model I trained", "looks for people in every picture."),
    3: ("The orange boxes are its own. It draws one", "wherever it thinks it sees a person."),
    4: ("When it has been over the whole forest,", "it goes back to the place it is most sure of."),
    5: ("Here, there are leaves in the way", "in most of the pictures."),
    6: ("But the drone keeps moving, so the leaves shift", "from picture to picture. Someone who lies still doesn't."),
    7: ("Afterwards, I put all the pictures together,", "and the leaves disappear."),
    8: ("And here is the person.", ""),
    9: ("It checks the other places too, just to be safe.", ""),
    10: ("Only the first one was a person.", ""),
    11: ("Then it flies home, and lands by itself.", ""),
    12: ("I tried it in 30 forests, with one person lying in each.", "It found all 30."),
}
WAIT = 0  # yielded like a line: holds the last picture until the current line is finished
BREATH = 0.45  # seconds between two lines of the voice-over
BAND = 136  # the height of the dark band behind a caption
FADE = 10  # pictures in the transition from one scene to the next
SKY = "#7cc4ff"  # the route on the dark map
# The size and colour of a place on the map.
DOTS = {"marked": (11, ORANGE), "person": (17, ORANGE), "no": (7, "#c8c8c8")}
LEAVES = 2.3  # the brightness factor of the pictures of the place under the trees, where the shade is deep
FASTER = 3  # the search is shown this much faster than the flight, and half of that when the person comes into view
WIDE = CAMERA.width, CAMERA.width * HEIGHT / WIDTH  # the part of the camera's picture that fills the film

Scene = Iterable[Image.Image | int]  # pictures, and the number of a line of the voice-over where it begins


def joined(scenes: Iterable[Scene]) -> Iterator[Image.Image | int]:
    last = None
    for scene in scenes:
        before, i = last, 0
        for picture in scene:
            if isinstance(picture, int):  # a line of the voice-over
                yield picture
                continue
            last = Image.blend(before, picture, (i + 1) / (FADE + 1)) if before and i < FADE else picture
            i += 1
            yield last


def told(pictures: Scene, lengths: dict[int, float], starts: dict[int, float]) -> Iterator[Image.Image]:
    """Adds captions, and holds a picture until the voice-over is ready for the next line. lengths has the length of
    each line in seconds. starts is filled with the second at which each one begins."""
    number, line, end = 0, WAIT, 0

    def shown(picture: Image.Image) -> Image.Image:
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


def seconds(file: Path) -> float:
    return float(
        subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", file])
    )


def add_voice(silent: Path, out: Path, starts: dict[int, float], lengths: dict[int, float]) -> None:
    files = [VOICE / f"{line:02d}.mp3" for line in starts]
    late = "".join(f"[{i}]adelay={round(1000 * start)}:all=1[v{i}];" for i, start in enumerate(starts.values(), 1))
    together = "".join(f"[v{i}]" for i in range(1, len(files) + 1))
    mixed = f"{late}{together}amix={len(files)}:normalize=0,volume=-1dB,apad[voice]"
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, *(word for file in files for word in ("-i", file))]
    command += ["-filter_complex", mixed, "-map", "0:v", "-map", "[voice]", *h264(24), "-c:a", "aac"]
    command += ["-b:a", "128k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(command, check=True)
    for line, start in starts.items():
        print(f"{start:5.1f} to {start + lengths[line]:5.1f} s: {said(line)}")


def said(line: int, *numbers: int) -> str:
    """The words of a line. The voice-over is recorded, so this checks that the numbers in it still match the
    results."""
    words = " ".join(WORDS[line]).strip()
    assert all(str(number) in words.replace(".", "").split() for number in numbers), (words, numbers)
    return words


def caption(picture: Image.Image, first: str, second: str) -> Image.Image:
    """Draws two rows of text at the bottom, on a dark band."""
    below = picture.crop(pixels(0, HEIGHT - BAND, WIDTH, HEIGHT))
    picture.paste(Image.blend(below, Image.new("RGB", below.size, INK), 0.72), pixels(0, HEIGHT - BAND))
    pen = Pen(picture)
    for row, words in enumerate((first, second)):
        pen.text((44, HEIGHT - 72 + (row - (1 if second else 0.5)) * 52), words, PAPER, 38)
    return picture


def from_outside(
    folder: Path, times: Sequence[tuple[float, float]] = ((0, 1.0),), first: int = 0, power: float = 1.0
) -> Iterator[Image.Image]:
    """The pictures that outside.py rendered.

    times: (index of a picture, brightness factor), interpolated in between.
    first: the index of the first picture to use.
    power: below 1 it lightens mostly the dark parts, for pictures with sky in them.
    """
    for i, path in enumerate(sorted(folder.glob("*.jpg"))[first:], first):
        picture = Image.open(path).convert("RGB").resize(pixels(WIDTH, HEIGHT), Image.LANCZOS)
        now = float(np.interp(i, *zip(*times)))  # type: ignore[call-overload]
        if power != 1:
            picture = picture.point(lambda value: 255 * (value / 255) ** power)
        yield picture if now == 1 else lighter(picture, now)


class Eye:
    """The view of the drone's camera during the search, with the boxes that the drone saved."""

    name: str | None  # of the picture in photo
    photo: Image.Image | None

    def __init__(self, film: Film) -> None:
        self.film, self.times = film, np.array([frame["time"] for frame in film.frames])
        self.boxes = {line["file"]: line["boxes"] for line in read_lines(film.folder / "seen.jsonl")}
        self.name, self.photo, self.shown = None, None, False

    def clearest(self, person: Thing) -> tuple[Frame, tuple[float, float, float, float]]:
        """The picture with the highest confidence in a box around this person, and the box. Boxes near the edge are
        left out, because the film could not zoom in on them."""
        best = 0, None, None
        for frame in self.film.frames:
            pose = self.film.poses.at(frame["time"])
            if pose.altitude < self.film.config["altitude_m"] - 3:
                continue
            u, v = place_to_pixel(CAMERA, pose, person["north"], person["east"])
            for left, top, width, height, sure in self.boxes.get(frame["file"], []):
                near = (
                    abs(left + width / 2 - u / CAMERA.width) < 0.05 and abs(top + height / 2 - v / CAMERA.height) < 0.05
                )
                if near and sure > best[0] and 0.12 < left + width / 2 < 0.88 and 0.3 < top + height / 2 < 0.7:
                    best = sure, frame, (left, top, width, height)
        return best[1:]

    def at(self, time: float, closer: float = 0.0, box: tuple[float, float, float, float] | None = None) -> Image.Image:
        """The view at this time. The camera takes 4 pictures per second and the film shows 30, so in between the
        nearest picture is shifted along the ground. closer goes from 0, the whole picture, to 1, a close-up of the
        box."""
        frame = self.film.frames[int(np.argmin(np.abs(self.times - time)))]
        if frame["file"] != self.name:
            self.name, self.photo = frame["file"], lighter(Image.open(self.film.folder / frame["file"]).convert("RGB"))
        there, now = self.film.poses.at(frame["time"]), self.film.poses.at(time)
        slid = np.subtract(
            place_to_pixel(CAMERA, there, now.north, now.east), place_to_pixel(CAMERA, there, there.north, there.east)
        )
        middle, size = np.array([CAMERA.width / 2, CAMERA.height / 2]) + slid, 1.0
        if box:
            target = np.array([(box[0] + box[2] / 2) * CAMERA.width, (box[1] + box[3] / 2) * CAMERA.height])
            size = 1 / (1 + 3 * closer)
            # This factor makes the box move in a straight line to the middle of the film.
            middle = middle + (1 - (1 - closer) * size) * (target - middle)
        width, height = size * WIDE[0], size * WIDE[1]
        left = np.clip(middle[0] - width / 2, 0, CAMERA.width - width)
        top = np.clip(middle[1] - height / 2, 0, CAMERA.height - height)
        across, down = pixels(WIDTH, HEIGHT)
        view = self.photo.transform(
            (across, down), Image.AFFINE, (width / across, 0, left, 0, height / down, top), Image.BICUBIC
        )
        pen, self.shown = Pen(view), False  # whether there is a box that the caption does not cover
        for x, y, wide, high, _ in self.boxes.get(frame["file"], []):
            x, wide = (x * CAMERA.width - left) * WIDTH / width, wide * CAMERA.width * WIDTH / width
            y, high = (y * CAMERA.height - top) * WIDTH / width, high * CAMERA.height * WIDTH / width
            pen.box((x - 6, y - 6, x + wide + 6, y + high + 6), None, ORANGE, 3)
            self.shown = self.shown or bool(0 < x < WIDTH - wide and 0 < y < HEIGHT - BAND - high - 6)
        return view


def the_search(film: Film, lasts: int) -> Iterator[Image.Image | int]:
    """The search, from seven seconds before the clearest picture of the person. The line about the boxes starts when
    the first box is visible, and then the view zooms in on the person. lasts is the length of that line in pictures."""
    eye, told_of = Eye(film), 0
    frame, box = eye.clearest(film.persons[0])
    slow, fast = np.arange(-4, 0, FASTER / 2 / RATE), np.arange(-7, -4, FASTER / RATE)  # seconds of the flight
    for before in [*fast, *slow, 0]:
        picture = eye.at(frame["time"] + before)
        if eye.shown and not told_of:
            yield 3
        told_of += eye.shown or told_of > 0
        yield picture
    assert 0 < told_of < lasts
    for i in range(lasts - told_of):
        yield eye.at(frame["time"], float(soft(i / (lasts - told_of))), box)


class Above:
    """The forest from above, with the route over the trees and a dot at each place that the drone marked."""

    def __init__(self, film: Film) -> None:
        self.film, self.side, self.top, self.left = film, 550, 17, (WIDTH - 550) / 2
        # Also the places where it may have seen a bag, which the film itself leaves out: the drone checks them as well.
        self.finds = read_lines(film.folder / "finds.jsonl")
        self.checked: list[Answer] = read_lines(film.folder / "answers.jsonl")
        self.ground = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        pen = Pen(self.ground)
        for tree in trees_of(film.config):
            if 0 <= tree[0] <= FIELD and 0 <= tree[1] <= FIELD:
                pen.circle(*self.on(*tree), 4.5, "#3f5a34", "#2f4527", 1)
        pen.box((self.left, self.top, self.left + self.side, self.top + self.side), None, MUTED, 1)
        lines = read_lines(film.folder / "flight.jsonl")
        turned = next(line["time"] for line in lines if line.get("event") == ROUTE_FLOWN)
        over = (film.place[:, 2] > film.config["altitude_m"] - 1) & (film.time <= turned)
        self.flown, self.times = film.place[over][::5], film.time[over][::5]

    def on(self, north: float, east: float) -> tuple[float, float]:
        return self.left + east / FIELD * self.side, self.top + (1 - north / FIELD) * self.side

    def picture(self, gone: int, looks: list[str]) -> Image.Image:
        """gone is how many points of the route have been flown, and looks has the kind of dot for each find."""
        picture = self.ground.copy()
        pen = Pen(picture)
        pen.line([self.on(north, east) for north, east, _ in self.flown[:gone]], SKY, 3)
        for find, look in zip(self.finds, looks):
            # The places that may have a bag are only chosen when the whole route has been flown.
            if gone == len(self.flown) or find["time"] <= self.times[gone - 1]:
                size, colour = DOTS[look]
                x, y = self.on(find["north"], find["east"])
                if look == "no":  # crossed out
                    pen.line([(x - size, y - size), (x + size, y + size)], colour, 3)
                    pen.line([(x - size, y + size), (x + size, y - size)], colour, 3)
                else:
                    pen.circle(x, y, size, colour, PAPER, 2)
        return picture

    def search(self, number: int = round(1.9 * RATE)) -> Iterator[Image.Image]:
        """The route of the search, and then the way to the first place that the drone looks at again."""

        def with_the_drone(gone: int, place: np.ndarray) -> Image.Image:
            picture = self.picture(gone, ["marked"] * len(self.finds))
            Pen(picture).circle(*self.on(*place[:2]), 8, PAPER, INK, 2)
            return picture

        for i in range(number):
            gone = max(2, round(len(self.flown) * i / number))
            yield with_the_drone(gone, self.flown[gone - 1])
        first = self.finds[self.checked[0]["find"]]
        way = on_the_way(self.film.place[self.film.time >= self.times[-1]], (first["north"], first["east"]))
        for i in range(RATE):
            yield with_the_drone(len(self.flown), way[min(len(way) - 1, round(len(way) * i / (0.8 * RATE)))])

    def answers(self, seconds: float) -> Iterator[Image.Image]:
        """Crosses out the rejected places in the order the drone checked them, until only the person is left."""
        answers = self.checked
        sure = [self.finds[answer["find"]]["score"] for answer in answers]
        assert sure[0] == max(sure), "the voice says that it goes to the place it is most sure of"
        assert [answer["person"] for answer in answers] == [True] + [False] * (len(self.finds) - 1), (
            "and that only the first one was a person"
        )
        number = round(seconds * RATE)
        for i in range(number):
            yield self.picture(
                len(self.flown),
                dots(len(self.finds), answers, min(len(answers), i * (len(answers) + 1) * 4 // (3 * number))),
            )


def on_the_way(places: np.ndarray, to: Place) -> np.ndarray:
    """The part of a track until the drone is at the square that it flies around this place."""
    near = np.hypot(places[:, 0] - to[0], places[:, 1] - to[1]) <= np.hypot(AROUND, AROUND) + 0.5
    return places[: int(np.argmax(near)) + 1]


def dots(finds: int, answers: list[Answer], given: int) -> list[str]:
    """The kind of dot for each find when this many answers have been given."""
    looks = ["marked"] * finds
    for answer in answers[:given]:
        looks[answer["find"]] = "person" if answer["person"] else "no"
    return looks


def trees_of(config: Config) -> list[Place]:
    models = with_somebody(config)[0]
    places = {
        cast(Place, tuple(map(float, part.split("<pose>")[1].split()[:2]))[::-1])
        for part in models.split('<model name="trees">')[1].split("<visual")[1:]
    }
    return sorted(places)


def apart(places: np.ndarray, least: float) -> list[int]:
    """The numbers of the places that are at least this many metres from the last one before them that was kept."""
    kept = [0]
    for i, place in enumerate(places):
        if np.hypot(*(place - places[kept[-1]])) >= least:
            kept.append(i)
    return kept


def most_hidden(laid: np.ndarray, clear: np.ndarray) -> np.ndarray:
    """The numbers of the pictures, from the one that hides most of the person to the one that hides least."""
    # Compares only the middle, which is 1.1 m wide and mostly shows the person.
    a, b = round(0.36 * laid.shape[1]), round(0.36 * laid.shape[2])
    unlike = [np.abs(picture[a:-a, b:-b].astype(int) - clear[a:-a, b:-b]).mean() for picture in laid]
    return np.argsort(unlike, kind="stable")[::-1]


def one_by_one(number: int, lasts: int, a_second: int) -> list[int]:
    """The index of the picture to show at each film frame, evenly from the first to the last, with a_second of them per
    second."""
    each = RATE // a_second
    last = (lasts - 1) // each
    return [round(i // each * (number - 1) / last) for i in range(lasts)]


def built_up(number: int, first: int, second: int) -> list[int]:
    """The number of pictures merged at each film frame: just over half of them after `first` frames, and all of them
    after `second` more."""
    return [
        round(n) for n in np.interp(range(first + second + 1), (0, first, first + second), (1, number // 2 + 1, number))
    ]


def through_the_leaves(film: Film, lasts: dict[int, int]) -> Iterator[Image.Image | int]:
    """The pictures from the second look one at a time, and then more and more of them merged. The median picture stays
    beside them: as many hide more of the person as hide less. lasts has the length of each line in film frames."""
    answer = next(answer for answer in read_lines(film.folder / "answers.jsonl") if answer["person"])
    laid = of_a_find(film.folder, film.poses, film.frames, answer["north"], answer["east"])
    clear = blend(laid, votes(laid))
    laid = laid[most_hidden(laid, clear)]
    # The drone goes straight down at a corner of its square, and the pictures from there are all nearly the same. Only
    # those from different places are shown alone: the half that hides most, in the order they were taken, and then the
    # median picture. The person can be clearly visible in the others, and then the film has nothing to reveal.
    places = np.array([(pose.north, pose.east) for pose in (film.poses.at(frame["time"]) for frame in film.frames)])
    moving = [film.frames[i] for i in apart(places, 0.5)]
    alone = of_a_find(film.folder, film.poses, moving, answer["north"], answer["east"])
    order, half = most_hidden(alone, clear), len(alone) // 2 + 1
    alone = alone[[*sorted(order[: half - 1]), order[half - 1]]]
    together = [blend(laid[:n], votes(laid[:n])) for n in range(1, len(laid) + 1)]

    def sheet_with(*panels: tuple[np.ndarray, str, float, float, float]) -> Image.Image:
        """Each panel is a picture, the text above it, its left and top, and its width."""
        sheet = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        for picture, words, x, y, side in panels:
            Pen(sheet).text((x, 12), words, PAPER, 32)
            sheet.paste(lighter(picture, LEAVES).resize(pixels(side, side), Image.LANCZOS), pixels(x, y))
        return sheet

    side, left, right, middle = 500, 100, 680, (WIDTH - 500) / 2
    for i, n in enumerate(one_by_one(half, lasts[5] + lasts[6], 2)):
        if i == lasts[5]:
            yield 6
        yield sheet_with((alone[n], "One picture at a time", middle, 66, side))
    yield 7
    aside, first = round(0.4 * RATE), round(1.2 * RATE)
    for i in range(aside):  # the single picture moves aside to make room
        yield sheet_with((alone[-1], "One picture", middle + float(soft(i / aside)) * (left - middle), 66, side))
    for n in built_up(len(laid), first, lasts[7] - first):
        yield sheet_with(
            (alone[-1], "One picture", left, 66, side),
            (together[n - 1], f"{n} pictures put together" if n > 1 else "", right, 66, side),
        )
    yield 8
    for i in range(round(2.6 * RATE)):
        share, size = float(soft(min(1, i / RATE))), 564
        yield sheet_with(
            (
                together[-1],
                "",
                right + share * ((WIDTH - size) / 2 - right),
                66 + share * (10 - 66),
                side + share * (size - side),
            )
        )


def everybody(runs: Path, lasts: int, across: int = 8) -> Iterator[Image.Image]:
    """The person in each of the 30 forests, in the picture with the highest confidence. The last one appears just
    before the line ends. lasts is its length in film frames."""
    flights = flown("lying-last")
    said(12, sum(flight["finds"]["found"] for flight in flights))
    said(12, len(flights))
    assert all(flight["finds"]["persons"] == 1 for flight in flights)
    views, down = [portrait(runs / flight["folder"]) for flight in flights], -(-len(flights) // across)
    side = (HEIGHT - BAND - 20 + 8) / down - 8
    picture = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
    for k, view in enumerate(views):
        picture = picture.copy()
        row = min(across, len(views) - k // across * across)  # how many there are in this row
        picture.paste(
            view.resize(pixels(side, side), Image.LANCZOS),
            pixels((WIDTH + 8 - row * (side + 8)) / 2 + k % across * (side + 8), 10 + k // across * (side + 8)),
        )
        yield from [picture] * (lasts * 9 // 10 // len(views))


def portrait(folder: Path) -> Image.Image:
    """The person in the picture named in the answer from the second look, with the box that the drone saved."""
    film = Film(folder, 1)
    (person,) = film.persons
    answer = min(
        (answer for answer in read_lines(folder / "answers.jsonl") if answer["person"]),
        key=lambda answer: np.hypot(answer["north"] - person["north"], answer["east"] - person["east"]),
    )
    pose = film.poses.at(next(frame["time"] for frame in film.frames if frame["file"] == answer["file"]))
    u, v = place_to_pixel(CAMERA, pose, person["north"], person["east"])
    picture = Image.open(folder / answer["file"]).convert("RGB")
    left, top = (round(np.clip(at - 70, 0, length - 140)) for at, length in zip((float(u), float(v)), picture.size))
    seen = next(line for line in read_lines(folder / "seen.jsonl") if line["file"] == answer["file"])
    square = picture.crop((left, top, left + 140, top + 140))
    light = float(np.clip(80 / np.asarray(square).mean(), LIGHTER, 4))  # more for those in deep shade
    square = lighter(square, light).resize((560, 560), Image.LANCZOS)
    for x, y, wide, high, _ in seen["boxes"]:
        x, y = 4 * (x * CAMERA.width - left), 4 * (y * CAMERA.height - top)
        ImageDraw.Draw(square).rectangle(
            (x - 12, y - 12, x + 4 * wide * CAMERA.width + 12, y + 4 * high * CAMERA.height + 12), None, ORANGE, 9
        )
    return square


def flown(name: str) -> list[Result]:
    return counted([json.loads(line) for line in (RESULTS / f"flights/{name}.jsonl").read_text().splitlines()])[0]


def front(picture: Image.Image) -> Image.Image:
    """The picture in README.md. GitHub cannot play the film there, so the text says what a click does."""
    picture = caption(picture.copy(), "", "")
    pen, x, y = Pen(picture), 92, HEIGHT - BAND / 2
    pen.circle(x, y, 36, PAPER, PAPER, 1)
    pen.pen.polygon([pixels(x - 11, y - 18), pixels(x - 11, y + 18), pixels(x + 20, y)], INK)
    pen.text((156, HEIGHT - 110), "Click to download and view the video", PAPER, 34)
    pen.text((156, HEIGHT - 56), "A drone searches a forest for a missing person.", "#d0d0d0", 21)
    return picture.resize((WIDTH, HEIGHT), Image.LANCZOS)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("flight", type=Path, help="the flight to follow")
    parser.add_argument("scenes", type=Path, help="the folder with the pictures from outside")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    film, scenes = Film(arguments.flight, 1), arguments.scenes
    lengths = {line: seconds(VOICE / f"{line:02d}.mp3") for line in WORDS}
    starts: dict[int, float]
    starts, silent = {}, arguments.out.with_suffix(".silent.mp4")
    lasts, above = {line: round((length + BREATH) * RATE) for line, length in lengths.items()}, Above(film)

    def follow() -> Iterator[Image.Image]:
        return from_outside(scenes / "follow", power=0.7)

    dive = list(from_outside(scenes / "dive", ((0, LIGHTER),), first=20))
    story = [
        [1],
        from_outside(scenes / "take_off", ((15, LIGHTER), (45, 1))),
        [2],
        follow(),
        the_search(film, lasts[3]),
        [4],
        above.search(),
        from_outside(scenes / "descend", ((0, LIGHTER),), first=70),
        [5],
        through_the_leaves(film, lasts),
        [9],
        above.answers(lengths[9] + 0.6),
        [*dive[:50], 10, *dive[50:], *dive[-1:] * RATE],  # line 10 starts just before the person comes into view
        [11],
        from_outside(scenes / "land", ((105, 1), (135, LIGHTER))),
        [12],
        everybody(arguments.flight.parent, lasts[12]),
    ]
    longer = {**lengths, 12: lengths[12] + 0.6}  # the last caption stays a little longer
    film_file(silent, told(joined(story), longer, starts), crf=12)
    add_voice(silent, arguments.out, starts, lengths)
    pictures = list(follow())
    front(pictures[len(pictures) // 2]).save(arguments.out.with_suffix(".jpg"), quality=88)


if __name__ == "__main__":
    main()
