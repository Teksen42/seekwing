"""Runs one flight: starts the simulator, flies, stops everything and measures the result.

scripts/run --mission square --seed 1
scripts/run --world markers --seed 1
scripts/run --world field --mission search --seed 1
scripts/run --world forest --density 300 --mission search --seed 1 --problem wind
"""

import argparse
import contextlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

from vision import PROJECT
from vision.drone.finder import BAG, MODEL, TRAINED, WEAKER, Config
from vision.drone.second_look import (
    AGAIN,
    AGAINST,
    ANSWERED,
    AROUND,
    FROM,
    HIGH,
    LOWER,
    SURE,
    SURE_BAG,
    SURE_BAG_HIGH,
    SURE_HIGH,
)
from vision.files import RUNS, Lines, write_at_once
from vision.flights.measure import PROGRAM_ENDED, SIMULATOR_STOPPED, measure, read_lines
from vision.flights.missions import ALTITUDE, MISSIONS, PROBLEMS, SPACING, SPEED
from vision.flights.tracks import path_length, tracks_between
from vision.simulator.forest import SEARCH, Maker, forest
from vision.simulator.things import Truth, chair, person, rucksack, sacks, sitting, standing, tent, walk_around, walking
from vision.simulator.worlds import FIELD, draw_textures, field, markers, middle_of, world

PX4 = Path.home() / "PX4-Autopilot/build/px4_sitl_default"
FLY = Path.home() / "drone-build/flight/fly"
MODEL_PYTHON = Path.home() / "drone-build/venv-model/bin/python"  # has the packages that the trained model needs

CAMERA_TOPIC = "/world/{}/model/search_drone/link/camera_link/sensor/camera/image"

WORLDS: dict[str, Callable[[Config], tuple[str, Truth]]] = {
    "empty": lambda config: ("", {}),
    "markers": lambda config: markers(config["seed"]),
    "field": lambda config: field(config["seed"]),
    "forest": lambda config: with_somebody(config),  # defined below
}
WHO: dict[str, Maker] = {"lying": person, "standing": standing, "sitting": sitting, "walking": walking}
# The model was trained with other rucksacks, and never with the rest.
LEFT: tuple[Maker, ...] = rucksack, sacks, chair, tent
ROOM = 20e9  # bytes. A flight over the forest takes 2-6 GB, and a full disk stops every program on the computer.
LONGEST_SECOND_LOOK = 8000  # metres, with both squares at each find. The most finds on one flight were 17.
FASTER = 5  # times real time, for a flight without the window on a computer that has nothing else to do

DIM = 0.25  # the share of the light on a clear day
WIND = (0, 8)  # metres per second towards north and east, across the search tracks
# The strength varies by 40 % and the direction by 20 degrees. The wind acts on the rotors, as in PX4's own windy world.
# No link has <enable_wind>, because that force is far too large for a drone.
GUSTS = """\
    <plugin entity_name="*" entity_type="world"
            filename="gz-sim-wind-effects-system" name="gz::sim::systems::WindEffects">
      <horizontal>
        <magnitude><sin><amplitude_percent>0.4</amplitude_percent><period>8</period></sin></magnitude>
        <direction><sin><amplitude>20</amplitude><period>13</period></sin></direction>
      </horizontal>
    </plugin>
"""
# The battery lasts ten minutes, and the drone flies home when 30 % is left. That is after seven minutes of a search
# that takes nine. PX4's own limits are so low that a drone far away would not reach home.
SMALL_BATTERY = {
    "PX4_PARAM_SIM_BAT_DRAIN": "600",
    "PX4_PARAM_SIM_BAT_MIN_PCT": "0",
    "PX4_PARAM_BAT_LOW_THR": "0.4",
    "PX4_PARAM_BAT_CRIT_THR": "0.3",
}
LOST_AFTER = 250  # seconds in the air

# What PX4 writes in its log: the topic, the shortest time between two samples in milliseconds, and which instance if
# there are several. PX4's usual list is much longer, and at five times real time the disk could not always keep up.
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


