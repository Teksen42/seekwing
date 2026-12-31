"""Tests of how much of the field the camera has seen, from the true poses of the drone."""

import unittest

from vision.flights.coverage import field_places, seen_share
from vision.drone.geometry import Camera, Pose
from vision.flights.tracks import parallel_tracks, pictures_of_each_place

CAMERA = Camera(1280, 960, 50)


class Coverage(unittest.TestCase):
    def test_the_field_is_square_metres_with_their_middles(self):
        north, east = field_places(4, 3)
        self.assertEqual(north.shape, (4, 3))
        self.assertEqual((north[0, 0], east[0, 0]), (0.5, 0.5))
        self.assertEqual((north[3, 2], east[3, 2]), (3.5, 2.5))

    def test_one_picture_covers_what_is_worked_out_by_hand(self):
        """From 40 m a picture is 2 x 40 x tan(25) = 37.3 m across and 28.0 m along.

        Over the middle of 200 x 200 m, it contains the centres of 38 x 28 cells of one square metre.
        """
        seen = pictures_of_each_place(CAMERA, [Pose(100, 100, 40)], *field_places(200, 200))
        self.assertEqual(seen.sum(), 38 * 28)
        self.assertAlmostEqual(seen_share(seen), 38 * 28 / 40000)

    def test_the_planned_flight_sees_everything(self):
        turns = parallel_tracks(200, 200, 28)
        poses = [Pose(north, east, 40) for _, east in turns[::2] for north in range(0, 201)]
        self.assertEqual(seen_share(pictures_of_each_place(CAMERA, poses, *field_places(200, 200))), 1)

    def test_a_missing_track_is_noticed(self):
        turns = parallel_tracks(200, 200, 28)
        poses = [Pose(north, east, 40) for _, east in turns[2::2] for north in range(0, 201)]
        self.assertLess(seen_share(pictures_of_each_place(CAMERA, poses, *field_places(200, 200))), 0.95)


if __name__ == "__main__":
    unittest.main()
