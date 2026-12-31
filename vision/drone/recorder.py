"""Saves every picture from the drone's camera with the simulator's time.

python3 -m vision.drone.recorder <run folder> <camera topic> <seed for the noise>
"""

import json
import signal
import sys
import threading
import time
from pathlib import Path

import numpy as np
from gz.msgs10.image_pb2 import Image as ImageMessage
from gz.transport13 import Node
from PIL import Image

from vision.simulator.grain import Grain


def main(folder: str | Path, topic: str, seed: str) -> None:
    folder, grain = Path(folder), Grain(int(seed))
    (folder / "frames").mkdir()
    done = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: done.set())

    with open(folder / "frames.jsonl", "w") as index:
        number = 0

        def on_image(message: ImageMessage) -> None:
            nonlocal number
            stamp = message.header.stamp
            name = f"frames/{number:06d}.jpg"
            pixels = np.frombuffer(message.data, np.uint8).reshape(message.height, message.width, 3)
            # No chroma subsampling, because the methods look for small spots of colour.
            Image.fromarray(grain.on(pixels)).save(folder / name, quality=95, subsampling=0)
            index.write(
                json.dumps({"time": stamp.sec + stamp.nsec / 1e9, "file": name, "wall": round(time.monotonic(), 3)})
                + "\n"
            )
            index.flush()
            number += 1

        node = Node()
        if not node.subscribe(ImageMessage, topic, on_image):
            sys.exit(f"Could not subscribe to {topic}")
        done.wait()
        node.unsubscribe(topic)


if __name__ == "__main__":
    main(*sys.argv[1:])
