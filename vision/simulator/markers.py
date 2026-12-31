"""Four coloured squares at known places, to measure how accurately a pixel is converted to a place."""

import numpy as np
from PIL import Image

COLOURS = {"red": (255, 0, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0), "magenta": (255, 0, 255)}
SMALLEST = 20  # pixels in a marker


def find_markers(picture: Image.Image | np.ndarray) -> dict[str, tuple[float, float]]:
    """The middle of each marker in pixels. A marker that touches the edge is left out."""
    picture = np.asarray(picture).astype(int)
    brightest = picture.max(axis=2)
    colourful = brightest - picture.min(axis=2) > 80
    found = {}
    for name, colour in COLOURS.items():
        # Each channel must be clearly on or clearly off, relative to the brightest one.
        fits = colourful.copy()
        for channel, value in enumerate(colour):
            share = picture[:, :, channel] / np.maximum(brightest, 1)
            fits &= share > 0.7 if value else share < 0.4
        v, u = np.nonzero(fits)
        if len(u) < SMALLEST:
            continue
        height, width = fits.shape
        if u.min() == 0 or v.min() == 0 or u.max() == width - 1 or v.max() == height - 1:
            continue
        found[name] = (float(u.mean() + 0.5), float(v.mean() + 0.5))
    return found


def time_shift(error: np.ndarray, velocity: np.ndarray) -> float:
    """Seconds between the clock of the pictures and the clock of the log.

    If the two differ, a place is wrong by the speed times the difference. This is the difference that explains the
    errors best (least squares).
    """
    return float((error * velocity).sum() / (velocity**2).sum())
