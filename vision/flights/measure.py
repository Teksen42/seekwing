"""Calculates the numbers in result.json from the folder of a flight, and decides whether the flight passed.

    python3 -m vision.flights.measure <run folder>      measures an old flight again

The flight is judged by PX4's log and the pictures, and not by what `fly` says about it.
"""

import json
import sys
import xml.etree.ElementTree as ElementTree
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from pyulog import ULog

from vision.drone.geometry import Camera, Place, pixel_to_place
from vision.drone.poses import Frame
from vision.drone.second_look import AGAIN, FROM, LOWER, SECOND_SEARCH, Answer
from vision.files import write_at_once
from vision.flights.coverage import field_places, seen_share
from vision.flights.drawings import draw_coverage, draw_route
from vision.flights.flight_log import Track, lost_seconds, own_poses, read_log, time_in_air, true_poses, true_track
from vision.flights.missions import CUT_SHORT, MISSIONS, SPEED
from vision.flights.route import distance_to_route, slowest_pace, visits
from vision.flights.scoring import FOUND_WITHIN
from vision.flights.tracks import path_length, pictures_of_each_place
from vision.simulator.markers import find_markers, time_shift
from vision.simulator.things import Thing, Truth, walking_at
from vision.simulator.worlds import CAMERA_ABOVE_FEET, FIELD, FOV_DEG, HEIGHT, WIDTH, middle_of

# Metres: from the lines, from the places on the route, from the planned height, and from a marker with the drone's own
# pose.
ALLOWED = 2.0
ALLOWED_TRUE = 0.3  # metres from a marker with the true pose
FEWEST = 20  # pictures of each marker
ALLOWED_DELAY = 1.25  # times the planned time, for slowing down and turning
# Gazebo does not wait for PX4. On a busy computer PX4 gets its sensor data late and flies worse. So a flight does not
# count if the simulator ran slower than this share of the planned speed for 25 seconds.
KEPT_UP = 0.8
# Seconds. Even without falling behind, a busy computer can deliver sensor data late, and then the drone believes it is
# where it was a moment ago. In 18 of the first 20 flights this was under 0.05 s, and in the other two 0.10 s.
LATE = 0.05
# The first event of the second look. Older flights went straight down and have only the second name.
LOOKING_AGAIN = "looking from above", "looking again"
LEFT_ROUTE = *LOOKING_AGAIN, SECOND_SEARCH[0]
# Two events that run.py writes. The second also has the wall-clock time.
SIMULATOR_STOPPED = "the simulator stopped by itself"
PROGRAM_ENDED = "the program that flies has ended"
UP = 0.5  # metres. The climb is over when the drone is this close to the planned height.
BESIDE = 1  # metres from the crown of a tree to the middle of the drone. Closer than this it counts as over the tree.

Result = dict[str, Any]  # result.json. What is in it depends on how far the flight came.


def when_reached(track: Track, route: Sequence[Place], altitude: float) -> list[float | None]:
    """When the drone came to each place after the start, or None. The climb is left out, because the first place may be
    right beside the start."""
    up = np.flatnonzero(np.abs(track.altitude - altitude) <= UP)
    if len(up) == 0:
        return [None] * (len(route) - 1)
    return visits(track.between(track.time[up[0]], np.inf), route[1:], ALLOWED)


def when_it_left(written: list[dict[str, Any]]) -> float | None:
    """The time in the flight log when the drone went on from the route instead of home. None if it flew home."""
    return next((line["time"] for line in written if line.get("event") in LEFT_ROUTE), None)


