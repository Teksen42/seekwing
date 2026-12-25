"""Rules from docs/research/04-maaling.md, with numbers small enough to check by hand."""

import unittest

import numpy as np

from scoring import count, difference, threshold_for, wilson


class Wilson(unittest.TestCase):
    def test_the_two_rows_in_the_note(self):
        self.assertEqual([round(100 * x) for x in wilson(24, 30)], [63, 90])
        self.assertEqual([round(100 * x) for x in wilson(80, 100)], [71, 87])

    def test_none_found_is_not_the_same_as_impossible(self):
        low, high = wilson(0, 100)
        self.assertEqual(low, 0)
        self.assertAlmostEqual(high, 0.037, delta=0.001)


# Three forests. Each find is (score, metres from the person).
FORESTS = [
    [(9.0, 0.4), (5.0, 12.0)],
    [(7.0, 15.0), (6.0, 1.0)],
    [(4.0, 8.0), (3.0, 2.9)],
]


class Counting(unittest.TestCase):
    def test_found_and_false_alarms_above_a_threshold(self):
        found, false_alarms = count(FORESTS, threshold=4.5)
        self.assertEqual(found.tolist(), [True, True, False])
        self.assertEqual(false_alarms.tolist(), [1, 1, 0])

    def test_three_metres_is_the_limit(self):
        found, false_alarms = count([[(1.0, 3.0)], [(1.0, 3.01)]], threshold=0)
        self.assertEqual(found.tolist(), [True, False])
        self.assertEqual(false_alarms.tolist(), [0, 1])

    def test_a_wider_limit_turns_the_same_person_seen_twice_into_one_find(self):
        seen_twice = [[(9.0, 1.0), (8.0, 5.0)]]
        self.assertEqual(count(seen_twice, threshold=0)[1].sum(), 1)
        self.assertEqual(count(seen_twice, threshold=0, within=8)[1].sum(), 0)
        self.assertEqual(threshold_for(seen_twice, allowed=0), 8.0)
        self.assertEqual(threshold_for(seen_twice, allowed=0, within=8), -np.inf)


class Threshold(unittest.TestCase):
    """The false alarms in FORESTS have the scores 7, 5 and 4."""

    def test_one_allowed(self):
        threshold = threshold_for(FORESTS, allowed=1)
        self.assertEqual(count(FORESTS, threshold)[1].sum(), 1)
        self.assertEqual(threshold, 5.0)

    def test_none_allowed(self):
        self.assertEqual(count(FORESTS, threshold_for(FORESTS, allowed=0))[1].sum(), 0)

    def test_more_allowed_than_there_are(self):
        self.assertEqual(threshold_for(FORESTS, allowed=5), -np.inf)


class Difference(unittest.TestCase):
    def test_same_forests_same_answers(self):
        found = np.array([True, False, True, True])
        self.assertEqual(difference(found, found), (0, 0, 0))

    def test_size_of_the_uncertainty(self):
        """15 forests only the first finds and 5 only the second, of 100: 10 points, about 9 either way."""
        first = np.array([True] * 15 + [False] * 5 + [True] * 80)
        second = np.array([False] * 15 + [True] * 5 + [True] * 80)
        middle, low, high = difference(first, second)
        self.assertAlmostEqual(middle, 0.10)
        self.assertAlmostEqual(low, 0.01, delta=0.015)
        self.assertAlmostEqual(high, 0.19, delta=0.015)


if __name__ == "__main__":
    unittest.main()
