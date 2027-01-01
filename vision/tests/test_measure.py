"""Tests of what it takes for a flight to pass, on a small invented log of a flight round a square."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from vision.flights.flight_log import Track, lost_seconds, own_poses, true_poses, true_track
from vision.flights.measure import (
    PROGRAM_ENDED,
    answers_after,
    before_and_after,
    judge_finds,
    looked_from,
    measure_finds,
    measure_flight,
    measure_search,
    measure_second_look,
    own_position,
    pace_of,
    was_disturbed,
    what_is_wrong,
    what_lies_there,
    when_it_left,
    when_reached,
)
from vision.flights.run import MISSIONS

SQUARE = [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]
ORIGIN = (47.397971057728974, 8.546163739800146)
LEVEL_NOSE_EAST = (np.sqrt(0.5), 0, 0, np.sqrt(0.5))


class FakeLog:
    """The two things from pyulog that are used: datasets by name, and the dropouts."""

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
        # The drone's own estimate is 1 m too far north and 2 m too far east. It points north.
        self.data = {
            "vehicle_local_position_groundtruth": {"timestamp": stamp, "x": north, "y": east, "z": -altitude},
            "vehicle_attitude_groundtruth": {"timestamp": stamp} | q,
            "vehicle_land_detected": {"timestamp": stamp, "landed": landed},
            "vehicle_global_position": {
                "timestamp": stamp,
                "lat": ORIGIN[0] + (north + 1) / 111178.6,
                "lon": ORIGIN[1] + (east + 2) / 75489.4,
                "alt": altitude + 300,
            },
            "vehicle_attitude": {
                "timestamp": stamp,
                "q[0]": np.ones(len(time)),
                "q[1]": np.zeros(len(time)),
                "q[2]": np.zeros(len(time)),
                "q[3]": np.zeros(len(time)),
            },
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

    def test_what_the_drone_believes_against_the_truth(self):
        """The estimate is 0.1 s late and 0.3 % short to the east, on the way out and back at 4 m/s."""
        time = np.arange(0, 100, 0.1)
        east = 4 * np.minimum(time, 100 - time)
        truth = Track(time, np.zeros(1000), east, np.full(1000, 40.0))
        late = np.interp(time - 0.1, time, east)
        own = Track(time, np.zeros(1000), late, truth.altitude)
        got = own_position(own, truth)
        self.assertAlmostEqual(got["own_late_s"], 0.1, places=2)
        self.assertAlmostEqual(got["own_wrong_m"]["median"], 0.4, places=2)
        short = own_position(Track(time, np.zeros(1000), east * 0.997, truth.altitude), truth)
        self.assertAlmostEqual(short["own_wrong_m"]["largest"], 0.6, places=2)
        self.assertAlmostEqual(short["own_late_s"], 0, places=2)

    def test_holes(self):
        self.assertEqual(lost_seconds(FakeLog(SQUARE, holes=(500, 1500))), 2)


class WhenReached(unittest.TestCase):
    def test_a_first_place_beside_the_start(self):
        """Up for 10 s, 1 m sideways to (0, 1), 100 m north, back past the first place and home."""
        track = Track(
            np.array([0, 10, 12.5, 37.5, 63.0, 80.0]),
            north=np.array([0, 0, 0, 100, 0, 0.0]),
            east=np.array([0, 0, 1, 1, 0, 0.0]),
            altitude=np.array([0, 40, 40, 40, 40, 0.0]),
        )
        self.assertEqual(when_reached(track, [(0, 0), (0, 1), (100, 1), (0, 0)], 40), [10, 37.5, 63])

    def test_never_up(self):
        track = Track(np.arange(3.0), np.zeros(3), np.zeros(3), np.array([0, 5.0, 0]))
        self.assertEqual(when_reached(track, SQUARE, 40), [None] * 4)


class WhatIsWrong(unittest.TestCase):
    def wrong(self, log, pace=5.0, height=10, late=0.01):
        result = measure_flight(log, SQUARE, height) | {"slowest_pace": pace, "own_late_s": late}
        return what_is_wrong(result, times_real_time=5, altitude=height)

    def test_a_good_flight(self):
        self.assertEqual(self.wrong(FakeLog(SQUARE)), [])

    def test_only_up_and_down(self):
        self.assertIn("place 1 of the route was never reached", self.wrong(FakeLog([(0, 0), (0, 0)])))

    def test_landing_at_the_third_corner(self):
        """It has been near every corner, but near the last one only because it took off there."""
        self.assertIn("place 4 of the route was never reached", self.wrong(FakeLog(SQUARE[:4])))

    def test_the_corners_in_the_wrong_order(self):
        self.assertIn(
            "place 2 of the route was never reached", self.wrong(FakeLog([(0, 0), (0, 40), (40, 40), (40, 0), (0, 0)]))
        )

    def test_landing_beside_the_place(self):
        self.assertIn("it landed 3.0 m from the end of the route", self.wrong(FakeLog([*SQUARE, (0, -3)])))

    def test_never_down(self):
        self.assertIn("it did not land", self.wrong(FakeLog(SQUARE, lands=False)))

    def test_too_low(self):
        self.assertIn("place 1 of the route was never reached", self.wrong(FakeLog(SQUARE, height=6), height=10))
        sinks = FakeLog(SQUARE)
        sinks.data["vehicle_local_position_groundtruth"]["z"][60:80] = -6
        self.assertIn("it was 4.0 m from the right height", self.wrong(sinks))

    def test_a_hole_in_the_log_and_a_busy_computer(self):
        self.assertIn("2.0 s are missing from the log", self.wrong(FakeLog(SQUARE, holes=(2000,))))
        self.assertIn(
            "the simulator fell behind: 3.2 instead of 5 times real time", self.wrong(FakeLog(SQUARE), pace=3.2)
        )
        self.assertIn("the drone was told where it was 0.12 s late", self.wrong(FakeLog(SQUARE), late=0.12))

    def test_only_a_disturbed_flight_may_be_flown_again(self):
        for log, pace, late, answer in (
            (FakeLog(SQUARE), 5.0, 0.01, False),
            (FakeLog(SQUARE), 3.2, 0.01, True),
            (FakeLog(SQUARE), 5.0, 0.12, True),
            (FakeLog(SQUARE, holes=(2000,)), 5.0, 0.01, True),
            (FakeLog(SQUARE[:4]), 5.0, 0.01, False),
        ):
            self.assertEqual(
                was_disturbed(measure_flight(log, SQUARE, 10) | {"slowest_pace": pace, "own_late_s": late}, 5), answer
            )

    def test_a_drone_that_never_took_off(self):
        """PX4 refused because a sensor was late, or the flight program crashed first. Only the crash is a failure."""
        refused = [{"time": 9, "event": "failed", "text": "still on the ground after 60 seconds"}]
        self.assertTrue(was_disturbed({"flown": False}, 5, refused))
        self.assertFalse(was_disturbed({"flown": False}, 5, [{"time": 9, "event": "armed"}]))

    def test_a_simulator_that_stands_still_sends_no_pictures(self):
        """Ten seconds at five times real time, and then nothing for four seconds until the program gave up."""
        frames = [{"time": i / 4, "wall": 100 + i / 20} for i in range(41)]
        gave_up = {"time": 10.1, "event": PROGRAM_ENDED, "wall": 106.0}
        self.assertAlmostEqual(pace_of(frames, [gave_up], landed=False), 10.1 / 6)
        self.assertAlmostEqual(pace_of(frames, [gave_up], landed=True), 5)
        self.assertAlmostEqual(pace_of(frames, [], landed=False), 5)

    def test_a_lost_connection_counts_against_the_drone_unless_the_simulator_stopped(self):
        """PX4 or the flight program may have crashed, and then the flight has failed."""
        good = {"flown": True, "lost_from_log_s": 0, "slowest_pace": 5.0, "own_late_s": 0.01}
        lost = [
            {"time": 1, "event": "in the air"},
            {"time": 9, "event": "failed", "text": "lost the connection to the drone"},
        ]
        self.assertFalse(was_disturbed(good, 5, lost))
        self.assertTrue(was_disturbed(good, 5, [*lost, {"time": 9, "event": "the simulator stopped by itself"}]))
        self.assertTrue(was_disturbed(good | {"slowest_pace": 2.0}, 5, lost))

    def test_never_up(self):
        log = FakeLog(SQUARE)
        log.data["vehicle_land_detected"]["landed"][:] = 1
        self.assertEqual(self.wrong(log), ["it never took off"])

    def test_a_flight_that_must_come_home_early(self):
        """It turns back at the third corner, so only the landing is as planned."""
        early = measure_flight(FakeLog([*SQUARE[:3], (0, 0)]), SQUARE, 10) | {"slowest_pace": 5.0, "own_late_s": 0.01}
        self.assertEqual(what_is_wrong(early, 5, 10, cut_short=True), [])
        self.assertIn("place 3 of the route was never reached", what_is_wrong(early, 5, 10))
        whole = measure_flight(FakeLog(SQUARE), SQUARE, 10) | {"slowest_pace": 5.0, "own_late_s": 0.01}
        self.assertEqual(
            what_is_wrong(whole, 5, 10, cut_short=True), ["it flew the whole route, so nothing cut it short"]
        )
        away = measure_flight(FakeLog(SQUARE[:3]), SQUARE, 10) | {"slowest_pace": 5.0, "own_late_s": 0.01}
        self.assertIn("it landed 56.6 m from the end of the route", what_is_wrong(away, 5, 10, cut_short=True))

    def markers(self, **changes):
        good = {"pictures": 50, "median_m": 0.01, "largest_m": 0.1}
        own = {"pictures": 50, "median_m": 0.5, "largest_m": 1.5}
        result = measure_flight(FakeLog(SQUARE), SQUARE, 10) | {"slowest_pace": 5.0, "own_late_s": 0.01}
        result["markers"] = {
            "true": {"red": good | changes.get("true", {})},
            "own": {"red": own | changes.get("own", {})},
        }
        return what_is_wrong(result, times_real_time=5, altitude=10)

    def test_markers(self):
        self.assertEqual(self.markers(), [])
        self.assertIn("red is up to 0.4 m wrong with the true pose", self.markers(true={"largest_m": 0.4}))
        self.assertIn("red is up to 2.2 m wrong with the drone's own pose", self.markers(own={"largest_m": 2.2}))
        self.assertIn("red was only in 3 pictures", self.markers(true={"pictures": 3}))


class Finds(unittest.TestCase):
    PERSONS = [{"north": 50, "east": 50, "jacket": "red"}, {"north": 20, "east": 90, "jacket": "green"}]

    def test_one_of_two_found_twice_and_one_false_alarm(self):
        finds = [{"north": 10, "east": 10}, {"north": 50, "east": 52}, {"north": 49, "east": 50}]
        self.assertEqual(
            judge_finds(finds, self.PERSONS),
            {
                "persons": 2,
                "found": 1,
                "metres_wrong": [2.0, None],
                "first_find": [1, None],
                "finds_of_each": [[1, 2], []],
                "false_alarms": 1,
                "jackets": ["red", "green"],
            },
        )

    def test_a_find_is_of_the_nearest_when_a_thing_lies_beside_the_person(self):
        """A rucksack lies 2 m from the person. A find on it is within 3 m of both, but is still a false alarm."""
        person, bag = (
            {"north": 50, "east": 50, "jacket": "red"},
            {"kind": "rucksack", "north": 52, "east": 50, "colour": "blue"},
        )
        truth = {"persons": [person], "left": [bag]}
        for north, found, wrong, taken in ((50.4, 1, 0, []), (51.9, 0, 1, ["rucksack"])):
            finds = [{"north": north, "east": 50}]
            result = judge_finds(finds, [person], left=[bag]) | what_lies_there(finds, truth)
            self.assertEqual(
                (result["found"], result["false_alarms"], result["taken"], result["at_nothing"]),
                (found, wrong, taken, 0),
            )

    def test_just_too_far_away(self):
        result = judge_finds([{"north": 53.01, "east": 50}], self.PERSONS)
        self.assertEqual((result["found"], result["false_alarms"]), (0, 1))

    def test_someone_who_walks_has_to_be_there_when_the_picture_is_taken(self):
        """They start north at 1.3 m/s on a circle with a radius of 15 m. After 36 s they are halfway round, 30 m to the
        west."""
        walks = [
            {
                "north": 50,
                "east": 50,
                "jacket": "red",
                "walks": {"speed": 1.3, "radius": 15, "heading": np.pi / 2, "turn": 1},
            }
        ]
        finds = [{"north": 50, "east": 20, "file": "late"}, {"north": 50, "east": 20, "file": "early"}]
        result = judge_finds(finds, walks, {"late": np.pi * 15 / 1.3, "early": 0})
        self.assertEqual(
            (result["found"], result["first_find"], result["metres_wrong"], result["false_alarms"]), (1, [0], [0], 1)
        )

    def test_the_time_is_from_when_it_took_off(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "truth.json").write_text(json.dumps({"persons": self.PERSONS}))
            (folder / "finds.jsonl").write_text(
                "".join(
                    json.dumps({"north": 20, "east": east, "time": 130.0, "late_s": late}) + "\n"
                    for east, late in ((91, 0.4), (10, 7.5))
                )
            )
            finds = measure_finds(folder, took_off=30.0)
        self.assertEqual((finds["found_after_s"], finds["latest_report_s"]), ([None, 100.0], 7.5))


class LookedFrom(unittest.TestCase):
    def test_the_flights_from_before_always_looked_from_25_metres(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(looked_from(Path(folder), 10, 20), 25)
            (Path(folder) / "again.txt").write_text("30.12 40\n10 20\n50 60\n")
            self.assertEqual(looked_from(Path(folder), 10, 20), 25)
            (Path(folder) / "heights.txt").write_text("31.5\n26.0\n")  # it did not reach the last one
            self.assertEqual([looked_from(Path(folder), *place) for place in ((30.4, 39), (10.5, 20))], [31.5, 26])
            # The finds of a second search are in a file of their own, and their heights come after the first ones.
            (Path(folder) / "again-2.txt").write_text("60 70\n")
            (Path(folder) / "heights.txt").write_text((Path(folder) / "heights.txt").read_text() + "28.0\n")
            self.assertEqual([looked_from(Path(folder), *place) for place in ((60, 70), (30.4, 39))], [28, 31.5])


class SecondLook(unittest.TestCase):
    """A flight round the square at 10 m, and then lower past two finds on the way home."""

    ROUTE = [*SQUARE[:4], (10, 40), (10, 0), (0, 0)]
    LEFT = 5 + 40 * 3 * 0.25  # seconds, when it left the third corner

    def log(self, lower):
        log = FakeLog(self.ROUTE)
        truth = log.data["vehicle_local_position_groundtruth"]
        late = truth["timestamp"] / 1e6 > self.LEFT + 5
        truth["z"][late & (truth["z"] != 0)] = -lower
        return log

    def test_the_route_is_judged_until_it_left_it(self):
        result = measure_flight(self.log(lower=6), SQUARE, 10, left_route=self.LEFT)
        self.assertEqual((result["places_reached"], result["places_on_route"], result["landed_m_from_end"]), (3, 3, 0))
        self.assertEqual((result["height_wrong_m"], result["largest_distance_m"]), (0, 0))

    def test_a_second_search_leaves_the_route_too(self):
        """Also when the first search found nothing to look at again."""
        self.assertEqual(
            when_it_left([{"time": 1, "event": "route flown"}, {"time": 5, "event": "searching again"}]), 5
        )
        self.assertEqual(
            when_it_left([{"time": 3, "event": "looking from above"}, {"time": 5, "event": "searching again"}]), 3
        )
        self.assertIsNone(when_it_left([{"time": 1, "event": "route flown"}, {"time": 2}]))

    def test_never_lower_than_agreed_before_it_is_home(self):
        self.assertEqual(measure_second_look(true_track(self.log(lower=6)), self.LEFT, end=(0, 0)), {"lowest_m": 6})

    def test_each_find_is_held_up_to_its_own_height(self):
        """It descends to 6 m twice. The heights should have been 6 and 8, so the second time it is 2 m too low."""
        track, middle = true_track(self.log(lower=6)), self.LEFT + 9
        for heights, under in (((6, 6), 0), ((6, 8), 2), ((8, 6), 2)):
            self.assertEqual(
                measure_second_look(track, self.LEFT, (0, 0), went_down=(self.LEFT + 6, middle), heights=heights)[
                    "under_m"
                ],
                under,
            )

    def test_the_room_over_the_trees_is_measured_to_those_that_it_flew_over(self):
        """It passes (10, 20) at 6 m. The first tree is right there, the taller one is 5 m away, and the drone was still
        at 10 m when it passed the last one."""
        trees = [(10, 20, 3.5, 2), (17, 20, 5.5, 2), (40, 20, 7, 2)]
        self.assertEqual(
            measure_second_look(true_track(self.log(lower=6)), self.LEFT, (0, 0), trees)["over_the_trees_m"], 2.5
        )

    FINDS = [{"time": 1, "north": n, "east": 0, "score": 0.7, "file": "a", "late_s": 0.1} for n in (10, 20, 30)]
    ANSWERS = [
        {"find": 1, "person": False, "north": 20, "east": 0, "time": 9, "file": "b", "score": 0.1, "late_s": 0},
        {"find": 0, "person": True, "north": 10.5, "east": 0.5, "time": 8, "file": "c", "score": 0.8, "late_s": 0},
    ]

    def test_only_a_clear_no_takes_a_find_away(self):
        finds, answers = self.FINDS, self.ANSWERS
        self.assertEqual(
            [(find["north"], find["time"], find["file"]) for find in answers_after(finds, answers)],
            [(10.5, 8, "c"), (30, 1, "a")],
        )

    def test_someone_who_walked_stays_where_the_search_saw_them_but_is_reported_later(self):
        answers = [answer | {"person": True, "walked": {"speed": 1.3}} for answer in self.ANSWERS]
        self.assertEqual(
            answers_after(self.FINDS, answers),
            [self.FINDS[0] | {"time": 8, "late_s": 0}, self.FINDS[1] | {"time": 9, "late_s": 0}, self.FINDS[2]],
        )

    def folder(self, answers):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "truth.json").write_text(json.dumps({"persons": [{"north": 20, "east": 1, "jacket": "red"}]}))
        (folder / "finds.jsonl").write_text("".join(json.dumps(find) + "\n" for find in self.FINDS))
        if answers is not None:
            (folder / "answers.jsonl").write_text("".join(json.dumps(answer) + "\n" for answer in answers))
        return folder

    def test_a_person_is_found_when_the_first_of_their_finds_is_confirmed(self):
        """There are two finds of the same person, and the second look answers the second of them first."""
        folder = self.folder(
            [
                {
                    "find": i,
                    "person": True,
                    "north": 20,
                    "east": 1,
                    "time": time,
                    "file": "c",
                    "score": 0.8,
                    "late_s": 0,
                }
                for i, time in ((1, 60), (0, 95))
            ]
        )
        (folder / "finds.jsonl").write_text(
            "".join(json.dumps(find | {"north": 20, "east": 1}) + "\n" for find in self.FINDS[:2])
        )
        found = before_and_after(folder, took_off=10)[1]
        self.assertEqual((found["found_after_s"], found["finds_of_each"]), ([50], [[0, 1]]))

    def test_a_person_who_is_taken_for_nobody_is_lost(self):
        look, after = before_and_after(self.folder(self.ANSWERS), took_off=0)
        self.assertEqual(
            (look["asked"], look["answers"], look["walked"], look["finds_before"]["found"], after["found"]),
            (3, 2, 0, 1, 0),
        )
        self.assertEqual((look["finds_before"]["false_alarms"], after["false_alarms"]), (2, 2))

    def test_a_tent_that_is_taken_for_a_person(self):
        folder = self.folder(None)
        truth = json.loads((folder / "truth.json").read_text())
        self.assertNotIn("taken", measure_finds(folder, took_off=0))
        # The find at 10 m is 2 m from the tent, and there is nothing at the one at 30 m.
        (folder / "truth.json").write_text(
            json.dumps(
                truth | {"left": [{"kind": "tent", "north": 10, "east": 2}, {"kind": "chair", "north": 60, "east": 0}]}
            )
        )
        found = measure_finds(folder, took_off=0)
        self.assertEqual(
            (found["taken"], found["at_nothing"], found["found"], found["false_alarms"]), (["tent"], 1, 1, 2)
        )
        # The second look moves a find a little, and it must still count as the tent.
        moved = [
            {"find": 0, "person": True, "north": 8.8, "east": -1, "time": 8, "file": "c", "score": 0.8, "late_s": 0}
        ]
        self.assertEqual(measure_finds(folder, 0, moved)["taken"], ["tent"])
        self.assertEqual(measure_finds(folder, 0, [moved[0] | {"person": False}])["taken"], [])

    def with_a_rucksack(self, answers):
        folder = self.folder(answers)
        truth = json.loads((folder / "truth.json").read_text())
        (folder / "truth.json").write_text(
            json.dumps(
                truth
                | {"left": [{"kind": "rucksack", "north": 40, "east": 1}, {"kind": "tent", "north": 50, "east": 0}]}
            )
        )
        (folder / "finds.jsonl").write_text(
            "".join(
                json.dumps(find) + "\n"
                for find in [self.FINDS[1], *(self.FINDS[0] | {"north": n, "kind": "bag"} for n in (40, 50, 60))]
            )
        )
        return folder

    def test_a_bag_is_no_false_alarm(self):
        """The search found the person, the rucksack, and two other things that it took for bags. The last of them got
        no second look."""

        def answer(find, person, bag, north):
            return {
                "find": find,
                "person": person,
                "bag": bag,
                "north": north,
                "east": 0,
                "time": 9,
                "file": "b",
                "score": 0.1,
                "late_s": 0,
            }

        folder = self.with_a_rucksack(
            [answer(0, True, False, 20), answer(1, False, True, 40.5), answer(2, False, False, 50)]
        )
        look, after = before_and_after(folder, took_off=0)
        self.assertEqual(
            (look["finds_before"]["false_alarms"], after["found"], after["false_alarms"], after["taken"]), (0, 1, 0, [])
        )
        self.assertEqual(look["bags"], {"lay": 1, "found": 1, "elsewhere": 1})

    def test_what_the_search_took_for_a_person_can_be_a_bag(self):
        folder = self.with_a_rucksack(
            [
                {
                    "find": 0,
                    "person": False,
                    "bag": True,
                    "north": 38,
                    "east": 1,
                    "time": 9,
                    "file": "b",
                    "score": 0.1,
                    "late_s": 0,
                }
            ]
        )
        (folder / "finds.jsonl").write_text(json.dumps(self.FINDS[1] | {"north": 38}) + "\n")
        look, after = before_and_after(folder, took_off=0)
        self.assertEqual(
            (look["finds_before"]["taken"], after["taken"], look["bags"]),
            (["rucksack"], [], {"lay": 1, "found": 1, "elsewhere": 0}),
        )

    def test_a_find_of_someone_who_walks_is_not_at_nothing(self):
        walks = {"north": 50, "east": 50, "walks": {"speed": 1.3, "radius": 15, "heading": np.pi / 2, "turn": 1}}
        find = {"north": 50, "east": 20, "file": "late"}
        self.assertEqual(
            what_lies_there([find], {"persons": [walks], "left": []}, {"late": np.pi * 15 / 1.3})["at_nothing"], 0
        )

    def test_two_finds_at_one_tent(self):
        folder = self.folder(None)
        truth = json.loads((folder / "truth.json").read_text())
        (folder / "truth.json").write_text(json.dumps(truth | {"left": [{"kind": "tent", "north": 31, "east": 0}]}))
        with (folder / "finds.jsonl").open("a") as finds:
            finds.write(json.dumps(self.FINDS[2] | {"north": 33}) + "\n")
        found = measure_finds(folder, took_off=0)
        self.assertEqual((found["taken"], found["at_nothing"], found["false_alarms"]), (["tent"], 1, 3))

    def test_a_second_look_that_never_came_is_no_good_flight(self):
        look, after = before_and_after(self.folder(None), took_off=0)
        self.assertEqual((look["asked"], look["answers"], after["found"]), (3, 0, 1))
        good = measure_flight(FakeLog(SQUARE), SQUARE, 10) | {"slowest_pace": 5.0, "own_late_s": 0.01}

        def wrong(**changes):
            return what_is_wrong(
                good | {"second_look": look | {"lower_m": 6} | changes}, times_real_time=5, altitude=10
            )

        self.assertEqual(wrong(), ["only 0 of 3 finds were seen again"])
        self.assertEqual(wrong(answers=3, lowest_m=5.9, under_m=0.1), [])
        self.assertEqual(wrong(answers=3, lowest_m=5.9, under_m=2.1), ["it came 2.1 m under the height it had chosen"])
        self.assertEqual(wrong(answers=3, lowest_m=5.9, over_the_trees_m=2.1), [])
        self.assertEqual(
            wrong(answers=3, lowest_m=5.9, over_the_trees_m=1.8), ["it came within 1.8 m of the top of a tree"]
        )


class TheSearch(unittest.TestCase):
    """The route over the field, flown at 4 m/s and 40 m with four pictures per second."""

    ROUTE = MISSIONS["search"][1]

    def search(self, route, height=40.0, planned=40.0):
        log = FakeLog(route, height)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            times = np.arange(0, log.data["vehicle_local_position_groundtruth"]["timestamp"][-1] / 1e6, 0.25)
            (folder / "frames.jsonl").write_text("".join(json.dumps({"time": float(time)}) + "\n" for time in times))
            with patch("vision.flights.measure.read_log", return_value=log):
                return measure_search(folder, self.ROUTE, planned)

    def test_the_whole_field(self):
        result = self.search(self.ROUTE)
        self.assertEqual(result["seen_share"], 1.0)
        self.assertAlmostEqual(result["seconds"], result["planned_seconds"], delta=0.02 * result["planned_seconds"])

    def test_cut_short_half_way(self):
        half = self.ROUTE[: len(self.ROUTE) // 2]
        result = self.search(half)
        self.assertTrue(0.3 < result["seen_share"] < 0.7, result["seen_share"])
        self.assertTrue(0 < result["seconds"] < result["planned_seconds"])

    def test_a_search_from_another_height(self):
        result = self.search(self.ROUTE, height=50.0, planned=50.0)
        self.assertEqual(result["seen_share"], 1.0)
        self.assertAlmostEqual(result["seconds"], result["planned_seconds"], delta=0.02 * result["planned_seconds"])

    def test_never_up_where_it_searches_from(self):
        self.assertEqual(self.search(self.ROUTE, height=10.0), {"seen_share": 0.0, "seconds": None})


if __name__ == "__main__":
    unittest.main()
