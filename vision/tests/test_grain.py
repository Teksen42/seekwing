import unittest

import numpy as np

from vision.simulator.grain import Grain


class OnAPicture(unittest.TestCase):
    GREY = np.full((960, 1280, 3), 100, np.uint8)

    def test_how_much(self):
        """A standard deviation of 3 out of 255, different in red, green and blue."""
        noise = Grain(1).on(self.GREY).astype(float) - 100
        self.assertAlmostEqual(noise.std(), 3, delta=0.1)
        self.assertAlmostEqual(noise.mean(), 0, delta=0.05)
        self.assertLess(abs(np.corrcoef(noise[..., 0].ravel(), noise[..., 1].ravel())[0, 1]), 0.01)

    def test_new_in_every_picture_and_the_same_for_a_seed(self):
        one, again, other = Grain(1), Grain(1), Grain(2)
        first, second = one.on(self.GREY), one.on(self.GREY)
        np.testing.assert_array_equal(first, again.on(self.GREY))
        for picture in (second, other.on(self.GREY)):
            self.assertLess(abs(np.corrcoef(first.ravel(), picture.ravel())[0, 1]), 0.01)

    def test_black_and_white_do_not_wrap_around(self):
        self.assertLess(Grain(1).on(np.zeros_like(self.GREY)).max(), 30)
        self.assertGreater(Grain(1).on(np.full_like(self.GREY, 255)).min(), 225)


if __name__ == "__main__":
    unittest.main()
