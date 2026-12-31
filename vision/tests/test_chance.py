import unittest

import numpy as np

from vision.flights.chance import chance, curve


class Curve(unittest.TestCase):
    def test_ten_finds_with_the_same_score(self):
        """Three people count as 4/5 each and seven others as 1/9, so the share is (3 x 0.8 + 7 / 9) / 10 = 0.318."""
        got = curve([0.7] * 10, [True] * 3 + [False] * 7)
        self.assertAlmostEqual(chance(0.7, *got), 0.3178, places=4)

    def test_a_clean_split_is_steep_but_never_certain(self):
        """Ten people over 0.9 and thirty others under 0.8."""
        scores = np.r_[np.linspace(0.9, 0.95, 10), np.linspace(0.5, 0.8, 30)]
        got = curve(scores, [True] * 10 + [False] * 30)
        self.assertTrue(np.all(np.diff(chance(np.linspace(0.5, 0.95, 10), *got)) > 0))
        self.assertTrue(0.001 < chance(0.6, *got) < 0.1)
        self.assertTrue(0.8 < chance(0.95, *got) < 0.999)


if __name__ == "__main__":
    unittest.main()
