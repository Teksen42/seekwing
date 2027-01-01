import unittest

from vision.flights.missions import CUT_SHORT, MISSIONS
from vision.flights.tracks import path_length


class Missions(unittest.TestCase):
    """`fly` works out its route from the words, and the flight is judged by the places. So they must say the same."""

    def test_the_square(self):
        """Four sides of 40 m, and back to where it began."""
        words, places = MISSIONS["square"]
        self.assertEqual(words, ["square", 40])
        self.assertEqual(places, [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)])

    def test_the_search(self):
        """8 tracks of 200 m with 7 steps of 28 m between them, which leaves 2 m at each edge: 2 m out to the first,
        and 198 m home from the last, which ends in the south."""
        words, places = MISSIONS["search"]
        self.assertEqual(words, ["search", 200, 200, 28])
        self.assertEqual(places[:4], [(0, 0), (0, 2), (200, 2), (200, 30)])
        self.assertEqual(places[-3:], [(200, 198), (0, 198), (0, 0)])
        self.assertEqual(path_length(places), 2 + 8 * 200 + 7 * 28 + 198)

    def test_the_problems_that_bring_the_drone_home_early(self):
        """CUT_SHORT is the end of PROBLEMS, so a new problem in the wrong place would change it."""
        self.assertEqual(CUT_SHORT, ("low battery", "lost connection"))


if __name__ == "__main__":
    unittest.main()
