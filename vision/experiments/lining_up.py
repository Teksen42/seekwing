"""Aligns the pictures with each other before method C combines them.

When the drone's own position is wrong, the same stone lands in a different place on the ground in each picture, and the
combined picture is blurred. Here each picture is shifted north, south, east and west to where it fits the mean of the
others best.

There is no rotation or scaling, so an error in tilt is only partly corrected. An error that is the same in all pictures
cannot be detected.
"""

from dataclasses import replace

import numpy as np

from vision.drone.finding import SURROUNDINGS, Grid, average_nearby
from vision.drone.geometry import Camera, Pose, place_to_pixel

AREA = Grid(north=(-14, 14), east=(-18.5, 18.5), cell=0.12)
REACH = 2.5  # metres a picture may be moved in one round
ROUNDS = 4


def line_up(
    camera: Camera, pictures: list[np.ndarray], poses: list[Pose], altitude: float, area: Grid = AREA
) -> list[Pose]:
    """The same poses, with north and east shifted so that the pictures fit each other."""
    places = area.places()
    size = round(SURROUNDINGS * camera.focal / altitude)
    # Local contrast, clipped so that no single colour dominates.
    details = [np.clip(p - average_nearby(p, size), -40, 40).astype(np.float32) for p in pictures]
    reach = int(REACH / area.cell)
    steps = np.arange(-reach, reach + 1)
    window = np.ix_(steps % area.shape[0], steps % area.shape[1])

    for _ in range(ROUNDS):
        laid, seen = [], []
        for detail, pose in zip(details, poses, strict=True):
            u, v = place_to_pixel(camera, pose, *places)
            inside = (u >= 0) & (u < camera.width) & (v >= 0) & (v < camera.height)
            ground = np.zeros((*area.shape, 3), dtype=np.float32)
            ground[inside] = detail[v[inside].astype(np.int32), u[inside].astype(np.int32)]
            laid.append(ground)
            seen.append(inside)
        total, times = sum(laid), np.sum(seen, axis=0)
        moves = []
        for ground, inside in zip(laid, seen):
            others = (total - ground) / np.maximum(times - inside, 1)[..., None]
            # The product of the two spectra gives the correlation for every shift at once.
            fit = np.fft.irfft2(
                (np.conj(np.fft.rfft2(ground, axes=(0, 1))) * np.fft.rfft2(others, axes=(0, 1))).sum(axis=2),
                s=area.shape,
            )
            best = np.unravel_index(np.argmax(fit[window]), (len(steps), len(steps)))
            moves.append(steps[list(best)] * area.cell)
        moves = np.array(moves) - np.mean(moves, axis=0)  # the pictures as a group are not shifted
        poses = [
            replace(pose, north=pose.north + north, east=pose.east + east) for pose, (north, east) in zip(poses, moves)
        ]
        if np.abs(moves).max() < area.cell:
            break
    return poses
