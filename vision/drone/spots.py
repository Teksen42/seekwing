"""Rejects spots that do not look like a whole person lying in the open.

The length of a spot in metres is known, because the height of the camera is. Stones are shorter than a person and tree
trunks are longer. A bush has the right length but only one colour, while a person has a jacket, trousers and skin. In a
forest only parts of a person are visible, so these rules are not used there.

The limits were chosen on fields 120-128 with 17 people on each (docs/decision-log.md number 43).
"""

import cv2
import numpy as np

from vision.drone.finding import average_nearby

cv2.setNumThreads(1)  # the finder already looks at several pictures at a time

SPOT = 12.0  # a pixel this odd belongs to a spot
SHORTEST, LONGEST = 1.45, 2.25  # metres, including the shadow beside the person
SEVERAL_COLOURS = 0.07  # the least colour_spread of a person


def lengths(spots: np.ndarray, cell: float) -> tuple[np.ndarray, np.ndarray]:
    """The number of each pixel's spot, and how long each spot is in metres. Spot 0 is all the rest."""
    # https://docs.opencv.org/5.x/d3/dc0/group__imgproc__shape.html
    number, labels, boxes, _ = cv2.connectedComponentsWithStats(spots.astype(np.uint8))
    metres = np.zeros(number)
    for spot in range(1, number):
        left, top, width, height = boxes[spot, :4]
        rows, columns = np.nonzero(labels[top : top + height, left : left + width] == spot)
        # The smallest box at any angle. Its sides run between the middles of the pixels, hence the + 1.
        _, sides, _ = cv2.minAreaRect(np.column_stack([columns, rows]).astype(np.float32))
        metres[spot] = (max(sides) + 1) * cell
    return labels, metres


def colour_spread(colours: np.ndarray) -> float:
    """How far the colours are from their mean. The same colour in light and in shadow counts as one."""
    brightness = np.maximum(colours.sum(axis=1), 1)
    share = colours / brightness[:, None]  # of red, green and blue
    mean = np.average(share, axis=0, weights=brightness)  # a dark pixel has more noise and counts less
    return float(np.sqrt(np.average(((share - mean) ** 2).sum(axis=1), weights=brightness)))


def person_like(odd: np.ndarray, picture: np.ndarray, cell: float) -> np.ndarray:
    """The scores in odd, but 0 outside the spots that could be a person."""
    labels, metres = lengths(average_nearby(odd, 3) > SPOT, cell)
    keep = (metres >= SHORTEST) & (metres <= LONGEST)
    for spot in np.flatnonzero(keep):
        keep[spot] = colour_spread(picture[labels == spot].astype(np.float64)) > SEVERAL_COLOURS
    return np.where(keep[labels], odd, 0)
