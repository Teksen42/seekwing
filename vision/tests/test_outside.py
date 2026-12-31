import unittest

import numpy as np

from vision.drone.geometry import Camera, Pose, place_to_pixel
from vision.film.outside import BASE, behind, look_at, rotors, soft

VIEW = Camera(1280, 720, 60)


class LookAt(unittest.TestCase):
    def test_what_is_looked_at_is_in_the_middle(self):
        for eye, target in [((0, 0, 40), (10, 5, 0)), ((3, -4, 1.5), (0, 0, 30)), ((-8, 2, 43), (0, 2, 40))]:
            pose = look_at(eye, target)
            self.assertEqual((pose.north, pose.east, pose.altitude), eye)
            u, v = place_to_pixel(VIEW, pose, target[0], target[1], target[2])
            np.testing.assert_allclose((u, v), (640, 360), atol=1e-6)

    def test_up_is_up(self):
        """From 8 m south of the target, a point above it is above the middle, and a point east of it is to the
        right."""
        pose = look_at((-8, 0, 10), (0, 0, 10))
        u, v = place_to_pixel(VIEW, pose, 0, 1, 11)
        self.assertGreater(u, 640)
        self.assertLess(v, 360)


class Behind(unittest.TestCase):
    def test_a_drone_that_flies_straight_is_followed_from_the_same_distance(self):
        """It flies east. In the middle of the track the moving average contains neither the start nor the end."""
        track = [Pose(5, east, 40, yaw=90) for east in range(41)]
        pose = behind(track, back=6, up=2, width=9)[20]
        np.testing.assert_allclose((pose.north, pose.east, pose.altitude), (5, 14, 42), atol=1e-9)
        self.assertAlmostEqual(pose.yaw, 90)

    def test_a_quick_turn_of_the_drone_is_a_slow_turn_of_the_camera(self):
        track = [Pose(0, 0, 40, yaw=0)] * 20 + [Pose(0, 0, 40, yaw=90)] * 20
        turned = np.diff([pose.yaw for pose in behind(track, back=6, up=2, width=11)])
        self.assertLess(turned.max(), 20)
        self.assertAlmostEqual(turned.sum(), 90)


class Soft(unittest.TestCase):
    def test_starts_and_ends_without_a_jump(self):
        np.testing.assert_allclose(soft(np.array([0, 0.5, 1])), [0, 0.5, 1])
        self.assertLess(soft(0.05), 0.02)


@unittest.skipUnless(BASE.exists(), "reads the drone's shape from PX4, which is not installed")
class Rotors(unittest.TestCase):
    def test_four_around_the_body(self):
        places = rotors()
        self.assertEqual(len(places), 4)
        np.testing.assert_allclose(np.abs(places)[:, :2], 0.174)


if __name__ == "__main__":
    unittest.main()
