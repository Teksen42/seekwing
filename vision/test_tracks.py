"""The worked example in docs/research/03-soegning-og-geometri.md: a field of 200 x 200 m."""

import unittest

import numpy as np

from geometry import Camera, Pose
from tracks import chance_of_random_search, parallel_tracks, path_length, pictures_of_each_place

CAMERA = Camera(width=1280, height=960, fov_deg=50)


class ParallelTracks(unittest.TestCase):
    def setUp(self):
        self.path = parallel_tracks(width=200, length=200, spacing=28)

    def test_number_length_and_time(self):
        self.assertEqual(len(self.path), 2 * 8)
        self.assertAlmostEqual(path_length(self.path), 1796)
        self.assertAlmostEqual(path_length(self.path) / 4, 449)

    def test_tracks_lie_inside_the_field_and_symmetrically(self):
        east = [point[1] for point in self.path]
        self.assertAlmostEqual(min(east), 2)
        self.assertAlmostEqual(max(east), 198)

    def test_every_second_track_goes_back(self):
        self.assertEqual([north for north, _ in self.path[:6]], [0, 200, 200, 0, 0, 200])

    def test_a_field_narrower_than_the_spacing_gets_one_track_in_the_middle(self):
        self.assertEqual(parallel_tracks(width=20, length=50, spacing=28), [(0, 10), (50, 10)])


class Coverage(unittest.TestCase):
    def test_count_for_one_picture(self):
        """From 40 m a picture covers 14 m forwards and 18.65 m to the side."""
        north = np.array([0.0, 13.9, 14.1, 0.0, 0.0])
        east = np.array([0.0, 0.0, 0.0, 18.6, 18.7])
        seen = pictures_of_each_place(CAMERA, [Pose(0, 0, 40)], north, east)
        self.assertEqual(seen.tolist(), [1, 1, 0, 1, 0])

    def test_a_picture_for_every_metre_gives_28_looks(self):
        poses = [Pose(north, 0, 40) for north in range(-24, 25)]
        seen = pictures_of_each_place(CAMERA, poses, np.array([0.5]), np.array([3.0]))
        self.assertEqual(seen.tolist(), [28])


class SearchTheory(unittest.TestCase):
    def test_random_search(self):
        """Sweep width 33.6 m, 1600 m of track, 40 000 m2: coverage 1.34, chance 74 %."""
        self.assertAlmostEqual(chance_of_random_search(33.6, 1600, 40_000), 0.74, delta=0.005)


if __name__ == "__main__":
    unittest.main()
