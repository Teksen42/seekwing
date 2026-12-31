import unittest

from vision.film.film import LEFT, MAP, TOP, moments, on_map, pixels, square_around


class OnMap(unittest.TestCase):
    def test_north_is_up(self):
        """The drone starts at (0, 0), which is the lower left corner. The field is 200 x 200 m."""
        self.assertEqual(on_map(0, 0), (LEFT, TOP + MAP))
        self.assertEqual(on_map(200, 100), (LEFT + MAP / 2, TOP))


class Moments(unittest.TestCase):
    def test_a_find_between_two_shown_pictures_is_not_lost(self):
        """Pictures 0, 2 and 4 are shown. The find at 1.5 s is shown with the picture at 2 s."""
        finds = [{"time": 1.5}, {"time": 2.0}, {"time": 3.5}]
        self.assertEqual(moments([0, 1, 2, 3, 4], finds, every=2), [(0, []), (2, [0, 1]), (4, [2])])


class CloseUp(unittest.TestCase):
    """In a picture of 1280 x 960. The square is 80 pixels."""

    def test_in_the_middle_of_its_square(self):
        self.assertEqual(square_around((1280, 960), 640, 480), (600, 440, 680, 520))

    def test_none_at_the_edge(self):
        """Less than half of the find is in the picture there."""
        self.assertIsNone(square_around((1280, 960), 1275, 480))
        self.assertIsNone(square_around((1280, 960), 640, 39))


class Pixels(unittest.TestCase):
    def test_the_layout_fills_full_hd(self):
        self.assertEqual(pixels(1280, 720), (1920, 1080))


if __name__ == "__main__":
    unittest.main()
