"""Serves the ground station and the run folders at http://localhost:8130.

    scripts/ground

It only reads the runs, and only listens on this computer. Once a second the page asks for the new lines of a file, by
sending the number of bytes it already has.
"""

import argparse
import io
import json
import re
import sys
import time
from collections.abc import Iterable
from functools import lru_cache
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import numpy as np
from PIL import Image

from vision.drone.finder import CAMERA, SMALLER, Poses
from vision.drone.finding import Grid
from vision.drone.geometry import Place, Pose, place_to_pixel
from vision.flights.measure import read_lines
from vision.flights.missions import MISSIONS
from vision.flights.see_through import of_a_find, without_leaves

RUNS = Path.home() / "drone-data/runs"
SITE = Path.home() / "drone-build/ground"
PORT = 8130
STILL_FLYING = 20  # seconds. A run counts as flying if something was written this recently.
CLOSED = 330  # seconds without changes before a run counts as finished. run.py waits up to 300 s for the finder.

WRITTEN = ("config.json", "flight.jsonl", "frames.jsonl", "finds.jsonl", "answers.jsonl", "seen.jsonl")
RUN = r"/api/runs/([\w-]+)"
FILE = re.compile(
    RUN + r"/files/((?:result|truth)\.json|(?:flight|frames|finds|answers|seen)\.jsonl|frames/\d{6}\.jpg)"
)
ONE_RUN = re.compile(RUN)
FIND = re.compile(RUN + r"/finds/(\d+)/(one|all|clear)\.png")
NUMBER = re.compile(r"[0-9]{1,12}")
AROUND = 4.0  # metres to each side of a find in the two small pictures
CELL = 0.03


def lines_from(path: Path, start: int) -> bytes:
    """The complete lines of a file after its first start bytes. The last line may be only half written, and is then
    left out."""
    if not path.exists():
        return b""
    with open(path, "rb") as file:
        file.seek(start)
        text = file.read()
    return text[: text.rfind(b"\n") + 1]


def describe(folder: Path, now: float) -> dict[str, Any] | None:
    """The summary of a run that the page needs before it reads the long files."""
    config, result = folder / "config.json", folder / "result.json"
    if not config.exists():
        return None
    config = json.loads(config.read_text())
    quiet = now - max(path.stat().st_mtime for path in (folder / name for name in WRITTEN) if path.exists())
    return {
        "name": folder.name,
        "world": config["world"],
        "mission": config["mission"],
        "seed": config["seed"],
        "density": config.get("density", 0),
        "persons": config.get("persons", 1),
        "who": config.get("who", "lying"),
        "problem": config.get("problem", "none"),
        "detector": config.get("detector", "rx"),
        "model": config.get("model"),
        "altitude": config["altitude_m"],
        "started": folder.name[:17],
        "route": [list(map(float, place)) for place in MISSIONS[config["mission"]][1]],
        "flying": not result.exists() and quiet < STILL_FLYING,
        "closed": result.exists() or quiet > CLOSED,
        "passed": json.loads(result.read_text())["passed"] if result.exists() else None,
    }


def on_the_ground(pictures: Iterable[np.ndarray], poses: list[Pose], grid: Grid) -> np.ndarray:
    """The mean colour of each place on the ground, north up, over the pictures that show it."""
    total, times = np.zeros((*grid.shape, 3)), np.zeros(grid.shape)
    for picture, pose in zip(pictures, poses):
        u, v = place_to_pixel(CAMERA, pose, *grid.places())
        inside = (u >= 0) & (u < CAMERA.width) & (v >= 0) & (v < CAMERA.height)
        total[inside] += picture[v[inside].astype(int), u[inside].astype(int)]
        times += inside
    return (total / np.maximum(times, 1)[..., None])[::-1].round().astype(np.uint8)


def png(picture: np.ndarray) -> bytes:
    out = io.BytesIO()
    Image.fromarray(picture).save(out, "PNG")
    return out.getvalue()


def place_of(folder: Path, number: int, find: dict[str, Any]) -> Place:
    """The place of a find according to the second look, which is more accurate than the search, if it had one."""
    answers = read_lines(folder / "answers.jsonl") if (folder / "answers.jsonl").exists() else []
    best = next((answer for answer in answers if answer["find"] == number), find)
    return best["north"], best["east"]


