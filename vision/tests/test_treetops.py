import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from vision.drone.geometry import Camera, Pose, pixel_to_place, place_to_pixel
from vision.drone.second_look import how_low
from vision.drone.treetops import Treetops, follow, height_of

CAMERA = Camera(640, 480, 50)


class HeightOf(unittest.TestCase):
    def test_a_treetop_moves_more_in_the_picture_than_the_ground(self):
        """By hand: from 40 m the focal length of 686 pixels gives 34.3 pixels for 2 m on the ground, and 68.6 for a
        treetop 20 m up."""
        before, after = Pose(0, 0, 40), Pose(2, 0, 40)
        for moved, height in ((34.31, 0), (68.62, 20)):
            up, apart = height_of(CAMERA, before, (320, 240), after, (320, 240 + moved))
            self.assertAlmostEqual(float(up), height, delta=0.02)
            self.assertAlmostEqual(float(apart), 0, delta=0.01)

    def test_also_when_the_drone_leans_and_turns(self):
        before, after = Pose(5, 3, 40, 4, -6, 80), Pose(6, 5, 39, -3, 5, 85)
        places = np.array([8.0, 1.0]), np.array([2.0, 7.0])
        for height in (0.0, 13.0, 27.0):
            up, apart = height_of(
                CAMERA,
                before,
                place_to_pixel(CAMERA, before, *places, height),
                after,
                place_to_pixel(CAMERA, after, *places, height),
            )
            np.testing.assert_allclose(up, height, atol=1e-6)
            np.testing.assert_allclose(apart, 0, atol=1e-6)

    def test_two_rays_that_do_not_meet_are_not_one_point(self):
        """The point moved 20 pixels to the side, although the drone flew straight ahead."""
        _, apart = height_of(CAMERA, Pose(0, 0, 40), (320, 240), Pose(2, 0, 40), (340, 280))
        self.assertGreater(float(apart), 0.5)


def seen_from(pose, rng_seed=3, top=18.0, aside=0.0):
    """Noise on the ground, and a square of 6 x 6 m of other noise at height top, with its centre 3 m north."""
    u, v = np.meshgrid(np.arange(CAMERA.width) + 0.5, np.arange(CAMERA.height) + 0.5)
    noise = np.random.default_rng(rng_seed).uniform(40, 220, (2, 400, 400))

    def paint(layer, height):
        north, east = pixel_to_place(CAMERA, pose, u, v, height)
        return (
            noise[layer][np.floor(north / 0.4).astype(int) % 400, np.floor(east / 0.4).astype(int) % 400],
            north,
            east,
        )

    ground, *_ = paint(0, 0.0)
    crown, north, east = paint(1, top)
    return np.where((np.abs(north - 3) < 3) & (np.abs(east - aside) < 3), crown, ground).astype(np.uint8)


def cone_seen_from(pose, top, aside):
    """The same ground, and a crown that is a cone, 4.8 m wide at the bottom and 10 m tall, drawn as one slice for each
    half metre."""
    u, v = np.meshgrid(np.arange(CAMERA.width) + 0.5, np.arange(CAMERA.height) + 0.5)
    noise, picture = np.random.default_rng(3).uniform(40, 220, (2, 400, 400)), None
    for height in (0.0, *np.arange(top - 10, min(top, 39) + 0.01, 0.5)):
        north, east = pixel_to_place(CAMERA, pose, u, v, float(height))
        size = 0.25 if height else 0.4
        painted = noise[int(height > 0)][
            np.floor(north / size + height).astype(int) % 400, np.floor(east / size).astype(int) % 400
        ]
        picture = (
            painted
            if picture is None
            else np.where(np.hypot(north - aside, east - 3) < 2.4 * (top - height) / 10 + 0.3, painted, picture)
        )
    return picture.astype(np.uint8)


