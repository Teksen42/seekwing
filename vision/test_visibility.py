import unittest

import numpy as np

from visibility import along_the_line, glowing_pixels, shares


class Shares(unittest.TestCase):
    def test_by_hand(self):
        """The person fills 100 pixels. In the last picture most of it is outside the edge."""
        self.assertEqual(shares([100, 80, 100, 40], [50, 80, 0, 40]), [0.5, 1.0, 0.0, None])

    def test_only_the_glow_counts(self):
        picture = np.array([[(255, 0, 255), (250, 60, 240), (255, 255, 255), (190, 30, 35), (60, 80, 40)]], dtype=np.uint8)
        self.assertEqual(glowing_pixels(picture), 2)


class TheLine(unittest.TestCase):
    def test_a_picture_for_every_metre_and_the_same_every_time(self):
        poses = along_the_line(3, step=1)
        self.assertEqual(len(poses), 49)
        self.assertEqual(poses, along_the_line(3, step=1))
        self.assertLess(abs(poses[0].north + 24), 1)
        self.assertLess(abs(poses[-1].north - 24), 1)


if __name__ == "__main__":
    unittest.main()
