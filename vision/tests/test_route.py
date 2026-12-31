"""Tests of how far a flight strays from the lines it should follow, on a square of 40 x 40 m."""

import unittest

import numpy as np

from vision.flights.flight_log import Track
from vision.flights.route import distance_to_route, slowest_pace, visits

SQUARE = [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]


class DistanceToRoute(unittest.TestCase):
    def test_worked_by_hand(self):
        places = np.array(
            [
                (20, 0),  # on the first line
                (20, -1.5),  # beside it
                (20, 20),  # the middle, equally far from all four
                (-3, -4),  # outside a corner, a 3-4-5 triangle
                (43, 44),  # outside the opposite corner
                (39, 20),  # one metre inside the second line
            ],
            dtype=float,
        )
        got = distance_to_route(places[:, 0], places[:, 1], SQUARE)
        np.testing.assert_allclose(got, [0, 1.5, 20, 5, 5, 1])

    def test_a_point_given_twice_is_not_a_division_by_zero(self):
        got = distance_to_route(np.array([3.0]), np.array([4.0]), [(0, 0), (0, 0)])
        np.testing.assert_allclose(got, [5])


class Visits(unittest.TestCase):
    def track(self, places):
        north, east = np.array(places, dtype=float).T
        return Track(np.arange(len(places), dtype=float), north, east, np.full(len(places), 40.0))

    def test_in_order(self):
        self.assertEqual(
            visits(self.track([(0, 0), (20, 0), (39, 1), (40, 39)]), [(40, 0), (40, 40)], within=2), [2, 3]
        )

    def test_a_drone_that_only_goes_up_and_down(self):
        """Its distance to the lines is 0, so that number alone does not show that the route was flown."""
        up = self.track([(0, 0)] * 3)
        np.testing.assert_allclose(distance_to_route(up.north, up.east, SQUARE), 0)
        self.assertEqual(visits(up, SQUARE[1:], within=2), [None] * 4)

    def test_the_wrong_order(self):
        self.assertEqual(visits(self.track([(0, 40), (40, 0)]), [(40, 0), (0, 40)], within=2), [1, None])


class SlowestPace(unittest.TestCase):
    def test_a_slow_stretch_is_not_hidden_by_the_rest(self):
        """The pictures are 0.25 s apart. They arrive 5 times as fast, but for a while only 2.5 times."""
        time = np.arange(400) * 0.25
        wall = np.cumsum([0.05] * 150 + [0.1] * 100 + [0.05] * 150)
        self.assertAlmostEqual(slowest_pace(time, wall), 2.5)

    def test_a_hiccup_of_a_second(self):
        """One picture arrives a second late, so 100 pictures take 6 s instead of 5."""
        time = np.arange(400) * 0.25
        wall = np.cumsum([0.05] * 200 + [1.05] + [0.05] * 199)
        self.assertAlmostEqual(slowest_pace(time, wall), 25 / 6)

    def test_a_flight_that_ended_before_a_whole_stretch(self):
        """45 pictures, 0.25 s apart, that arrived every 0.2 s."""
        time = np.arange(45) * 0.25
        self.assertAlmostEqual(slowest_pace(time, time * 0.8), 1.25)

    def test_an_even_pace(self):
        time = np.arange(150) * 0.25
        self.assertAlmostEqual(slowest_pace(time, 100 + time / 5), 5)


if __name__ == "__main__":
    unittest.main()
