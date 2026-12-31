"""The score of each place on the ground after all the pictures so far.

These are methods A and B from finding.py, but updated one picture at a time and only in the area that the picture
covers. That is fast enough to keep up with a flight over a large field.
"""

from collections.abc import Sequence
from types import EllipsisType

import numpy as np

from vision.drone.finding import PERSON_WIDTH, Grid, average_nearby
from vision.drone.geometry import Camera, Pose, pixel_to_place, place_to_pixel

Part = tuple[slice, ...]  # the rows and columns of a part of the map
Scored = tuple[float, float, float, *tuple[str, ...]]  # score, north and east first, as in a Find


class GroundMap:
    files: list[str]

    def __init__(self, grid: Grid) -> None:
        self.grid = grid
        self.strongest, self.total, self.times = (np.zeros(grid.shape) for _ in range(3))
        self.files, self.strongest_in = [], np.zeros(grid.shape, np.int32)  # for each place, an index into files
        # The rows and columns that the last picture covered. At the start it is all of them.
        self.changed = tuple(slice(0, number) for number in grid.shape)

    def add(self, camera: Camera, odd: np.ndarray, pose: Pose, file: str = "") -> None:
        """odd is the oddness of each pixel, seen from this pose."""
        self.files.append(file)
        size = max(1, round(PERSON_WIDTH / self.grid.cell))
        rows, columns = self.changed = self.window(camera, pose, size)
        if rows.start >= rows.stop or columns.start >= columns.stop:
            return
        cell, south, west = self.grid.cell, self.grid.north[0], self.grid.east[0]
        part = Grid(
            (south + rows.start * cell, south + rows.stop * cell),
            (west + columns.start * cell, west + columns.stop * cell),
            cell,
        )
        u, v = place_to_pixel(camera, pose, *part.places())
        inside = (u >= 0) & (u < camera.width) & (v >= 0) & (v < camera.height)
        score = np.zeros(part.shape)
        score[inside] = odd[v[inside].astype(np.int32), u[inside].astype(np.int32)]
        score = average_nearby(score, size)
        self.times[self.changed] += inside
        self.total[self.changed] += score
        higher = score > self.strongest[self.changed]
        self.strongest[self.changed][higher] = score[higher]
        self.strongest_in[self.changed][higher] = len(self.files) - 1

    def window(self, camera: Camera, pose: Pose, margin: int) -> Part:
        """The rows and columns that hold the four corners of the picture, with a margin in cells."""
        corners = pixel_to_place(
            camera, pose, np.array([0, camera.width, 0, camera.width]), np.array([0, 0, camera.height, camera.height])
        )
        ranges = []
        for places, start, number in zip(corners, (self.grid.north[0], self.grid.east[0]), self.grid.shape):
            cells = (places - start) / self.grid.cell
            ranges.append(slice(max(int(cells.min()) - margin, 0), min(int(cells.max()) + margin + 2, number)))
        return tuple(ranges)

    def score(self, method: str, part: Part | EllipsisType = ...) -> np.ndarray:
        if method == "A":
            return self.strongest[part]
        return self.total[part] / np.maximum(self.times[part], 1)

    def clearest(self, north: float, east: float) -> str:
        """The picture where this place scored highest."""
        row, column = (
            int((place - start) / self.grid.cell)
            for place, start in ((north, self.grid.north[0]), (east, self.grid.east[0]))
        )
        return self.files[self.strongest_in[row, column]]

    def around(self, north: float, east: float, metres: float) -> Part:
        """The rows and columns of a square with this place in the middle."""
        return tuple(
            slice(
                max(int((place - metres - start) / self.grid.cell), 0),
                max(int((place + metres - start) / self.grid.cell) + 1, 0),
            )
            for place, start in ((north, self.grid.north[0]), (east, self.grid.east[0]))
        )

    def new_finds(
        self, method: str, threshold: float, least: float, apart: float, earlier: Sequence[Scored], part: Part
    ) -> list[tuple[float, float, float]]:
        """Places over the threshold in one part of the map, as (score, north, east), highest first.

        They must have been in at least `least` pictures and lie at least `apart` metres from every earlier find.
        """
        score = np.where(self.times[part] >= least, self.score(method, part), -np.inf)
        south = self.grid.north[0] + (part[0].start + 0.5) * self.grid.cell
        west = self.grid.east[0] + (part[1].start + 0.5) * self.grid.cell
        north = south + self.grid.cell * np.arange(score.shape[0])[:, None]
        east = west + self.grid.cell * np.arange(score.shape[1])[None]

        def leave_out(find: Scored) -> None:
            # Only the rows near the find, to save time on a large map.
            rows = np.flatnonzero(np.abs(north[:, 0] - find[1]) < apart)
            if len(rows):
                near = slice(rows[0], rows[-1] + 1)
                score[near][np.hypot(north[near] - find[1], east - find[2]) < apart] = -np.inf

        for find in earlier:
            leave_out(find)
        new = []
        while score.size and score.max() > threshold:
            row, column = np.unravel_index(np.argmax(score), score.shape)
            new.append((float(score[row, column]), float(north[row, 0]), float(east[0, column])))
            leave_out(new[-1])
        return new