def with_somebody(config: Config) -> tuple[str, Truth]:
    who = config.get("who", "lying")
    models, truth = forest(
        config["seed"],
        config["density"],
        SEARCH,
        config["persons"],
        somebody=WHO[who],
        left=LEFT if config.get("left") else (),
        beside=config.get("beside", False),
        tallest=config.get("tallest_m", 20),
    )
    if who == "walking":
        models, truth["persons"][0]["walks"] = walk_around(models, truth["persons"][0], (FIELD / 2, FIELD / 2))
    return models, truth


# The Gazebo window follows the drone from behind and above.
FOLLOW = (
    "track_mode: FOLLOW, follow_target: {name: 'search_drone'}, follow_offset: {x: -3, y: -3, z: 2}, "
    "follow_pgain: 1, track_pgain: 1"
)


@contextlib.contextmanager
def running(command: list[str], output: Path, **options: Any) -> Iterator[subprocess.Popen[bytes]]:
    """Runs a program in a process group of its own, so that everything it starts is stopped with it."""
    with open(output, "w") as file:
        process = subprocess.Popen(
            command, stdout=file, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True, **options
        )
        try:
            yield process
        finally:
            for stop in (signal.SIGTERM, signal.SIGKILL):
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, stop)
                with contextlib.suppress(subprocess.TimeoutExpired):
                    process.wait(5)


def gazebo_environment() -> dict[str, str]:
    """The environment for Gazebo, with the paths that PX4's build writes in a shell file."""
    text = subprocess.run(
        ["bash", "-c", f'. "{PX4}/rootfs/gz_env.sh" && env -0'], check=True, capture_output=True, text=True
    ).stdout
    environment = dict(line.split("=", 1) for line in text.split("\0") if "=" in line)
    # Gazebo's processes discover each other by multicast, which a firewall may block. This keeps the traffic on this
    # computer, and separate from other flights.
    return environment | {"GZ_IP": "127.0.0.1", "GZ_PARTITION": f"run-{os.getpid()}"}


def wait_for_topic(name: str, environment: dict[str, str], patience: float = 120) -> None:
    give_up = time.monotonic() + patience
    while (
        name
        not in subprocess.run(["gz", "topic", "-l"], env=environment, capture_output=True, text=True).stdout.split()
    ):
        if time.monotonic() > give_up:
            sys.exit(f"Gazebo was not ready with {name} in {patience} seconds")
        time.sleep(0.2)


def wait_for_finder(finder: subprocess.Popen[bytes], folder: Path, patience: float = 120) -> None:
    """Waits for the file that finder.py makes when its model is loaded, usually after 3 seconds. Without the finder the
    drone would search the whole forest and see nothing."""
    give_up = time.monotonic() + patience
    while not (folder / "finds.jsonl").exists():
        if finder.poll() is not None or time.monotonic() > give_up:
            sys.exit(f"The finder did not start, so the drone stays on the ground. See {folder / 'finder.txt'}")
        time.sleep(0.2)


def fly_and_vanish(pilot: list[str], folder: Path, patience: float) -> bool:
    """Kills `fly` in the middle of the flight, as if the radio link was lost. PX4 must land by itself."""
    give_up = time.monotonic() + patience
    log, last = Lines(folder / "flight.jsonl"), {"time": 0}
    took_off = np.inf
    with subprocess.Popen(pilot) as process:
        while process.poll() is None and last["time"] < took_off + LOST_AFTER and time.monotonic() < give_up:
            time.sleep(0.1)
            for last in log.new():
                if last.get("event") == "in the air":
                    took_off = last["time"]
        process.kill()
    with open(folder / "flight.jsonl", "a") as file:
        file.write(
            json.dumps({"time": last["time"], "event": "failed", "text": "lost the connection to the drone"}) + "\n"
        )
    while time.monotonic() < give_up:
        if "Disarmed by landing" in (folder / "px4.txt").read_text(errors="replace"):
            return True
        time.sleep(0.2)
    return False


