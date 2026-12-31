"""Tests of the worked example in docs/research/03-search-and-geometry.md: a field of 200 x 200 m."""

import unittest

import numpy as np

from geometry import Camera, Pose
from tracks import parallel_tracks, path_length, pictures_of_each_place, tracks_between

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


class BetweenTheFirstTracks(unittest.TestCase):
    def test_they_lie_midway_between_the_first_ones(self):
        path = tracks_between(200, 200, 28)
        self.assertEqual([east for _, east in path[::2]], [16, 44, 72, 100, 128, 156, 184])
        self.assertEqual(path[:3], [(0, 16), (200, 16), (200, 44)])

    def test_there_is_nothing_between_one_track(self):
        self.assertEqual(tracks_between(20, 50, 28), [])


class Coverage(unittest.TestCase):
    def test_count_for_one_picture(self):
        """From 40 m a picture reaches 14 m ahead and 18.65 m to the side."""
        north = np.array([0.0, 13.9, 14.1, 0.0, 0.0])
        east = np.array([0.0, 0.0, 0.0, 18.6, 18.7])
        seen = pictures_of_each_place(CAMERA, [Pose(0, 0, 40)], north, east)
        self.assertEqual(seen.tolist(), [1, 1, 0, 1, 0])

    def test_a_picture_for_every_metre_gives_28_looks(self):
        poses = [Pose(north, 0, 40) for north in range(-24, 25)]
        seen = pictures_of_each_place(CAMERA, poses, np.array([0.5]), np.array([3.0]))
        self.assertEqual(seen.tolist(), [28])


if __name__ == "__main__":
    unittest.main()
