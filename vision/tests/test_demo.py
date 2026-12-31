import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from vision.flights.demo import EVERY, export


class Demo(unittest.TestCase):
    """A flight as plain files, so that a web server that only hands out files can show it."""

    def flight(self, folder):
        (folder / "frames").mkdir(parents=True)
        for i in range(10):
            Image.fromarray(np.full((960, 1280, 3), 20 * i, np.uint8)).save(folder / f"frames/{i:06d}.jpg")
        config = {"world": "forest", "mission": "search", "seed": 7, "altitude_m": 40}
        lines = {
            "flight": [{"time": t / 4, "event": "x"} for t in range(10)],
            "frames": [{"time": t / 4, "file": f"frames/{t:06d}.jpg"} for t in range(10)],
            "seen": [{"time": t / 4, "file": f"frames/{t:06d}.jpg", "boxes": []} for t in range(10)],
            "finds": [{"time": 2, "north": 1, "east": 2, "file": "frames/000005.jpg"}],
            "answers": [],
        }
        (folder / "config.json").write_text(json.dumps(config))
        (folder / "result.json").write_text(json.dumps({"passed": True}))
        (folder / "truth.json").write_text(json.dumps({"persons": [{"north": 1, "east": 2}], "trees": [1] * 9}))
        for name, some in lines.items():
            (folder / f"{name}.jsonl").write_text("".join(json.dumps(line) + "\n" for line in some))

    def test_a_flight_becomes_files_with_fewer_and_smaller_pictures(self):
        with tempfile.TemporaryDirectory() as place:
            run, out = Path(place) / "2026-12-31_120000-forest-search-7", Path(place) / "demo"
            self.flight(run)
            export(run, out, pictures_of_finds=lambda *_: b"png")
            (listed,) = json.loads((out / "api/runs.json").read_text())
            self.assertEqual((listed["name"], listed["closed"], listed["passed"]), (run.name, True, True))
            here = out / "api/runs" / run.name
            self.assertEqual(json.loads((here / "run.json").read_text()), listed)

            def files_in(name):
                return [json.loads(line)["file"] for line in (here / f"files/{name}.jsonl").read_text().splitlines()]

            # One picture a second, and the one that the find is from.
            kept = [f"frames/{i:06d}.jpg" for i in range(10) if i % EVERY == 0 or i == 5]
            self.assertEqual(files_in("frames"), kept)
            self.assertEqual(files_in("seen"), kept)
            self.assertEqual(sorted(f"frames/{path.name}" for path in (here / "files/frames").iterdir()), kept)
            with Image.open(here / "files" / kept[0]) as picture:
                self.assertEqual(picture.size, (640, 480))
            self.assertEqual(len((here / "files/flight.jsonl").read_text().splitlines()), 10)
            self.assertEqual(
                json.loads((here / "files/truth.json").read_text()), {"persons": [{"north": 1, "east": 2}]}
            )
            self.assertEqual((here / "finds/0/clear.png").read_bytes(), b"png")
