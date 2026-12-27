"""Worlds for the simulator, written from a seed. Metres north and east from the middle.

Gazebo calls east x and north y.
"""

import numpy as np

from markers import COLOURS

# The camera of the search drone. geometry.Camera needs the same numbers.
WIDTH, HEIGHT, FOV_DEG, PICTURES_PER_SECOND = 1280, 960, 50, 4
# PX4 and Gazebo give the place of the drone's feet. Its body is 0.24 m above them, and the camera
# hangs 0.05 m under the body, so that no part of the drone is in the picture.
CAMERA_ABOVE_FEET = 0.19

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
        </inertial>
        <sensor name="camera" type="camera">
          <update_rate>{PICTURES_PER_SECOND}</update_rate>
          <always_on>1</always_on>
          <camera>
            <horizontal_fov>{np.radians(FOV_DEG):.6f}</horizontal_fov>
            <image><width>{WIDTH}</width><height>{HEIGHT}</height></image>
            <clip><near>0.1</near><far>300</far></clip>
          </camera>
        </sensor>
      </link>
      <joint name="camera_joint" type="fixed"><parent>base_link</parent><child>camera_link</child></joint>
    </model>"""


def world(name, models, times_real_time):
    """The parts that every world has. The middle is the place PX4 uses in its own worlds."""
    return f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{name}">
    <physics type="ode">
      <max_step_size>0.004</max_step_size>
      <real_time_factor>{times_real_time}</real_time_factor>
    </physics>
    <gravity>0 0 -9.8</gravity>
    <magnetic_field>6e-06 2.3e-05 -4.2e-05</magnetic_field>
    <atmosphere type="adiabatic"/>
    <spherical_coordinates>
      <surface_model>EARTH_WGS84</surface_model>
      <world_frame_orientation>ENU</world_frame_orientation>
      <latitude_deg>47.397971057728974</latitude_deg>
      <longitude_deg>8.546163739800146</longitude_deg>
      <elevation>0</elevation>
    </spherical_coordinates>
    <scene>
      <ambient>0.4 0.4 0.4 1</ambient>
      <background>0.7 0.7 0.7 1</background>
      <shadows>true</shadows>
    </scene>
    <light name="sun" type="directional">
      <cast_shadows>true</cast_shadows>
      <direction>0.3 0.5 -0.8</direction>
      <diffuse>0.9 0.9 0.9 1</diffuse>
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
    </model>{models}{DRONE}
  </world>
</sdf>
"""


def middle_of(root):
    """Latitude and longitude of the point (0, 0) in a world."""
    place = root.find("world/spherical_coordinates")
    return float(place.findtext("latitude_deg")), float(place.findtext("longitude_deg"))


def marker_world(seed, times_real_time):
    """Four coloured squares of 1 x 1 m, one near each corner of the square the drone flies."""
    rng = np.random.default_rng(seed)
    markers, models = {}, ""
    for (name, colour), corner in zip(COLOURS.items(), [(5, 5), (35, 5), (35, 35), (5, 35)]):
        north, east = (round(float(c + shift), 2) for c, shift in zip(corner, rng.uniform(-8, 8, 2)))
        markers[name] = (north, east)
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
    return world("markers", models, times_real_time), {"markers": markers}
