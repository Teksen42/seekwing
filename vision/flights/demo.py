"""Saves a flight as plain files, so that the ground station can show it from a web server that only hands out files.

    python3 -m vision.flights.demo ~/drone-data/runs/<flight> ~/drone-data/demo
    (cd ground && npm run build -- --mode demo --outDir ~/drone-data/demo --emptyOutDir false --base ./)

The addresses are those of serve.py, with .json after the two that are also the name of a folder. One picture a second is
kept, in half size, because a whole flight fills some gigabytes.
"""

import argparse
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PIL import Image

from vision.flights.measure import read_lines
from vision.flights.serve import describe, picture_of_find

EVERY = 4  # the camera takes four pictures a second
SMALLER = 2
QUALITY = 60


def write_lines(path: Path, lines: list[Any]) -> None:
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))


def export(run: Path, out: Path, pictures_of_finds: Callable[[Path, int, str], bytes | None] = picture_of_find) -> None:
    about = describe(run, time.time())
    here = out / "api/runs" / run.name
    (here / "files/frames").mkdir(parents=True)
    (out / "api/runs.json").write_text(json.dumps([about]))
    (here / "run.json").write_text(json.dumps(about))
    frames, finds = read_lines(run / "frames.jsonl"), read_lines(run / "finds.jsonl")
    kept = {frame["file"] for frame in frames[::EVERY]} | {find["file"] for find in finds}
    for name in ("flight", "finds", "answers"):
        write_lines(here / f"files/{name}.jsonl", read_lines(run / f"{name}.jsonl"))
    write_lines(here / "files/frames.jsonl", [frame for frame in frames if frame["file"] in kept])
    write_lines(here / "files/seen.jsonl", [seen for seen in read_lines(run / "seen.jsonl") if seen["file"] in kept])
    persons = json.loads((run / "truth.json").read_text())["persons"]
    (here / "files/truth.json").write_text(json.dumps({"persons": persons}))
    for file in kept:
        Image.open(run / file).reduce(SMALLER).save(here / "files" / file, quality=QUALITY)
    for number in range(len(finds)):
        folder = here / f"finds/{number}"
        folder.mkdir(parents=True)
        for which in ("one", "all", "clear"):
            if picture := pictures_of_finds(run, number, which):
                (folder / f"{which}.png").write_bytes(picture)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("out", type=Path)
    arguments = parser.parse_args()
    export(arguments.run, arguments.out)


if __name__ == "__main__":
    main()
