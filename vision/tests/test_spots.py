import unittest

import numpy as np

from vision.drone.spots import colour_spread, lengths, person_like

CELL = 0.06  # metres per pixel


class Lengths(unittest.TestCase):
    def test_a_spot_along_the_picture_and_one_across_a_corner(self):
        spots = np.zeros((100, 100), bool)
        spots[10:18, 20:48] = True  # 28 pixels, 1.68 m
        for i in range(20):
            spots[60 + i, 60 + i] = True  # 20 pixels at 45 degrees: 19 * 1.414 + 1 = 27.9 pixels
        labels, metres = lengths(spots, CELL)
        self.assertAlmostEqual(metres[labels[12, 30]], 1.68, places=2)
        self.assertAlmostEqual(metres[labels[65, 65]], 27.87 * CELL, places=2)
        self.assertEqual(metres[labels[0, 0]], 0)


class ColourSpread(unittest.TestCase):
    def test_half_red_and_half_blue(self):
        """The mean is (0.5, 0, 0.5), and both colours are the square root of 0.5 away from it."""
        self.assertAlmostEqual(colour_spread(np.array([[200.0, 0, 0], [0, 0, 200]])), 0.7071, places=4)

    def test_a_stone_with_a_bright_and_a_dark_side_has_one_colour(self):
        self.assertAlmostEqual(colour_spread(np.array([[150.0, 144, 128], [75, 72, 64]])), 0)


class PersonLike(unittest.TestCase):
    def left(self, rows, columns, colours):
        """What is left of an odd spot on grass. Half of it has the first colour, and half the last."""
        odd, picture = np.ones((100, 100)), np.full((100, 100, 3), (70.0, 90, 40))
        odd[20 : 20 + rows, 20 : 20 + columns] = 100
        picture[20 : 20 + rows, 20 : 20 + columns // 2] = colours[0]
        picture[20 : 20 + rows, 20 + columns // 2 : 20 + columns] = colours[-1]
        return person_like(odd, picture, CELL)[20 + rows // 2, 20 + columns // 2]

    def test_a_person_a_stone_a_trunk_and_a_bush(self):
        clothes = [(180.0, 30, 30), (30.0, 40, 90)]
        self.assertEqual(self.left(8, 29, clothes), 100)  # 1.74 m
        self.assertEqual(self.left(12, 12, clothes), 0)  # 0.72 m
        self.assertEqual(self.left(5, 60, clothes), 0)  # 3.6 m
        self.assertEqual(self.left(8, 29, [(40.0, 60, 25)]), 0)  # the right length, but one colour

    def test_the_ground_is_left_out(self):
        self.assertEqual(person_like(np.ones((100, 100)), np.full((100, 100, 3), 90.0), CELL).max(), 0)


if __name__ == "__main__":
    unittest.main()
