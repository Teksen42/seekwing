"""Tests of the worked examples in docs/research/03-search-and-geometry.md and 05-seeing-through-the-trees.md."""

import unittest

import numpy as np

from vision.drone.geometry import Camera, Pose, footprint, pixel_to_place, place_to_pixel

CAMERA = Camera(width=1280, height=960, fov_deg=50)


class PixelToPlace(unittest.TestCase):
    def check(self, pixel, pose, north, east):
        found = pixel_to_place(CAMERA, pose, *pixel)
        self.assertAlmostEqual(found[0], north, delta=0.005)
        self.assertAlmostEqual(found[1], east, delta=0.005)

    def test_focal_length(self):
        self.assertAlmostEqual(CAMERA.focal, 1372.5, delta=0.05)

    def test_middle_of_picture_is_below_the_drone(self):
        self.check((640, 480), Pose(0, 0, 40), 0, 0)

    def test_level_nose_north(self):
        self.check((900, 300), Pose(0, 0, 40), 5.25, 7.58)

    def test_level_nose_east(self):
        self.check((900, 300), Pose(0, 0, 40, yaw=90), -7.58, 5.25)

    def test_nose_five_degrees_down_looks_backwards(self):
        self.check((640, 480), Pose(0, 0, 40, pitch=-5), -3.50, 0)

    def test_right_side_down_looks_left(self):
        self.check((640, 480), Pose(0, 0, 40, roll=5), 0, -3.50)

    def test_drone_position_is_added(self):
        self.check((900, 300), Pose(100, -20, 40), 105.25, -12.42)

    def test_a_ray_above_the_horizon_hits_nothing(self):
        north, _ = pixel_to_place(CAMERA, Pose(0, 0, 40, pitch=85), 640, 0)
        self.assertTrue(np.isnan(north))


class ThereAndBack(unittest.TestCase):
    def test_tilted_and_turned(self):
        pose = Pose(12, -7, 38, roll=6, pitch=-9, yaw=130)
        u, v = np.meshgrid([5.0, 400.0, 1270.0], [3.0, 500.0, 950.0])
        north, east = pixel_to_place(CAMERA, pose, u, v)
        back_u, back_v = place_to_pixel(CAMERA, pose, north, east)
        np.testing.assert_allclose(back_u, u, atol=1e-6)
        np.testing.assert_allclose(back_v, v, atol=1e-6)


class Sizes(unittest.TestCase):
    def test_footprint(self):
        for altitude, across, along in ((30, 28.0, 21.0), (40, 37.3, 28.0), (50, 46.6, 35.0)):
            size = footprint(CAMERA, altitude)
            self.assertAlmostEqual(size[0], across, delta=0.05)
            self.assertAlmostEqual(size[1], along, delta=0.05)

    def test_lying_person_in_pixels(self):
        top, _ = place_to_pixel(CAMERA, Pose(0, 0, 40), 0, 0)
        end, _ = place_to_pixel(CAMERA, Pose(0, 0, 40), 0, 1.7)
        self.assertAlmostEqual(end - top, 58, delta=0.5)

    def test_a_branch_glides_when_the_camera_moves(self):
        """A branch 10 m up and a camera at 40 m that moves 28 m: the branch appears to move 9.3 m on the ground."""
        places = []
        for camera_north in (0, 28):
            pose = Pose(camera_north, 0, 40)
            pixel = place_to_pixel(CAMERA, pose, 14, 0, height=10)
            places.append(pixel_to_place(CAMERA, pose, *pixel)[0])
        self.assertAlmostEqual(abs(places[1] - places[0]), 9.33, delta=0.01)


class WhereErrorsComeFrom(unittest.TestCase):
    """How far off a place is when the pose is slightly wrong."""

    def error(self, u, v, true, believed):
        a = pixel_to_place(CAMERA, true, u, v)
        b = pixel_to_place(CAMERA, believed, u, v)
        return np.hypot(a[0] - b[0], a[1] - b[1])

    def test_one_degree_of_tilt(self):
        level = Pose(0, 0, 40)
        self.assertAlmostEqual(self.error(640, 480, level, Pose(0, 0, 40, pitch=1)), 0.70, delta=0.005)
        self.assertAlmostEqual(self.error(1280, 480, level, Pose(0, 0, 40, roll=-1)), 0.86, delta=0.005)

    def test_two_degrees_of_compass(self):
        self.assertAlmostEqual(self.error(1280, 480, Pose(0, 0, 40), Pose(0, 0, 40, yaw=2)), 0.65, delta=0.005)

    def test_one_metre_of_altitude(self):
        self.assertAlmostEqual(self.error(1280, 480, Pose(0, 0, 40), Pose(0, 0, 41)), 0.47, delta=0.005)

    def test_ground_five_metres_higher(self):
        self.assertAlmostEqual(self.error(1280, 480, Pose(0, 0, 40), Pose(0, 0, 35)), 2.33, delta=0.005)


if __name__ == "__main__":
    unittest.main()
