"""Generates worlds for the simulator from a seed. Places are metres north and east of the origin.

markers() and field() return what stands in a world, and the ground truth. world() adds the sun, the ground and a
camera. Gazebo calls east x and north y.
"""

import os
from pathlib import Path
from typing import cast
from xml.etree.ElementTree import Element

import numpy as np
from PIL import Image

from vision.simulator.ground import GROUND_TILE, KINDS, make_ground
from vision.simulator.markers import COLOURS
from vision.simulator.things import Truth, bench, bush, log, person, scatter, stone

TEXTURES = Path.home() / "drone-data/textures"
GROUNDS = 5  # different pictures of each kind of ground. The seed chooses one of them.

FIELD = 200  # metres north and east from the start
ON_THE_FIELD = ((stone, 60), (log, 12), (bush, 25), (bench, 4))

# The camera of the search drone. geometry.Camera needs the same numbers.
WIDTH, HEIGHT, FOV_DEG, PICTURES_PER_SECOND = 1280, 960, 50, 4
# PX4 and Gazebo give the position of the drone's feet. Its body is 0.24 m above them, and the camera hangs 0.05 m under
# the body, so that no part of the drone is in the picture.
CAMERA_ABOVE_FEET = 0.19

# Without Gazebo's own camera noise. grain.py says why.
CAMERA = f"""
        <sensor name="camera" type="camera">
          <update_rate>{PICTURES_PER_SECOND}</update_rate>
          <always_on>1</always_on>
          <camera>
            <horizontal_fov>{np.radians(FOV_DEG):.6f}</horizontal_fov>
            <image><width>{WIDTH}</width><height>{HEIGHT}</height></image>
            <clip><near>0.1</near><far>300</far></clip>
          </camera>
        </sensor>"""

# PX4's x500 with a different camera, which looks straight down with the top of the picture towards the nose. PX4's own
# camera is too wide (docs/decision-log.md number 8).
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


def world(
    name: str,
    models: str = "",
    times_real_time: float = 1,
    step: float = 0.004,
    eye: str = DRONE,
    light: float = 1,
    wind: tuple[float, float] = (0, 0),
    sun_to: tuple[float, float, float] = (0.3, 0.5, -0.8),
) -> str:
    """A complete world file with these models in it. The origin has the coordinates that PX4 uses in its own worlds.

    step: the time step of the simulation in seconds.
    eye: the model that carries the camera, either the drone or RIG in rig.py.
    light: the brightness, as a share of a clear day.
    wind: metres per second towards north and east.
    sun_to: the direction the sunlight travels in: east, north and up.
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
      <direction>{sun_to[0]:g} {sun_to[1]:g} {sun_to[2]:g}</direction>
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


def model(name: str, visuals: str) -> str:
    return f"""
    <model name="{name}">
      <static>true</static>
      <link name="link">{visuals}
      </link>
    </model>"""


def texture(kind: str, seed: int) -> Path:
    return TEXTURES / f"{kind.replace(' ', '-')}-{seed % GROUNDS}.png"


def save_ground(picture: np.ndarray, path: Path) -> None:
    """Writes a temporary file and renames it. Several processes may need the same picture at the same time, so each has
    a name of its own for the unfinished one."""
    half_done = path.with_suffix(f".{os.getpid()}.new")
    Image.fromarray(picture).save(half_done, "PNG")
    half_done.rename(path)


def draw_textures(seed: int) -> None:
    """Makes the ground pictures that the worlds of this seed refer to. They are made once and kept."""
    TEXTURES.mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        path = texture(kind, seed)
        if not path.exists():
            save_ground(make_ground(kind, seed % GROUNDS), path)


def ground_tiles(kind: str, seed: int, start: float, end: float) -> str:
    """The ground from start to end, both north and east, covered with copies of one picture."""
    picture = texture(kind, seed)
    middles = np.arange(start + GROUND_TILE / 2, end, GROUND_TILE)
    visuals = "".join(
        f"""
        <visual name="{number}">
          <pose>{east:g} {north:g} 0.005 0 0 0</pose>
          <geometry><plane><normal>0 0 1</normal><size>{GROUND_TILE:g} {GROUND_TILE:g}</size></plane></geometry>
          <material>
            <diffuse>1 1 1 1</diffuse>
            <pbr><metal><albedo_map>{picture}</albedo_map><metalness>0</metalness><roughness>1</roughness></metal></pbr>
          </material>
        </visual>"""
        for number, (north, east) in enumerate((n, e) for n in middles for e in middles)
    )
    return model(kind.replace(" ", "_"), visuals)


def field(seed: int, jacket: str | None = None) -> tuple[str, Truth]:
    """An open field of grass with one person, and things that could be mistaken for one.

    The grass continues for 20 m outside the field, because the camera sees that far.
    """
    rng = np.random.default_rng(seed)
    north, east = (round(float(value), 2) for value in rng.uniform(5, FIELD - 5, 2))
    body, jacket = person(rng, north, east, jacket)
    things = "".join(
        make(rng, *place, f"{make.__name__}_{i}")
        for make, number in ON_THE_FIELD
        for i, place in enumerate(scatter(rng, number, (0, FIELD), (0, FIELD), [(north, east, 3)]))
    )
    models = ground_tiles("grass", seed, -20, FIELD + 20) + model("things", things) + model("person", body)
    return models, {"persons": [{"north": north, "east": east, "jacket": jacket}]}


def middle_of(root: Element) -> tuple[float, float]:
    """Latitude and longitude of the point (0, 0) in a world."""
    place = cast(Element, root.find("world/spherical_coordinates"))
    return float(place.findtext("latitude_deg")), float(place.findtext("longitude_deg"))  # type: ignore[arg-type]


def markers(seed: int) -> tuple[str, Truth]:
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
