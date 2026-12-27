import unittest

from evaluate import seeds_in, summary


class SeedsIn(unittest.TestCase):
    def test_single_seeds_and_rows_of_them(self):
        self.assertEqual(seeds_in("2,7,10-12"), [2, 7, 10, 11, 12])
        self.assertEqual(seeds_in("0-3"), [0, 1, 2, 3])


class Summary(unittest.TestCase):
    def test_a_failed_flight_counts_as_not_found(self):
        good = {"passed": True, "landed": True, "finds": {"persons": 1, "found": 1, "metres_wrong": [0.4], "false_alarms": 2, "jackets": ["red"], "found_after_s": [200.0]}}
        missed = {"passed": True, "landed": True, "finds": {"persons": 1, "found": 0, "metres_wrong": [None], "false_alarms": 0, "jackets": ["green"], "found_after_s": [None]}}
        crashed = {"passed": False, "landed": False}
        got = summary([good, good, missed, crashed])
        self.assertTrue(got["found"].startswith("2 of 4"))
        self.assertEqual((got["passed"], got["landed"], got["false_alarms"], got["most_false_alarms_in_a_flight"]), (3, 3, 4, 2))
        self.assertEqual(got["jackets_not_found"], ["?", "green"])
        self.assertEqual((got["median_metres_wrong"], got["median_seconds_to_find"]), (0.4, 200.0))


if __name__ == "__main__":
    unittest.main()
