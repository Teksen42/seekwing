import unittest

import numpy as np

from vision.simulator.markers import COLOURS, find_markers, time_shift


def picture_with(squares, ground=(120, 130, 90)):
    picture = np.full((96, 128, 3), ground, dtype=np.uint8)
    for colour, (left, top, size) in squares.items():
        # Darker than the pure colour, as in weak light.
        picture[top : top + size, left : left + size] = 0.7 * np.array(COLOURS[colour]) + 20
    return picture


class FindMarkers(unittest.TestCase):
    def test_centre_in_pixels_from_the_outer_corner(self):
        """Pixels 10 to 19 have their centre at 15.0, because pixel i goes from i to i + 1."""
        found = find_markers(picture_with({"red": (10, 30, 10), "blue": (60, 50, 8)}))
        self.assertEqual(found, {"red": (15.0, 35.0), "blue": (64.0, 54.0)})

    def test_all_four_colours_are_told_apart(self):
        squares = {name: (10 + 25 * i, 40, 10) for i, name in enumerate(COLOURS)}
        found = find_markers(picture_with(squares))
        self.assertEqual(
            {name: u for name, (u, _) in found.items()}, {name: 15.0 + 25 * i for i, name in enumerate(COLOURS)}
        )

    def test_a_marker_cut_by_the_edge_is_left_out(self):
        self.assertEqual(find_markers(picture_with({"red": (0, 30, 10)})), {})

    def test_grass_and_grey_are_not_markers(self):
        self.assertEqual(find_markers(picture_with({}, ground=(60, 140, 40))), {})
        self.assertEqual(find_markers(picture_with({}, ground=(200, 200, 200))), {})


class TimeShift(unittest.TestCase):
    def test_an_error_that_grows_with_speed_is_a_shift_in_time(self):
        """At 4 m/s north, an error of 0.2 m north means that the clock is 0.05 s off. At a standstill there is no
        error."""
        velocity = np.array([[4, 0], [0, 2], [0, 0]], dtype=float)
        error = np.array([[0.2, 0], [0, 0.1], [0, 0]])
        self.assertAlmostEqual(time_shift(error, velocity), 0.05)


if __name__ == "__main__":
    unittest.main()