def measure_flight(log: ULog, route: Sequence[Place], altitude: float, left_route: float | None = None) -> Result:
    """How well the drone followed the route, by its true position in the simulator.

    left_route is when it left the way home for the second look. The route is judged until then.
    """
    up, down = time_in_air(log)
    if up is None:
        return {"flown": False}
    whole = true_track(log).between(up, down or np.inf)
    flight, places = (whole.between(up, left_route), route[:-1]) if left_route else (whole, route)
    reached = [moment for moment in when_reached(flight, places, altitude) if moment is not None]
    on_route = flight.between(reached[0], reached[-1]) if reached else flight
    return {
        "flown": True,
        "landed": down is not None,
        "lost_from_log_s": lost_seconds(log),
        "seconds_in_air": round(float(whole.time[-1] - whole.time[0]), 1),
        "largest_distance_m": round(float(distance_to_route(flight.north, flight.east, route).max()), 2),
        "places_on_route": len(places) - 1,
        "places_reached": len(reached),
        "landed_m_from_end": round(float(np.hypot(whole.north[-1] - route[-1][0], whole.east[-1] - route[-1][1])), 2),
        "height_wrong_m": round(float(np.abs(on_route.altitude - altitude).max()), 2),
    }


def measure_second_look(
    track: Track,
    left_route: float,
    end: Place,
    trees: Sequence[Sequence[float]] = (),
    went_down: Sequence[float] = (),
    heights: Sequence[float] = (),
) -> dict[str, float]:
    """The clearances of the second look: the lowest point, how far the drone went below the height chosen for a find,
    and the smallest gap to a treetop that it flew over.

    trees is (north, east, height, radius) of each. The descent over the landing place is left out.
    """
    after = track.between(left_route, np.inf)
    under_way = np.hypot(after.north - end[0], after.east - end[1]) > ALLOWED
    north, east, altitude = after.north[under_way], after.east[under_way], after.altitude[under_way]
    over = [
        (altitude[near] - height).min()
        for tree_north, tree_east, height, radius in trees
        if (near := np.hypot(north - tree_north, east - tree_east) <= radius + BESIDE).any()
    ]
    time = after.time[under_way]
    under = [
        height - altitude[there].min()
        for begins, ends, height in zip(went_down, [*went_down[1:], np.inf], heights)
        if (there := (time >= begins) & (time < ends)).any()
    ]
    return (
        {"lowest_m": round(float(altitude.min()), 2)}
        | ({"under_m": round(float(max(under)), 2)} if under else {})
        | ({"over_the_trees_m": round(float(min(over)), 2)} if over else {})
    )


def kinds_after(finds: list[dict[str, Any]], answers: Sequence[Answer]) -> list[str | None]:
    """What each find is after the second look: "person", "bag" or None. A find without an answer stays what the search
    took it for, because only a clear no removes it. The first flights have no bags."""
    by_find = {
        answer["find"]: "person" if answer["person"] else "bag" if answer.get("bag") else None for answer in answers
    }
    return [by_find.get(i, find.get("kind", "person")) for i, find in enumerate(finds)]


def answers_after(finds: list[dict[str, Any]], answers: Sequence[Answer], kind: str = "person") -> list[dict[str, Any]]:
    """The finds of this kind that are left after the second look. A person who walks has left by then, so only the time
    of the answer is used."""
    by_find = {answer["find"]: answer for answer in answers}

    def new(answer: Mapping[str, Any]) -> dict[str, Any]:
        return {
            key: answer[key]
            for key in ("time", "late_s", *(() if "walked" in answer else ("north", "east", "file", "score")))
        }

    return [
        find | new(by_find[i]) if i in by_find else find
        for i, (find, now) in enumerate(zip(finds, kinds_after(finds, answers)))
        if now == kind
    ]


def own_position(own: Track, truth: Track) -> Result:
    """How far the drone was from where it believed it was. Both arguments are a Track."""
    north, east = np.interp(own.time, truth.time, truth.north), np.interp(own.time, truth.time, truth.east)
    error = np.column_stack([own.north - north, own.east - east])
    velocity = np.column_stack([np.gradient(north, own.time), np.gradient(east, own.time)])
    metres = np.hypot(*error.T)
    return {
        "own_wrong_m": {"median": round(float(np.median(metres)), 2), "largest": round(float(metres.max()), 2)},
        "own_late_s": round(-time_shift(error, velocity), 3),
    }


