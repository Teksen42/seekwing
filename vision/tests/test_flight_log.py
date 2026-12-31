import unittest

import numpy as np

from vision.flights.flight_log import air_time


class AirTime(unittest.TestCase):
    TIME = np.array([1.0, 5.0, 9.0, 30.0, 31.0])

    def test_up_and_down(self):
        landed = np.array([1, 1, 0, 1, 1], dtype=bool)
        self.assertEqual(air_time(self.TIME, landed), (9.0, 30.0))

    def test_a_bounce_does_not_end_the_flight(self):
        landed = np.array([1, 0, 1, 0, 1], dtype=bool)
        self.assertEqual(air_time(self.TIME, landed), (5.0, 31.0))

    def test_never_down_again(self):
        landed = np.array([1, 1, 0, 0, 0], dtype=bool)
        self.assertEqual(air_time(self.TIME, landed), (9.0, None))

    def test_never_up(self):
        self.assertEqual(air_time(self.TIME, np.ones(5, dtype=bool)), (None, None))


if __name__ == "__main__":
    unittest.main()
