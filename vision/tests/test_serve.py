import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

from vision.drone.finder import CAMERA
from vision.drone.finding import Grid
from vision.drone.geometry import Pose, pixel_to_place
from vision.flights.serve import Handler, describe, lines_from, on_the_ground

CONFIG = {"world": "field", "mission": "search", "seed": 3, "altitude_m": 40}


class LinesFrom(unittest.TestCase):
    def test_only_whole_new_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "finds.jsonl"
            self.assertEqual(lines_from(path, 0), b"")
            path.write_bytes(b'{"a": 1}\n{"a": 2}\n{"a"')
            self.assertEqual(lines_from(path, 0), b'{"a": 1}\n{"a": 2}\n')
            self.assertEqual(lines_from(path, 9), b'{"a": 2}\n')
            self.assertEqual(lines_from(path, 18), b"")


class OverHttp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.run_folder = Path(folder.name) / "runs/2026-12-27_010203-field-search-3"
        self.run_folder.mkdir(parents=True)
        (self.run_folder / "config.json").write_text(json.dumps(CONFIG))
        (self.run_folder / "finds.jsonl").write_text('{"north": 1}\n')
        (Path(folder.name) / "secret.json").write_text("{}")
        Handler.runs = Path(folder.name) / "runs"
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f"http://127.0.0.1:{server.server_port}/api/runs"

    def get(self, path):
        try:
            with urllib.request.urlopen(self.address + path) as answer:
                return answer.status, answer.read()
        except urllib.error.HTTPError as error:
            return error.code, b""

    def test_the_list_and_a_file(self):
        (run,) = json.loads(self.get("")[1])
        self.assertEqual((run["seed"], run["flying"], run["passed"], run["route"][1]), (3, True, None, [0, 2]))
        self.assertEqual(self.get(f"/{run['name']}/files/finds.jsonl?from=0"), (200, b'{"north": 1}\n'))
        self.assertEqual(self.get(f"/{run['name']}/files/finds.jsonl?from=13"), (200, b""))
        self.assertEqual(self.get(f"/{run['name']}/files/frames/000001.jpg")[0], 404)
        self.assertEqual(self.get(f"/{run['name']}/finds/7/one.png")[0], 404)

    def test_nothing_else_can_be_read(self):
        for path in (
            "/../secret.json",
            "/..%2f..%2fsecret.json",
            "/2026-12-27_010203-field-search-3/files/config.json",
            "/2026-12-27_010203-field-search-3/files/../../secret.json",
        ):
            self.assertEqual(self.get(path)[0], 404, path)

    def test_nobody_has_written_for_a_while(self):
        """The finder may still be busy for a while after the landing, so the run is not closed at once."""
        written = (self.run_folder / "finds.jsonl").stat().st_mtime
        got = [describe(self.run_folder, written + seconds) for seconds in (5, 60, 400)]
        self.assertEqual(
            [(run["flying"], run["closed"]) for run in got], [(True, False), (False, False), (False, True)]
        )
        (self.run_folder / "result.json").write_text('{"passed": true}')
        run = describe(self.run_folder, written + 5)
        self.assertEqual((run["flying"], run["closed"]), (False, True))

    def test_strange_questions(self):
        name = self.run_folder.name
        for start in ("%C2%B2", "9" * 30, "-1", ""):
            self.assertIn(self.get(f"/{name}/files/finds.jsonl?from={start}")[0], (200, 404), start)
        Handler.runs = self.run_folder / "nothing here"
        self.assertEqual(self.get(""), (200, b"[]"))

    def test_the_picture_of_a_find_grows_while_the_drone_flies(self):
        """The first picture is black. The second is white, and arrives later."""

        def add(number, light):
            (self.run_folder / "frames").mkdir(exist_ok=True)
            Image.new("RGB", (1280, 960), (light,) * 3).save(self.run_folder / f"frames/00000{number}.jpg")
            with open(self.run_folder / "frames.jsonl", "a") as file:
                file.write(json.dumps({"time": number, "file": f"frames/00000{number}.jpg"}) + "\n")

        (self.run_folder / "flight.jsonl").write_text(
            "".join(
                json.dumps({"time": t, "north": 0, "east": 0, "altitude": 40, "q": [1, 0, 0, 0]}) + "\n" for t in (0, 9)
            )
        )
        (self.run_folder / "finds.jsonl").write_text(json.dumps({"north": 1, "east": 1}) + "\n")
        add(1, 0)
        address = f"/{self.run_folder.name}/finds/0/all.png"
        first = self.get(address)[1]
        add(2, 255)
        second = self.get(address)[1]
        self.assertEqual([int(np.asarray(Image.open(io.BytesIO(png))).max()) for png in (first, second)], [0, 128])
        # Most of the pictures of an old flight are deleted to save space.
        (self.run_folder / "frames/000001.jpg").unlink()
        self.assertEqual(int(np.asarray(Image.open(io.BytesIO(self.get(address)[1]))).max()), 255)
        (self.run_folder / "frames/000002.jpg").unlink()
        self.assertEqual([self.get(address.replace("all", which))[0] for which in ("one", "all", "clear")], [404] * 3)

    def test_the_picture_without_leaves_is_from_the_second_look_and_where_that_put_the_find(self):
        """There is no such picture from 40 m. From 25 m the ground is grey, and in one of three pictures a green leaf
        covers everything."""
        (self.run_folder / "frames").mkdir()
        (self.run_folder / "flight.jsonl").write_text(
            "".join(
                json.dumps({"time": t, "north": 0, "east": 0, "altitude": 40 if t < 5 else 25, "q": [1, 0, 0, 0]})
                + "\n"
                for t in range(10)
            )
        )
        (self.run_folder / "finds.jsonl").write_text(json.dumps({"north": 60, "east": 1}) + "\n")
        (self.run_folder / "answers.jsonl").write_text(
            json.dumps({"find": 0, "person": True, "north": 1, "east": 1}) + "\n"
        )
        address = f"/{self.run_folder.name}/finds/0/clear.png"
        with open(self.run_folder / "frames.jsonl", "a") as file:
            for time, colour in ((2, (90, 90, 90)), (6, (90, 90, 90)), (7, (20, 200, 20)), (8, (90, 90, 90))):
                Image.new("RGB", (1280, 960), colour).save(self.run_folder / f"frames/00000{time}.jpg")
                file.write(json.dumps({"time": time, "file": f"frames/00000{time}.jpg"}) + "\n")
                file.flush()
                if time == 2:
                    self.assertEqual(self.get(address)[0], 404)
        status, picture = self.get(address)
        self.assertEqual(status, 200)
        np.testing.assert_allclose(np.asarray(Image.open(io.BytesIO(picture))).mean(axis=(0, 1)), (90, 90, 90), atol=8)


class OnTheGround(unittest.TestCase):
    def test_a_red_place_in_the_north_east(self):
        """It is in the same corner from both poses, and north is up."""
        u, v = np.meshgrid(np.arange(CAMERA.width) + 0.5, np.arange(CAMERA.height) + 0.5)
        poses, pictures = [Pose(8, 2, 40), Pose(12, -1, 40, yaw=30)], []
        for pose in poses:
            north, east = pixel_to_place(CAMERA, pose, u, v)
            picture = np.full((*u.shape, 3), 100.0)
            picture[(north > 11) & (east > 1)] = (200, 0, 0)
            pictures.append(picture)
        seen = on_the_ground(pictures, poses, Grid((8, 14), (-2, 4), 0.1))
        np.testing.assert_array_equal(seen[5, 55], (200, 0, 0))
        np.testing.assert_array_equal(seen[5, 5], (100, 100, 100))
        np.testing.assert_array_equal(seen[55, 55], (100, 100, 100))


if __name__ == "__main__":
    unittest.main()
