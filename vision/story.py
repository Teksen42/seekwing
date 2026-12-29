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
from PIL import Image, ImageDraw

from evaluate import counted
from figures import INK, MUTED, PAPER
from film import HEIGHT, ORANGE, RATE, WIDTH, Film, Pen, film_file, pixels
from finder import middle_on_the_ground
from geometry import pixel_to_place, place_to_pixel
from measure import read_lines
from outside import soft
from run import with_somebody
from scoring import FOUND_WITHIN
from second_look import AROUND, CAMERA
from see_through import LIGHTER, blend, lighter, of_a_find, votes
from things import walking_at
from worlds import FIELD

RESULTS = Path(__file__).parent.parent / "docs/resultater"
VOICE = Path(__file__).parent.parent / "docs/billeder/stemme"
WORDS = {  # what is said in 01.mp3 and so on, in two rows
    1: ("Someone is missing in this forest.", "A drone takes off to look for them."),
    2: ("It flies by itself, and a model I trained", "looks for people in every picture."),
    3: ("The orange boxes are its own. It draws one", "wherever it thinks it sees a person."),
    4: ("When it has been over the whole forest,", "it goes lower to check the places it marked."),
    5: ("Here, there are leaves in the way", "in most of the pictures."),
    6: ("But the drone keeps moving, so the leaves shift", "from picture to picture. Someone who lies still doesn't."),
    7: ("Afterwards, I put all the pictures together,", "and the leaves disappear."),
    8: ("There they are.", ""),
    9: ("It checked every place it marked.", ""),
    10: ("Only this one was a person.", ""),
    11: ("Then it flies home, and lands by itself.", ""),
    12: ("It can also spot someone who is walking.", ""),
    13: ("I tried it in 30 forests, with one person lying in each.", "It found all 30."),
}
WAIT = 0  # stands between pictures as a line does: stay here until the voice is done
BREATH = 0.45  # seconds between two lines of the voice
BAND = 136  # how high the dark band with a caption is
FADE = 10  # pictures from one scene to the next
SKY = "#7cc4ff"  # the route on the dark map
DOTS = {"marked": (11, ORANGE), "person": (17, ORANGE), "no": (8, "#5c5c5c")}  # how big a place is on the map, and its colour
LEAVES = 2.3  # how much lighter the pictures of the place under the trees are made. That is more than the others, because the shade is deep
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
                    "-filter_complex", f"{late}{together}amix={len(files)}:normalize=0,volume=-1dB,apad[voice]", "-map", "0:v", "-map", "[voice]",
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
        pen.text((44, HEIGHT - 72 + (row - (1 if second else 0.5)) * 52), words, PAPER, 38)
    return picture


def from_outside(folder, times=((0, 1.0),), first=0, power=1.0):
    """times is how much lighter the pictures are made: (number of the picture, times), and in between it changes evenly. Where the
    sky is in the picture, it has to stay as it is, and then a power under 1 makes only the dark parts lighter. first is the
    picture to begin with."""
    for i, path in enumerate(sorted(folder.glob("*.jpg"))[first:], first):
        picture, now = Image.open(path).convert("RGB").resize(pixels(WIDTH, HEIGHT), Image.LANCZOS), float(np.interp(i, *zip(*times)))
        if power != 1:
            picture = picture.point(lambda value: 255 * (value / 255) ** power)
        yield picture if now == 1 else lighter(picture, now)