class FromPictures(unittest.TestCase):
    poses = Pose(0, 0, 40), Pose(1, 0, 40)

    def test_points_are_followed_to_where_they_went(self):
        before, after = follow(CAMERA, *(seen_from(pose) for pose in self.poses), *self.poses)
        up, apart = height_of(CAMERA, self.poses[0], before, self.poses[1], after)
        up = up[apart < 0.2]
        self.assertGreater(len(up), 100)
        # An error of one pixel is 2.3 m of height at the ground, and 0.7 m at the top.
        self.assertGreater(np.mean((np.abs(up) < 1.5) | (np.abs(up - 18) < 1)), 0.95)

    def test_the_tallest_tree(self):
        self.assertIsNone(Treetops().tallest())  # nothing measured yet, which is not the same as no trees
        for top in (18.0, 30.0):  # the last one is so close that it moves 69 pixels per metre
            trees = Treetops()
            for i in range(6):
                pose = Pose(i * 1.0, 0, 40)
                trees.add(CAMERA, seen_from(pose, top=top), pose)
            self.assertGreater(trees.tallest(), top - 0.5)  # an estimate that is too low is the dangerous one
            self.assertLess(trees.tallest(), top + 3)

    def test_the_top_of_a_tree_to_the_side_is_never_in_the_picture(self):
        """From 40 m a treetop 30 m up is only in the picture within 4.7 m to each side. That is why the drone first
        flies the same way at search altitude."""
        trees = Treetops()
        for i in range(6):
            pose = Pose(i * 1.0, 0, 40)
            trees.add(CAMERA, seen_from(pose, top=30.0, aside=14.0), pose)
        self.assertLess(trees.tallest(), 5)

    def test_the_tallest_one_near_a_place(self):
        trees = Treetops()
        for north, height in ((1.0, 15.0), (30.0, 28.0)):
            trees.keep(np.array([north] * 4), np.array([1.0] * 4), np.array([height] * 4))
        self.assertEqual(
            [trees.tallest(), trees.tallest((0, 0), 12), trees.tallest((33, 9), 12), trees.tallest((60, 0), 12)],
            [28, 15, 28, None],
        )

    def test_a_tree_counts_if_any_of_its_cell_is_near_enough(self):
        """At 11.9 m the tree is in the cell from 8 to 12 m, and at 12.1 m it is in the next one, which begins at 12."""
        for at, there in ((11.9, 25.0), (12.1, 25.0), (16.1, None)):
            trees = Treetops()
            trees.keep(np.array([at] * 4), np.array([1.0] * 4), np.array([25.0] * 4))
            self.assertEqual(trees.tallest((0, 0), 12), there)

    def test_a_place_that_the_drone_was_over_and_did_not_measure_is_not_low(self):
        """It flew north over three cells, and only three points could be followed in the middle one."""
        for points, height in ((4, 12.0), (3, None)):
            trees = Treetops()
            for north, many in ((1.0, 4), (5.0, points), (9.0, 4)):
                trees.over(Pose(north, 1, 40))
                trees.keep(np.array([north] * many), np.array([1.0] * many), np.array([12.0] * many))
            self.assertEqual(trees.tallest((5, 1), 12), height)
            self.assertEqual(trees.tallest((22, 1), 12), 12.0)  # the gap is too far away to matter

    def test_the_drone_always_has_room_over_a_pointed_top(self):
        """The crowns are cones, one directly below the drone's path and one 3.5 m beside it. The closer the top is to
        the camera, the further it moves in the picture, and from about 34 m it is measured metres too low. Then the
        drone must stay at search altitude."""
        for top in (26, 30, 34, 39):
            for aside in (0.0, 3.5):
                trees = Treetops()
                for i in range(-3, 11):
                    trees.add(CAMERA, cone_seen_from(Pose(0, i, 40), top, aside), Pose(0, i, 40))
                self.assertGreater(how_low(trees.tallest((0, 3), 12), 40) - top, 2 if top < 39 else 0.9, (top, aside))

    def test_a_picture_from_a_file_gives_the_same(self):
        """The file has twice the width and height of the picture that is compared."""
        heights = []
        with tempfile.TemporaryDirectory() as folder:
            for from_file in (False, True):
                trees = Treetops()
                for i in range(6):
                    pose, path = Pose(i * 1.0, 0, 40), Path(folder) / f"{i}.png"
                    picture = seen_from(pose)
                    if from_file:
                        cv2.imwrite(str(path), picture.repeat(2, axis=0).repeat(2, axis=1))
                        trees.look(CAMERA, path, pose)
                    else:
                        trees.add(CAMERA, picture, pose)
                heights.append(trees.tallest())
        self.assertAlmostEqual(*heights, delta=0.1)

    def test_a_file_is_not_read_before_the_drone_has_moved_on(self):
        trees = Treetops()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one.png"
            cv2.imwrite(str(path), np.zeros((960, 1280), np.uint8))
            trees.look(CAMERA, path, Pose(0, 0, 40))
        trees.look(CAMERA, path, Pose(0.5, 0, 40))  # the file has been deleted
        self.assertEqual(trees.last[1], Pose(0, 0, 40))

    def test_one_wrong_point_is_not_a_tree(self):
        trees = Treetops()
        trees.keep(np.array([1.0] * 5), np.array([1.0] * 5), np.array([12.0] * 4 + [33.0]))
        self.assertLess(trees.tallest(), 13)


if __name__ == "__main__":
    unittest.main()
