import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from vision.flights.run import wait_for_finder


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


if __name__ == "__main__":
    unittest.main()
