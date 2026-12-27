import unittest

from PIL import Image

from story import FADE, in_words, joined, spread


def one_colour(value):
    return Image.new("RGB", (4, 4), (value, value, value))


class Joined(unittest.TestCase):
    def test_a_scene_grows_out_of_the_last_picture_of_the_one_before(self):
        dark, light = [one_colour(0)] * 20, [one_colour(200)] * 20
        values = [picture.getpixel((0, 0))[0] for picture in joined([dark, light])]
        self.assertEqual(len(values), 40)
        self.assertEqual(values[:20], [0] * 20)
        self.assertEqual(values[20:20 + FADE], sorted(values[20:20 + FADE]))
        self.assertTrue(0 < values[20] < 200)
        self.assertEqual(values[20 + FADE:], [200] * (20 - FADE))


class InWords(unittest.TestCase):
    def test_in_the_same_order_every_time(self):
        self.assertEqual(in_words({"blue", "red", "white"}), "red, white or blue")


class Spread(unittest.TestCase):
    def test_few_pictures_last_as_long_as_the_scene(self):
        self.assertEqual(list(spread("abc", 7)), list("aaabbcc"))


if __name__ == "__main__":
    unittest.main()
