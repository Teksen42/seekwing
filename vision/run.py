"""One flight from start to end: starts the simulator, flies, stops everything, measures.

scripts/run --mission square --seed 1
scripts/run --world markers --seed 1
"""

import argparse
import contextlib
import json
import os
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

from figures import draw_route
from flight_log import lost_seconds, own_poses, read_log, time_in_air, true_poses, true_track
from geometry import Camera, pixel_to_place
from markers import find_markers, time_shift
from route import distance_to_route, nearest_to_corners
from worlds import CAMERA_ABOVE_FEET, FOV_DEG, HEIGHT, WIDTH, marker_world, middle_of, world

PX4 = Path.home() / "PX4-Autopilot/build/px4_sitl_default"
FLY = Path.home() / "drone-build/flight/fly"
RUNS = Path.home() / "drone-data/runs"

CAMERA_TOPIC = "/world/{}/model/search_drone/link/camera_link/sensor/camera/image"

SIDE, SPEED = 40, 4  # metres, metres per second
ALTITUDE = {"empty": 10, "markers": 40}
SQUARE = [(0, 0), (SIDE, 0), (SIDE, SIDE), (0, SIDE), (0, 0)]
ALLOWED = 2.0  # metres from the lines
FASTER = 5  # times real time, when nobody is watching
PATIENCE = 300  # seconds before a flight that does not end is stopped

# What PX4 writes in its log: the name, the shortest time between two lines in milliseconds, and
# which one if there are several. PX4's usual list is much longer, and at five times real time the
# disk could not always keep up with it.
LOG_TOPICS = """\
vehicle_local_position_groundtruth 20 0
vehicle_attitude_groundtruth 20 0
vehicle_global_position 20 0
vehicle_attitude 20 0
vehicle_local_position 100 0
trajectory_setpoint 100 0
sensor_gps 0 0
vehicle_land_detected 0 0
vehicle_status 0 0
mission_result 0 0
"""


@contextlib.contextmanager
def running(command, output, **options):
    """A program with a process group of its own, so that what it starts is stopped with it."""
    with open(output, "w") as file:
        process = subprocess.Popen(command, stdout=file, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, start_new_session=True, **options)
        try:
            yield process
        finally:
            for stop in (signal.SIGTERM, signal.SIGKILL):
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, stop)
                with contextlib.suppress(subprocess.TimeoutExpired):
                    process.wait(5)


def gazebo_environment():
    """PX4 writes the paths to its worlds and models in a shell file when it is built."""
    text = subprocess.run(["bash", "-c", f'. "{PX4}/rootfs/gz_env.sh" && env -0'],
                          check=True, capture_output=True, text=True).stdout
    environment = dict(line.split("=", 1) for line in text.split("\0") if "=" in line)
    # Gazebo's programs find each other by calling out on the network, and a firewall stops
    # that. This keeps it inside the computer.
    return environment | {"GZ_IP": "127.0.0.1"}


def fly(folder, world_name, altitude, seed, window, times_real_time):
    environment = gazebo_environment()
    world_file = folder / "world.sdf"
    latitude, longitude = middle_of(ElementTree.parse(world_file).getroot())
    # A folder of its own for each flight. PX4 remembers its settings there, and a setting
    # from an earlier flight must not follow along.
    px4_folder = folder / "px4"
    # PX4 reads its start scripts, and our list for the log, from "etc" in the folder it runs in.
    (px4_folder / "etc/logging").mkdir(parents=True)
    (px4_folder / "etc/logging/logger_topics.txt").write_text(LOG_TOPICS)
    for part in (PX4 / "etc").iterdir():
        (px4_folder / "etc" / part.name).symlink_to(part)
    server = ["gz", "sim", "--seed", str(seed), "-r", "-s", str(world_file)]
    recorder = [sys.executable, str(Path(__file__).with_name("recorder.py")), str(folder),
                CAMERA_TOPIC.format(world_name)]
    px4 = [str(PX4 / "bin/px4"), "-d", str(px4_folder / "etc")]
    # 4014 is PX4's setup for the x500 with a camera. The drone is already in the world.
    px4_environment = environment | {"PX4_SYS_AUTOSTART": "4014", "PX4_GZ_MODEL_NAME": "search_drone",
                                     "PX4_GZ_WORLD": world_name,
                                     "PX4_PARAM_SDLOG_PROFILE": "0",  # nothing but our own list
                                     # PX4 then waits longer, in its own time, for our program.
                                     "PX4_SIM_SPEED_FACTOR": str(times_real_time)}
    pilot = [str(FLY), repr(latitude), repr(longitude), str(SIDE), str(altitude), str(SPEED),
             str(folder / "flight.jsonl")]
    with contextlib.ExitStack() as everything:
        everything.enter_context(running(server, folder / "gazebo.txt", env=environment))
        if window:
            everything.enter_context(running(["gz", "sim", "-g"], folder / "window.txt", env=environment))
        everything.enter_context(running(recorder, folder / "recorder.txt", env=environment))
        everything.enter_context(running(px4, folder / "px4.txt", cwd=px4_folder, env=px4_environment))
        try:
            landed = subprocess.run(pilot, timeout=PATIENCE).returncode == 0
        except subprocess.TimeoutExpired:
            print(f"Stopped: not down again after {PATIENCE} seconds")
            landed = False
        if landed:
            time.sleep(2)  # PX4 closes its log just after the motors stop
    logs = sorted(px4_folder.glob("log/**/*.ulg"))
    if not logs:
        sys.exit(f"PX4 left no log. See {folder / 'px4.txt'}")
    logs[-1].rename(folder / "flight.ulg")


