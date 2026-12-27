"""What it takes for a flight to count, tried on a small made-up log of a flight round a square."""

import unittest
from types import SimpleNamespace

import numpy as np

from flight_log import lost_seconds, own_poses, true_poses, true_track
from measure import measure_flight, what_is_wrong

SQUARE = [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]
ORIGIN = (47.397971057728974, 8.546163739800146)
LEVEL_NOSE_EAST = (np.sqrt(0.5), 0, 0, np.sqrt(0.5))


class FakeLog:
    """The same two things that pyulog gives: datasets by name, and the holes."""

    def __init__(self, route, height=10.0, lands=True, holes=()):
        self.dropouts = [SimpleNamespace(duration=milliseconds) for milliseconds in holes]
        time, north, east = [0.0, 5.0], [0.0, 0.0], [0.0, 0.0]
        for (n1, e1), (n2, e2) in zip(route, route[1:]):
            steps = max(int(np.hypot(n2 - n1, e2 - e1)), 1)
            for i in range(1, steps + 1):
                time.append(time[-1] + 0.25)
                north.append(n1 + (n2 - n1) * i / steps)
                east.append(e1 + (e2 - e1) * i / steps)
        time += [time[-1] + 5]
        north, east = np.array([*north, north[-1]]), np.array([*east, east[-1]])
        time = np.array(time)
        altitude = np.full(len(time), height)
        altitude[[0, -1]] = 0
        stamp = time * 1e6
        q = {f"q[{i}]": np.full(len(time), value) for i, value in enumerate(LEVEL_NOSE_EAST)}
        landed = np.array([1] + [0] * (len(time) - 2) + [int(lands)])
        # The drone believes that it is 1 m further north and 2 m further east, with its nose north.
        self.data = {
            "vehicle_local_position_groundtruth": {"timestamp": stamp, "x": north, "y": east, "z": -altitude},
            "vehicle_attitude_groundtruth": {"timestamp": stamp} | q,
            "vehicle_land_detected": {"timestamp": stamp, "landed": landed},
            "vehicle_global_position": {"timestamp": stamp, "lat": ORIGIN[0] + (north + 1) / 111178.6,
                                        "lon": ORIGIN[1] + (east + 2) / 75489.4, "alt": altitude + 300},
            "vehicle_attitude": {"timestamp": stamp, "q[0]": np.ones(len(time)), "q[1]": np.zeros(len(time)),
                                 "q[2]": np.zeros(len(time)), "q[3]": np.zeros(len(time))},
        }

    def get_dataset(self, name):
        return SimpleNamespace(data=self.data[name])


class ReadingTheLog(unittest.TestCase):
    def test_north_east_and_up(self):
        track = true_track(FakeLog([(0, 0), (40, 0), (40, 10)]))
        self.assertEqual((track.north[-1], track.east[-1]), (40, 10))
        self.assertEqual(track.altitude.max(), 10)

    def test_the_true_pose_and_what_the_drone_believes(self):
        log = FakeLog(SQUARE)
        true, own = true_poses(log, 0.19).at(5), own_poses(log, ORIGIN, 0.19).at(5)
        np.testing.assert_allclose((true.north, true.east, true.altitude, true.yaw), (0, 0, 10.19, 90), atol=1e-6)
        np.testing.assert_allclose((own.north, own.east, own.altitude, own.yaw), (1, 2, 10.19, 0), atol=1e-3)

    def test_holes(self):
        self.assertEqual(lost_seconds(FakeLog(SQUARE, holes=(500, 1500))), 2)


class WhatIsWrong(unittest.TestCase):
    def wrong(self, log, pace=5.0, height=10):
        result = measure_flight(log, SQUARE, height) | {"slowest_pace": pace}
        return what_is_wrong(result, times_real_time=5, altitude=height)

    def test_a_good_flight(self):
        self.assertEqual(self.wrong(FakeLog(SQUARE)), [])

    def test_only_up_and_down(self):
        self.assertIn("place 1 of the route was never reached", self.wrong(FakeLog([(0, 0), (0, 0)])))

    def test_landing_at_the_third_corner(self):
        """It has been near every corner, the last one because that is where it took off."""
        self.assertIn("place 4 of the route was never reached", self.wrong(FakeLog(SQUARE[:4])))

    def test_the_corners_in_the_wrong_order(self):
        self.assertIn("place 2 of the route was never reached", self.wrong(FakeLog([(0, 0), (0, 40), (40, 40), (40, 0), (0, 0)])))

    def test_landing_beside_the_place(self):
        self.assertIn("it landed 3.0 m from the end of the route", self.wrong(FakeLog([*SQUARE, (0, -3)])))

    def test_never_down(self):
        self.assertIn("it did not land", self.wrong(FakeLog(SQUARE, lands=False)))

    def test_too_low(self):
        self.assertIn("it was 4.0 m from the right height", self.wrong(FakeLog(SQUARE, height=6), height=10))

    def test_a_hole_in_the_log_and_a_busy_computer(self):
        self.assertIn("2.0 s are missing from the log", self.wrong(FakeLog(SQUARE, holes=(2000,))))
        self.assertIn("the simulator fell behind: 3.2 instead of 5 times real time", self.wrong(FakeLog(SQUARE), pace=3.2))

    def test_never_up(self):
        log = FakeLog(SQUARE)
        log.data["vehicle_land_detected"]["landed"][:] = 1
        self.assertEqual(self.wrong(log), ["it never took off"])

    def markers(self, **changes):
        good = {"pictures": 50, "median_m": 0.01, "largest_m": 0.1}
        own = {"pictures": 50, "median_m": 0.5, "largest_m": 1.5}
        result = measure_flight(FakeLog(SQUARE), SQUARE, 10) | {"slowest_pace": 5.0}
        result["markers"] = {"true": {"red": good | changes.get("true", {})}, "own": {"red": own | changes.get("own", {})}}
        return what_is_wrong(result, times_real_time=5, altitude=10)

    def test_markers(self):
        self.assertEqual(self.markers(), [])
        self.assertIn("red is up to 0.4 m wrong with the true pose", self.markers(true={"largest_m": 0.4}))
        self.assertIn("red is up to 2.2 m wrong with the drone's own pose", self.markers(own={"largest_m": 2.2}))
        self.assertIn("red was only in 3 pictures", self.markers(true={"pictures": 3}))


if __name__ == "__main__":
    unittest.main()
