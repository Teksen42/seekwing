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
        self.lock, self.queue = self.home / ".gpu-laas", self.home / ".gpu-venter"

    def start(self, *command):
        job = subprocess.Popen(
            ["bash", WITH_LOCK, *command], cwd=self.home, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            env=os.environ | {"HOME": str(self.home), "PATH": f"{self.home}/bin:{os.environ['PATH']}"},
        )  # fmt: skip
        self.addCleanup(job.communicate)  # closes the pipes
        self.addCleanup(job.kill)
        return job

    def instead_of(self, name, script):
        """Puts a script in front of a command that with-lock uses."""
        command = self.home / "bin" / name
        command.parent.mkdir(exist_ok=True)
        command.write_text(f"#!/bin/bash\n{script}\n")
        command.chmod(0o755)

    def wait_for(self, file):
        while not (self.home / file).exists():
            time.sleep(0.02)

    def test_the_lock_is_there_while_the_job_runs_and_gone_afterwards(self):
        words, _ = self.start("bash", "-c", "cat .gpu-laas; cat; exit 3").communicate("from outside")
        self.assertRegex(words, r"^drone \d+ \S+\nfrom outside$")
        self.assertFalse(self.lock.exists())

    def test_the_exit_code_is_that_of_the_job(self):
        self.assertEqual(self.start("bash", "-c", "exit 3").wait(), 3)

    def test_a_stop_reaches_what_the_job_has_started_and_the_lock_is_held_until_it_is_done(self):
        for stop in signal.SIGTERM, signal.SIGINT, signal.SIGHUP:
            with self.subTest(stop=stop):
                job = self.start("bash", "-c", f'bash -c "{CLEANS_UP}"; true')
                self.wait_for("started")
                job.send_signal(stop)
                self.assertEqual(job.wait(10), 143)
                self.assertTrue((self.home / "cleaned").exists())
                self.assertFalse(self.lock.exists())
                for name in "started", "cleaned":
                    (self.home / name).unlink()

    def test_only_one_of_two_jobs_takes_over_the_lock_of_a_dead_one(self):
        """The second job comes while the first is removing the old lock, and must not remove the new one."""
        dead = subprocess.Popen(["true"])
        dead.wait()
        self.lock.write_text(f"drone {dead.pid} 2026-12-31T12:00:00+01:00\n")
        self.instead_of("rm", 'touch removing; /bin/sleep 0.5; exec /bin/rm "$@"')
        self.instead_of("sleep", "exec /bin/sleep 0.05")
        first = self.start("bash", "-c", "echo started; cat")
        self.wait_for("removing")
        time.sleep(0.2)
        second = self.start("echo", "started")
        self.assertIn("started\n", iter(first.stdout.readline, ""))
        time.sleep(1)
        self.assertIsNone(second.poll())
        self.assertEqual(self.lock.read_text().split()[1], str(first.pid))

    def test_an_empty_lock_is_only_removed_when_it_is_old(self):
        """A job creates the file and then writes its line. If it is stopped in between, nobody else can remove it."""
        self.lock.touch()
        job = self.start("echo", "started")
        time.sleep(0.5)
        self.assertTrue(self.lock.exists())
        self.assertIsNone(job.poll())
        job.kill()
        self.lock.touch()
        os.utime(self.lock, (time.time() - 120,) * 2)
        self.assertEqual(self.start("echo", "started").wait(5), 0)

    def test_it_waits_for_a_job_that_runs_and_for_one_that_came_first(self):
        self.instead_of("sleep", "exec /bin/sleep 0.05")
        for file in self.lock, self.queue:
            with self.subTest(file=file.name):
                file.write_text(f"other {os.getpid()} 2026-12-31T12:00:00+01:00\n")
                job = self.start("echo", "started")
                self.assertRegex(job.stdout.readline(), "^The graphics card is used by .+ Waiting.$")
                time.sleep(0.3)
                self.assertIsNone(job.poll())
                self.assertTrue(file.read_text().startswith("other"))
                file.unlink()
                self.assertEqual(job.stdout.readline(), "started\n")
                self.assertEqual(job.wait(), 0)
                self.assertFalse(self.lock.exists() or self.queue.exists())


if __name__ == "__main__":
    unittest.main()
