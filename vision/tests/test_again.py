import unittest

import numpy as np

from vision.experiments.again import drift
from vision.flights.measure import judge_finds


class Drift(unittest.TestCase):
    TIME = np.arange(0, 200_000, 0.25)
    ERROR = drift(np.random.default_rng(1), TIME, spread=1.3, memory=120)

    def test_its_size(self):
        self.assertAlmostEqual(self.ERROR.std(), 1.3, delta=0.1)
        self.assertAlmostEqual(self.ERROR.mean(), 0, delta=0.15)

    def test_it_moves_slowly_and_then_forgets(self):
        """After 12 s it has moved 1.3 * sqrt(2 * (1 - exp(-12 / 120))) = 0.57 m. After 120 s, 37 % of the error is
        left."""
        moved = self.ERROR[48:] - self.ERROR[:-48]
        self.assertAlmostEqual(moved.std(), 0.57, delta=0.03)
        self.assertAlmostEqual(np.corrcoef(self.ERROR[480:], self.ERROR[:-480])[0, 1], 0.37, delta=0.06)


class JudgeFinds(unittest.TestCase):
    def test_two_persons_and_one_stone(self):
        """The first person is found twice, 1 m and 2 m off. The second is never found."""
        finds = [{"north": 90, "east": 90}, {"north": 11, "east": 20}, {"north": 10, "east": 22}]
        persons = [{"north": 10, "east": 20, "jacket": "red"}, {"north": 50, "east": 50, "jacket": "blue"}]
        got = judge_finds(finds, persons)
        self.assertEqual((got["persons"], got["found"], got["false_alarms"]), (2, 1, 1))
        self.assertEqual((got["metres_wrong"], got["first_find"]), ([1.0, None], [1, None]))


if __name__ == "__main__":
    unittest.main()
