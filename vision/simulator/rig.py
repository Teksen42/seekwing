"""Takes pictures from given poses without flying: the camera is moved to each pose in turn.

Gazebo runs inside this process and takes one step for each picture. A forest takes seconds instead of the minutes of a
flight, and the true pose of the camera is known exactly.
"""

import os
import threading
import time
from collections.abc import Iterator
from pathlib import Path

# Must be set before Gazebo is loaded. This keeps its traffic on this computer, and separate from any flight.
os.environ.setdefault("GZ_IP", "127.0.0.1")
os.environ.setdefault("GZ_PARTITION", f"rig-{os.getpid()}")

import numpy as np
from gz.math7 import Pose3d
from gz.msgs10.image_pb2 import Image as ImageMessage
from gz.sim8 import EntityComponentManager, Model, TestFixture, UpdateInfo, World, world_entity
from gz.transport13 import Node

from vision.drone.geometry import Pose
from vision.simulator.grain import Grain
from vision.simulator.worlds import CAMERA

STEP = 0.25  # seconds between pictures, as on the drone. The world must be made with the same step.
WARM_UP = 4  # steps between Gazebo's first pictures and the first one that is used
PATIENCE = 30  # seconds to wait for a picture

# A camera without a drone. It needs its own list of systems, because PX4's is only loaded for flights.
RIG = f"""
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>
    <model name="rig">
      <pose>0 0 40 0 0 0</pose>
      <link name="link">
        <gravity>false</gravity>
        <pose>0 0 0 0 1.5707963 0</pose>{CAMERA}
      </link>
    </model>"""


def take_pictures(
    world_file: Path,
    poses: list[Pose],
    at_a_time: int = 40,
    seed: int | None = 0,
    moved: dict[str, list[Pose]] | None = None,
) -> Iterator[np.ndarray]:
    """Yields one picture (height x width x 3) for each pose. The world must have RIG in place of the drone.

    at_a_time: Gazebo pauses after this many pictures until they are used, because a thousand would fill the memory.
    seed: for the camera noise. None gives pictures without noise.
    moved: a list of poses for each other model that moves, by its name.
    """
    pictures, arrived = {}, threading.Condition()  # the pictures by the step they were taken in
    start = np.inf  # the step of the first pose
    now = 0  # the last step that was taken

    def on_image(message: ImageMessage) -> None:
        step = round((message.header.stamp.sec + message.header.stamp.nsec / 1e9) / STEP)
        pixels = np.frombuffer(message.data, np.uint8).reshape(message.height, message.width, 3).copy()
        with arrived:
            pictures[step] = pixels
            arrived.notify()

    def wait_for(step: int) -> np.ndarray:
        with arrived:
            if not arrived.wait_for(lambda: step in pictures, PATIENCE):
                raise RuntimeError(f"The picture of step {step} never came")
            return pictures.pop(step)

    node = Node()
    node.subscribe(ImageMessage, f"/world/{world_file.stem}/model/rig/link/link/sensor/camera/image", on_image)
    fixture = TestFixture(str(world_file))

    def before_step(info: UpdateInfo, components: EntityComponentManager) -> None:
        nonlocal now
        now = round(info.sim_time.total_seconds() / STEP)
        all_models = World(world_entity(components))
        for name, places in {"rig": poses, **(moved or {})}.items():
            pose = places[int(np.clip(now - start, 0, len(places) - 1))]
            # Gazebo has x east, y north and z up, and yaw goes the opposite way to a compass.
            Model(all_models.model_by_name(components, name)).set_world_pose_cmd(
                components,
                Pose3d(
                    pose.east,
                    pose.north,
                    pose.altitude,
                    np.radians(pose.roll),
                    -np.radians(pose.pitch),
                    np.radians(90 - pose.yaw),
                ),
            )

    fixture.on_pre_update(before_step)
    fixture.finalize()
    server = fixture.server()
    # Gazebo renders nothing until it has discovered a subscriber, which takes a while on a busy computer.
    begun = time.monotonic()
    while not pictures:
        server.run(True, 1, False)
        with arrived:
            arrived.wait_for(lambda: pictures, 0.1)
        if time.monotonic() - begun > PATIENCE:
            raise RuntimeError("Gazebo sends no pictures")
    # Counted from the last step, because the last picture may be several steps old.
    start = now + WARM_UP
    server.run(True, WARM_UP - 1, False)
    wait_for(start - 1)
    grain = None if seed is None else Grain(seed)
    for first in range(0, len(poses), at_a_time):
        number = min(at_a_time, len(poses) - first)
        server.run(True, number, False)
        for i in range(first, first + number):
            picture = wait_for(start + i)
            yield grain.on(picture) if grain else picture
