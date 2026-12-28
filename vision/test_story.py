import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

from film import HEIGHT, RATE, WIDTH, pixels
from geometry import Pose
from second_look import CAMERA
from story import BREATH, FADE, VOICE, WAIT, WORDS, Eye, joined, told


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
    """15 pictures are half a second."""

    @patch("story.caption", lambda picture, *words: picture)
    def test_a_line_starts_where_it_stands_and_is_not_a_picture(self):
        starts, scene = {}, [one_colour(0)] * 45
        self.assertEqual(len(list(told([9, *scene, 10, *scene], {9: 1, 10: 1}, starts))), 90)
        self.assertEqual(starts, {9: 0, 10: 1.5})

    @patch("story.caption", lambda picture, *words: picture)
    def test_the_picture_waits_until_the_line_is_over(self):
        starts, scene = {}, [one_colour(value) for value in range(15)]
        values = [picture.getpixel((0, 0))[0] for picture in told([9, *scene, 10, *scene, WAIT, *scene], {9: 1, 10: 2}, starts)]
        first, second = round((1 + BREATH) * RATE), round((2 + BREATH) * RATE)
        self.assertEqual(starts, {9: 0, 10: first / RATE})
        self.assertEqual(values, [*range(15), *[14] * (first - 15), *range(15), *[14] * (second - 15), *range(15)])

    @patch("story.caption", lambda picture, *words: picture)
    def test_the_last_line_is_said_to_the_end(self):
        self.assertEqual(len(list(told([9, one_colour(0)], {9: 1}, {}))), round((1 + BREATH) * RATE))

    def test_the_words_are_on_the_picture_only_while_they_are_said(self):
        plain = Image.new("RGB", pixels(WIDTH, HEIGHT), (90, 120, 60))
        shown = list(told([1, *[plain] * 60], {1: 1}, {}))
        with_words = [picture.tobytes() != plain.tobytes() for picture in shown]
        self.assertEqual(with_words, [True] * round((1 + BREATH) * RATE) + [False] * (60 - round((1 + BREATH) * RATE)))

    def test_every_line_has_a_recording_and_the_other_way_round(self):
        self.assertEqual({f"{line:02d}.mp3" for line in WORDS}, {file.name for file in VOICE.iterdir()})


class TheEye(unittest.TestCase):
    """A flight north at 4 m/s and 40 m. The camera has 34.3 pixels for a metre on the ground there."""

    def eye(self):
        photo = Image.new("RGB", (CAMERA.width, CAMERA.height))
        photo.putpixel((640, 480), (255, 255, 255))
        photo.paste((255, 255, 255), (620, 470, 660, 490))
        poses = SimpleNamespace(at=lambda time: Pose(4 * time, 0, 40))
        eye = Eye.__new__(Eye)
        eye.film = SimpleNamespace(frames=[{"time": 0.0, "file": "a"}, {"time": 10.0, "file": "b"}], poses=poses)
        eye.times, eye.boxes, eye.name, eye.photo = np.array([0.0, 10.0]), {"a": [[620 / 1280, 470 / 960, 40 / 1280, 20 / 960, 0.9]]}, "a", photo
        return eye

    def white(self, picture):
        rows, columns = np.nonzero(np.asarray(picture).min(axis=2) > 200)
        return rows.mean() / picture.height, columns.mean() / picture.width

    def test_between_two_pictures_the_ground_slides_down_the_film(self):
        """After a quarter of a second the drone is 1 m further north, and what was in the middle is 34 of 720 pixels lower."""
        eye = self.eye()
        np.testing.assert_allclose(self.white(eye.at(0.0)), (0.5, 0.5), atol=0.002)
        np.testing.assert_allclose(self.white(eye.at(0.25)), (0.5 + 34.3 / 720, 0.5), atol=0.003)

    def test_the_box_is_around_what_it_was_around_in_the_picture(self):
        for time, closer in ((0.0, 0), (0.25, 0), (0.0, 1), (0.0, 0.5)):
            picture = np.asarray(self.eye().at(time, closer, (620 / 1280, 470 / 960, 40 / 1280, 20 / 960))).astype(int)
            orange = np.nonzero((picture[..., 0] > 200) & (picture[..., 2] < 100))
            white = np.nonzero(picture.min(axis=2) > 200)
            for box, inside in zip(orange, white):
                self.assertLess(box.min(), inside.min())
                self.assertGreater(box.max(), inside.max())
                self.assertAlmostEqual((box.min() + box.max()) / 2, (inside.min() + inside.max()) / 2, delta=3)


if __name__ == "__main__":
    unittest.main()
