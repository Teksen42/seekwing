"""Reading PX4's own log of a flight (.ulg)."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from pyulog import ULog

from vision.drone.geometry import Pose
from vision.drone.poses import attitude_at, camera_pose, to_metres


@dataclass(frozen=True)
class Track:
    """Where the drone was: simulated seconds, and metres from the origin of the world."""

    time: np.ndarray
    north: np.ndarray
    east: np.ndarray
    altitude: np.ndarray

    def between(self, start: float, end: float) -> "Track":
        keep = (self.time >= start) & (self.time <= end)
        return Track(self.time[keep], self.north[keep], self.east[keep], self.altitude[keep])


def read_log(path: Path) -> ULog:
    return ULog(str(path))


def true_track(log: ULog) -> Track:
    """The true position from the simulator, not the drone's own estimate."""
    data = log.get_dataset("vehicle_local_position_groundtruth").data
    return Track(data["timestamp"] / 1e6, data["x"], data["y"], -data["z"])


def lost_seconds(log: ULog) -> float:
    """The length of the gaps in the log. PX4 leaves them when the disk cannot keep up."""
    return sum(gap.duration for gap in log.dropouts) / 1000


def time_in_air(log: ULog) -> tuple[float | None, float | None]:
    """When the drone took off and when it was down again. Each is None if it never happened."""
    data = log.get_dataset("vehicle_land_detected").data
    return air_time(data["timestamp"] / 1e6, data["landed"].astype(bool))


def air_time(time: np.ndarray, landed: np.ndarray) -> tuple[float | None, float | None]:
    in_air = np.flatnonzero(~landed)
    if len(in_air) == 0:
        return None, None
    down_again = np.flatnonzero(landed[in_air[-1] :])
    return float(time[in_air[0]]), float(time[in_air[-1] + down_again[0]]) if len(down_again) else None


class PosesFromLog:
    """The pose of the camera at any moment of the flight. In PX4's log the position and the attitude have different
    times, and in flight.jsonl, which poses.Poses reads, they are in the same line."""

    def __init__(self, track: Track, attitude_time: np.ndarray, attitude: np.ndarray, above: float) -> None:
        self.track, self.attitude_time, self.attitude, self.above = track, attitude_time, attitude, above

    def at(self, moment: float) -> Pose:
        track = self.track
        place = [float(np.interp(moment, track.time, values)) for values in (track.north, track.east, track.altitude)]
        return camera_pose(place, attitude_at(moment, self.attitude_time, self.attitude), self.above)


def attitude_of(log: ULog, topic: str) -> tuple[np.ndarray, np.ndarray]:
    data = log.get_dataset(topic).data
    return data["timestamp"] / 1e6, np.stack([data[f"q[{i}]"] for i in range(4)], axis=1).astype(float)


def true_poses(log: ULog, above: float) -> PosesFromLog:
    return PosesFromLog(true_track(log), *attitude_of(log, "vehicle_attitude_groundtruth"), above)


def own_poses(log: ULog, origin: tuple[float, float], above: float) -> PosesFromLog:
    """The drone's own estimate, which PX4 calculates from the GPS and the other sensors.

    The altitude is relative to the take-off point, and the ground here is flat.
    """
    data = log.get_dataset("vehicle_global_position").data
    time = data["timestamp"] / 1e6
    north, east = to_metres(origin, data["lat"], data["lon"])
    up, _ = time_in_air(log)
    before = time < up
    altitude = data["alt"] - np.median(data["alt"][before])
    return PosesFromLog(Track(time, north, east, altitude), *attitude_of(log, "vehicle_attitude"), above)
