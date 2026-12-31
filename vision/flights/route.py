"""How well a flight followed its planned route. Places are metres north and east."""

from collections.abc import Sequence

import numpy as np

from vision.flights.flight_log import Track
from vision.drone.geometry import Place


def distance_to_route(north: np.ndarray, east: np.ndarray, corners: Sequence[Place]) -> np.ndarray:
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


def visits(track: Track, places: Sequence[Place], within: float) -> list[float | None]:
    """When each place was reached, in the order given. None from the first one that was missed.

    The order matters, because the drone takes off from the last place.
    """
    moments: list[float | None]
    moments, start = [], 0
    for north, east in places:
        near = np.flatnonzero(np.hypot(track.north[start:] - north, track.east[start:] - east) <= within)
        if len(near) == 0:
            return moments + [None] * (len(places) - len(moments))
        start += near[0]
        moments.append(float(track.time[start]))
    return moments


def slowest_pace(time: Sequence[float] | np.ndarray, wall: Sequence[float] | np.ndarray, pictures: int = 100) -> float:
    """The speed of the simulator in the slowest stretch, as times real time. time and wall are the simulated and the
    wall-clock time of each picture.

    A stretch is 100 pictures, which is 25 seconds of the flight, or the whole flight if it was shorter. A pause of one
    second does the drone no harm.
    """
    time, wall = np.asarray(time), np.asarray(wall)
    pictures = min(pictures, len(time) - 1)
    return float(((time[pictures:] - time[:-pictures]) / (wall[pictures:] - wall[:-pictures])).min())