def was_disturbed(result: Result, times_real_time: float, events: Sequence[dict[str, Any]] = ()) -> bool:
    """Whether the computer was too busy. That says nothing about the drone, so the flight may be flown again.

    Nothing here depends on what was found, and each reason is a sign from the computer itself. A lost connection is not
    enough, because PX4 or `fly` may have crashed, and that is a failure. A drone that never took off was disturbed if
    `fly` was still running and reported that PX4 refused.
    """
    happened = {event.get("event") for event in events}
    if not result["flown"]:
        return "failed" in happened
    return (
        SIMULATOR_STOPPED in happened
        or result["lost_from_log_s"] > 0
        or result["own_late_s"] > LATE
        or result["slowest_pace"] < KEPT_UP * times_real_time
    )


def pace_of(frames: list[Frame], events: list[dict[str, Any]], landed: bool) -> float:
    """slowest_pace of the pictures. A simulator that has stopped sends none, so for a flight that never landed the
    moment when `fly` gave up counts too."""
    moments = [(frame["time"], frame["wall"]) for frame in frames]
    if not landed:
        moments += [(event["time"], event["wall"]) for event in events if event.get("event") == PROGRAM_ENDED]
    return slowest_pace(*zip(*moments))  # type: ignore[arg-type]  # two rows, and not three


def what_is_wrong(result: Result, times_real_time: float, altitude: float, cut_short: bool = False) -> list[str]:
    """Every reason why the flight did not pass. The list is empty for a good flight.

    cut_short is for the flights that must end early. Then only the landing has to be right.
    """
    if not result["flown"]:
        return ["it never took off"]
    wrong = []
    if not result["landed"]:
        wrong.append("it did not land")
    if result["lost_from_log_s"]:
        wrong.append(f"{result['lost_from_log_s']:.1f} s are missing from the log")
    if result["slowest_pace"] < KEPT_UP * times_real_time:
        wrong.append(
            f"the simulator fell behind: {result['slowest_pace']} instead of {times_real_time} times real time"
        )
    if result["own_late_s"] > LATE:
        wrong.append(f"the drone was told where it was {result['own_late_s']:.2f} s late")
    if result["landed_m_from_end"] > ALLOWED:
        wrong.append(f"it landed {result['landed_m_from_end']:.1f} m from the end of the route")
    if cut_short:
        if result["places_reached"] == result["places_on_route"]:
            wrong.append("it flew the whole route, so nothing cut it short")
        return wrong
    if result["largest_distance_m"] > ALLOWED:
        wrong.append(f"it was {result['largest_distance_m']:.1f} m from the route")
    if result["places_reached"] < result["places_on_route"]:
        wrong.append(f"place {result['places_reached'] + 1} of the route was never reached")
    if result["height_wrong_m"] > ALLOWED:
        wrong.append(f"it was {result['height_wrong_m']:.1f} m from the right height")
    if "markers" in result:
        for pose, name, allowed in (("true", "the true pose", ALLOWED_TRUE), ("own", "the drone's own pose", ALLOWED)):
            for marker, numbers in result["markers"][pose].items():
                if numbers["pictures"] < FEWEST:
                    wrong.append(f"{marker} was only in {numbers['pictures']} pictures")
                elif numbers["largest_m"] > allowed:
                    wrong.append(f"{marker} is up to {numbers['largest_m']:.1f} m wrong with {name}")
    if "search" in result:
        search = result["search"]
        if search["seen_share"] < 1:
            wrong.append(f"only {100 * search['seen_share']:.2f} % of the field was seen")
        if search["seconds"] and search["seconds"] > ALLOWED_DELAY * search["planned_seconds"]:
            wrong.append(f"the search took {search['seconds']} s and should take {search['planned_seconds']} s")
    if "second_look" in result:
        look = result["second_look"]
        if look.get("under_m", 0) > ALLOWED:
            wrong.append(f"it came {look['under_m']:.1f} m under the height it had chosen")
        if look.get("over_the_trees_m", np.inf) < ALLOWED:
            wrong.append(f"it came within {look['over_the_trees_m']:.1f} m of the top of a tree")
        if look["answers"] < look["asked"]:
            wrong.append(f"only {look['answers']} of {look['asked']} finds were seen again")
    return wrong


