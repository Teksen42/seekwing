import unittest

from PIL import Image

from story import BREATH, FADE, in_words, joined, one_at_a_time, spread, without_lines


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


class Voice(unittest.TestCase):
    def test_a_line_starts_where_it_stands_and_is_not_a_picture(self):
        starts, scene = {}, [one_colour(0)] * 45
        alone = list(without_lines(joined([[1], scene, [2], scene]), starts))
        self.assertEqual(starts, {1: 0, 2: 1.5})
        self.assertEqual([picture.tobytes() for picture in alone], [picture.tobytes() for picture in joined([scene, scene])])

    def test_a_line_waits_for_the_one_before_it(self):
        self.assertEqual(one_at_a_time({1: 0, 2: 3, 3: 20}, {1: 4, 2: 2, 3: 1}), {1: 0, 2: 4 + BREATH, 3: 20})


class InWords(unittest.TestCase):
    def test_in_the_same_order_every_time(self):
        self.assertEqual(in_words({"blue", "red", "white"}), "red, white or blue")


class Spread(unittest.TestCase):
    def test_few_pictures_last_as_long_as_the_scene(self):
        self.assertEqual(list(spread("abc", 7)), list("aaabbcc"))


if __name__ == "__main__":
    unittest.main()
