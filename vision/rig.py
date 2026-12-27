"""Pictures from places we choose, without flying: the camera is set in each place in turn.

Gazebo runs inside this program and takes one step for each picture. A forest takes seconds
instead of the minutes of a flight, and we know exactly where the camera was.
"""

import os
import threading

# Before Gazebo is loaded: keep it inside the computer, and apart from any flight that is going on.
os.environ.setdefault("GZ_IP", "127.0.0.1")
os.environ.setdefault("GZ_PARTITION", f"rig-{os.getpid()}")

import numpy as np
from gz.math7 import Pose3d, Rand
from gz.msgs10.image_pb2 import Image as ImageMessage
from gz.sim8 import Model, TestFixture, World, world_entity
from gz.transport13 import Node

from worlds import CAMERA

STEP = 0.25  # seconds between pictures, as on the drone, and also what "step" must be in the world
WARM_UP = 4  # steps before the first picture that counts
PATIENCE = 30  # seconds to wait for the last picture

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


def take_pictures(world_file, poses, at_a_time=40, seed=0):
    """Gives one picture (height x width x 3) for each pose. The world must hold RIG for a drone.

    Gazebo stops after every at_a_time pictures until they are used, because a thousand of them
    would fill the memory. seed is for the noise in the camera.
    """
    Rand.seed(seed)
    pictures, arrived = {}, threading.Condition()

    def on_image(message):
        number = round((message.header.stamp.sec + message.header.stamp.nsec / 1e9) / STEP) - WARM_UP
        pixels = np.frombuffer(message.data, np.uint8).reshape(message.height, message.width, 3).copy()
        with arrived:
            pictures[number] = pixels
            arrived.notify()

    node = Node()
    node.subscribe(ImageMessage, f"/world/{world_file.stem}/model/rig/link/link/sensor/camera/image", on_image)
    fixture = TestFixture(str(world_file))

    def before_step(info, components):
        number = round(info.sim_time.total_seconds() / STEP) - WARM_UP
        pose = poses[int(np.clip(number, 0, len(poses) - 1))]
        # Gazebo: x east, y north, z up, and turns the other way than a compass.
        rig = Model(World(world_entity(components)).model_by_name(components, "rig"))
        rig.set_world_pose_cmd(components, Pose3d(
            pose.east, pose.north, pose.altitude,
            np.radians(pose.roll), -np.radians(pose.pitch), np.radians(90 - pose.yaw)))

    fixture.on_pre_update(before_step)
    fixture.finalize()
    server = fixture.server()
    server.run(True, WARM_UP + 1, False)
    for first in range(0, len(poses), at_a_time):
        wanted = range(first, min(first + at_a_time, len(poses)))
        server.run(True, len(wanted), False)
        for number in wanted:
            with arrived:
                if not arrived.wait_for(lambda: number in pictures, PATIENCE):
                    raise RuntimeError(f"Picture {number} of {len(poses)} never came")
                picture = pictures.pop(number)
            yield picture
