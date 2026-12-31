"""Search tracks back and forth over a field, and how well they cover it.

Run it to see the numbers for the test field:  python3 vision/tracks.py
"""

import numpy as np

from geometry import Camera, Pose, footprint, place_to_pixel


def parallel_tracks(width, length, spacing):
    """Turning points (north, east) for a field of width metres east and length metres north."""
    number = int(np.ceil(width / spacing))
    first = (width - (number - 1) * spacing) / 2
    path = []
    for i in range(number):
        east = first + i * spacing
        ends = [(0, east), (length, east)]
        path += ends if i % 2 == 0 else ends[::-1]
    return path


def tracks_between(width, length, spacing):
    """The tracks midway between those above. From there the camera sees each place at another angle."""
    return [(north, east + spacing / 2) for north, east in parallel_tracks(width, length, spacing)[:-2]]


def path_length(path):
    return sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))


def pictures_of_each_place(camera, poses, north, east):
    """How many of the pictures each place is in, if nothing is in the way."""
    seen = np.zeros(np.shape(north), dtype=int)
    for pose in poses:
        u, v = place_to_pixel(camera, pose, north, east)
        seen += (u >= 0) & (u < camera.width) & (v >= 0) & (v < camera.height)
    return seen


def main():
    camera, altitude, speed, size = Camera(1280, 960, 50), 40, 4, 200

    north, east = np.meshgrid(np.arange(size) + 0.5, np.arange(size) + 0.5, indexing="ij")
    print(f"picture from {altitude} m: {footprint(camera, altitude)[0]:.1f} m across")
    print("spacing  tracks  metres  seconds  seen, level  seen, roll 5 deg  seen, roll 10 deg")
    for spacing in (28, 34, 40):
        path = parallel_tracks(size, size, spacing)
        shares = []
        for roll in (0, 5, 10):
            # The worst case: neighbouring tracks lean away from each other.
            poses = [
                Pose(n, east_of_track, altitude, roll=roll if i % 2 == 0 else -roll)
                for i, (_, east_of_track) in enumerate(path[::2])
                for n in range(0, size + 1, 4)
            ]
            seen = pictures_of_each_place(camera, poses, north, east)
            shares.append(100 * (seen > 0).mean())
        metres = path_length(path)
        print(
            f"{spacing:5} m {len(path) // 2:7} {metres:7.0f} {metres / speed:8.0f}"
            f" {shares[0]:10.1f} % {shares[1]:14.1f} % {shares[2]:15.1f} %"
        )


if __name__ == "__main__":
    main()
