"""Where the flights are kept, and files that one program writes while another one reads them."""

import json
from pathlib import Path
from typing import Any

RUNS = Path.home() / "drone-data/runs"  # one folder for each flight


class Lines:
    """The new lines of a file that another program is still writing."""

    def __init__(self, path: Path) -> None:
        self.path, self.read_to = path, 0

    def new(self) -> list[Any]:
        if not self.path.exists():
            return []
        with open(self.path, "rb") as file:
            file.seek(self.read_to)
            text = file.read()
        text = text[: text.rfind(b"\n") + 1]  # the last line may be half written
        self.read_to += len(text)
        return [json.loads(line) for line in text.splitlines()]


def write_at_once(path: Path, text: str) -> None:
    """Writes a temporary file and renames it, because `fly` and the ground station read a file as soon as it exists."""
    half_done = path.with_suffix(".new")
    half_done.write_text(text)
    half_done.rename(path)
