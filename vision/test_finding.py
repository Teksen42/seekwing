"""The RX detector and the three ways of using it, on pictures made by hand."""

import unittest

import numpy as np

from finding import Grid, average_nearby, look, peaks, rx, search
from geometry import Camera, Pose


class Rx(unittest.TestCase):
    def test_distance_by_hand(self):
        """One colour channel does the work: values 0,0,0,0,10 have mean 2 and variance 16.

        10 lies 8 above the mean: 8 * 8 / 16 = 4. The zeros: 2 * 2 / 16 = 0.25.
        The other two channels never vary, so they say nothing.
        """
        picture = np.zeros((1, 5, 3))
        picture[0, 4, 0] = 10
        np.testing.assert_allclose(rx(picture)[0], [0.25, 0.25, 0.25, 0.25, 4], rtol=1e-3)

    def test_a_difference_against_the_usual_pattern_counts_more(self):
        """Red and green follow each other. Breaking that is odder than being bright."""
        rng = np.random.default_rng(1)
        light = rng.normal(0.5, 0.1, (50, 50))
        picture = np.stack([light, light + rng.normal(0, 0.01, (50, 50)), light], axis=2)
        picture[0, 0] = [0.7, 0.7, 0.7]
        picture[0, 1] = [0.6, 0.4, 0.6]
        score = rx(picture)
        self.assertGreater(score[0, 1], 10 * score[0, 0])


class AverageNearby(unittest.TestCase):
    def test_by_hand(self):
        row = np.array([[9.0, 0, 0, 0, 9]])
        np.testing.assert_allclose(average_nearby(row, 3), [[4.5, 3, 0, 3, 4.5]])
        np.testing.assert_allclose(average_nearby(row.T, 3), [[4.5], [3], [0], [3], [4.5]])

    def test_square_and_colours(self):
        values = np.zeros((5, 5, 3))
        values[2, 2] = [9, 18, 27]
        np.testing.assert_allclose(average_nearby(values, 3)[1, 1], [1, 2, 3])
        np.testing.assert_allclose(average_nearby(values, 3)[0, 0], [0, 0, 0])


class Peaks(unittest.TestCase):
    def test_strongest_first_and_one_per_place(self):
        grid = Grid(north=(0, 10), east=(0, 10), cell=1.0)
        score = np.zeros(grid.shape)
        score[2, 2], score[2, 3], score[8, 8] = 5, 4, 3
        found = peaks(score, grid, apart=3.0, most=2)
        self.assertEqual(found, [(5.0, 2.5, 2.5), (3.0, 8.5, 8.5)])


class Search(unittest.TestCase):
    """A red spot on noisy grey ground, seen from five places, twice behind something."""

    CAMERA = Camera(width=160, height=120, fov_deg=50)
    SPOT = (1.5, -3.0)

    def pictures(self, hidden=()):
        from geometry import pixel_to_place
        rng = np.random.default_rng(3)
        poses = [Pose(north, 0, 40, roll=2, pitch=-3) for north in (-4, -2, 0, 2, 4)]
        u, v = np.meshgrid(np.arange(160) + 0.5, np.arange(120) + 0.5)
        pictures = []
        for i, pose in enumerate(poses):
            north, east = pixel_to_place(self.CAMERA, pose, u, v)
            picture = rng.normal(0.5, 0.03, (120, 160, 3)).astype(np.float32)
            if i not in hidden:
                picture[np.hypot(north - self.SPOT[0], east - self.SPOT[1]) < 0.6] = [0.9, 0.2, 0.2]
            pictures.append(picture)
        return pictures, poses

    def test_all_methods_put_the_spot_in_the_right_place(self):
        grid = Grid(north=(-6, 6), east=(-8, 8), cell=0.1)
        pictures, poses = self.pictures(hidden=(1, 3))
        looks = look(self.CAMERA, pictures, 40)
        for name, score in search(self.CAMERA, pictures, looks, poses, grid)[0].items():
            with self.subTest(method=name):
                _, north, east = peaks(score, grid, apart=3.0, most=1)[0]
                self.assertLess(np.hypot(north - self.SPOT[0], east - self.SPOT[1]), 0.4)

    def test_wrong_poses_smear_the_combined_picture(self):
        grid = Grid(north=(-6, 6), east=(-8, 8), cell=0.1)
        pictures, poses = self.pictures()
        wrong = [Pose(p.north, p.east + shift, p.altitude, p.roll, p.pitch)
                 for p, shift in zip(poses, (-2, 1, 0, 2, -1))]
        looks = look(self.CAMERA, pictures, 40)
        right = search(self.CAMERA, pictures, looks, poses, grid)[0]["C"].max()
        smeared = search(self.CAMERA, pictures, looks, wrong, grid)[0]["C"].max()
        self.assertLess(smeared, 0.7 * right)


if __name__ == "__main__":
    unittest.main()
