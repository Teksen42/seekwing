"""Where the camera was, and how it tilted, at the moment a picture was taken."""

import numpy as np

from geometry import Pose

EQUATOR, ECCENTRICITY_2 = 6378137.0, 0.00669437999014  # WGS84: metres, and eccentricity squared


def to_metres(origin, latitude, longitude):
    """North and east of the origin. The other way is to_global in flight/route.cpp."""
    w = 1 - ECCENTRICITY_2 * np.sin(np.radians(origin[0])) ** 2
    north = np.radians(latitude - origin[0]) * EQUATOR * (1 - ECCENTRICITY_2) / w ** 1.5
    east = np.radians(longitude - origin[1]) * EQUATOR / np.sqrt(w) * np.cos(np.radians(origin[0]))
    return north, east


def angles(q):
    """Roll, pitch and yaw in degrees from PX4's quaternion (w, x, y, z)."""
    w, x, y, z = q
    roll = np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    pitch = np.arcsin(np.clip(2 * (w * y - z * x), -1, 1))
    yaw = np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    return tuple(np.degrees([roll, pitch, yaw]))


def attitude_at(moment, time, q):
    """The attitude between two samples. They are so close that a straight line is good enough."""
    if len(time) == 1:
        return q[0]
    after = int(np.clip(np.searchsorted(time, moment), 1, len(time) - 1))
    first, second = q[after - 1], q[after]
    if first @ second < 0:  # q and -q are the same attitude, so take the short way
        second = -second
    share = (moment - time[after - 1]) / (time[after] - time[after - 1])
    mixed = first + share * (second - first)
    return mixed / np.linalg.norm(mixed)


def camera_pose(place, q, above=0.0):
    """Pose of a camera that sits this many metres above the place that is given for the drone."""
    north, east, altitude = place
    tilt = Pose(north, east, altitude, *angles(q))
    offset = tilt.rotation() @ [0, 0, -above]  # north, east, down
    return Pose(north + offset[0], east + offset[1], altitude - offset[2], tilt.roll, tilt.pitch, tilt.yaw)
