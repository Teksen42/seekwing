"""Draws a flight for its run folder: the route, and how well the field was covered."""

from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from vision.drone.geometry import Place
from vision.flights.flight_log import Track

INK, MUTED, PAPER = "#191919", "#666666", "#ffffff"
BLUE, ORANGE = "#257de0", "#f47230"


def font(size: float) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("segoeui.ttf", "DejaVuSans.ttf"):  # the fonts on Windows and on Ubuntu
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def draw_route(path: Path, flight: Track, corners: Sequence[Place]) -> None:
    """Draws the flight from above, north up, with the lines it should follow."""
    size, margin, top = 1400, 150, 170
    wanted = np.array(corners, dtype=float)
    low = np.minimum(wanted.min(axis=0), [flight.north.min(), flight.east.min()]) - 3
    high = np.maximum(wanted.max(axis=0), [flight.north.max(), flight.east.max()]) + 3
    scale = (size - 2 * margin) / (high - low).max()
    picture = Image.new("RGB", (size, size + top - margin), PAPER)
    pen = ImageDraw.Draw(picture)

    def on_page(north: np.ndarray, east: np.ndarray) -> list[tuple[float, float]]:
        return [(margin + (e - low[1]) * scale, top + (high[0] - n) * scale) for n, e in zip(north, east)]

    pen.text((60, 28), "The route from above", INK, font(36))
    pen.line((60, 104, 104, 104), MUTED, 3)
    pen.text((118, 88), "the plan", INK, font(26))
    pen.line((260, 104, 304, 104), BLUE, 6)
    pen.text((318, 88), "true position of the drone", INK, font(26))
    pen.line(on_page(*wanted.T), MUTED, 3)
    pen.line(on_page(flight.north, flight.east), BLUE, 5, joint="curve")
    for (north, east), (x, y) in zip(corners[:-1], on_page(*wanted[:-1].T)):
        pen.ellipse((x - 8, y - 8, x + 8, y + 8), PAPER, INK, 3)
        if len(corners) > 6:  # no room for the labels
            continue
        above = north > wanted[:, 0].mean()
        pen.text(
            (x, y + (-22 if above else 22)),
            f"{north:.0f} m north, {east:.0f} m east",
            MUTED,
            font(24),
            anchor="mb" if above else "ma",
        )
    picture.resize((picture.width // 2, picture.height // 2), Image.LANCZOS).save(path)


def draw_coverage(path: Path, pictures: np.ndarray, track: Track) -> None:
    """Draws how many pictures each square metre of the field is in, north up. Places in no picture are orange."""
    size, margin, top = 1400, 150, 170
    scale = (size - 2 * margin) / max(pictures.shape)
    most = pictures.max()
    share = pictures[::-1, :, None] / most  # row 0 is the south edge
    low, high = np.array([222, 235, 250]), np.array([37, 90, 165])
    colours = np.where(pictures[::-1, :, None] > 0, low + share * (high - low), [244, 114, 48])
    field = Image.fromarray(colours.astype(np.uint8)).resize(
        (round(pictures.shape[1] * scale), round(pictures.shape[0] * scale)), Image.NEAREST
    )
    picture = Image.new("RGB", (size, size + top - margin), PAPER)
    picture.paste(field, (margin, top))
    pen = ImageDraw.Draw(picture)
    pen.text((60, 28), "How many pictures each place is in", INK, font(36))
    x = 60
    for colour, text in ((ORANGE, "not seen"), (tuple(low), "1"), (tuple(high), f"{most}")):
        pen.rectangle((x, 92, x + 32, 116), colour)
        pen.text((x + 44, 88), text, INK, font(26))
        x += 84 + pen.textlength(text, font(26))
    pen.line((x, 104, x + 44, 104), INK, 3)
    pen.text((x + 58, 88), "true way of the drone", INK, font(26))
    pen.line(
        [
            (margin + east * scale, top + (pictures.shape[0] - north) * scale)
            for north, east in zip(track.north, track.east)
        ],
        INK,
        3,
    )
    pen.text(
        (margin, top + field.height + 14),
        f"The field is {pictures.shape[1]} m wide and {pictures.shape[0]} m long. North is up.",
        MUTED,
        font(24),
    )
    picture.resize((picture.width // 2, picture.height // 2), Image.LANCZOS).save(path)