def sensors_for(folder: Path, config: Config, gazebos_own: str) -> Path:
    """Writes Gazebo's list of what it simulates, and returns the file."""
    # Gazebo's compass is mirrored, which PX4 calls "a weird left handed coordinate system", and it made the drone up to
    # 10 degrees wrong about north. So it is removed, and PX4 simulates its own (SENS_EN_MAGSIM).
    lines = Path(gazebos_own).read_text().splitlines(keepends=True)
    sensors = "".join(line for line in lines if "magnetometer" not in line)
    if config["problem"] == "wind":
        sensors = sensors.replace("  </plugins>", GUSTS + "  </plugins>")
    (folder / "server.config").write_text(sensors)
    return folder / "server.config"


def folder_for_px4(folder: Path) -> Path:
    """Each flight has its own. PX4 saves its settings there, and a setting from an earlier flight must not carry over."""
    px4_folder = folder / "px4"
    # PX4 reads its start scripts, and the list of topics to log, from "etc" in the folder it runs in.
    (px4_folder / "etc/logging").mkdir(parents=True)
    (px4_folder / "etc/logging/logger_topics.txt").write_text(LOG_TOPICS)
    for part in (PX4 / "etc").iterdir():
        (px4_folder / "etc" / part.name).symlink_to(part)
    return px4_folder


def settings_for_px4(config: Config) -> dict[str, str]:
    settings = {
        # 4014 is PX4's setup for the x500 with a camera. The drone is already in the world.
        "PX4_SYS_AUTOSTART": "4014",
        "PX4_GZ_MODEL_NAME": "search_drone",
        "PX4_GZ_WORLD": config["world"],
        "HEADLESS": "1",
        "PX4_PARAM_SDLOG_PROFILE": "0",  # log only what is in LOG_TOPICS
        # PX4 corrects for the 110 ms delay of a real GPS. The simulated one has no delay, so with the correction the
        # drone believed it was 0.4 m ahead.
        "PX4_PARAM_SENS_GPS0_DELAY": "0",
        "PX4_PARAM_SENS_EN_MAGSIM": "1",
        # If something goes wrong the drone flies home at search altitude, which is known to be clear. PX4's default for
        # this kind of drone is 30 m, and trees can be taller.
        # https://docs.px4.io/main/en/flight_modes/return.html
        "PX4_PARAM_RTL_RETURN_ALT": str(config["altitude_m"]),
        # PX4 multiplies its timeouts for a lost connection by this. They are in simulated time, and `fly` answers in
        # real time.
        "PX4_SIM_SPEED_FACTOR": str(config["times_real_time"]),
    }
    return settings | (SMALL_BATTERY if config["problem"] == "low battery" else {})


def words_for_the_pilot(folder: Path, config: Config, number: int) -> tuple[list[str], float]:
    """The command that starts `fly`, and how many seconds to wait for it."""
    words, route = MISSIONS[config["mission"]]
    latitude, longitude = middle_of(ElementTree.parse(folder / "world.sdf").getroot())
    pilot = [str(FLY), str(14540 + number), repr(latitude), repr(longitude), str(config["altitude_m"]), str(SPEED)]
    pilot += [str(folder / "flight.jsonl"), *map(str, words)]
    metres = path_length(route)
    if config["lower_m"]:
        pilot += [*(str(folder / name) for name in (AGAIN[0], FROM)), str(2 * AROUND)]
        metres += LONGEST_SECOND_LOOK
        if config["search_twice"]:
            pilot += [str(folder / ANSWERED), str(folder / AGAIN[1])]
            metres += path_length(tracks_between(FIELD, FIELD, SPACING))
    # Twice the time the flight should take, and two minutes to start.
    return pilot, 120 + 2 * metres / SPEED / config["times_real_time"]


def take_off_and_land(pilot: list[str], folder: Path, patience: float, connection_is_lost: bool) -> bool:
    """Whether the drone landed in time."""
    if connection_is_lost:
        return fly_and_vanish(pilot, folder, patience)
    try:
        return subprocess.run(pilot, timeout=patience).returncode == 0
    except subprocess.TimeoutExpired:
        print(f"Stopped: not down again after {patience:.0f} seconds")
        return False


