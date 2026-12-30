"""One flight from start to end: starts the simulator, flies, stops everything, measures.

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
from datetime import datetime
from pathlib import Path

import numpy as np

from finder import AGAIN, BAG, FROM, MODEL, TRAINED, WEAKER, Lines
from forest import SEARCH, forest
from measure import PROGRAM_ENDED, SIMULATOR_STOPPED, measure, read_lines
from missions import ALTITUDE, MISSIONS, PROBLEMS, SPEED
from second_look import AROUND, HIGH, LOWER, SURE, SURE_BAG, SURE_BAG_HIGH, SURE_HIGH
from tracks import path_length
from things import chair, person, rucksack, sacks, sitting, standing, tent, walk_around, walking
from worlds import FIELD, draw_textures, field, markers, middle_of, world

PX4 = Path.home() / "PX4-Autopilot/build/px4_sitl_default"
FLY = Path.home() / "drone-build/flight/fly"
RUNS = Path.home() / "drone-data/runs"
MODEL_PYTHON = Path.home() / "drone-build/venv-model/bin/python"  # with what the trained model needs

CAMERA_TOPIC = "/world/{}/model/search_drone/link/camera_link/sensor/camera/image"

WORLDS = {
    "empty": lambda config: ("", {}),
    "markers": lambda config: markers(config["seed"]),
    "field": lambda config: field(config["seed"]),
    "forest": lambda config: with_somebody(config),  # it is further down
}
WHO = {"lying": person, "standing": standing, "sitting": sitting, "walking": walking}
LEFT = rucksack, sacks, chair, tent  # the model has been trained with other rucksacks, and never with the rest
ROOM = 20e9  # bytes. A flight over the forest takes 2 GB, and a full disk stops every program on the computer.
LONGEST_SECOND_LOOK = 4000  # metres, which is about 20 finds seen from above and then from lower down
FASTER = 5  # times real time, when nobody is watching and the computer has nothing else to do

DIM = 0.25  # of the light on a clear day
WIND = (0, 8)  # metres per second towards north and east, across the search tracks
# The strength goes up and down by 40 % and the direction by 20 degrees. The rotors feel it as they do
# in PX4's own windy world. No link has <enable_wind>, because that force is far too large for a drone.
GUSTS = """\
    <plugin entity_name="*" entity_type="world" filename="gz-sim-wind-effects-system" name="gz::sim::systems::WindEffects">
      <horizontal>
        <magnitude><sin><amplitude_percent>0.4</amplitude_percent><period>8</period></sin></magnitude>
        <direction><sin><amplitude>20</amplitude><period>13</period></sin></direction>
      </horizontal>
    </plugin>
