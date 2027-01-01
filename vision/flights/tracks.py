"""Search tracks back and forth over a field, and how well they cover it, also for people who walk.

Run it to see the numbers for the test field:  python3 -m vision.flights.tracks
"""

from collections.abc import Iterator, Sequence

import numpy as np

from vision.drone.geometry import Camera, Place, Pose, footprint, place_to_pixel
from vision.simulator.things import ROUND, WALKS, Walk, turn_towards, way_of
from vision.simulator.worlds import FIELD, FOV_DEG, HEIGHT, PICTURES_PER_SECOND, WIDTH

TURN = 3.5  # seconds that each turn costs. With it the search takes 500 s, as on the flights.


def parallel_tracks(width: float, length: float, spacing: float) -> list[Place]:
    """Turning points (north, east) for a field of width metres east and length metres north."""
    number = int(np.ceil(width / spacing))
    first = (width - (number - 1) * spacing) / 2
    path = []
    for i in range(number):
        east = first + i * spacing
        ends = [(0, east), (length, east)]
        path += ends if i % 2 == 0 else ends[::-1]
    return path


def tracks_between(width: float, length: float, spacing: float) -> list[Place]:
    """The tracks midway between those above. From there the camera sees each place at another angle."""
    return [(north, east + spacing / 2) for north, east in parallel_tracks(width, length, spacing)[:-2]]


def path_length(path: Sequence[Place]) -> float:
    return sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))


def pictures_of_each_place(camera: Camera, poses: list[Pose], north: np.ndarray, east: np.ndarray) -> np.ndarray:
    """How many of the pictures each place is in, if nothing is in the way."""
    seen = np.zeros(np.shape(north), dtype=int)
    for pose in poses:
        u, v = place_to_pixel(camera, pose, north, east)
        seen += (u >= 0) & (u < camera.width) & (v >= 0) & (v < camera.height)
    return seen


def flown(path: Sequence[Place], speed: float, begins: float = 0.0) -> np.ndarray:
    """When and where the pictures are taken along a path: seconds, metres north and metres east."""
    pictures = []
    for start, end in zip(path, path[1:]):
        lasts = float(np.hypot(end[0] - start[0], end[1] - start[1])) / speed
        share = np.arange(0, lasts, 1 / PICTURES_PER_SECOND)[:, None] / lasts
        pictures.append(np.hstack([begins + share * lasts, start + share * np.subtract(end, start)]))
        begins += lasts + TURN
    return np.vstack(pictures)


def pictures_of_walker(pictures: np.ndarray, size: tuple[float, float], start: Place | np.ndarray, walks: Walk) -> int:
    """How many of the pictures a person who walks is in, if nothing is in the way. size is that of a picture on the
    ground, in metres: across and along the track."""
    north, east = way_of(start, walks, pictures[:, 0])
    across, along = size
    return int(((abs(north - pictures[:, 1]) < along / 2) & (abs(east - pictures[:, 2]) < across / 2)).sum())


def walkers(
    number: int, size: float, radius: float, seconds: float, rng: np.random.Generator
) -> Iterator[tuple[np.ndarray, Walk]]:
    """People who begin at random places and walk in a circle towards the middle, as in things.walk_around. Those who
    would leave the field within this many seconds are left out."""
    while number:
        start, heading = rng.uniform(5, size - 5, 2), rng.uniform(-np.pi, np.pi)
        turn = turn_towards((size / 2, size / 2), start, heading, radius)
        walks: Walk = {"speed": WALKS, "radius": radius, "heading": heading, "turn": turn}
        way = np.array(way_of(start, walks, np.arange(0, seconds, 5)))
        if way.min() >= 0 and way.max() <= size:
            number -= 1
            yield start, walks


def people_who_walk(
    camera: Camera, altitude: float, speed: float, size: float, spacing: float, number: int = 4000, pause: float = 400
) -> None:
    """Prints how many are missed by one search, and by a second one between the first tracks. pause is the seconds
    between them, when the drone looks again at what it found."""
    area = footprint(camera, altitude)
    first = flown([(0, 0), *parallel_tracks(size, size, spacing)], speed)
    second = flown(tracks_between(size, size, spacing), speed, first[-1, 0] + pause)
    print(f"\nof {number} people who walk in a circle, the share that is in none, and in at most 10, of the pictures")
    print("radius      one search      and a second between the tracks")
    for radius in (ROUND, 2 * ROUND, 4 * ROUND):
        seen = np.array(
            [
                [pictures_of_walker(search, area, *walker) for search in (first, second)]
                for walker in walkers(number, size, radius, second[-1, 0], np.random.default_rng(1))
            ]
        )
        shares = [100 * (most <= few).mean() for most in (seen[:, 0], seen.max(axis=1)) for few in (0, 10)]
        print("{:4} m {:7.1f} % {:5.1f} % {:12.1f} % {:5.1f} %".format(radius, *shares))


def main() -> None:
    # Not at the top of the file, because missions.py needs this file for its routes.
    from vision.flights.missions import ALTITUDE, SPACING, SPEED

    camera = Camera(WIDTH, HEIGHT, FOV_DEG)
    altitude = ALTITUDE["field"]
    north, east = np.meshgrid(np.arange(FIELD) + 0.5, np.arange(FIELD) + 0.5, indexing="ij")
    print(f"picture from {altitude} m: {footprint(camera, altitude)[0]:.1f} m across")
    print("spacing  tracks  metres  seconds  seen, level  seen, roll 5 deg  seen, roll 10 deg")
    for spacing in (SPACING, 34, 40):
        path = parallel_tracks(FIELD, FIELD, spacing)
        shares = []
        for roll in (0, 5, 10):
            # The worst case: neighbouring tracks lean away from each other.
            poses = [
                Pose(n, east_of_track, altitude, roll=roll if i % 2 == 0 else -roll)
                for i, (_, east_of_track) in enumerate(path[::2])
                for n in range(0, FIELD + 1, 4)
            ]
            seen = pictures_of_each_place(camera, poses, north, east)
            shares.append(100 * (seen > 0).mean())
        metres = path_length(path)
        print(
            f"{spacing:5} m {len(path) // 2:7} {metres:7.0f} {metres / SPEED:8.0f}"
            f" {shares[0]:10.1f} % {shares[1]:14.1f} % {shares[2]:15.1f} %"
        )
    people_who_walk(camera, altitude, SPEED, FIELD, SPACING)


if __name__ == "__main__":
    main()
