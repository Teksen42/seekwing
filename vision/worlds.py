"""Worlds for the simulator, written from a seed. Metres north and east from the middle.

markers() and field() give what stands in a world, and the right answers. world() puts the sun,
the ground and a camera around it. Gazebo calls east x and north y.
"""

from pathlib import Path

import numpy as np
from PIL import Image

from ground import KINDS, TILE, make_ground
from markers import COLOURS
from things import bench, bush, log, person, scatter, stone

TEXTURES = Path.home() / "drone-data/textures"
GROUNDS = 5  # different pictures of each kind of ground. The seed chooses one of them.

FIELD = 200  # metres north and east from the start
ON_THE_FIELD = ((stone, 60), (log, 12), (bush, 25), (bench, 4))

# The camera of the search drone. geometry.Camera needs the same numbers.
WIDTH, HEIGHT, FOV_DEG, PICTURES_PER_SECOND = 1280, 960, 50, 4
# PX4 and Gazebo give the place of the drone's feet. Its body is 0.24 m above them, and the camera
# hangs 0.05 m under the body, so that no part of the drone is in the picture.
CAMERA_ABOVE_FEET = 0.19

GRAIN = 0.012  # standard deviation of the noise, where 1 is white. 3 of 255, as in the drawn forest.
CAMERA = f"""
        <sensor name="camera" type="camera">
          <update_rate>{PICTURES_PER_SECOND}</update_rate>
          <always_on>1</always_on>
          <camera>
            <horizontal_fov>{np.radians(FOV_DEG):.6f}</horizontal_fov>
            <image><width>{WIDTH}</width><height>{HEIGHT}</height></image>
            <clip><near>0.1</near><far>300</far></clip>
            <noise><type>gaussian</type><mean>0</mean><stddev>{GRAIN}</stddev></noise>
          </camera>
        </sensor>"""

# PX4's x500 with our own camera, which looks straight down with the top of the picture
# towards the nose. PX4's own camera is too wide: see decision 8.
DRONE = f"""
    <model name="search_drone">
      <pose>0 0 0 0 0 0</pose>
      <include merge="true"><uri>model://x500</uri></include>
      <link name="camera_link">
        <pose>0 0 {CAMERA_ABOVE_FEET} 0 1.5707963 0</pose>
        <inertial>
          <mass>0.05</mass>
          <inertia><ixx>4e-5</ixx><iyy>4e-5</iyy><izz>4e-5</izz></inertia>
        </inertial>{CAMERA}
      </link>
      <joint name="camera_joint" type="fixed"><parent>base_link</parent><child>camera_link</child></joint>
    </model>"""


def world(name, models="", times_real_time=1, step=0.004, eye=DRONE, light=1, wind=(0, 0)):
    """The parts that every world has. The middle is the place PX4 uses in its own worlds.

    eye is what carries the camera: the drone, or the RIG in rig.py. step is in seconds. light is
    how much of a clear day there is, and wind is where the air moves to: metres per second north and east.
    """
    sky, sun = (f"{part * light:.4g}" for part in (0.4, 0.9))
    return f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{name}">
    <physics type="ode">
      <max_step_size>{step}</max_step_size>
      <real_time_factor>{times_real_time}</real_time_factor>
    </physics>
    <gravity>0 0 -9.8</gravity>
    <magnetic_field>6e-06 2.3e-05 -4.2e-05</magnetic_field>
    <atmosphere type="adiabatic"/>
    <wind><linear_velocity>{wind[1]:g} {wind[0]:g} 0</linear_velocity></wind>
    <spherical_coordinates>
      <surface_model>EARTH_WGS84</surface_model>
      <world_frame_orientation>ENU</world_frame_orientation>
      <latitude_deg>47.397971057728974</latitude_deg>
      <longitude_deg>8.546163739800146</longitude_deg>
      <elevation>0</elevation>
    </spherical_coordinates>
    <scene>
      <ambient>{sky} {sky} {sky} 1</ambient>
      <background>0.7 0.7 0.7 1</background>
      <shadows>true</shadows>
    </scene>
    <light name="sun" type="directional">
      <cast_shadows>true</cast_shadows>
      <direction>0.3 0.5 -0.8</direction>
      <diffuse>{sun} {sun} {sun} 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
    </light>
    <model name="ground">
      <static>true</static>
      <link name="link">
        <collision name="collision">
          <geometry><plane><normal>0 0 1</normal><size>1 1</size></plane></geometry>
        </collision>
        <visual name="visual">
          <geometry><plane><normal>0 0 1</normal><size>600 600</size></plane></geometry>
          <material><ambient>0.3 0.35 0.2 1</ambient><diffuse>0.3 0.35 0.2 1</diffuse></material>
        </visual>
      </link>
    </model>{models}{eye}
  </world>
