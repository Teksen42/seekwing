"""Makes a short film of one or more flights: what the camera sees, where the drone is, and what it finds.

    python3 -m vision.film.film --out film.mp4 ~/drone-data/runs/2026-12-27_055209-field-search-5

It shows the recorded pictures and finds of the flight. It also marks the person, whose position the drone never knew.
"""

import argparse
import json
import subprocess
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vision.film import figures
from vision.film.figures import INK, LINES, MUTED, PAPER
from vision.drone.finder import Poses
from vision.drone.geometry import Camera, Place, Pose, place_to_pixel
from vision.flights.measure import FOUND_WITHIN, judge_finds, read_lines
from vision.drone.poses import Frame
from vision.simulator.worlds import FIELD, FOV_DEG

# Every position and size below is in a layout of 1280 x 720. The film is SHARP times larger, which is full HD.
WIDTH, HEIGHT, SHARP = 1280, 720, 1.5
VIEW = Camera(960, 720, FOV_DEG)
RATE = 30  # pictures per second
HOLD = 2 * RATE  # pictures that the film stops for at a find
MAP, LEFT, TOP = 272, 984, 150  # the map of the field: its size and its corner
HALF = 40  # pixels in the camera picture: half the width of a close-up
ROWS = 5  # only this many of the newest finds have a line of text. A forest can give twice as many.
LIST = TOP + MAP + 24
BLUE, ORANGE = "#257de0", "#f47230"
PROBLEMS = {
    "wind": "Wind, 8 m/s",
    "dim light": "Dim light",
    "low battery": "Low battery",
    "lost connection": "Lost connection",
}


def pixels(*layout: float) -> tuple[int, ...]:
    """Converts from the layout to whole pixels in the film."""
    return tuple(round(number * SHARP) for number in layout)


def font(size: float) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype("NotoSans-Regular.ttf", *pixels(size))
    except OSError:
        return figures.font(*pixels(size))


def empty() -> Image.Image:
    return Image.new("RGB", pixels(WIDTH, HEIGHT), PAPER)


class Pen:
    """Draws on a picture of the film, with positions and sizes in the layout."""

    def __init__(self, picture: Image.Image) -> None:
        self.pen = ImageDraw.Draw(picture)

    def text(self, place: Place, text: str, colour: str, size: float, edge: float = 0, anchor: str = "la") -> None:
        self.pen.text(pixels(*place), text, colour, font(size), anchor, stroke_width=pixels(edge)[0], stroke_fill=INK)

    def line(self, points: list[Place], colour: str, width: float) -> None:
        self.pen.line([pixels(*point) for point in points], colour, *pixels(width))

    def box(
        self, corners: tuple[float, float, float, float], inside: str | None, edge: str | None = None, width: float = 1
    ) -> None:
        self.pen.rectangle(pixels(*corners), inside, edge, *pixels(width))

    def circle(self, x: float, y: float, radius: float, inside: str | None, edge: str | None, width: float) -> None:
        self.pen.ellipse(pixels(x - radius, y - radius, x + radius, y + radius), inside, edge, *pixels(width))


def on_map(north: float, east: float) -> tuple[float, float]:
    return LEFT + east / FIELD * MAP, TOP + (1 - north / FIELD) * MAP


def moments(times: list[float], finds: list[dict[str, Any]], every: int) -> list[tuple[int, list[int]]]:
    """The indices of the pictures to show, each with the finds made since the previous one."""
    chosen, before = [], -np.inf
    for i in range(0, len(times), every):
        chosen.append((i, [k for k, find in enumerate(finds) if before < find["time"] <= times[i]]))
        before = times[i]
    return chosen


def square_around(  # type: ignore[return]
    size: tuple[int, int], u: float, v: float
) -> tuple[int, int, int, int] | None:
    """The left, top, right and bottom of the close-up of a place, or None if part of it is outside the picture."""
    left, top = round(u) - HALF, round(v) - HALF
    if min(left, top) >= 0 and left + 2 * HALF <= size[0] and top + 2 * HALF <= size[1]:
        return left, top, left + 2 * HALF, top + 2 * HALF


