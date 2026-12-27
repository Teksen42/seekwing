"""Saves every picture from the drone's camera with the simulator's time.

python3 vision/recorder.py <run folder> <camera topic>
"""

import json
import signal
import sys
import threading
import time
from pathlib import Path

from gz.msgs10.image_pb2 import Image as ImageMessage
from gz.transport13 import Node
from PIL import Image


def main(folder, topic):
    folder = Path(folder)
    (folder / "frames").mkdir()
    done = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: done.set())

    with open(folder / "frames.jsonl", "w") as index:
        number = 0

        def on_image(message):
            nonlocal number
            stamp = message.header.stamp
            name = f"frames/{number:06d}.jpg"
            picture = Image.frombytes("RGB", (message.width, message.height), message.data)
            # Without subsampling, because the methods look at small spots of colour.
            picture.save(folder / name, quality=95, subsampling=0)
            index.write(json.dumps({"time": stamp.sec + stamp.nsec / 1e9, "file": name,
                                    "wall": round(time.monotonic(), 3)}) + "\n")
            index.flush()
            number += 1

        node = Node()
        if not node.subscribe(ImageMessage, topic, on_image):
            sys.exit(f"Could not subscribe to {topic}")
        done.wait()
        node.unsubscribe(topic)


if __name__ == "__main__":
    main(*sys.argv[1:])
