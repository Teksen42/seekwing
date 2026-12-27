import unittest

from film import LEFT, MAP, TOP, moments, on_map, pixels


class OnMap(unittest.TestCase):
    def test_north_is_up(self):
        """The drone starts at (0, 0), which is the lower left corner. The field is 200 m both ways."""
        self.assertEqual(on_map(0, 0), (LEFT, TOP + MAP))
        self.assertEqual(on_map(200, 100), (LEFT + MAP / 2, TOP))


class Moments(unittest.TestCase):
    def test_a_find_between_two_shown_pictures_is_not_lost(self):
        """Pictures 0, 2 and 4 are shown. The find at 1.5 s comes with the picture at 2 s."""
        finds = [{"time": 1.5}, {"time": 2.0}, {"time": 3.5}]
        self.assertEqual(moments([0, 1, 2, 3, 4], finds, every=2), [(0, []), (2, [0, 1]), (4, [2])])


class Pixels(unittest.TestCase):
    def test_the_layout_fills_full_hd(self):
        self.assertEqual(pixels(1280, 720), (1920, 1080))


if __name__ == "__main__":
    unittest.main()
