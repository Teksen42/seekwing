"""Tests of the rules in docs/research/04-measurement.md, with numbers small enough to check by hand."""

import unittest

import numpy as np

from vision.flights.scoring import count, difference, difference_with_new_thresholds, threshold_for, wilson


class Wilson(unittest.TestCase):
    def test_the_two_rows_in_the_note(self):
        self.assertEqual([round(100 * x) for x in wilson(24, 30)], [63, 90])
        self.assertEqual([round(100 * x) for x in wilson(80, 100)], [71, 87])

    def test_none_found_is_not_the_same_as_impossible(self):
        self.assertEqual(wilson(0, 0), (0, 1))  # nobody was missing, so nothing is known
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
        """In 15 of 100 forests only the first method finds the person, and in 5 only the second. The difference is 10
        points, with an uncertainty of about 9 either way."""
        first = np.array([True] * 15 + [False] * 5 + [True] * 80)
        second = np.array([False] * 15 + [True] * 5 + [True] * 80)
        middle, low, high = difference(first, second)
        self.assertAlmostEqual(middle, 0.10)
        self.assertAlmostEqual(low, 0.01, delta=0.015)
        self.assertAlmostEqual(high, 0.19, delta=0.015)


class DifferenceWithNewThresholds(unittest.TestCase):
    """Two methods in 100 forests. Each forest has one false alarm, and most of them also a right find."""

    def forests(self, rng, number, found):
        """A person who is found scores 5. The false alarms are spread evenly from 0 to 4, with a little random
        noise."""
        return [[(5.0 if rng.random() < found else -1.0, 0.5), (float(rng.uniform(0, 4)), 20.0)] for _ in range(number)]

    def test_the_same_as_before_when_the_threshold_is_far_from_the_people(self):
        rng = np.random.default_rng(1)
        tuning = [[self.forests(rng, 200, 0.5)], [self.forests(rng, 200, 0.5)]]
        final = [[self.forests(rng, 100, 0.8)], [self.forests(rng, 100, 0.5)]]
        middle, low, high = difference_with_new_thresholds(tuning, final, allowed=10)
        old = difference(*(count(method[0], 4.5)[0] for method in final))
        self.assertAlmostEqual(middle, old[0])
        self.assertAlmostEqual(low, old[1], delta=0.03)
        self.assertAlmostEqual(high, old[2], delta=0.03)

    def test_wider_when_the_threshold_could_as_well_have_been_another(self):
        """Half of the people score the same as the strongest false alarm, so the threshold decides whether they are
        found."""
        tuning = [[[[(3.0, 20.0)]] * 6 + [[(1.0, 20.0)]] * 94], [[[(1.0, 20.0)]] * 100]]
        final = [[[[(2.0, 0.5)]] * 100], [[[(2.0, 0.5)]] * 100]]
        middle, low, high = difference_with_new_thresholds(tuning, final, allowed=5)
        self.assertEqual((middle, low, high), (-1, -1, 0))

    def test_the_mean_of_two_densities(self):
        """The first method finds everyone at one density and nobody at the other. The second finds nobody."""
        far, near = [[(1.0, 20.0)]] * 50, [[(9.0, 0.5)]] * 50
        self.assertEqual(
            difference_with_new_thresholds([[far, far], [far, far]], [[near, far], [far, far]], allowed=1),
            (0.5, 0.5, 0.5),
        )


if __name__ == "__main__":
    unittest.main()
