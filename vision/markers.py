"""Four coloured squares on known places, to measure how well a pixel is turned into a place."""

import numpy as np

COLOURS = {"red": (255, 0, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0), "magenta": (255, 0, 255)}
SMALLEST = 20  # pixels


def find_markers(picture):
    """The middle of each marker in pixels. A marker that touches the edge is left out."""
    picture = np.asarray(picture).astype(int)
    brightest = picture.max(axis=2)
    colourful = brightest - picture.min(axis=2) > 80
    found = {}
    for name, colour in COLOURS.items():
        # Each channel must be clearly on or clearly off, however bright the light is.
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


def time_shift(error, velocity):
    """Seconds between the clock of the pictures and the clock of the log.

    If the two differ, the place is wrong by speed times the difference. This is the
    difference that explains the errors best (least squares).
    """
    return float((error * velocity).sum() / (velocity ** 2).sum())
