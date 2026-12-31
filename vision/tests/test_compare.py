import json
import unittest

import numpy as np

from vision.experiments.compare import FIELD, strongest


class Strongest(unittest.TestCase):
    def score(self):
        """Two spots: 9 in the middle of the field, and 5 another 6 m north."""
        score = np.zeros(FIELD.shape)
        north, east = FIELD.places()
        score[(np.hypot(north, east) < 0.3)] = 9
        score[(np.hypot(north - 6, east) < 0.3)] = 5
        return score

    def test_how_far_each_find_is_from_the_person_and_where_it_is(self):
        first, second, *_ = strongest(self.score(), (0.0, 1.0))
        self.assertEqual(first[0], 9)
        self.assertAlmostEqual(first[1], 1.0, delta=0.4)
        self.assertAlmostEqual(first[2], 0, delta=0.4)
        self.assertEqual(second[0], 5)
        self.assertAlmostEqual(second[2], 6, delta=0.4)

    def test_nobody_there(self):
        """Every find is then a false alarm, also after a round trip through a file."""
        finds = json.loads(json.dumps(strongest(self.score(), None)))
        self.assertTrue(all(metres > 1000 for _, metres, *_ in finds))


if __name__ == "__main__":
    unittest.main()