def read_lines(path: Path) -> list[Any]:
    return [json.loads(line) for line in path.read_text().splitlines()]


def looked_from(folder: Path, north: float, east: float) -> float:
    """The height of the second look at the find at this place in a recorded flight. Early flights always used LOWER."""
    if not (folder / FROM).exists():
        return float(LOWER)
    written = {name: (folder / name).read_text() for name in (FROM, *AGAIN) if (folder / name).exists()}
    heights, places = (
        np.array([line.split() for name in names for line in written.get(name, "").splitlines()], float)
        for names in ([FROM], AGAIN)
    )
    return float(heights[np.argmin(np.hypot(*(places[: len(heights)] - (north, east)).T)), 0])


def measure_search(folder: Path, route: Sequence[Place], altitude: float) -> dict[str, Any]:
    """What the camera has seen of the field, and how long it took."""
    log = read_log(folder / "flight.ulg")
    track, poses = true_track(log), true_poses(log, CAMERA_ABOVE_FEET)
    tracks = route[1:-1]
    start, *_, end, _ = when_reached(track, route, altitude)
    if start is None:
        return {"seen_share": 0.0, "seconds": None}
    if end is None:  # the search was cut short, so it ends when the drone left search altitude
        after = track.between(start, np.inf)
        end = float(after.time[np.argmax(np.abs(after.altitude - altitude) > ALLOWED)])
    pictures = pictures_of_each_place(
        Camera(WIDTH, HEIGHT, FOV_DEG),
        [poses.at(frame["time"]) for frame in read_lines(folder / "frames.jsonl") if start <= frame["time"] <= end],
        *field_places(FIELD, FIELD),
    )
    draw_coverage(folder / "coverage.png", pictures, track.between(start, end))
    return {
        "seen_share": seen_share(pictures),
        "fewest_pictures_of_a_place": int(pictures.min()),
        "seconds": round(end - start, 1),
        "planned_seconds": round(path_length(tracks) / SPEED, 1),
    }


def metres_from(one: Thing, find: Mapping[str, Any], times: dict[str, float] | None) -> float:
    """The distance from a find to a person or a thing. For a person who walks it is to where they were when the picture
    of the find was taken."""
    start = one["north"], one["east"]
    place = walking_at(start, one["walks"], times[find["file"]]) if "walks" in one else start  # type: ignore[index]
    return float(np.hypot(find["north"] - place[0], find["east"] - place[1]))


def judge_finds(
    finds: Sequence[Mapping[str, Any]],
    persons: list[Thing],
    times: dict[str, float] | None = None,
    left: Sequence[Thing] = (),
) -> dict[str, Any]:
    """Compares the finds with the ground truth: who was found, and how far off.

    times maps the file name of each picture to its time, and is only needed for people who walk. A find that is closer
    to a thing in left than to a person is not a find of that person. finds_of_each has the indices of the finds of each
    person, and first_find the first of them.
    """
    away = [[metres_from(person, find, times) for find in finds] for person in persons]
    to_thing = [min((metres_from(one, find, times) for one in left), default=np.inf) for find in finds]
    hits = [[i for i, metres in enumerate(row) if metres <= FOUND_WITHIN and metres <= to_thing[i]] for row in away]
    return {
        "persons": len(persons),
        "found": sum(bool(hit) for hit in hits),
        "metres_wrong": [round(away[i][hit[0]], 2) if hit else None for i, hit in enumerate(hits)],
        "first_find": [hit[0] if hit else None for hit in hits],
        "finds_of_each": hits,
        "false_alarms": len(finds) - len({i for hit in hits for i in hit}),
        "jackets": [person["jacket"] for person in persons],
    }


