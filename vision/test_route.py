"""How far a flight strays from the lines it should follow. A square of 40 x 40 m."""

import unittest

import numpy as np

from route import distance_to_route, nearest_to_corners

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


class NearestToCorners(unittest.TestCase):
    def test_a_drone_that_only_goes_up_and_down_misses_the_corners(self):
        """Its distance to the lines is 0, so that number alone does not prove a flight."""
        up = np.zeros(10)
        np.testing.assert_allclose(distance_to_route(up, up, SQUARE), 0)
        np.testing.assert_allclose(nearest_to_corners(up, up, SQUARE[1:]),
                                   [40, 40 * np.sqrt(2), 40, 0])


if __name__ == "__main__":
    unittest.main()