def write_the_end(log: Path, simulator: subprocess.Popen[bytes]) -> None:
    """Two lines that `fly` cannot write itself: that it has ended, and that the simulator had stopped before it."""
    written = read_lines(log) if log.exists() else []
    last = written[-1]["time"] if written else 0
    with open(log, "a") as file:
        file.write(json.dumps({"time": last, "event": PROGRAM_ENDED, "wall": round(time.monotonic(), 3)}) + "\n")
        if simulator.poll() is not None:
            file.write(json.dumps({"time": last, "event": SIMULATOR_STOPPED}) + "\n")


def fly(folder: Path, config: Config, window: bool, number: int) -> None:
    world_name, seed = config["world"], str(config["seed"])
    environment = gazebo_environment()
    sensors = sensors_for(folder, config, environment["GZ_SIM_SERVER_CONFIG_PATH"])
    environment["GZ_SIM_SERVER_CONFIG_PATH"] = str(sensors)
    px4_folder = folder_for_px4(folder)
    pilot, patience = words_for_the_pilot(folder, config, number)
    server = ["gz", "sim", "--seed", seed, "-r", "-s", str(folder / "world.sdf")]
    camera = CAMERA_TOPIC.format(world_name)
    recorder = [sys.executable, "-m", "vision.drone.recorder", str(folder), camera, seed]
    px4 = [str(PX4 / "bin/px4"), "-i", str(number), "-d", str(px4_folder / "etc")]
    # The finder gets a lower priority (nice): it may fall a little behind, and the simulator may not.
    python = MODEL_PYTHON if config["detector"] == "trained" else sys.executable
    finder = ["nice", "-n", "10", str(python), "-m", "vision.drone.finder", str(folder)]
    with contextlib.ExitStack() as everything:
        simulator = everything.enter_context(running(server, folder / "gazebo.txt", env=environment))
        if window:
            everything.enter_context(running(["gz", "sim", "-g"], folder / "window.txt", env=environment))
        everything.enter_context(running(recorder, folder / "recorder.txt", env=environment, cwd=PROJECT))
        looking = None
        if config["mission"] == "search":
            looking = everything.enter_context(running(finder, folder / "finder.txt", cwd=PROJECT))
        # A large forest takes some seconds to load. If PX4 finds no world by then, it starts one of its own.
        wait_for_topic(f"/world/{world_name}/clock", environment)
        if looking:
            wait_for_finder(looking, folder)
        if window:
            wait_for_topic("/gui/track", environment)
            follow = ["gz", "topic", "-t", "/gui/track", "-m", "gz.msgs.CameraTrack", "-p", FOLLOW]
            subprocess.run(follow, env=environment, check=True)
        px4_environment = environment | settings_for_px4(config)
        everything.enter_context(running(px4, folder / "px4.txt", cwd=px4_folder, env=px4_environment))
        landed = take_off_and_land(pilot, folder, patience, config["problem"] == "lost connection")
        write_the_end(folder / "flight.jsonl", simulator)
        if landed:
            time.sleep(2)  # PX4 closes its log just after the motors stop
            if looking and looking.wait(300) != 0:  # at five times real time the finder falls behind
                sys.exit(f"The finder failed. See {folder / 'finder.txt'}")
    logs = sorted(px4_folder.glob("log/**/*.ulg"))
    if not logs:
        sys.exit(f"PX4 left no log. See {folder / 'px4.txt'}")
    logs[-1].rename(folder / "flight.ulg")


