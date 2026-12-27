"""A short film of one or more flights: what the camera sees, where the drone is, and what it finds.

    python3 vision/film.py --out film.mp4 ~/drone-data/runs/2026-12-27_055209-field-search-5

Nothing in it is made for the film. It shows the pictures and the finds that the flight left behind,
and marks where the person is, which the drone never knew.
"""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from figures import INK, LINES, MUTED, PAPER, font
from finder import Poses
from geometry import Camera, place_to_pixel
from measure import FOUND_WITHIN, judge_finds, read_lines
from worlds import FIELD, FOV_DEG

SIZE = WIDTH, HEIGHT = 1280, 720
VIEW = Camera(960, 720, FOV_DEG)
RATE = 30  # pictures in a second
HOLD = 2 * RATE  # how long the film stops at a find
MAP, LEFT, TOP = 272, 984, 150  # the map of the field, in pixels
ROWS = 5  # the newest finds that have a line of text. A forest can give twice as many.
LIST = TOP + MAP + 24
BLUE, ORANGE = "#257de0", "#f47230"
PROBLEMS = {"wind": "Vind på 8 m/s", "dim light": "Svagt lys", "low battery": "Lavt batteri",
            "lost connection": "Forbindelsen forsvinder"}


def on_map(north, east):
    return LEFT + east / FIELD * MAP, TOP + (1 - north / FIELD) * MAP


def moments(times, finds, every):
    """The numbers of the pictures to show, each with the finds made since the one before."""
    chosen, before = [], -np.inf
    for i in range(0, len(times), every):
        chosen.append((i, [k for k, find in enumerate(finds) if before < find["time"] <= times[i]]))
        before = times[i]
    return chosen


def danish(number, digits=1):
    return f"{number:.{digits}f}".replace(".", ",")


def ring(pen, x, y, radius, colour):
    pen.ellipse((x - radius, y - radius, x + radius, y + radius), None, colour, 3)


