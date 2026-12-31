"""Three ways to find what does not look like the forest floor.

A: look in each picture, and keep the strongest score at each place on the ground.
B: look in each picture, and add up the scores at each place on the ground.
C: add up the pictures on the ground, and then look once.

All three use the same detector (RX) and the same grid on the ground, so the only difference is when the pictures are
combined.
"""

from dataclasses import dataclass

import numpy as np

from vision.drone.geometry import Camera, Pose, place_to_pixel

PERSON_WIDTH = 0.5  # metres; scores are averaged over a square of this size
SURROUNDINGS = 3.0  # metres; a colour is compared with the mean of a square of this size


@dataclass(frozen=True)
class Grid:
    """Squares on the ground. north and east are (from, to) in metres."""

    north: tuple[float, float]
    east: tuple[float, float]
    cell: float

    @property
    def shape(self) -> tuple[int, int]:
        return (round((self.north[1] - self.north[0]) / self.cell), round((self.east[1] - self.east[0]) / self.cell))

    def places(self) -> tuple[np.ndarray, np.ndarray]:
        rows, columns = self.shape
        return np.meshgrid(
            self.north[0] + (np.arange(rows) + 0.5) * self.cell,
            self.east[0] + (np.arange(columns) + 0.5) * self.cell,
            indexing="ij",
        )


def rx(picture: np.ndarray) -> np.ndarray:
    """How unusual each colour is: its squared distance from the mean, relative to the variation in the picture.

    This is the squared Mahalanobis distance. The detector was described by Reed and Yu in 1990.
    """
    colours = picture.reshape(-1, 3).astype(np.float64)
    away = colours - colours.mean(axis=0)
    covariance = away.T @ away / len(away)
    # The small addition makes the matrix invertible even if a channel never varies.
    inverse = np.linalg.inv(covariance + 1e-9 * np.eye(3))
    return np.einsum("ij,ij->i", away @ inverse, away).reshape(picture.shape[:2])


def average_nearby(values: np.ndarray, size: int) -> np.ndarray:
    """Mean over a square of size x size cells around each cell, as far as the edge allows."""
    for axis in (0, 1):
        number = values.shape[axis]
        first = np.maximum(np.arange(number) - size // 2, 0)
        after = np.minimum(np.arange(number) - size // 2 + size, number)
        # The sum over a window is the running total at its end minus the one at its start.
        start = np.zeros_like(np.take(values, [0], axis=axis), dtype=np.float64)
        total = np.concatenate([start, np.cumsum(values, axis=axis, dtype=np.float64)], axis=axis)
        cells = (after - first).reshape([-1 if i == axis else 1 for i in range(values.ndim)])
        values = (np.take(total, after, axis=axis) - np.take(total, first, axis=axis)) / cells
    return values


def oddness(picture: np.ndarray, cell: float) -> np.ndarray:
    """RX on how each colour differs from its surroundings. cell is metres per pixel."""
    return rx(picture - average_nearby(picture, round(SURROUNDINGS / cell)))


def look(camera: Camera, pictures: list[np.ndarray], altitude: float) -> list[np.ndarray]:
    """The first step of A and B: RX in each picture. It uses no positions, so an error in them cannot affect it."""
    return [oddness(picture, altitude / camera.focal) for picture in pictures]


def search(
    camera: Camera, pictures: list[np.ndarray], looks: list[np.ndarray], poses: list[Pose], grid: Grid
) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Score maps on the ground for the three methods, and the combined picture C looks in."""
    places = grid.places()
    size = max(1, round(PERSON_WIDTH / grid.cell))
    strongest, total, times = np.zeros(grid.shape), np.zeros(grid.shape), np.zeros(grid.shape)
    colours = np.zeros((*grid.shape, 3))
    for picture, odd, pose in zip(pictures, looks, poses, strict=True):
        # The pixel that sees each place on the ground.
        u, v = place_to_pixel(camera, pose, *places)
        inside = (u >= 0) & (u < camera.width) & (v >= 0) & (v < camera.height)
        pixel = v[inside].astype(np.int32), u[inside].astype(np.int32)
        times += inside
        colours[inside] += picture[pixel]
        score = np.zeros(grid.shape)
        score[inside] = odd[pixel]
        score = average_nearby(score, size)
        np.maximum(strongest, score, out=strongest)
        total += score
    times = np.maximum(times, 1)
    combined = colours / times[..., None]
    return {"A": strongest, "B": total / times, "C": average_nearby(oddness(combined, grid.cell), size)}, combined


def peaks(score: np.ndarray, grid: Grid, apart: float, most: int) -> list[tuple[float, float, float]]:
    """The highest places as (score, north, east), at least this many metres apart."""
    north, east = grid.places()
    left = score.copy()
    found: list[tuple[float, float, float]] = []
    while len(found) < most:
        i = np.unravel_index(np.argmax(left), left.shape)
        if left[i] == -np.inf:
            break
        found.append((float(left[i]), float(north[i]), float(east[i])))
        left[np.hypot(north - north[i], east - east[i]) < apart] = -np.inf
    return found