def read_the_command_line() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mission", choices=list(MISSIONS), default="square")
    parser.add_argument("--world", choices=list(ALTITUDE), default="empty")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--density", type=int, default=0, help="trees per hectare in the forest")
    parser.add_argument("--tallest", type=int, default=20, help="tree in the forest, in metres. The lowest is 12")
    parser.add_argument("--persons", type=int, default=1, help="in the forest")
    parser.add_argument("--who", choices=WHO, default="lying", help="what the person in the forest does")
    parser.add_argument(
        "--left", action="store_true", help="a rucksack, rubbish bags, a chair and a tent lie in the forest too"
    )
    parser.add_argument("--beside", action="store_true", help="the rucksack of --left lies beside the person")
    parser.add_argument("--problem", choices=PROBLEMS, default="none")
    parser.add_argument("--detector", choices=("rx", "trained"), default="rx", help="what looks for people")
    parser.add_argument(
        "--look-again", action="store_true", help="look at each find once more from lower down, with the trained model"
    )
    parser.add_argument(
        "--search-twice", action="store_true", help="search once more, between the tracks, if nobody has been found"
    )
    parser.add_argument("--window", action="store_true", help="show the flight")
    parser.add_argument("--faster", type=int, default=FASTER, help="times real time")
    parser.add_argument("--number", type=int, default=0, help="of the drone, when several fly at the same time")
    arguments = parser.parse_args()
    if (arguments.mission == "search") != (arguments.world in ("field", "forest")):
        parser.error("--mission search is for --world field and --world forest")
    if arguments.who == "walking" and arguments.persons != 1:
        parser.error("only one person can walk")
    if arguments.beside and not (arguments.left and arguments.persons):
        parser.error("--beside is for --left, and for a flight with somebody to lie beside")
    if arguments.look_again and (arguments.mission != "search" or arguments.detector != "trained"):
        parser.error("--look-again is for --mission search with --detector trained")
    if arguments.search_twice and not arguments.look_again:
        parser.error("--search-twice is for --look-again")
    return arguments


def as_config(arguments: argparse.Namespace) -> Config:
    """Everything that was chosen for the flight, for config.json."""
    return {
        "mission": arguments.mission,
        "world": arguments.world,
        "seed": arguments.seed,
        "density": arguments.density,
        "tallest_m": arguments.tallest,
        "persons": arguments.persons,
        "who": arguments.who,
        "left": arguments.left,
        "beside": arguments.beside,
        "problem": arguments.problem,
        "detector": arguments.detector,
        "model": MODEL.parent.name if arguments.detector == "trained" else None,
        "limits": {
            "search": TRAINED[1],
            "search_walking": WEAKER,
            "search_bag": BAG[1],
            "again": SURE,
            "again_bag": SURE_BAG,
            "high_m": HIGH,
            "again_high": SURE_HIGH,
            "again_high_bag": SURE_BAG_HIGH,
            "against": AGAINST,
        }
        if arguments.detector == "trained"
        else None,
        "route": MISSIONS[arguments.mission][0],
        "altitude_m": ALTITUDE[arguments.world],
        "speed_m_s": SPEED,
        "lower_m": LOWER if arguments.look_again else None,
        "search_twice": arguments.search_twice,
        "times_real_time": 1 if arguments.window else arguments.faster,
    }


def main() -> None:
    arguments = read_the_command_line()
    if subprocess.run(["pgrep", "-f", rf"^\S*/px4 -i {arguments.number} "], capture_output=True).returncode == 0:
        sys.exit(f"Drone number {arguments.number} is already flying. Stop it, or choose another --number.")
    RUNS.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(RUNS).free < ROOM:
        sys.exit(f"Less than {ROOM / 1e9:.0f} GB free on the disk. Old flights are in {RUNS}")
    # Exits normally on these signals, so that the simulator is stopped too. HUP comes when the terminal is closed.
    for stop in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(stop, lambda *_: sys.exit("Stopped"))

    folder = RUNS / f"{datetime.now():%Y-%m-%d_%H%M%S}-{arguments.world}-{arguments.mission}-{arguments.seed}"
    folder.mkdir(parents=True)
    config = as_config(arguments)
    write_at_once(folder / "config.json", json.dumps(config, indent=2) + "\n")
    models, truth = WORLDS[arguments.world](config)
    draw_textures(arguments.seed)
    (folder / "world.sdf").write_text(
        world(
            arguments.world,
            models,
            config["times_real_time"],
            light=DIM if arguments.problem == "dim light" else 1,
            wind=WIND if arguments.problem == "wind" else (0, 0),
        )
    )
    write_at_once(folder / "truth.json", json.dumps(truth, indent=2) + "\n")

    fly(folder, config, arguments.window, arguments.number)
    result = measure(folder)
    print(folder)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