class Film:
    def __init__(self, folder, every):
        self.folder, self.every = folder, every
        self.config = json.loads((folder / "config.json").read_text())
        self.persons = json.loads((folder / "truth.json").read_text())["persons"]
        self.finds = read_lines(folder / "finds.jsonl")
        self.right = [any(np.hypot(find["north"] - person["north"], find["east"] - person["east"]) <= FOUND_WITHIN
                          for person in self.persons) for find in self.finds]
        self.poses = Poses()
        for line in read_lines(folder / "flight.jsonl"):
            if "q" in line:
                self.poses.add(line)
        self.time, self.place = np.array(self.poses.time), np.array(self.poses.place)
        up = np.flatnonzero(self.place[:, 2] > 0.5)
        self.start, end = self.time[up[0]] - 2, self.time[up[-1]] + 2
        self.frames = [frame for frame in read_lines(folder / "frames.jsonl") if self.start <= frame["time"] <= end]

    def frame_of(self, k):
        """The picture with find k in it. When the find is decided, the drone has passed it."""
        return next(frame for frame in self.frames if frame["file"] == self.finds[k]["file"])

    def title(self):
        world = f"Skov, {self.config['density']} træer pr. hektar" if self.config["world"] == "forest" else "Åben mark"
        return world, PROBLEMS.get(self.config["problem"], ""), f"Simuleret. Seed {self.config['seed']}"

    def picture(self, frame, found, zoom=None):
        """One picture of the film, with the finds made so far. zoom is the find to show close up."""
        pose = self.poses.at(frame["time"])
        photo = Image.open(self.folder / frame["file"]).convert("RGB")
        sheet = Image.new("RGB", SIZE, PAPER)
        sheet.paste(photo.resize((VIEW.width, VIEW.height), Image.BILINEAR), (0, 0))
        pen = ImageDraw.Draw(sheet)
        if pose.altitude > 5:
            for person in self.persons:
                if at := self.in_view(pose, person):
                    ring(pen, *at, 48, PAPER)
                    pen.text((at[0], at[1] + 54), "person", PAPER, font(17), anchor="ma", stroke_width=2, stroke_fill=INK)
            for k in found:
                if at := self.in_view(pose, self.finds[k]):
                    ring(pen, *at, 34, ORANGE)
                    if k == zoom:
                        self.close_up(sheet, pen, photo, *at, "Person" if self.right[k] else "Falsk alarm")
        pen.rectangle((VIEW.width, 0, WIDTH, HEIGHT), PAPER)
        self.side(pen, frame, pose, found)
        return sheet

    def in_view(self, pose, place):
        u, v = (float(x) for x in place_to_pixel(VIEW, pose, place["north"], place["east"]))
        return (u, v) if 0 <= u < VIEW.width and 0 <= v < VIEW.height else None

    def close_up(self, sheet, pen, photo, u, v, what):
        scale, half = photo.width / VIEW.width, 40
        middle = u * scale, v * scale
        cut = photo.crop([round(m + side * half) for side in (-1, 1) for m in middle]).resize((300, 300), Image.LANCZOS)
        x = 20 if u > VIEW.width / 2 else VIEW.width - 320  # not on top of the find
        sheet.paste(cut, (x, 20))
        pen.rectangle((x, 20, x + 300, 320), None, PAPER, 3)
        pen.text((x + 14, 308), what, PAPER, font(21), anchor="ls", stroke_width=2, stroke_fill=INK)

    def side(self, pen, frame, pose, found):
        world, problem, simulated = self.title()
        pen.text((LEFT, 22), world, INK, font(21))
        pen.text((LEFT, 52), problem or simulated, INK if problem else MUTED, font(17))
        if problem:
            pen.text((LEFT, 76), simulated, MUTED, font(17))
        seconds = max(0, frame["time"] - self.start - 2)
        pen.text((LEFT, 112), f"{int(seconds // 60)}:{int(seconds % 60):02d}   {pose.altitude:.0f} m oppe", INK, font(17))
        pen.rectangle((LEFT, TOP, LEFT + MAP, TOP + MAP), None, LINES, 2)
        flown = self.place[self.time <= frame["time"]][::5]
        if len(flown) > 1:
            pen.line([on_map(north, east) for north, east, _ in flown], BLUE, 2)
        for person in self.persons:
            x, y = on_map(person["north"], person["east"])
            ring(pen, x, y, 16, INK)
        for k in found:
            x, y = on_map(self.finds[k]["north"], self.finds[k]["east"])
            pen.ellipse((x - 11, y - 11, x + 11, y + 11), ORANGE, PAPER, 2)
            pen.text((x, y), str(k + 1), PAPER, font(14), anchor="mm")
        x, y = on_map(pose.north, pose.east)
        pen.ellipse((x - 6, y - 6, x + 6, y + 6), INK, PAPER, 2)
        for row, k in enumerate(found[-ROWS:]):
            pen.text((LEFT, LIST + 26 * row),
                     f"Fund {k + 1}:  {self.finds[k]['north']:.0f} m nord, {self.finds[k]['east']:.0f} m øst", INK, font(17))
        pen.text((LEFT, HEIGHT - 62), "Ring på kortet: her er personen", MUTED, font(15))
        pen.text((LEFT, HEIGHT - 40), f"Afspillet {round(self.every * RATE / 4)} gange hurtigere", MUTED, font(15))

    def answer(self, last):
        """What was right, beside the first person who was found. The drone never sees these answers."""
        sheet = last.copy()
        result = judge_finds(self.finds, self.persons)
        right = [k for k in result["first_find"] if k is not None]
        if right:
            sheet.paste(self.picture(self.frame_of(right[0]), right[:1], zoom=right[0]).crop((0, 0, VIEW.width, HEIGHT)))
        pen = ImageDraw.Draw(sheet)
        y = LIST + 26 * ROWS + 8
        pen.rectangle((VIEW.width, y, WIDTH, HEIGHT), PAPER)
        pen.text((LEFT, y), "Facit", INK, font(19))
        for i, metres in enumerate(result["metres_wrong"]):
            text = "Personen blev ikke fundet" if metres is None else f"Person fundet, {danish(metres)} m forkert"
            pen.text((LEFT, y + 30 + 24 * i), text, INK, font(17))
        pen.text((LEFT, y + 30 + 24 * len(self.persons)), f"Falske alarmer: {result['false_alarms']}", INK, font(17))
        return sheet

    def pictures(self, hold=lambda right: HOLD, after=lambda k: ()):
        """hold is how many pictures a find is shown in, and after gives pictures to show right after it."""
        found, last = [], None
        for i, new in moments([frame["time"] for frame in self.frames], self.finds, self.every):
            for k in new:
                found.append(k)
                last = self.picture(self.frame_of(k), found, zoom=k)
                yield from [last] * hold(self.right[k])
                yield from after(k)
            last = self.picture(self.frames[i], found)
            yield last
        yield from [self.answer(last)] * (2 * HOLD)


def film_file(out, pictures):
    # https://trac.ffmpeg.org/wiki/Encode/H.264
    ffmpeg = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
                               "-r", str(RATE), "-i", "-", "-c:v", "libx264", "-threads", "2", "-crf", "30", "-pix_fmt", "yuv420p",
                               "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    number = 0
    for picture in pictures:
        ffmpeg.stdin.write(picture.tobytes())
        number += 1
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg could not make the film")
    print(f"{out}: {number / RATE:.0f} seconds")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--every", type=int, default=3, help="show every third picture from the flight")
    arguments = parser.parse_args()
    film_file(arguments.out, (picture for folder in arguments.folders for picture in Film(folder, arguments.every).pictures()))


if __name__ == "__main__":
    main()