def measure(folder):
    """Everything here comes from PX4's log and not from the program that flew."""
    log = read_log(folder / "flight.ulg")
    up, down = time_in_air(log)
    if up is None:
        return {"landed": False, "flown": False}
    flight = true_track(log).between(up, down or np.inf)
    distance = distance_to_route(flight.north, flight.east, SQUARE)
    draw_route(folder / "route.png", flight, SQUARE)
    first, *_, last = read_lines(folder / "frames.jsonl")
    return {
        "landed": down is not None,
        "lost_from_log_s": lost_seconds(log),
        "seconds_in_air": round(float(flight.time[-1] - flight.time[0]), 1),
        "largest_distance_m": round(float(distance.max()), 2),
        "nearest_to_corners_m": [round(d, 2) for d in nearest_to_corners(flight.north, flight.east, SQUARE[1:])],
        "highest_m": round(float(flight.altitude.max()), 2),
        "times_real_time": round((last["time"] - first["time"]) / (last["wall"] - first["wall"]), 2),
    }


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def markers_in(path):
    return find_markers(Image.open(path))


def measure_markers(folder):
    """How far from each marker its pixel lands, with the true pose and with the drone's own."""
    log = read_log(folder / "flight.ulg")
    truth = json.loads((folder / "truth.json").read_text())["markers"]
    origin = middle_of(ElementTree.parse(folder / "world.sdf").getroot())
    camera = Camera(WIDTH, HEIGHT, FOV_DEG)
    track = true_track(log)
    sources = {"true": true_poses(log, CAMERA_ABOVE_FEET), "own": own_poses(log, origin, CAMERA_ABOVE_FEET)}
    speed_north, speed_east = (np.gradient(values, track.time) for values in (track.north, track.east))
    frames = [frame for frame in read_lines(folder / "frames.jsonl")
              if frame["time"] <= track.time[-1] and np.interp(frame["time"], track.time, track.altitude) >= 20]
    with ProcessPoolExecutor(6) as pool:
        found = list(pool.map(markers_in, [folder / frame["file"] for frame in frames], chunksize=8))
    seen = []
    for frame, pixels in zip(frames, found):
        moment = frame["time"]
        poses = {source: at.at(moment) for source, at in sources.items()}
        velocity = [np.interp(moment, track.time, speed) for speed in (speed_north, speed_east)]
        for name, pixel in pixels.items():
            errors = {source: np.subtract(pixel_to_place(camera, pose, *pixel), truth[name]).tolist()
                      for source, pose in poses.items()}
            seen.append({"time": moment, "marker": name, "pixel": pixel, "velocity": velocity} | errors)
    (folder / "markers.jsonl").write_text("".join(json.dumps(line) + "\n" for line in seen))

    result = {}
    for source in sources:
        result[source] = {}
        for name in truth:
            errors = [np.hypot(*line[source]) for line in seen if line["marker"] == name]
            result[source][name] = {"pictures": len(errors)} | ({} if not errors else {
                "median_m": round(float(np.median(errors)), 3), "largest_m": round(float(np.max(errors)), 3)})
    result["clock_shift_s"] = round(time_shift(np.array([line["true"] for line in seen]),
                                               np.array([line["velocity"] for line in seen])), 4)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mission", choices=["square"], default="square")
    parser.add_argument("--world", choices=["empty", "markers"], default="empty")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--window", "--vindue", action="store_true", help="show the flight")
    arguments = parser.parse_args()

    if subprocess.run(["pgrep", "-f", r"^(gz sim|\S*/px4) "], capture_output=True).returncode == 0:
        sys.exit("A simulator is already running. Stop it first.")
    # So that everything is stopped when this program is told to stop.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("Stopped"))

    folder = RUNS / f"{datetime.now():%Y-%m-%d_%H%M%S}-{arguments.world}-{arguments.mission}-{arguments.seed}"
    folder.mkdir(parents=True)
    altitude = ALTITUDE[arguments.world]
    config = {"mission": arguments.mission, "world": arguments.world, "seed": arguments.seed,
              "side_m": SIDE, "altitude_m": altitude, "speed_m_s": SPEED}
    (folder / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    times_real_time = 1 if arguments.window else FASTER
    if arguments.world == "markers":
        text, truth = marker_world(arguments.seed, times_real_time)
    else:
        text, truth = world("empty", "", times_real_time), {}
    (folder / "world.sdf").write_text(text)
    (folder / "truth.json").write_text(json.dumps(truth, indent=2) + "\n")

    fly(folder, arguments.world, altitude, arguments.seed, arguments.window, times_real_time)
    result = measure(folder)
    result["passed"] = bool(result["landed"] and not result["lost_from_log_s"] and result["largest_distance_m"] < ALLOWED
                            and max(result["nearest_to_corners_m"]) < ALLOWED)
    if arguments.world == "markers" and result["landed"]:
        result["markers"] = measure_markers(folder)
    (folder / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(folder)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