</sdf>
"""


def model(name, visuals):
    return f"""
    <model name="{name}">
      <static>true</static>
      <link name="link">{visuals}
      </link>
    </model>"""


def texture(kind, seed):
    return TEXTURES / f"{kind.replace(' ', '-')}-{seed % GROUNDS}.png"


def draw_textures(seed):
    """The pictures that the worlds of this seed point to. They are drawn once and kept."""
    TEXTURES.mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        path = texture(kind, seed)
        if not path.exists():
            Image.fromarray(make_ground(kind, seed % GROUNDS)).save(path)


def ground_tiles(kind, seed, start, end):
    """The ground from start to end, both north and east, laid with the same picture again and again."""
    picture = texture(kind, seed)
    middles = np.arange(start + TILE / 2, end, TILE)
    visuals = "".join(f"""
        <visual name="{number}">
          <pose>{east:g} {north:g} 0.005 0 0 0</pose>
          <geometry><plane><normal>0 0 1</normal><size>{TILE:g} {TILE:g}</size></plane></geometry>
          <material>
            <diffuse>1 1 1 1</diffuse>
            <pbr><metal><albedo_map>{picture}</albedo_map><metalness>0</metalness><roughness>1</roughness></metal></pbr>
          </material>
        </visual>""" for number, (north, east) in enumerate((n, e) for n in middles for e in middles))
    return model(kind.replace(" ", "_"), visuals)


def field(seed, jacket=None):
    """An open field of grass with one person, and things that could be mistaken for one.

    The grass goes on for 20 m around it, because the camera sees that far.
    """
    rng = np.random.default_rng(seed)
    north, east = (round(float(value), 2) for value in rng.uniform(5, FIELD - 5, 2))
    body, jacket = person(rng, north, east, jacket)
    things = "".join(make(rng, *place, f"{make.__name__}_{i}")
                     for make, number in ON_THE_FIELD
                     for i, place in enumerate(scatter(rng, number, (0, FIELD), (0, FIELD), [(north, east, 3)])))
    models = ground_tiles("grass", seed, -20, FIELD + 20) + model("things", things) + model("person", body)
    return models, {"persons": [{"north": north, "east": east, "jacket": jacket}]}


def middle_of(root):
    """Latitude and longitude of the point (0, 0) in a world."""
    place = root.find("world/spherical_coordinates")
    return float(place.findtext("latitude_deg")), float(place.findtext("longitude_deg"))


def markers(seed):
    """Four coloured squares of 1 x 1 m, one near each corner of the square the drone flies."""
    rng = np.random.default_rng(seed)
    places, models = {}, ""
    for (name, colour), corner in zip(COLOURS.items(), [(5, 5), (35, 5), (35, 35), (5, 35)]):
        north, east = (round(float(c + shift), 2) for c, shift in zip(corner, rng.uniform(-8, 8, 2)))
        places[name] = (north, east)
        rgba = " ".join(str(value / 255) for value in colour) + " 1"
        models += f"""
    <model name="{name}">
      <static>true</static>
      <pose>{east} {north} 0.01 0 0 0</pose>
      <link name="link"><visual name="visual">
        <geometry><box><size>1 1 0.02</size></box></geometry>
        <material><ambient>{rgba}</ambient><diffuse>{rgba}</diffuse></material>
      </visual></link>
    </model>"""
    return models, {"markers": places}
