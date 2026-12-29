import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

from film import HEIGHT, RATE, WIDTH, pixels
from geometry import Pose, place_to_pixel
from second_look import CAMERA
from story import BAND, BREATH, FADE, VOICE, WAIT, WORDS, Eye, Still, built_up, caption, dots, hidden_first, in_a_row, joined, on_the_way, one_by_one, told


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


class Caption(unittest.TestCase):
    def test_all_words_are_inside_the_picture_and_on_the_band(self):
        for line, rows in WORDS.items():
            plain = Image.new("RGB", pixels(WIDTH, HEIGHT), (0, 0, 0))
            rows, columns = np.nonzero(np.asarray(caption(plain, *rows)).min(axis=2) > 150)
            across, down = pixels(WIDTH, HEIGHT)
            self.assertLess(columns.max() / across, 0.97, line)
            self.assertGreater(rows.min() / down, 1 - BAND / HEIGHT, line)
            self.assertLess(rows.max() / down, 0.99, line)


class Leaves(unittest.TestCase):
    def test_the_pictures_where_most_is_hidden_come_first(self):
        """The middle of the picture is what counts. In the first, half of it is hidden, in the second nothing, and in the third all of it."""
        ground = np.full((40, 40, 3), 100, np.uint8)
        half, none, whole = ground.copy(), ground.copy(), ground.copy()
        half[10:30, 10:20], whole[10:30, 10:30], none[:13] = 0, 0, 0
        np.testing.assert_array_equal(hidden_first(np.array([half, none, whole]), ground), np.array([whole, half, none]))

    def test_each_picture_stays_long_enough_to_be_seen(self):
        """The first 33 pictures of a row, in 4 seconds with 3 a second: 12 of them, 10 pictures of the film each, from the first to the last."""
        shown = one_by_one(33, 4 * RATE, 3)
        self.assertEqual((len(shown), shown[0], shown[-1]), (4 * RATE, 0, 32))
        self.assertEqual([shown.count(i) for i in sorted(set(shown))], [10] * 12)
        self.assertEqual(shown, sorted(shown))

    def test_the_number_grows_all_the_way(self):
        """65 pictures, 3 seconds to the half and 2 more to the last one, and never still for more than four pictures of the film."""
        numbers = built_up(65, 3 * RATE, 2 * RATE)
        self.assertEqual((numbers[0], numbers[3 * RATE], numbers[-1], len(numbers)), (1, 33, 65, 5 * RATE + 1))
        self.assertTrue(all(0 <= b - a <= 1 for a, b in zip(numbers, numbers[1:])))
        self.assertGreaterEqual(min(len(set(numbers[i:i + 5])) for i in range(len(numbers) - 5)), 2)


class Dots(unittest.TestCase):
    def test_a_place_goes_out_when_the_drone_has_said_no_to_it(self):
        """Three places, asked in the order 2, 0, 1. Only number 2 is a person."""
        answers = [{"find": 2, "person": True}, {"find": 0, "person": False}, {"find": 1, "person": False}]
        self.assertEqual([dots(3, answers, given) for given in range(4)],
                         [["marked"] * 3, ["marked", "marked", "person"], ["no", "marked", "person"], ["no", "no", "person"]])


class OnTheWay(unittest.TestCase):
    def test_until_the_drone_is_at_the_square_around_the_place(self):
        """Straight east past a place 100 m away. The corners of the square are 8.5 m from it, so it is there after 92 m."""
        track = np.array([(0, east, 25) for east in range(0, 200, 4)])
        np.testing.assert_array_equal(on_the_way(track, (0, 100))[[0, -1]], [(0, 0, 25), (0, 92, 25)])


class SomeoneWalks(unittest.TestCase):
    def test_what_lies_on_the_ground_is_in_the_same_place_from_wherever_the_drone_is(self):
        """A stone 2 m north and 3 m east of the middle. The drone comes from the south, and then it is 4 m further and has turned around."""
        still = Still(100, 50)
        for pose in (Pose(97, 50, 40), Pose(101, 50, 40), Pose(101, 50, 40, yaw=np.pi)):
            photo = Image.new("RGB", (CAMERA.width, CAMERA.height))
            u, v = (round(float(at)) for at in place_to_pixel(CAMERA, pose, 102, 53))
            photo.paste((255, 255, 255), (u - 4, v - 4, u + 5, v + 5))
            picture = still.picture(photo, pose, [[(u - 10) / CAMERA.width, (v - 5) / CAMERA.height, 20 / CAMERA.width, 10 / CAMERA.height, 0.9]])
            rows, columns = np.nonzero(np.asarray(picture).min(axis=2) > 200)
            x, y = still.on(102, 53)
            np.testing.assert_allclose((columns.mean(), rows.mean()), pixels(x, y), atol=4)
            self.assertAlmostEqual((x, y), (WIDTH / 2 + 3 * still.scale, (HEIGHT - BAND) / 2 - 2 * still.scale))
            colours = np.asarray(picture).astype(int)
            orange = np.nonzero((colours[..., 0] > 200) & (colours[..., 2] < 100))
            np.testing.assert_allclose([(at.min() + at.max()) / 2 for at in orange], (rows.mean(), columns.mean()), atol=4)

    def test_all_of_the_ground_has_to_be_in_the_picture(self):
        still = Still(100, 50)
        self.assertTrue(still.inside(Pose(100, 50, 40)))
        self.assertFalse(still.inside(Pose(110, 50, 40)))

    def test_the_longest_row(self):
        self.assertEqual(in_a_row([True, False, True, True, True, False, True]), [2, 3, 4])
        self.assertEqual(in_a_row([False]), [])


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

    def test_a_box_is_shown_when_all_of_it_is_above_the_words(self):
        """The film shows the rows from 120 to 840 of the camera's picture, and the band begins 584 below the first of them, at 704."""
        eye = self.eye()
        for top, shown in ((470, True), (670, True), (690, False), (110, False)):
            eye.boxes = {"a": [[620 / 1280, top / 960, 40 / 1280, 20 / 960, 0.9]]}
            eye.at(0.0)
            self.assertEqual(eye.shown, shown, top)

    def test_the_box_goes_straight_to_the_middle_when_the_film_goes_closer(self):
        """It begins 320 pixels left of the middle and 180 under it. Half way it is 160 and 90 from it, and never lower than where it began."""
        eye = self.eye()
        eye.photo = Image.new("RGB", (CAMERA.width, CAMERA.height))
        eye.photo.paste((255, 255, 255), (310, 650, 330, 670))
        for closer, across, down in ((0, 320, 540), (0.5, 480, 450), (1, 640, 360)):
            picture = eye.at(0.0, closer, (310 / 1280, 650 / 960, 20 / 1280, 20 / 960))
            np.testing.assert_allclose(self.white(picture), (down / 720, across / 1280), atol=0.004)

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
