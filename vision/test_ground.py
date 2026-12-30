import unittest

import numpy as np

from ground import make_ground, smooth_noise


class SmoothNoise(unittest.TestCase):
    def test_the_edges_fit_together(self):
        """The picture is laid side by side with itself, so the step over the edge must be like any other."""
        noise = smooth_noise(np.random.default_rng(1), 256, 16)
        inside = np.abs(np.diff(noise, axis=0)).max()
        over_the_edge = np.abs(noise[0] - noise[-1]).max()
        self.assertLessEqual(over_the_edge, 1.5 * inside)

    def test_middle_and_spread(self):
        noise = smooth_noise(np.random.default_rng(1), 256, 4)
        self.assertAlmostEqual(noise.mean(), 0, places=6)
        self.assertAlmostEqual(noise.std(), 1, places=6)

    def test_bigger_patches_change_more_slowly(self):
        small, large = (smooth_noise(np.random.default_rng(1), 256, size) for size in (4, 32))
        self.assertGreater(np.abs(np.diff(small, axis=0)).mean(), 3 * np.abs(np.diff(large, axis=0)).mean())


class Ground(unittest.TestCase):
    def test_the_same_seed_gives_the_same_picture(self):
        np.testing.assert_array_equal(make_ground("grass", 3, 128), make_ground("grass", 3, 128))
        self.assertFalse(np.array_equal(make_ground("grass", 3, 128), make_ground("grass", 4, 128)))

    def test_grass_is_greener_than_the_forest_floor(self):
        def green(kind):
            red, green, blue = make_ground(kind, 3, 256).reshape(-1, 3).mean(axis=0)
            return green - (red + blue) / 2

        self.assertGreater(green("grass"), green("forest floor") + 10)


if __name__ == "__main__":
    unittest.main()
