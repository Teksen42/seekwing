import unittest

from vision.experiments.sides import quarters, summary


class Quarters(unittest.TestCase):
    def test_nine_pictures(self):
        """Two in each quarter, and the one left over is in the last quarter."""
        self.assertEqual(quarters([0.1, 0.3, 0.9, 0.9, 0, 0, 0.5, 0.4, 0.6]), [0.2, 0.9, 0.0, 0.5])


class Summary(unittest.TestCase):
    ROWS = [
        {"seed": 1, "is_person": True, "in_the_air": 0.6, "again": 0.61, "one_side": 0.1},
        {"seed": 1, "is_person": False, "in_the_air": 0.02, "again": 0.05, "one_side": 0.3},
        {"seed": 2, "is_person": True, "in_the_air": 0.19, "again": 0.21, "one_side": 0.7},
        {"seed": 3, "is_person": False, "in_the_air": 0.01, "again": 0.01, "one_side": 0.01},
    ]

    def test_what_changes(self):
        self.assertEqual(
            summary(self.ROWS, 0.2),
            {
                "finds": 4,
                "other_answers": [2],
                "largest_change": 0.03,
                "persons_lost_from_one_side": [1],
                "others_kept_from_one_side": [1],
            },
        )


if __name__ == "__main__":
    unittest.main()
