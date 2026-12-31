"""Saves one picture from the drone's camera and prints how fast the simulator runs.

python3 -m vision.simulator.one_frame out.png
"""

import sys
import time

from gz.msgs10.image_pb2 import Image as ImageMessage
from gz.transport13 import Node
from PIL import Image

SECONDS = 10


def main(path: str) -> None:
    node = Node()
    topics = [t for t in node.topic_list() if t.endswith("/camera/image")]
    if len(topics) != 1:
        sys.exit(f"Expected one camera, found {topics}")

    frames = []  # (simulated time, wall-clock time)
    last: list[ImageMessage] = []

    def on_image(message: ImageMessage) -> None:
        stamp = message.header.stamp
        frames.append((stamp.sec + stamp.nsec / 1e9, time.monotonic()))
        last[:] = [message]

    if not node.subscribe(ImageMessage, topics[0], on_image):
        sys.exit(f"Could not subscribe to {topics[0]}")
    time.sleep(SECONDS)
    if len(frames) < 2:
        sys.exit(f"Got {len(frames)} pictures in {SECONDS} seconds")

    message = last[0]
    picture = Image.frombytes("RGB", (message.width, message.height), message.data)
    picture.save(path)
    simulated = frames[-1][0] - frames[0][0]
    real = frames[-1][1] - frames[0][1]
    print(
        f"{path}: {message.width} x {message.height}, darkest and brightest value {picture.convert('L').getextrema()}"
    )
    print(f"{len(frames)} pictures. The simulator runs at {simulated / real:.2f} times real time.")


if __name__ == "__main__":
    main(sys.argv[1])