class Eye:
    """What the drone's camera saw during the search, with the boxes that the drone drew in it."""

    def __init__(self, film):
        self.film, self.times = film, np.array([frame["time"] for frame in film.frames])
        self.boxes = {line["file"]: line["boxes"] for line in read_lines(film.folder / "seen.jsonl")}
        self.name, self.photo, self.shown = None, None, False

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
            size = 1 / (1 + 3 * closer)
            middle = middle + (1 - (1 - closer) * size) * (target - middle)  # so the box goes straight to the middle of the film
        width, height = size * WIDE[0], size * WIDE[1]
        left, top = np.clip(middle[0] - width / 2, 0, CAMERA.width - width), np.clip(middle[1] - height / 2, 0, CAMERA.height - height)
        across, down = pixels(WIDTH, HEIGHT)
        view = self.photo.transform((across, down), Image.AFFINE, (width / across, 0, left, 0, height / down, top), Image.BICUBIC)
        pen, self.shown = Pen(view), False  # whether there is a box that the words do not cover
        for x, y, wide, high, _ in self.boxes.get(frame["file"], []):
            x, y, wide, high = ((one * whole - start) * WIDTH / width for one, whole, start in (
                (x, CAMERA.width, left), (y, CAMERA.height, top), (wide, CAMERA.width, 0), (high, CAMERA.height, 0)))
            pen.box((x - 6, y - 6, x + wide + 6, y + high + 6), None, ORANGE, 3)
            self.shown = self.shown or bool(0 < x < WIDTH - wide and 0 < y < HEIGHT - BAND - high - 6)
        return view


