"""The lock on the graphics card, scripts/with-lock, with a home folder of its own so that a real job is not disturbed."""

import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

WITH_LOCK = Path(__file__).parents[2] / "scripts" / "with-lock"

# Stands in for a flight started by another program: it writes a file when it has cleaned up after itself.
CLEANS_UP = "trap 'sleep 0.3; touch cleaned; exit' TERM; touch started; for _ in {1..200}; do sleep 0.05; done"


class WithLock(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def start(self, *command):
        return subprocess.Popen(
            ["bash", WITH_LOCK, *command], cwd=self.home, env=os.environ | {"HOME": str(self.home)}, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        )  # fmt: skip

    def test_the_lock_is_there_while_the_job_runs_and_gone_afterwards(self):
        words, _ = self.start("bash", "-c", "cat .gpu-laas; cat; exit 3").communicate("from outside")
        self.assertRegex(words, r"^drone \d+ \S+\nfrom outside$")
        self.assertFalse((self.home / ".gpu-laas").exists())

    def test_the_exit_code_is_that_of_the_job(self):
        self.assertEqual(self.start("bash", "-c", "exit 3").wait(), 3)

    def test_a_stop_reaches_what_the_job_has_started_and_the_lock_is_held_until_it_is_done(self):
        for stop in signal.SIGTERM, signal.SIGINT, signal.SIGHUP:
            with self.subTest(stop=stop):
                job = self.start("bash", "-c", f'bash -c "{CLEANS_UP}"; true')
                while not (self.home / "started").exists():
                    time.sleep(0.02)
                job.send_signal(stop)
                self.assertEqual(job.wait(10), 143)
                self.assertTrue((self.home / "cleaned").exists())
                self.assertFalse((self.home / ".gpu-laas").exists())
                job.communicate()
                for name in "started", "cleaned":
                    (self.home / name).unlink()


if __name__ == "__main__":
    unittest.main()
