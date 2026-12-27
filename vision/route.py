"""How well a flight followed the lines it was sent along. Metres north and east."""

import numpy as np


def distance_to_route(north, east, corners):
    """Metres from each place to the nearest of the straight lines between the corners."""
    places = np.stack([north, east], axis=-1)
    nearest = np.full(len(places), np.inf)
    for start, end in zip(np.array(corners, float), np.array(corners[1:], float)):
        line = end - start
        length_squared = line @ line
        along = (places - start) @ line / length_squared if length_squared else np.zeros(len(places))
        foot = start + np.clip(along, 0, 1)[:, None] * line
        nearest = np.minimum(nearest, np.linalg.norm(places - foot, axis=1))
    return nearest


def nearest_to_corners(north, east, corners):
    """How close the flight came to each corner."""
    return [float(np.hypot(north - n, east - e).min()) for n, e in corners]