def the_search(film, lasts):
    """From a while before the drone sees the person, and closer to the box it draws for as long as the voice says what the boxes
    are. That begins when there is one. lasts is how many pictures of the film it needs."""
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

    def __init__(self, film):
        self.film, self.side, self.top, self.left = film, 550, 17, (WIDTH - 550) / 2
        self.ground = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        pen = Pen(self.ground)
        for tree in trees_of(film.config):
            if 0 <= tree[0] <= FIELD and 0 <= tree[1] <= FIELD:
                pen.circle(*self.on(*tree), 4.5, "#3f5a34", "#2f4527", 1)
        pen.box((self.left, self.top, self.left + self.side, self.top + self.side), None, MUTED, 1)
        over = film.place[:, 2] > film.config["altitude_m"] - 1
        self.flown, self.times = film.place[over][::5], film.time[over][::5]

    def on(self, north, east):
        return self.left + east / FIELD * self.side, self.top + (1 - north / FIELD) * self.side

    def picture(self, gone, looks):
        """gone is how much of the route is flown, and looks is how each find is shown."""
        picture = self.ground.copy()
        pen = Pen(picture)
        pen.line([self.on(north, east) for north, east, _ in self.flown[:gone]], SKY, 3)
        for find, look in zip(self.film.finds, looks):
            if find["time"] <= self.times[gone - 1]:
                size, colour = DOTS[look]
                pen.circle(*self.on(find["north"], find["east"]), size, colour, PAPER if look != "no" else None, 2)
        return picture

    def search(self, number=round(1.9 * RATE)):
        """The route, and then on to the first place that the drone looks at again."""
        def with_the_drone(gone, place):
            picture = self.picture(gone, ["marked"] * len(self.film.finds))
            Pen(picture).circle(*self.on(*place[:2]), 8, PAPER, INK, 2)
            return picture

        for i in range(number):
            gone = max(2, round(len(self.flown) * i / number))
            yield with_the_drone(gone, self.flown[gone - 1])
        first = self.film.finds[read_lines(self.film.folder / "answers.jsonl")[0]["find"]]
        way = on_the_way(self.film.place[self.film.time >= self.times[-1]], (first["north"], first["east"]))
        for i in range(RATE):
            yield with_the_drone(len(self.flown), way[min(len(way) - 1, round(len(way) * i / (0.8 * RATE)))])

    def answers(self, seconds):
        """The places go out one after the other, in the order that the drone looked at them again, and the person is left."""
        answers = read_lines(self.film.folder / "answers.jsonl")
        said(10)  # "this one"
        assert sum(answer["person"] for answer in answers) == 1 and len(answers) == len(self.film.finds)
        number = round(seconds * RATE)
        for i in range(number):
            yield self.picture(len(self.flown), dots(len(self.film.finds), answers, min(len(answers), i * (len(answers) + 1) * 4 // (3 * number))))


def on_the_way(places, to):
    """The part of a track until the drone is at the square that it flies around this place."""
    near = np.hypot(places[:, 0] - to[0], places[:, 1] - to[1]) <= np.hypot(AROUND, AROUND) + 0.5
    return places[:int(np.argmax(near)) + 1]


def dots(finds, answers, given):
    """How each find looks on the map when that many answers are given."""
    looks = ["marked"] * finds
    for answer in answers[:given]:
        looks[answer["find"]] = "person" if answer["person"] else "no"
    return looks


def trees_of(config):
    models = with_somebody(config)[0]
    places = {tuple(map(float, part.split("<pose>")[1].split()[:2]))[::-1] for part in models.split('<model name="trees">')[1].split("<visual")[1:]}
    return sorted(places)


def hidden_first(laid, clear):
    """The same pictures, with those first where the middle is least like the clear one. In the order they were taken, the person can
    be plain to see in the first of them, and then there is nothing to find out."""
    a, b = round(0.36 * laid.shape[1]), round(0.36 * laid.shape[2])  # what is left is 1.1 m wide, and most of that is the person
    unlike = [np.abs(picture[a:-a, b:-b].astype(int) - clear[a:-a, b:-b]).mean() for picture in laid]
    return laid[np.argsort(unlike, kind="stable")[::-1]]


def one_by_one(number, lasts, a_second):
    """Which of the pictures is shown at each picture of the film: evenly from the first to the last of them, and that many a second."""
    each = RATE // a_second
    last = (lasts - 1) // each
    return [round(i // each * (number - 1) / last) for i in range(lasts)]


def built_up(number, first, second):
    """How many pictures are put together at each picture of the film: a little more than half of them after first, and all after second more."""
    return [round(n) for n in np.interp(range(first + second + 1), (0, first, first + second), (1, number // 2 + 1, number))]


def through_the_leaves(film, lasts):
    """The pictures from the second look, one after the other, and then what is left when more and more of them are put together. The
    one in the middle of the row stays beside them: as many hide more of the person as hide less. lasts is how many pictures of the
    film each line of the voice needs."""
    answer = next(answer for answer in read_lines(film.folder / "answers.jsonl") if answer["person"])
    laid = of_a_find(film.folder, film.poses, film.frames, answer["north"], answer["east"])
    laid = hidden_first(laid, blend(laid, votes(laid)))
    together = [blend(laid[:n], votes(laid[:n])) for n in range(1, len(laid) + 1)]

    def sheet_with(*panels):
        """Each panel is a picture, the words over it, how far it is from the left and from the top, and how wide it is."""
        sheet = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
        for picture, words, x, y, side in panels:
            Pen(sheet).text((x, 12), words, PAPER, 32)
            sheet.paste(lighter(picture, LEAVES).resize(pixels(side, side), Image.LANCZOS), pixels(x, y))
        return sheet

    half, side, left, right, middle = len(laid) // 2 + 1, 500, 100, 680, (WIDTH - 500) / 2
    for i, n in enumerate(one_by_one(half, lasts[5] + lasts[6], 3)):
        if i == lasts[5]:
            yield 6
        yield sheet_with((laid[n], "One picture, the most hidden first", middle, 66, side))
    yield 7
    aside, first = round(0.4 * RATE), round(1.2 * RATE)
    for i in range(aside):  # it makes room
        yield sheet_with((laid[half - 1], "One picture", middle + float(soft(i / aside)) * (left - middle), 66, side))
    for n in built_up(len(laid), first, lasts[7] - first):
        yield sheet_with((laid[half - 1], "One picture", left, 66, side), (together[n - 1], f"{n} pictures put together" if n > 1 else "", right, 66, side))
    yield 8
    for i in range(round(2.6 * RATE)):
        share, size = float(soft(min(1, i / RATE))), 564
        yield sheet_with((together[-1], "", right + share * ((WIDTH - size) / 2 - right), 66 + share * (10 - 66), side + share * (size - side)))


class Still:
    """A piece of the ground that fills the film and is held still while the drone flies over it, so that only what moves by itself moves."""

    def __init__(self, north, east, scale=80):
        self.north, self.east, self.scale = north, east, scale  # scale is how much of the film a metre is
        across, down = pixels(WIDTH, HEIGHT)
        x, y = np.meshgrid((np.arange(across) + 0.5) * WIDTH / across, (np.arange(down) + 0.5) * HEIGHT / down)
        self.places = north + ((HEIGHT - BAND) / 2 - y) / scale, east + (x - WIDTH / 2) / scale

    def on(self, north, east):
        return WIDTH / 2 + (east - self.east) * self.scale, (HEIGHT - BAND) / 2 - (north - self.north) * self.scale

    def inside(self, pose):
        u, v = place_to_pixel(CAMERA, pose, *(at[::len(at) - 1, ::len(at[0]) - 1] for at in self.places))
        return bool(u.min() >= 0 and v.min() >= 0 and u.max() < CAMERA.width and v.max() < CAMERA.height)

    def picture(self, photo, pose, boxes):
        u, v = place_to_pixel(CAMERA, pose, *self.places)
        view = Image.fromarray(cv2.remap(np.asarray(photo), u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC))
        for left, top, width, height, _ in boxes:
            corners = [self.on(*pixel_to_place(CAMERA, pose, u * CAMERA.width, v * CAMERA.height)) for u in (left, left + width) for v in (top, top + height)]
            Pen(view).box((*np.min(corners, axis=0).tolist(), *np.max(corners, axis=0).tolist()), None, ORANGE, 3)
        return view


def in_a_row(true):
    """The places in the list of the most that come right after each other."""
    longest, now = [], []
    for i, one in enumerate([*true, False]):
        now = [*now, i] if one else []
        longest = max(longest, now, key=len)
    return longest


def someone_walks(folder, a_second=7):
    """The pictures from the search where the drone has a box around the person, after each other. The camera takes 4 a second."""
    film = Film(folder, 1)
    boxes, (person,) = {line["file"]: line["boxes"] for line in read_lines(folder / "seen.jsonl")}, film.persons
    seen = [frame for frame in film.frames if film.poses.at(frame["time"]).altitude > film.config["altitude_m"] - 3]

    def nearest(frame):
        """Where the box nearest to the person is, and how far from them."""
        north, east = walking_at((person["north"], person["east"]), person["walks"], frame["time"])
        places = [middle_on_the_ground(film.poses.at(frame["time"]), box) for box in boxes.get(frame["file"], [])]
        return min(((float(np.hypot(place[0] - north, place[1] - east)), place) for place in places), default=(np.inf, None))

    row = [seen[i] for i in in_a_row([nearest(frame)[0] <= FOUND_WITHIN for frame in seen])]
    still = Still(*np.mean([nearest(frame)[1] for frame in row], axis=0))
    row = [frame for frame in row if still.inside(film.poses.at(frame["time"]))]
    for i in range(len(row) * RATE // a_second):
        frame = row[i * a_second // RATE]
        yield still.picture(lighter(Image.open(folder / frame["file"]).convert("RGB")), film.poses.at(frame["time"]), boxes[frame["file"]])


def everybody(runs, lasts, across=8):
    """The person in each of the 30 forests, in the picture where the drone was surest. The last one comes just before the voice is
    done, and lasts is how many pictures of the film that takes."""
    flights = flown("ting-ny")
    said(13, sum(flight["finds"]["found"] for flight in flights))
    said(13, len(flights))
    assert all(flight["finds"]["persons"] == 1 for flight in flights)
    views, down = [portrait(runs / flight["folder"]) for flight in flights], -(-len(flights) // across)
    side = (HEIGHT - BAND - 20 + 8) / down - 8
    picture = Image.new("RGB", pixels(WIDTH, HEIGHT), INK)
    for k, view in enumerate(views):
        picture, row = picture.copy(), min(across, len(views) - k // across * across)  # how many there are beside each other here
        picture.paste(view.resize(pixels(side, side), Image.LANCZOS),
                      pixels((WIDTH + 8 - row * (side + 8)) / 2 + k % across * (side + 8), 10 + k // across * (side + 8)))
        yield from [picture] * (lasts * 9 // 10 // len(views))


def portrait(folder):
    """The person in the picture that the answer from the second look points at, with the box that the drone drew there."""
    film = Film(folder, 1)
    person, = film.persons
    answer = min((answer for answer in read_lines(folder / "answers.jsonl") if answer["person"]),
                 key=lambda answer: np.hypot(answer["north"] - person["north"], answer["east"] - person["east"]))
    pose = film.poses.at(next(frame["time"] for frame in film.frames if frame["file"] == answer["file"]))
    u, v = place_to_pixel(CAMERA, pose, person["north"], person["east"])
    picture = Image.open(folder / answer["file"]).convert("RGB")
    left, top = (round(np.clip(at - 70, 0, length - 140)) for at, length in zip((float(u), float(v)), picture.size))
    seen = next(line for line in read_lines(folder / "seen.jsonl") if line["file"] == answer["file"])
    square = lighter(picture.crop((left, top, left + 140, top + 140))).resize((560, 560), Image.LANCZOS)
    for x, y, wide, high, _ in seen["boxes"]:
        x, y = 4 * (x * CAMERA.width - left), 4 * (y * CAMERA.height - top)
        ImageDraw.Draw(square).rectangle((x - 12, y - 12, x + 4 * wide * CAMERA.width + 12, y + 4 * high * CAMERA.height + 12), None, ORANGE, 9)
    return square


def flown(name):
    return counted([json.loads(line) for line in (RESULTS / f"ture/{name}.jsonl").read_text().splitlines()])[0]


def front(picture):
    """The picture in README.md. GitHub cannot play the film there, so it says what a click does."""
    picture = caption(picture.copy(), "", "")
    pen, x, y = Pen(picture), 92, HEIGHT - BAND / 2
    pen.circle(x, y, 36, PAPER, PAPER, 1)
    pen.pen.polygon([pixels(x - 11, y - 18), pixels(x - 11, y + 18), pixels(x + 20, y)], INK)
    pen.text((156, HEIGHT - 110), "Click to download and view the video", PAPER, 34)
    pen.text((156, HEIGHT - 56), "A drone searches a forest for a missing person.", "#d0d0d0", 21)
    return picture.resize((WIDTH, HEIGHT), Image.LANCZOS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("flight", type=Path, help="the flight to follow")
    parser.add_argument("walks", type=Path, help="a flight where the person walks")
    parser.add_argument("scenes", type=Path, help="the folder with the pictures from outside")
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args()
    film, scenes = Film(arguments.flight, 1), arguments.scenes
    lengths = {line: seconds(VOICE / f"{line:02d}.mp3") for line in WORDS}
    starts, silent = {}, arguments.out.with_suffix(".silent.mp4")
    lasts, above = {line: round((length + BREATH) * RATE) for line, length in lengths.items()}, Above(film)

    def follow():
        return from_outside(scenes / "follow", power=0.7)

    dive = list(from_outside(scenes / "dive", ((0, LIGHTER),), first=20))
    film_file(silent, told(joined([
        [1], from_outside(scenes / "take_off", ((15, LIGHTER), (45, 1))),
        [2], follow(),
        the_search(film, lasts[3]),
        [4], above.search(), from_outside(scenes / "descend", ((0, LIGHTER),), first=70),
        [5], through_the_leaves(film, lasts),
        [9], above.answers(lengths[9] + 0.6),
        [*dive[:50], 10, *dive[50:], *dive[-1:] * RATE],  # the voice comes when the person is about to be seen
        [11], from_outside(scenes / "land", ((105, 1), (135, LIGHTER))),
        [12], someone_walks(arguments.walks),
        [13], everybody(arguments.flight.parent, lasts[13]),
    ]), {**lengths, 13: lengths[13] + 0.6}, starts))  # the last words stay a little
    add_voice(silent, arguments.out, starts, lengths)
    silent.unlink()
    pictures = list(follow())
    front(pictures[len(pictures) // 2]).save(arguments.out.with_suffix(".jpg"), quality=88)


if __name__ == "__main__":
    main()