class Film:
    def __init__(self, folder: Path, every: int) -> None:
        self.folder, self.every = folder, every
        self.config = json.loads((folder / "config.json").read_text())
        self.persons = json.loads((folder / "truth.json").read_text())["persons"]
        self.finds = [find for find in read_lines(folder / "finds.jsonl") if find.get("kind") != "bag"]
        self.right = [
            any(
                np.hypot(find["north"] - person["north"], find["east"] - person["east"]) <= FOUND_WITHIN
                for person in self.persons
            )
            for find in self.finds
        ]
        self.poses = Poses.of_flight(folder)
        self.time, self.place = np.array(self.poses.time), np.array(self.poses.place)
        up = np.flatnonzero(self.place[:, 2] > 0.5)
        self.start, end = self.time[up[0]] - 2, self.time[up[-1]] + 2
        self.frames = [frame for frame in read_lines(folder / "frames.jsonl") if self.start <= frame["time"] <= end]

    def frame_of(self, k: int) -> Frame:
        """The picture with find k in it. The drone has already passed the place when the find is made."""
        return next(frame for frame in self.frames if frame["file"] == self.finds[k]["file"])

    def nearest_to(self, k: int) -> Frame:
        """The picture that was taken closest to find k. The one named in the find can have it at the very edge."""

        def metres(frame: Frame) -> float:
            pose = self.poses.at(frame["time"])
            return np.hypot(pose.north - self.finds[k]["north"], pose.east - self.finds[k]["east"])

        return min(
            (frame for frame in self.frames if self.poses.at(frame["time"]).altitude > self.config["altitude_m"] - 3),
            key=metres,
        )

    def title(self) -> tuple[str, str, str]:
        world = (
            f"Forest, {self.config['density']} trees per hectare" if self.config["world"] == "forest" else "Open field"
        )
        return world, PROBLEMS.get(self.config["problem"], ""), f"Seed {self.config['seed']}"

    def picture(self, frame: Frame, found: list[int], zoom: int | None = None) -> Image.Image:
        """One picture of the film, with the finds made so far. zoom is the find to show close up."""
        pose = self.poses.at(frame["time"])
        photo = Image.open(self.folder / frame["file"]).convert("RGB")
        sheet = empty()
        sheet.paste(photo.resize(pixels(VIEW.width, VIEW.height), Image.LANCZOS), (0, 0))
        pen = Pen(sheet)
        if pose.altitude > 5:
            for person in self.persons:
                if at := self.in_view(pose, person):
                    pen.circle(*at, 48, None, PAPER, 3)
                    pen.text((at[0], at[1] + 54), "person", PAPER, 17, edge=2, anchor="ma")
            for k in found:
                if at := self.in_view(pose, self.finds[k]):
                    pen.circle(*at, 34, None, ORANGE, 3)
                    if k == zoom:
                        self.close_up(sheet, pen, photo, *at, "Person" if self.right[k] else "False alarm")
        pen.box((VIEW.width, 0, WIDTH, HEIGHT), PAPER)
        self.side(pen, frame, pose, found)
        return sheet

    def in_view(self, pose: Pose, place: Mapping[str, Any]) -> tuple[float, float] | None:
        u, v = (float(x) for x in place_to_pixel(VIEW, pose, place["north"], place["east"]))
        return (u, v) if 0 <= u < VIEW.width and 0 <= v < VIEW.height else None

    def close_up(self, sheet: Image.Image, pen: Pen, photo: Image.Image, u: float, v: float, what: str) -> None:
        scale = photo.width / VIEW.width
        square = square_around(photo.size, u * scale, v * scale)
        if not square:
            return
        cut = photo.crop(square).resize(pixels(300, 300), Image.LANCZOS)
        x = 20 if u > VIEW.width / 2 else VIEW.width - 320  # not on top of the find
        sheet.paste(cut, pixels(x, 20))
        pen.box((x, 20, x + 300, 320), None, PAPER, 3)
        pen.text((x + 14, 308), what, PAPER, 21, edge=2, anchor="ls")

    def side(self, pen: Pen, frame: Frame, pose: Pose, found: list[int]) -> None:
        world, problem, seed = self.title()
        pen.text((LEFT, 22), world, INK, 21)
        pen.text((LEFT, 52), problem or seed, INK if problem else MUTED, 17)
        if problem:
            pen.text((LEFT, 76), seed, MUTED, 17)
        seconds = max(0, frame["time"] - self.start - 2)
        pen.text((LEFT, 112), f"{int(seconds // 60)}:{int(seconds % 60):02d}   {pose.altitude:.0f} m up", INK, 17)
        pen.box((LEFT, TOP, LEFT + MAP, TOP + MAP), None, LINES, 2)
        flown = self.place[self.time <= frame["time"]][::5]
        if len(flown) > 1:
            pen.line([on_map(north, east) for north, east, _ in flown], BLUE, 2)
        for person in self.persons:
            pen.circle(*on_map(person["north"], person["east"]), 16, None, INK, 3)
        for k in found:
            x, y = on_map(self.finds[k]["north"], self.finds[k]["east"])
            pen.circle(x, y, 11, ORANGE, PAPER, 2)
            pen.text((x, y), str(k + 1), PAPER, 14, anchor="mm")
        pen.circle(*on_map(pose.north, pose.east), 6, INK, PAPER, 2)
        for row, k in enumerate(found[-ROWS:]):
            pen.text(
                (LEFT, LIST + 26 * row),
                f"Find {k + 1}:  {self.finds[k]['north']:.0f} m north, {self.finds[k]['east']:.0f} m east",
                INK,
                17,
            )
        pen.text((LEFT, HEIGHT - 62), "The ring on the map is the person", MUTED, 15)
        pen.text((LEFT, HEIGHT - 40), f"Played {round(self.every * RATE / 4)} times faster", MUTED, 15)

    def answer(self, last: Image.Image) -> Image.Image:
        """The final picture: what was right, beside the first person who was found. The drone never sees this."""
        sheet = last.copy()
        result = judge_finds(self.finds, self.persons)
        right = [k for k in result["first_find"] if k is not None]
        if right:
            sheet.paste(
                self.picture(self.nearest_to(right[0]), right[:1], zoom=right[0]).crop(
                    (0, 0, *pixels(VIEW.width, HEIGHT))
                )
            )
        pen = Pen(sheet)
        y = LIST + 26 * ROWS + 8
        pen.box((VIEW.width, y, WIDTH, HEIGHT), PAPER)
        pen.text((LEFT, y), "The answer", INK, 19)
        for i, metres in enumerate(result["metres_wrong"]):
            text = "The person was not found" if metres is None else f"Person found, {metres:.1f} m off"
            pen.text((LEFT, y + 30 + 24 * i), text, INK, 17)
        pen.text((LEFT, y + 30 + 24 * len(self.persons)), f"False alarms: {result['false_alarms']}", INK, 17)
        return sheet

    def pictures(
        self,
        hold: Callable[[bool], int] = lambda right: HOLD,
        after: Callable[[int | None], Iterable[Image.Image]] = lambda k: (),
    ) -> Iterator[Image.Image]:
        """All the pictures of the film. hold gives the number of pictures that a find is shown in, and after gives
        pictures to show right after it. after(None) is called when the flight is over, before the answer."""
        found, last = [], None
        for i, new in moments([frame["time"] for frame in self.frames], self.finds, self.every):
            for k in new:
                found.append(k)
                last = self.picture(self.frame_of(k), found, zoom=k)
                yield from [last] * hold(self.right[k])
                yield from after(k)
            last = self.picture(self.frames[i], found)
            yield last
        yield from after(None)
        yield from [self.answer(last)] * (2 * HOLD)


def h264(crf: int) -> list[str]:
    """A lower crf gives a better picture and a larger file: https://trac.ffmpeg.org/wiki/Encode/H.264."""
    return ["-c:v", "libx264", "-threads", "4", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p"]


def film_file(out: Path, pictures: Iterable[Image.Image], crf: int = 21) -> None:
    width, height = pixels(WIDTH, HEIGHT)
    raw = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(RATE), "-i", "-"]
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", *raw, *h264(crf), "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE,
    )
    number = 0
    for picture in pictures:
        ffmpeg.stdin.write(picture.tobytes())
        number += 1
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg could not make the film")
    print(f"{out}: {number / RATE:.0f} seconds")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--every", type=int, default=3, help="show every third picture from the flight")
    arguments = parser.parse_args()
    film_file(
        arguments.out, (picture for folder in arguments.folders for picture in Film(folder, arguments.every).pictures())
    )


if __name__ == "__main__":
    main()