def what_lies_there(finds: list[dict[str, Any]], truth: Truth, times: dict[str, float] | None = None) -> dict[str, Any]:
    """The things that were reported as persons, and how many finds are at neither a person nor a thing."""

    def at(find: dict[str, Any], one: Thing) -> bool:
        away = metres_from(one, find, times)
        return away <= FOUND_WITHIN and away == min(
            metres_from(other, find, times) for other in truth["persons"] + truth["left"]
        )

    return {
        "taken": [one["kind"] for one in truth["left"] if any(at(find, one) for find in finds)],
        "at_nothing": sum(not any(at(find, one) for one in truth["persons"] + truth["left"]) for find in finds),
    }


def measure_finds(folder: Path, took_off: float, answers: Sequence[Answer] = ()) -> dict[str, Any]:
    searched = read_lines(folder / "finds.jsonl")
    finds = answers_after(searched, answers)
    truth = json.loads((folder / "truth.json").read_text())
    walks = any("walks" in person for person in truth["persons"])
    times = {frame["file"]: frame["time"] for frame in read_lines(folder / "frames.jsonl")} if walks else {}
    result = judge_finds(finds, truth["persons"], times, truth.get("left", ()))
    if "left" in truth:  # by the position from the search, because the second look moves a find by up to 1.5 m
        result |= what_lies_there(
            [find for find, now in zip(searched, kinds_after(searched, answers)) if now == "person"], truth, times
        )
    # min, because the second look does not answer the finds in the order they were made.
    result["found_after_s"] = [
        round(min(finds[i]["time"] for i in some) - took_off, 1) if some else None for some in result["finds_of_each"]
    ]
    result["latest_report_s"] = max((find["late_s"] for find in finds if "late_s" in find), default=None)
    return result


def measure_bags(finds: list[dict[str, Any]], answers: list[Answer], left: Sequence[Thing]) -> dict[str, int]:
    """How many rucksacks lay in the forest, how many of them were reported, and how many other places were reported as
    a bag."""
    bags = answers_after(finds, answers, "bag")
    lay = [one for one in left if one["kind"] == "rucksack"]
    near = [[metres_from(one, bag, None) <= FOUND_WITHIN for bag in bags] for one in lay]
    return {
        "lay": len(lay),
        "found": sum(map(any, near)),
        "elsewhere": sum(not any(some) for some in zip(*near)) if lay else len(bags),
    }


def before_and_after(folder: Path, took_off: float) -> tuple[dict[str, Any], dict[str, Any]]:
    """What the second look changed: the finds of the search, or of both searches, and the ones that are left. If the
    drone never went back there are no answers, and all the finds are left."""
    path = folder / "answers.jsonl"
    answers = read_lines(path) if path.exists() else []
    finds, truth = read_lines(folder / "finds.jsonl"), json.loads((folder / "truth.json").read_text())
    return (
        {
            "asked": len(finds),
            "answers": len(answers),
            "walked": sum("walked" in answer for answer in answers),
            "bags": measure_bags(finds, answers, truth.get("left", ())),
            "finds_before": measure_finds(folder, took_off),
        },
        measure_finds(folder, took_off, answers),
    )


def markers_in(path: Path) -> dict[str, tuple[float, float]]:
    return find_markers(Image.open(path))