def picture_of_find(folder: Path, number: int, which: str) -> bytes | None:
    """A PNG of a find. "one" is the picture with the place closest to its middle, "clear" is the place without leaves,
    from the pictures of the second look, and otherwise it is the mean of all the pictures. None if there are none."""
    find = json.loads((folder / "finds.jsonl").read_text().splitlines()[number])
    poses = Poses.of_flight(folder)
    frames = [json.loads(line) for line in lines_from(folder / "frames.jsonl", 0).splitlines()]
    if which == "clear":
        laid = of_a_find(folder, poses, frames, *place_of(folder, number, find))
        return png(np.clip(without_leaves(laid), 0, 255).astype(np.uint8)) if len(laid) else None
    chosen = []
    for frame in frames:
        pose = poses.at(frame["time"])
        u, v = place_to_pixel(CAMERA, pose, find["north"], find["east"])
        if pose.altitude > 5 and 0 <= u < CAMERA.width and 0 <= v < CAMERA.height and (folder / frame["file"]).exists():
            chosen.append((float(np.hypot(u - CAMERA.width / 2, v - CAMERA.height / 2)), frame["file"], pose))
    if not chosen:
        return None
    if which == "one":
        chosen = [min(chosen, key=lambda one: one[0])]
    pictures = (np.asarray(Image.open(folder / file).reduce(SMALLER)) for _, file, _ in chosen)
    grid = Grid((find["north"] - AROUND, find["north"] + AROUND), (find["east"] - AROUND, find["east"] + AROUND), CELL)
    return png(on_the_ground(pictures, [pose for *_, pose in chosen], grid))


# Only for finished runs, because during a flight there may be more pictures of the place later.
finished_picture_of_find = lru_cache(maxsize=64)(picture_of_find)


class Handler(SimpleHTTPRequestHandler):
    runs = RUNS

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        if not url.path.startswith("/api/"):
            return super().do_GET()
        if url.path == "/api/runs":
            folders = sorted(self.runs.iterdir(), reverse=True) if self.runs.exists() else []
            runs = (describe(folder, time.time()) for folder in folders)
            return self.answer(json.dumps([run for run in runs if run]).encode(), "application/json")
        if match := FILE.fullmatch(url.path):
            path = self.runs / match[1] / match[2]
            if path.suffix == ".jsonl":
                start = parse_qs(url.query).get("from", ["0"])[0]
                return self.answer(
                    lines_from(path, int(start)) if NUMBER.fullmatch(start) else None, "application/x-ndjson"
                )
            jpg = path.suffix == ".jpg"
            return self.answer(
                path.read_bytes() if path.exists() else None, "image/jpeg" if jpg else "application/json", keep=jpg
            )
        if match := FIND.fullmatch(url.path):
            folder = self.runs / match[1]
            known = len(lines_from(folder / "finds.jsonl", 0).splitlines())
            finished = (folder / "result.json").exists()
            draw = finished_picture_of_find if finished else picture_of_find
            return self.answer(
                draw(folder, int(match[2]), match[3]) if int(match[2]) < known else None, "image/png", keep=finished
            )
        if match := ONE_RUN.fullmatch(url.path):
            folder = self.runs / match[1]
            run = describe(folder, time.time()) if folder.is_dir() else None
            return self.answer(run and json.dumps(run).encode(), "application/json")  # type: ignore[arg-type]
        self.answer(None, "")

    def answer(self, content: bytes | None, kind: str, keep: bool = False) -> None:
        """Sends the response. None as content gives a 404. keep lets the browser cache what never changes."""
        self.send_response(404 if content is None else 200)
        self.send_header("Content-Type", kind or "text/plain")
        self.send_header("Content-Length", str(len(content or b"")))
        self.send_header("Cache-Control", "max-age=3600" if keep else "no-store")
        self.end_headers()
        self.wfile.write(content or b"")

    def log_message(self, *_: object) -> None:
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--runs", type=Path, default=RUNS)
    arguments = parser.parse_args()
    if not (SITE / "index.html").exists():
        sys.exit("The page is not built yet. Run scripts/ground, which does it.")
    Handler.runs = arguments.runs
    server = ThreadingHTTPServer(("127.0.0.1", arguments.port), lambda *a: Handler(*a, directory=SITE))
    print(f"http://localhost:{arguments.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