"""
# Full to empty in ten minutes, and home when 30 % is left. That is after seven minutes of a search
# that takes nine. PX4's own limits are so low that a drone far away would not reach home.
SMALL_BATTERY = {
    "PX4_PARAM_SIM_BAT_DRAIN": "600",
    "PX4_PARAM_SIM_BAT_MIN_PCT": "0",
    "PX4_PARAM_BAT_LOW_THR": "0.4",
    "PX4_PARAM_BAT_CRIT_THR": "0.3",
}
LOST_AFTER = 250  # seconds in the air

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


def with_somebody(config):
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


# The window looks at the drone from behind and above, and goes where it goes.
FOLLOW = "track_mode: FOLLOW, follow_target: {name: 'search_drone'}, follow_offset: {x: -3, y: -3, z: 2}, follow_pgain: 1, track_pgain: 1"


@contextlib.contextmanager
def running(command, output, **options):
    """A program with a process group of its own, so that what it starts is stopped with it."""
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


def gazebo_environment():
    """PX4 writes the paths to its worlds and models in a shell file when it is built."""
    text = subprocess.run(
        ["bash", "-c", f'. "{PX4}/rootfs/gz_env.sh" && env -0'], check=True, capture_output=True, text=True
    ).stdout
    environment = dict(line.split("=", 1) for line in text.split("\0") if "=" in line)
    # Gazebo's programs find each other by calling out on the network, and a firewall stops
    # that. This keeps it inside the computer, and apart from the programs of other flights.
    return environment | {"GZ_IP": "127.0.0.1", "GZ_PARTITION": f"run-{os.getpid()}"}


def wait_for_topic(name, environment, patience=120):
    give_up = time.monotonic() + patience
    while (
        name
        not in subprocess.run(["gz", "topic", "-l"], env=environment, capture_output=True, text=True).stdout.split()
    ):
        if time.monotonic() > give_up:
            sys.exit(f"Gazebo was not ready with {name} in {patience} seconds")
        time.sleep(0.2)


def fly_and_vanish(pilot, folder, patience):
    """Stops our own program in the middle of the flight, as if the radio went dead. PX4 must land by itself."""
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


def fly(folder, config, window, number):
    world_name, times_real_time = config["world"], config["times_real_time"]
    route_words, route = MISSIONS[config["mission"]]
    environment = gazebo_environment()
    # Gazebo's compass is mirrored, which PX4 calls "a weird left handed coordinate system", and then
    # the drone was up to 10 degrees wrong about north. PX4 has a compass of its own (SENS_EN_MAGSIM).
    sensors = Path(environment["GZ_SIM_SERVER_CONFIG_PATH"]).read_text().splitlines(keepends=True)
    sensors = "".join(line for line in sensors if "magnetometer" not in line)
    if config["problem"] == "wind":
        sensors = sensors.replace("  </plugins>", GUSTS + "  </plugins>")
    (folder / "server.config").write_text(sensors)
    environment["GZ_SIM_SERVER_CONFIG_PATH"] = str(folder / "server.config")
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
    server = ["gz", "sim", "--seed", str(config["seed"]), "-r", "-s", str(world_file)]
    recorder = [
        sys.executable,
        str(Path(__file__).with_name("recorder.py")),
        str(folder),
        CAMERA_TOPIC.format(world_name),
        str(config["seed"]),
    ]
    px4 = [str(PX4 / "bin/px4"), "-i", str(number), "-d", str(px4_folder / "etc")]
    # 4014 is PX4's setup for the x500 with a camera. The drone is already in the world.
    px4_environment = environment | {
        "PX4_SYS_AUTOSTART": "4014",
        "PX4_GZ_MODEL_NAME": "search_drone",
        "PX4_GZ_WORLD": world_name,
        "HEADLESS": "1",
        "PX4_PARAM_SDLOG_PROFILE": "0",  # nothing but our own list
        # A real GPS is 110 ms late, and PX4 allows for it. The simulated
        # one is not, and then the drone believed it was 0.4 m ahead.
        "PX4_PARAM_SENS_GPS0_DELAY": "0",
        "PX4_PARAM_SENS_EN_MAGSIM": "1",
        # The way home if something goes wrong is as high as the search, where nothing is in the way.
        # PX4 has 30 m for a drone of this kind, and trees can be taller.
        # https://docs.px4.io/main/en/flight_modes/return.html
        "PX4_PARAM_RTL_RETURN_ALT": str(config["altitude_m"]),
        # PX4 then waits longer, in its own time, for our program.
        "PX4_SIM_SPEED_FACTOR": str(times_real_time),
    }
    if config["problem"] == "low battery":
        px4_environment |= SMALL_BATTERY
    pilot = [
        str(FLY),
        str(14540 + number),
        repr(latitude),
        repr(longitude),
        str(config["altitude_m"]),
        str(SPEED),
        str(folder / "flight.jsonl"),
        *map(str, route_words),
    ]
    metres = path_length(route)
    if config["lower_m"]:
        pilot += [str(folder / AGAIN), str(folder / FROM), str(2 * AROUND)]
        metres += LONGEST_SECOND_LOOK
    # Twice the time it should take, and two minutes to start.
    patience = 120 + 2 * metres / SPEED / times_real_time
    # The finder may fall a little behind, but the simulator may not, so it goes first.
    python = MODEL_PYTHON if config["detector"] == "trained" else sys.executable
    finder = ["nice", "-n", "10", str(python), str(Path(__file__).with_name("finder.py")), str(folder)]
    with contextlib.ExitStack() as everything:
        simulator = everything.enter_context(running(server, folder / "gazebo.txt", env=environment))
        if window:
            everything.enter_context(running(["gz", "sim", "-g"], folder / "window.txt", env=environment))
        everything.enter_context(running(recorder, folder / "recorder.txt", env=environment))
        looking = None
        if config["mission"] == "search":
            looking = everything.enter_context(running(finder, folder / "finder.txt"))
        # A large forest takes some seconds to load. If PX4 finds no world by then, it starts one of its own.
        wait_for_topic(f"/world/{world_name}/clock", environment)
        if window:
            wait_for_topic("/gui/track", environment)
            subprocess.run(
                ["gz", "topic", "-t", "/gui/track", "-m", "gz.msgs.CameraTrack", "-p", FOLLOW],
                env=environment,
                check=True,
            )
        everything.enter_context(running(px4, folder / "px4.txt", cwd=px4_folder, env=px4_environment))
        try:
            if config["problem"] == "lost connection":
                landed = fly_and_vanish(pilot, folder, patience)
            else:
                landed = subprocess.run(pilot, timeout=patience).returncode == 0
        except subprocess.TimeoutExpired:
            print(f"Stopped: not down again after {patience:.0f} seconds")
            landed = False
        written = read_lines(folder / "flight.jsonl") if (folder / "flight.jsonl").exists() else []
        last = written[-1]["time"] if written else 0
        with open(folder / "flight.jsonl", "a") as file:
            file.write(json.dumps({"time": last, "event": PROGRAM_ENDED, "wall": round(time.monotonic(), 3)}) + "\n")
            if simulator.poll() is not None:
                file.write(json.dumps({"time": last, "event": SIMULATOR_STOPPED}) + "\n")
        if landed:
            time.sleep(2)  # PX4 closes its log just after the motors stop
            if looking and looking.wait(300) != 0:  # at five times real time it falls behind
                sys.exit(f"The finder failed. See {folder / 'finder.txt'}")
    logs = sorted(px4_folder.glob("log/**/*.ulg"))
    if not logs:
        sys.exit(f"PX4 left no log. See {folder / 'px4.txt'}")
    logs[-1].rename(folder / "flight.ulg")


def main():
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
    parser.add_argument("--window", action="store_true", help="show the flight")
    parser.add_argument("--faster", type=int, default=FASTER, help="times real time")
    parser.add_argument("--number", type=int, default=0, help="of the drone, when several fly at the same time")
    arguments = parser.parse_args()
    if (arguments.mission == "search") != (arguments.world in ("field", "forest")):
        parser.error("--mission search is for --world field and --world forest")
    if arguments.who == "walking" and arguments.persons != 1:
        parser.error("only one person can walk")
    if arguments.beside and not arguments.left:
        parser.error("--beside is for --left")
    if arguments.look_again and (arguments.mission != "search" or arguments.detector != "trained"):
        parser.error("--look-again is for --mission search with --detector trained")

    if subprocess.run(["pgrep", "-f", rf"^\S*/px4 -i {arguments.number} "], capture_output=True).returncode == 0:
        sys.exit(f"Drone number {arguments.number} is already flying. Stop it, or choose another --number.")
    RUNS.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(RUNS).free < ROOM:
        sys.exit(f"Less than {ROOM / 1e9:.0f} GB free on the disk. Old flights are in {RUNS}")
    # So that everything is stopped when this program is told to stop.
    for stop in (signal.SIGTERM, signal.SIGHUP):  # HUP comes when its terminal is closed
        signal.signal(stop, lambda *_: sys.exit("Stopped"))

    folder = RUNS / f"{datetime.now():%Y-%m-%d_%H%M%S}-{arguments.world}-{arguments.mission}-{arguments.seed}"
    folder.mkdir(parents=True)
    config = {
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
        }
        if arguments.detector == "trained"
        else None,
        "route": MISSIONS[arguments.mission][0],
        "altitude_m": ALTITUDE[arguments.world],
        "speed_m_s": SPEED,
        "lower_m": LOWER if arguments.look_again else None,
        "times_real_time": 1 if arguments.window else arguments.faster,
    }
    (folder / "config.json").write_text(json.dumps(config, indent=2) + "\n")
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
    (folder / "truth.json").write_text(json.dumps(truth, indent=2) + "\n")

    fly(folder, config, arguments.window, arguments.number)
    result = measure(folder)
    print(folder)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
