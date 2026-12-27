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


def visits(track, places, within):
    """When each place was reached, in the order they are given. None from the first one that was missed.

    How near the flight came to each place is not enough: it takes off from the last one.
    """
    moments, start = [], 0
    for north, east in places:
        near = np.flatnonzero(np.hypot(track.north[start:] - north, track.east[start:] - east) <= within)
        if len(near) == 0:
            return moments + [None] * (len(places) - len(moments))
        start += near[0]
        moments.append(float(track.time[start]))
    return moments


def time_between(track, first, last, altitude):
    """When the flight was nearest to two places, once it was up. Not the climb and not the way home."""
    up = track.altitude > 0.95 * altitude
    return tuple(float(track.time[up][np.argmin(np.hypot(track.north[up] - north, track.east[up] - east))])
                 for north, east in (first, last))


def slowest_pace(time, wall, pictures=20):
    """Times real time in the slowest stretch, from the two clocks when each picture came."""
    time, wall = np.asarray(time), np.asarray(wall)
    return float(((time[pictures:] - time[:-pictures]) / (wall[pictures:] - wall[:-pictures])).min())
