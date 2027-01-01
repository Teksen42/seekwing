import contextlib
import io
import sys
import unittest
from unittest import mock

from vision.experiments import clearer, closer, compare_simulator, real_pictures, sides, sweep, try_walkers
from vision.flights import chance


class MissingOptions(unittest.TestCase):
    def test_the_program_says_what_is_missing(self):
        """Some options are only needed for some of the things a program can do, so argparse cannot require them."""
        for program, words, missing in (
            (compare_simulator, "--densities 300 --seeds 7-7", "--out"),
            (closer, "", "--like"),
            (closer, "--like some.jsonl --density 300 --altitudes 25", "--out"),
            (sweep, "", "--seeds"),
            (sweep, "--seeds 100-119", "--out"),
            (try_walkers, "take walking --out some", "--seeds"),
            (try_walkers, "take walking --seeds 100-129", "--out"),
            (try_walkers, "again some", "--out"),
            (sides, "", "--read"),
            (sides, "some", "--out"),
            (sides, "--out some.jsonl", "folder"),
            (clearer, "look some", "--out"),
            (real_pictures, "", "--out"),
            (chance, "", "--read"),
            (chance, "--read some.jsonl", "--fit"),
        ):
            with (
                self.subTest(program=program.__name__, words=words),
                mock.patch.object(sys, "argv", ["program", *words.split()]),
                contextlib.redirect_stderr(io.StringIO()) as said,
            ):
                with self.assertRaises(SystemExit) as stopped:
                    program.main()
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn(missing, said.getvalue().split("error:")[1])


if __name__ == "__main__":
    unittest.main()
