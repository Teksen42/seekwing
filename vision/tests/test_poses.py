"""Tests of the way from PX4's log to the pose of the camera when a picture was taken."""

import unittest

import numpy as np

from vision.drone.poses import Poses, angles, attitude_at, camera_pose, to_metres
from vision.simulator.worlds import CAMERA_ABOVE_FEET

HALF = np.sqrt(0.5)


class Angles(unittest.TestCase):
    """PX4's quaternion (w, x, y, z) turns (forward, right, down) into (north, east, down)."""

    def test_one_turn_at_a_time(self):
        cases = {
            (1, 0, 0, 0): (0, 0, 0),
            (HALF, 0, 0, HALF): (0, 0, 90),  # nose to the east
            (HALF, 0, 0, -HALF): (0, 0, -90),  # nose to the west
            (np.cos(np.radians(5)), np.sin(np.radians(5)), 0, 0): (10, 0, 0),  # right side down
            (np.cos(np.radians(5)), 0, np.sin(np.radians(5)), 0): (0, 10, 0),  # nose up
        }
        for quaternion, expected in cases.items():
            np.testing.assert_allclose(angles(quaternion), expected, atol=1e-9)

    def test_the_same_rotation_as_the_geometry(self):
        """All three at once: turn a direction with the quaternion and with Pose, and compare."""
        rng = np.random.default_rng(0)
        for _ in range(20):
            w, x, y, z = q = (lambda v: v / np.linalg.norm(v))(rng.normal(size=4))
            by_quaternion = np.array(
                [
                    [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                    [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                    [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
                ]
            )
            pose = camera_pose((0, 0, 10), q)
            np.testing.assert_allclose(pose.rotation(), by_quaternion, atol=1e-9)


class AttitudeBetweenSamples(unittest.TestCase):
    def test_half_way(self):
        time = np.array([10.0, 11.0])
        yaw = np.radians([20, 40]) / 2
        q = np.stack([np.cos(yaw), 0 * yaw, 0 * yaw, np.sin(yaw)], axis=1)
        self.assertAlmostEqual(angles(attitude_at(10.5, time, q))[2], 30, places=6)

    def test_q_and_minus_q_are_the_same_attitude(self):
        time = np.array([10.0, 11.0])
        yaw = np.radians([20, 40]) / 2
        q = np.stack([np.cos(yaw), 0 * yaw, 0 * yaw, np.sin(yaw)], axis=1) * [[1], [-1]]
        self.assertAlmostEqual(angles(attitude_at(10.5, time, q))[2], 30, places=6)


class CameraPose(unittest.TestCase):
    def test_the_camera_sits_above_the_feet_of_the_drone(self):
        level = camera_pose((3, 4, 40), (1, 0, 0, 0), above=0.19)
        np.testing.assert_allclose((level.north, level.east, level.altitude), (3, 4, 40.19))

    def test_the_offset_turns_with_the_drone(self):
        """With the right side down by 90 degrees, what was above now points east."""
        q = (HALF, HALF, 0, 0)
        turned = camera_pose((3, 4, 40), q, above=0.5)
        np.testing.assert_allclose((turned.north, turned.east, turned.altitude), (3, 4.5, 40), atol=1e-9)


class BetweenLines(unittest.TestCase):
    """The place from the lines of flight.jsonl."""

    def test_half_way(self):
        poses = Poses()
        poses.add({"time": 1.0, "north": 10, "east": 0, "altitude": 40, "q": [1, 0, 0, 0]})
        poses.add({"time": 2.0, "north": 14, "east": 2, "altitude": 41, "q": [1, 0, 0, 0]})
        pose = poses.at(1.5)
        np.testing.assert_allclose((pose.north, pose.east, pose.altitude), (12, 1, 40.5 + CAMERA_ABOVE_FEET))

    def test_only_one_line_so_far(self):
        """The first picture can arrive before the second line, and that must not cause a division by zero."""
        poses = Poses()
        poses.add({"time": 1.0, "north": 10, "east": 0, "altitude": 40, "q": [1, 0, 0, 0]})
        for moment in (0.5, 1.0):
            pose = poses.at(moment)
            np.testing.assert_allclose((pose.north, pose.east, pose.altitude), (10, 0, 40 + CAMERA_ABOVE_FEET))

    def test_before_between_at_and_after_the_lines(self):
        """North is ten times the time, so the right place is known at every moment. Outside the lines it is the place
        of the nearest one."""
        poses = Poses()
        for time in (1.0, 2.0, 3.0, 4.0):
            poses.add({"time": time, "north": 10 * time, "east": 0, "altitude": 40, "q": [1, 0, 0, 0]})
        for moment, north in ((0.0, 10), (1.0, 10), (1.2, 12), (2.0, 20), (3.7, 37), (4.0, 40), (9.0, 40)):
            self.assertAlmostEqual(poses.at(moment).north, north)


class ToMetres(unittest.TestCase):
    def test_a_degree_has_the_known_length(self):
        """https://en.wikipedia.org/wiki/Geographic_coordinate_system#Length_of_a_degree"""
        for latitude, metres_north, metres_east in ((0, 110574, 111320), (45, 111132, 78847), (60, 111412, 55800)):
            north, east = to_metres((latitude, 8.5), latitude + 0.01, 8.51)
            self.assertAlmostEqual(north, metres_north / 100, delta=0.05)
            self.assertAlmostEqual(east, metres_east / 100, delta=0.05)


if __name__ == "__main__":
    unittest.main()
