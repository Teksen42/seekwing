import unittest

from vision.experiments.compare_simulator import what_is_there

THINGS = [
    {"kind": "bush", "north": 0, "east": 0},
    {"kind": "stone", "north": 2, "east": 0},
    {"kind": "log", "north": -5, "east": 0},
]


class WhatIsThere(unittest.TestCase):
    def test_the_nearest_thing_that_reaches_this_far(self):
        self.assertEqual(what_is_there(THINGS, 1, 0), "bush")
        self.assertEqual(what_is_there(THINGS, 1.6, 0), "stone")
        self.assertEqual(what_is_there(THINGS, -2.6, 0), "log")  # a log is up to 5 m long
        self.assertEqual(what_is_there(THINGS, 0, 3), "")


if __name__ == "__main__":
    unittest.main()
