import tempfile
import unittest
from functools import partial
from pathlib import Path

import numpy as np

from vision.simulator.visibility import along_the_line, for_each_seed, glowing, shares


class Shares(unittest.TestCase):
    def test_by_hand(self):
        """The person covers 100 pixels. In the last picture most of them are outside the edge."""
        self.assertEqual(shares([100, 80, 100, 40], [50, 80, 0, 40]), [0.5, 1.0, 0.0, None])

    def test_only_the_glow_counts(self):
        picture = np.array(
            [[(255, 0, 255), (250, 60, 240), (255, 255, 255), (190, 30, 35), (60, 80, 40)]], dtype=np.uint8
        )
        self.assertEqual(int(glowing(picture).sum()), 2)

    def test_a_grey_pixel_with_noise_does_not_glow(self):
        """From seed 509 with 400 trees. The first pixel is far from the person. The second is half behind a sunlit
        leaf."""
        picture = np.array([[(132, 126, 129), (172, 126, 170)]], dtype=np.uint8)
        self.assertEqual(glowing(picture).tolist(), [[False, True]])


def sometimes(seed, folder):
    """Fails the first time it is called with seed 2. Each try is a new process, so a file remembers it."""
    mark = Path(folder) / "tried"
    if seed == 2 and not mark.exists():
        mark.touch()
        raise RuntimeError("Gazebo sends no pictures")
    return 10 * seed


def never(seed):
    raise RuntimeError("Gazebo sends no pictures")


class ForEachSeed(unittest.TestCase):
    def test_in_order_and_once_more_after_a_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(list(for_each_seed(partial(sometimes, folder=folder), [3, 2, 1], 2)), [30, 20, 10])

    def test_it_does_not_try_for_ever(self):
        with self.assertRaises(RuntimeError):
            list(for_each_seed(never, [1], 1))


class TheLine(unittest.TestCase):
    def test_a_picture_for_every_metre_and_the_same_every_time(self):
        poses = along_the_line(3, step=1)
        self.assertEqual(len(poses), 49)
        self.assertEqual(poses, along_the_line(3, step=1))
        self.assertLess(abs(poses[0].north + 24), 1)
        self.assertLess(abs(poses[-1].north - 24), 1)


if __name__ == "__main__":
    unittest.main()
