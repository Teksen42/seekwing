import contextlib
import io
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from vision.flights.run import FLY, read_the_command_line, wait_for_finder, words_for_the_pilot
from vision.simulator.worlds import world


class TheFinderIsReady(unittest.TestCase):
    """The drone must not take off before the program that looks at the pictures is running."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_it_goes_on_as_soon_as_the_file_is_there(self):
        (self.folder / "finds.jsonl").touch()
        wait_for_finder(SimpleNamespace(poll=lambda: None), self.folder, patience=5)

    def test_a_finder_that_hangs_stops_the_flight_before_it_begins(self):
        with self.assertRaisesRegex(SystemExit, "finder"):
            wait_for_finder(SimpleNamespace(poll=lambda: None), self.folder, patience=0.3)

    def test_a_finder_that_has_stopped_is_not_waited_for(self):
        before = time.monotonic()
        with self.assertRaisesRegex(SystemExit, "finder"):
            wait_for_finder(SimpleNamespace(poll=lambda: 1), self.folder, patience=30)
        self.assertLess(time.monotonic() - before, 5)


class WordsForThePilot(unittest.TestCase):
    """`fly` knows each word only by its place (main and read_route in flight/main.cpp), so the order must be right."""

    def words(self, mission, lower_m, number=0, twice=False):
        config = {"mission": mission, "altitude_m": 40, "lower_m": lower_m, "search_twice": twice}
        config["times_real_time"] = 5
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "world.sdf").write_text(world("forest"))
            (program, *words), patience = words_for_the_pilot(Path(folder), config, number)
        self.assertEqual(program, str(FLY))
        return [word.replace(folder, "RUN") for word in words], patience

    def test_a_search_without_a_second_look(self):
        """PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG search WIDTH LENGTH SPACING"""
        words, _ = self.words("search", None)
        self.assertEqual(
            words,
            ["14540", "47.397971057728974", "8.546163739800146", "40", "4", "RUN/flight.jsonl"]
            + ["search", "200", "200", "28"],
        )

    def test_a_search_with_a_second_look(self):
        """The same, and then FINDS HEIGHTS SIDE, and ANSWERED FINDS_2 if the drone may search twice."""
        once, short = self.words("search", 25, number=1)
        words, long = self.words("search", 25, number=1, twice=True)
        self.assertEqual(
            words,
            ["14541", "47.397971057728974", "8.546163739800146", "40", "4", "RUN/flight.jsonl"]
            + ["search", "200", "200", "28"]
            + ["RUN/again.txt", "RUN/heights.txt", "12", "RUN/answered.txt", "RUN/again-2.txt"],
        )
        self.assertEqual(once, words[:13])
        self.assertLess(short, long)

    def test_the_square(self):
        """160 m at 4 m/s and five times real time is 8 s. It may take twice that, and two minutes to start."""
        words, patience = self.words("square", None)
        self.assertEqual(words[5:], ["RUN/flight.jsonl", "square", "40"])
        self.assertEqual(patience, 136)


class TheCommandLine(unittest.TestCase):
    def read(self, words):
        with mock.patch.object(sys, "argv", ["run.py", "--seed", "1", *words.split()]):
            return read_the_command_line()

    def test_what_does_not_go_together_is_refused(self):
        forest = "--world forest --mission search"
        for words, why in (
            ("--world forest", "--mission search is for"),
            ("--world markers --mission search", "--mission search is for"),
            (f"{forest} --who walking --persons 2", "only one person can walk"),
            (f"{forest} --beside", "--beside is for --left"),
            (f"{forest} --left --beside --persons 0", "--beside is for --left"),
            (f"{forest} --look-again", "--look-again is for"),
            ("--world markers --detector trained --look-again", "--look-again is for"),
            (f"{forest} --search-twice", "--search-twice is for --look-again"),
        ):
            with self.subTest(words), contextlib.redirect_stderr(io.StringIO()) as said:
                with self.assertRaises(SystemExit) as stopped:
                    self.read(words)
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn(why, said.getvalue())

    def test_what_goes_together_is_not(self):
        self.assertEqual(self.read("--world markers").mission, "square")
        words = "--world forest --mission search --who walking --left --beside --detector trained --look-again"
        self.assertTrue(self.read(words).look_again)


if __name__ == "__main__":
    unittest.main()
