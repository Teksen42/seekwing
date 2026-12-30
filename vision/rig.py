"""Pictures from places we choose, without flying: the camera is set in each place in turn.

Gazebo runs inside this program and takes one step for each picture. A forest takes seconds
instead of the minutes of a flight, and we know exactly where the camera was.
"""

import os
import threading
import time

# Before Gazebo is loaded: keep it inside the computer, and apart from any flight that is going on.
os.environ.setdefault("GZ_IP", "127.0.0.1")
os.environ.setdefault("GZ_PARTITION", f"rig-{os.getpid()}")

import numpy as np
from gz.math7 import Pose3d
from gz.msgs10.image_pb2 import Image as ImageMessage
from gz.sim8 import Model, TestFixture, World, world_entity
from gz.transport13 import Node

from grain import Grain
from worlds import CAMERA

STEP = 0.25  # seconds between pictures, as on the drone, and also what "step" must be in the world
WARM_UP = 4  # steps after Gazebo has begun to send pictures, before the first that counts
PATIENCE = 30  # seconds to wait for a picture

# The camera hangs in the air by itself. Without a drone PX4's list of systems is not used either.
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


def take_pictures(world_file, poses, at_a_time=40, seed=0, moved={}):
    """Gives one picture (height x width x 3) for each pose. The world must hold RIG for a drone.

    Gazebo stops after every at_a_time pictures until they are used, because a thousand of them
    would fill the memory. seed is for the noise in the camera, and None is a camera without noise.
    moved has a list of poses for each other model that moves too.
    """
    pictures, arrived = {}, threading.Condition()  # by the step they were taken in
    start = np.inf  # the step of the first pose
    now = 0  # the last step that was taken

    def on_image(message):
        step = round((message.header.stamp.sec + message.header.stamp.nsec / 1e9) / STEP)
        pixels = np.frombuffer(message.data, np.uint8).reshape(message.height, message.width, 3).copy()
        with arrived:
            pictures[step] = pixels
            arrived.notify()

    def wait_for(step):
        with arrived:
            if not arrived.wait_for(lambda: step in pictures, PATIENCE):
                raise RuntimeError(f"The picture of step {step} never came")
            return pictures.pop(step)

    node = Node()
    node.subscribe(ImageMessage, f"/world/{world_file.stem}/model/rig/link/link/sensor/camera/image", on_image)
    fixture = TestFixture(str(world_file))

    def before_step(info, components):
        nonlocal now
        now = round(info.sim_time.total_seconds() / STEP)
        all_models = World(world_entity(components))
        for name, places in {"rig": poses, **moved}.items():
            pose = places[int(np.clip(now - start, 0, len(places) - 1))]
            # Gazebo: x east, y north, z up, and turns the other way than a compass.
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
    # Gazebo draws nothing before it knows that somebody listens. On a busy computer that takes a while.
    begun = time.monotonic()
    while not pictures:
        server.run(True, 1, False)
        with arrived:
            arrived.wait_for(lambda: pictures, 0.1)
        if time.monotonic() - begun > PATIENCE:
            raise RuntimeError("Gazebo sends no pictures")
    # From the last step and not from the last picture, which may be from a while ago.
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
