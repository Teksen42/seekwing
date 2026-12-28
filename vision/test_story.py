import unittest

from PIL import Image

from film import HEIGHT, RATE, WIDTH, pixels
from story import BREATH, FADE, VOICE, WAIT, WORDS, in_words, joined, spread, told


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
    """15 pictures are half a second. Line 9 is on a sheet, where the words are drawn with the rest."""

    def test_a_line_starts_where_it_stands_and_is_not_a_picture(self):
        starts, scene = {}, [one_colour(0)] * 45
        self.assertEqual(len(list(told([9, *scene, 10, *scene], {9: 1, 10: 1}, starts))), 90)
        self.assertEqual(starts, {9: 0, 10: 1.5})

    def test_the_picture_waits_until_the_line_is_over(self):
        starts, scene = {}, [one_colour(value) for value in range(15)]
        values = [picture.getpixel((0, 0))[0] for picture in told([9, *scene, 10, *scene, WAIT, *scene], {9: 1, 10: 2}, starts)]
        first, second = round((1 + BREATH) * RATE), round((2 + BREATH) * RATE)
        self.assertEqual(starts, {9: 0, 10: first / RATE})
        self.assertEqual(values, [*range(15), *[14] * (first - 15), *range(15), *[14] * (second - 15), *range(15)])

    def test_the_last_line_is_said_to_the_end(self):
        self.assertEqual(len(list(told([9, one_colour(0)], {9: 1}, {}))), round((1 + BREATH) * RATE))

    def test_the_words_are_on_the_picture_only_while_they_are_said(self):
        plain = Image.new("RGB", pixels(WIDTH, HEIGHT), (90, 120, 60))
        shown = list(told([1, *[plain] * 60], {1: 1}, {}))
        with_words = [picture.tobytes() != plain.tobytes() for picture in shown]
        self.assertEqual(with_words, [True] * round((1 + BREATH) * RATE) + [False] * (60 - round((1 + BREATH) * RATE)))

    def test_every_line_has_a_recording_and_the_other_way_round(self):
        self.assertEqual({f"{line:02d}.mp3" for line in WORDS}, {file.name for file in VOICE.iterdir()})


class InWords(unittest.TestCase):
    def test_in_the_same_order_every_time(self):
        self.assertEqual(in_words({"blue", "red", "white"}), "red, white or blue")


class Spread(unittest.TestCase):
    def test_few_pictures_last_as_long_as_the_scene(self):
        self.assertEqual(list(spread("abc", 7)), list("aaabbcc"))


if __name__ == "__main__":
    unittest.main()
