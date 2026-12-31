import math
import unittest

from vision.flights.order import legs, nearest, surest

# The two finds of flight/test_route.cpp, starting from (0, 198), where the search ends.
FINDS = [{"north": 100, "east": 50, "score": 0.9}, {"north": 10, "east": 190, "score": 0.6}]


class Order(unittest.TestCase):
    def test_nearest_first(self):
        """To (4, 196), round the first find, and from (4, 184) to (94, 56)."""
        order, metres, _ = legs(FINDS, nearest)
        self.assertEqual(order, [1, 0])
        self.assertAlmostEqual(metres[0], math.hypot(4, 2))
        self.assertAlmostEqual(metres[1], math.hypot(90, 128))

    def test_surest_first(self):
        """To (94, 56), round the first find, from (94, 44) to (16, 184), round the second, and home from (16, 196)."""
        order, metres, home = legs(FINDS, surest)
        self.assertEqual(order, [0, 1])
        self.assertAlmostEqual(metres[0], math.hypot(94, 142))
        self.assertAlmostEqual(metres[1], math.hypot(78, 140))
        self.assertAlmostEqual(home, math.hypot(16, 196))


if __name__ == "__main__":
    unittest.main()
