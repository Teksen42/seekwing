import unittest

import numpy as np

from compare_model import confidence_map
from finding import average_nearby
from model_on_flights import with_middles


class WithMiddles(unittest.TestCase):
    def test_the_highest_place_is_the_middle_of_the_box(self):
        """A box of 60 x 40 pixels is 30 x 20 in the small map, from column 50 and row 20. Its middle is (65, 30)."""
        boxes, confidences = with_middles([(100, 40, 160, 80)], [0.8])
        score = average_nearby(confidence_map((100, 200), boxes, confidences), 9)
        rows, columns = np.nonzero(score == score.max())
        self.assertAlmostEqual(rows.mean(), 29.5, delta=1)
        self.assertAlmostEqual(columns.mean(), 64.5, delta=1)
        self.assertAlmostEqual(score.max(), 0.8, delta=0.002)

    def test_no_boxes(self):
        self.assertEqual(with_middles([], []), ([], []))


if __name__ == "__main__":
    unittest.main()
