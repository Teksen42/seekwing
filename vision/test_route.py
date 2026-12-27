"""How far a flight strays from the lines it should follow. A square of 40 x 40 m."""

import unittest

import numpy as np

from flight_log import Track
from route import distance_to_route, slowest_pace, time_between, visits

SQUARE = [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]


class DistanceToRoute(unittest.TestCase):
    def test_worked_by_hand(self):
        places = np.array([
            (20, 0),      # on the first line
            (20, -1.5),   # beside it
            (20, 20),     # the middle, equally far from all four
            (-3, -4),     # outside a corner: 3-4-5
            (43, 44),     # outside the opposite corner
            (39, 20),     # one metre inside the second line
        ], dtype=float)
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
        self.assertEqual(visits(self.track([(0, 0), (20, 0), (39, 1), (40, 39)]), [(40, 0), (40, 40)], within=2), [2, 3])

    def test_a_drone_that_only_goes_up_and_down(self):
        """Its distance to the lines is 0, so that number alone does not prove a flight."""
        up = self.track([(0, 0)] * 3)
        np.testing.assert_allclose(distance_to_route(up.north, up.east, SQUARE), 0)
        self.assertEqual(visits(up, SQUARE[1:], within=2), [None] * 4)

    def test_the_wrong_order(self):
        self.assertEqual(visits(self.track([(0, 40), (40, 0)]), [(40, 0), (0, 40)], within=2), [1, None])


class TimeBetween(unittest.TestCase):
    def test_the_climb_and_the_way_home_do_not_count(self):
        """Up for 10 s, 10 m sideways to (0, 10), 100 m north at 4 m/s, and home and down."""
        time = np.array([0, 10, 12.5, 37.5, 63.0, 80.0])
        track = Track(time, north=np.array([0, 0, 0, 100, 0, 0.0]), east=np.array([0, 0, 10, 10, 0, 0.0]),
                      altitude=np.array([0, 40, 40, 40, 40, 0.0]))
        self.assertEqual(time_between(track, (0, 10), (100, 10), altitude=40), (12.5, 37.5))

    def test_the_first_place_may_be_where_it_took_off(self):
        time = np.array([0, 10, 35.0, 50])
        track = Track(time, north=np.array([0, 0, 100, 100.0]), east=np.zeros(4), altitude=np.array([0, 40, 40, 0.0]))
        self.assertEqual(time_between(track, (0, 0), (100, 0), altitude=40), (10, 35))


class SlowestPace(unittest.TestCase):
    def test_a_slow_stretch_is_not_hidden_by_the_rest(self):
        """Pictures 0.25 s apart. They arrive 5 times as fast, but only 2.5 times for a while."""
        time = np.arange(100) * 0.25
        wall = np.cumsum([0.05] * 40 + [0.1] * 20 + [0.05] * 40)
        self.assertAlmostEqual(slowest_pace(time, wall), 2.5)

    def test_an_even_pace(self):
        time = np.arange(50) * 0.25
        self.assertAlmostEqual(slowest_pace(time, 100 + time / 5), 5)


if __name__ == "__main__":
    unittest.main()