def measure_markers(folder: Path) -> dict[str, Any]:
    """The error of each marker when its pixel is converted to a place, with the true pose and with the drone's own."""
    log = read_log(folder / "flight.ulg")
    truth = json.loads((folder / "truth.json").read_text())["markers"]
    origin = middle_of(ElementTree.parse(folder / "world.sdf").getroot())
    camera = Camera(WIDTH, HEIGHT, FOV_DEG)
    track = true_track(log)
    sources = {"true": true_poses(log, CAMERA_ABOVE_FEET), "own": own_poses(log, origin, CAMERA_ABOVE_FEET)}
    speed_north, speed_east = (np.gradient(values, track.time) for values in (track.north, track.east))
    frames = [
        frame
        for frame in read_lines(folder / "frames.jsonl")
        if frame["time"] <= track.time[-1] and np.interp(frame["time"], track.time, track.altitude) >= 20
    ]
    with ProcessPoolExecutor(6) as pool:
        found = list(pool.map(markers_in, [folder / frame["file"] for frame in frames], chunksize=8))
    seen = []
    for frame, pixels in zip(frames, found):
        moment = frame["time"]
        poses = {source: at.at(moment) for source, at in sources.items()}
        velocity = [np.interp(moment, track.time, speed) for speed in (speed_north, speed_east)]
        for name, pixel in pixels.items():
            errors = {
                source: np.subtract(pixel_to_place(camera, pose, *pixel), truth[name]).tolist()
                for source, pose in poses.items()
            }
            seen.append({"time": moment, "marker": name, "pixel": pixel, "velocity": velocity} | errors)
    (folder / "markers.jsonl").write_text("".join(json.dumps(line) + "\n" for line in seen))

    result: dict[str, Any] = {}
    for source in sources:
        result[source] = {}
        for name in truth:
            errors = [np.hypot(*line[source]) for line in seen if line["marker"] == name]
            result[source][name] = {"pictures": len(errors)} | (
                {}
                if not errors
                else {"median_m": round(float(np.median(errors)), 3), "largest_m": round(float(np.max(errors)), 3)}
            )
    result["clock_shift_s"] = round(
        time_shift(np.array([line["true"] for line in seen]), np.array([line["velocity"] for line in seen])), 4
    )
    return result


def measure(folder: Path) -> Result:
    """Calculates all the numbers of one flight and writes them in result.json."""
    config = json.loads((folder / "config.json").read_text())
    route, log = MISSIONS[config["mission"]][1], read_log(folder / "flight.ulg")
    written = read_lines(folder / "flight.jsonl")
    left_route = when_it_left(written)
    result = measure_flight(log, route, config["altitude_m"], left_route)
    if result["flown"]:
        up: float
        up, down = time_in_air(log)  # type: ignore[assignment]  # it has flown, so it took off
        frames = [frame for frame in read_lines(folder / "frames.jsonl") if up <= frame["time"] <= (down or np.inf)]
        result["slowest_pace"] = round(pace_of(frames, written, result["landed"]), 2)
        lines = [line for line in written if "q" in line and up <= line["time"] <= (down or np.inf)]
        own = Track(*(np.array([line[name] for line in lines]) for name in ("time", "north", "east", "altitude")))
        result |= own_position(own, true_track(log))
        draw_route(folder / "route.png", true_track(log).between(up, down or np.inf), route)
        if result["landed"] and config["world"] == "markers":
            result["markers"] = measure_markers(folder)
        if config.get("lower_m"):  # also without a landing, because the finds from the search still count
            look, after = before_and_after(folder, up)
            trees = json.loads((folder / "truth.json").read_text()).get("trees", ())
            heights = (
                [float(line) for line in (folder / FROM).read_text().splitlines()]
                if (folder / FROM).exists()
                else [LOWER]
            )
            went_down = [event["time"] for event in written if event.get("event") == LOOKING_AGAIN[-1]]
            lowest = (
                measure_second_look(true_track(log), left_route, route[-1], trees, went_down, heights)
                if left_route
                else {}
            )
            result["second_look"] = {"lower_m": min(heights), "highest_m": max(heights)} | lowest | look
            result["searched_again"] = any(event.get("event") == SECOND_SEARCH[0] for event in written)
        if result["landed"] and config["mission"] == "search":
            result["search"] = measure_search(folder, route, config["altitude_m"])
            result["finds"] = after if config.get("lower_m") else measure_finds(folder, up)
    result["disturbed"] = was_disturbed(result, config["times_real_time"], written)
    result["wrong"] = what_is_wrong(
        result, config["times_real_time"], config["altitude_m"], config.get("problem") in CUT_SHORT
    )
    result["passed"] = not result["wrong"]
    write_at_once(folder / "result.json", json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path(sys.argv[1])), indent=2))
