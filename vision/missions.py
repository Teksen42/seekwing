"""The routes that can be flown. "fly" is told the first part, and the second is the same route here."""

from tracks import parallel_tracks
from worlds import FIELD

SPEED = 4  # metres per second
SIDE = 40  # metres, of the square
SPACING = 28  # metres between the search tracks. A picture is 37 m across, so they overlap.
ALTITUDE = {"empty": 10, "markers": 40, "field": 40, "forest": 40}  # metres, for each world
MISSIONS = {
    "square": (["square", SIDE], [(0, 0), (SIDE, 0), (SIDE, SIDE), (0, SIDE), (0, 0)]),
    "search": (["search", FIELD, FIELD, SPACING], [(0, 0), *parallel_tracks(FIELD, FIELD, SPACING), (0, 0)]),
}

# What can go wrong on a flight, one thing at a time. The last two must bring the drone home early.
PROBLEMS = ("none", "wind", "dim light", "low battery", "lost connection")
CUT_SHORT = PROBLEMS[3:]
