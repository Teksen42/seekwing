"""People and things for the simulated worlds, built from simple shapes.

The functions return <visual> elements for a world file. Places are metres north and east of the origin. Gazebo calls
east x and north y, and angles are measured from east towards north.
"""

import re
from collections.abc import Callable, Sequence
from colorsys import hsv_to_rgb
from typing import Any, TypedDict, cast, overload

import numpy as np

from vision.drone.geometry import Place

# The same clothes as in simple_forest.py, so that the drawn forest and the simulator can be compared.
from vision.simulator.simple_forest import JACKETS, SHOES, SKIN, TROUSERS, Colour

# Clothes and skin that person() never has. Only stranger() uses them, and no model is trained on it.
OTHER_JACKETS = {
    "orange": (225, 105, 30),
    "purple": (105, 50, 125),
    "turquoise": (45, 150, 150),
    "beige": (185, 165, 125),
    "navy": (24, 32, 66),
    "olive": (96, 98, 52),
}
OTHER_TROUSERS = ((190, 175, 150), (55, 75, 50), (22, 28, 58), (125, 45, 40))
OTHER_SKIN = ((120, 80, 60), (230, 185, 160), (80, 55, 45))
BAG, OTHER_SHOES = (70, 85, 95), (150, 150, 145)
# person() has no hair. anybody(), which is used in training, and stranger() have these colours.
HAIR = ((38, 28, 24), (200, 168, 105), (135, 132, 130), (118, 58, 30))

WALKS = 1.3  # metres per second
# Metres: the radius of the circle that a person walks in. In the 7 s that the drone sees them it is nearly a line.
ROUND = 15

GLOW = "1 0 1"  # magenta, which nothing else in the worlds has. It looks the same in the sun and in the shade.

Spot = tuple[float, float, float]  # metres, usually east, north and up


class Walk(TypedDict):
    """The circle that a person walks in, from their place at the start (walking_at)."""

    speed: float
    radius: float
    heading: float
    turn: int


class Thing(TypedDict, total=False):
    """A person or a thing in the forest. Only a person has a jacket, and only someone who walks has walks."""

    kind: str
    north: float
    east: float
    colour: str
    jacket: str
    walks: Walk


class Truth(TypedDict, total=False):
    """truth.json: what is where in a world. The world with markers has only markers, as (north, east)."""

    persons: list[Thing]
    left: list[Thing]
    things: list[Thing]
    trees: list[list[float]]  # north, east, height and radius
    markers: dict[str, tuple[float, float]]


def as_light(colour: Colour) -> np.ndarray:
    """Converts sRGB pixel values to the linear light from 0 to 1 that Gazebo expects. Without this a black jacket is
    grey. The formula is from the sRGB standard."""
    share = np.clip(colour, 0, 255) / 255
    return np.where(share <= 0.04045, share / 12.92, ((share + 0.055) / 1.055) ** 2.4)


def shape(
    name: str,
    geometry: str,
    colour: Colour,
    east: float,
    north: float,
    up: float,
    turn: Sequence[float] = (0, 0, 0),
    glow: bool = False,
) -> str:
    rgb = " ".join(f"{value:.4f}" for value in as_light(colour))
    roll, pitch, yaw = turn
    look = (
        f"<ambient>{rgb} 1</ambient><diffuse>{rgb} 1</diffuse><specular>0 0 0 1</specular>"
        if not glow
        else "<ambient>0 0 0 1</ambient><diffuse>0 0 0 1</diffuse><specular>0 0 0 1</specular>"
        f"<emissive>{GLOW} 1</emissive>"
    )
    return f"""
        <visual name="{name}">
          <pose>{east:.3f} {north:.3f} {up:.3f} {roll:.3f} {pitch:.3f} {yaw:.3f}</pose>
          <geometry>{geometry}</geometry>
          <material>{look}</material>
        </visual>"""


def box(length: float, width: float, height: float) -> str:
    return f"<box><size>{length:.3f} {width:.3f} {height:.3f}</size></box>"


def capsule(length: float, radius: float) -> str:
    """length is the straight part. The two round ends are added to it."""
    return f"<capsule><radius>{radius:.3f}</radius><length>{length:.3f}</length></capsule>"


def cylinder(length: float, radius: float) -> str:
    return f"<cylinder><radius>{radius:.3f}</radius><length>{length:.3f}</length></cylinder>"


def ellipsoid(length: float, width: float, height: float) -> str:
    return f"<ellipsoid><radii>{length / 2:.3f} {width / 2:.3f} {height / 2:.3f}</radii></ellipsoid>"


def body_part(north: float, east: float, heading: float, glow: bool) -> Callable[..., str]:
    """Returns a function that places one part of a body."""
    c, s = np.cos(heading), np.sin(heading)

    def part(
        name: str,
        geometry: str,
        colour: Colour,
        along: float,
        aside: float,
        up: float,
        turn: float = 0.0,
        flat: bool = False,
    ) -> str:
        """along is metres towards the head, aside is metres to the left of the body."""
        pitch = np.pi / 2 if flat else 0  # a capsule stands upright by default
        return shape(
            f"person_{name}",
            geometry,
            colour,
            east + c * along - s * aside,
            north + s * along + c * aside,
            up,
            (0, pitch, heading + turn),
            glow,
        )

    return part


def person(
    rng: np.random.Generator, north: float, east: float, jacket: str | None = None, glow: bool = False
) -> tuple[str, str]:
    """An adult lying on the ground, 1.7 m from head to shoes. Also returns the colour of the jacket.

    With glow the whole person is magenta, so that their pixels can be counted. It is only for measuring.
    """
    chosen = list(JACKETS)[rng.integers(len(JACKETS))]
    jacket = jacket or chosen
    trousers = TROUSERS[rng.integers(len(TROUSERS))]
    part = body_part(north, east, rng.uniform(0, 2 * np.pi), glow)
    text = part("body", ellipsoid(0.72, 0.44, 0.24), JACKETS[jacket], 0.28, 0, 0.12)
    text += part("head", ellipsoid(0.24, 0.17, 0.2), SKIN, 0.74, 0, 0.11)
    for name, side in (("left", 1), ("right", -1)):
        spread = rng.uniform(0.02, 0.25)  # radians between the leg and the axis of the body
        hip, shoulder = 0.10, 0.18
        text += part(
            f"{name}_leg",
            capsule(0.68, 0.075),
            trousers,
            -0.38 * np.cos(spread),
            side * (hip + 0.38 * np.sin(spread)),
            0.08,
            -side * spread,
            flat=True,
        )
        text += part(
            f"{name}_shoe",
            box(0.12, 0.10, 0.2),
            SHOES,
            -0.80 * np.cos(spread),
            side * (hip + 0.80 * np.sin(spread)),
            0.1,
            -side * spread,
        )
        bent = rng.uniform(0.1, 0.9)
        text += part(
            f"{name}_arm",
            capsule(0.44, 0.055),
            JACKETS[jacket],
            0.48 - 0.27 * np.cos(bent),
            side * (shoulder + 0.27 * np.sin(bent)),
            0.07,
            -side * bent,
            flat=True,
        )
    return text, jacket


def dressed(rng: np.random.Generator) -> tuple[str, tuple[int, int, int], float]:
    """Draws clothes and direction from rng in the same order as person(), so that a seed gives the same clothes and
    direction in every posture."""
    jacket, trousers = list(JACKETS)[rng.integers(len(JACKETS))], TROUSERS[rng.integers(len(TROUSERS))]
    return jacket, trousers, rng.uniform(0, 2 * np.pi)


def on_two_feet(rng: np.random.Generator, north: float, east: float, stride: float, glow: bool) -> tuple[str, str]:
    """A person on their feet, 1.7 m tall. stride is the angle of each leg from vertical, one forwards and one
    backwards."""
    jacket, trousers, heading = dressed(rng)
    c, s = np.cos(heading), np.sin(heading)

    def part(name: str, geometry: str, colour: Colour, ahead: float, aside: float, up: float, tip: float = 0.0) -> str:
        return shape(
            f"person_{name}",
            geometry,
            colour,
            east + c * ahead - s * aside,
            north + s * ahead + c * aside,
            up,
            (0, tip, heading),
            glow,
        )

    text = part("body", ellipsoid(0.26, 0.44, 0.72), JACKETS[jacket], 0, 0, 1.12)
    text += part("head", ellipsoid(0.2, 0.17, 0.24), SKIN, 0.03, 0, 1.58)
    for name, side in (("left", 1), ("right", -1)):
        for limb, long, thick, colour, aside, top, swing in (
            ("leg", 0.83, 0.075, trousers, 0.1, 0.88, side * stride),
            ("arm", 0.55, 0.055, JACKETS[jacket], 0.24, 1.38, -side * stride + rng.uniform(0, 0.2)),
        ):
            text += part(
                f"{name}_{limb}",
                capsule(long - 2 * thick, thick),
                colour,
                long / 2 * np.sin(swing),
                side * aside,
                top - long / 2 * np.cos(swing),
                -swing,
            )
        text += part(
            f"{name}_shoe",
            box(0.26, 0.1, 0.1),
            SHOES,
            0.83 * np.sin(side * stride) + 0.05,
            side * 0.1,
            0.05 + 0.83 * (1 - np.cos(stride)),
        )
    return text, jacket


def standing(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    return on_two_feet(rng, north, east, 0.0, glow)


def walking(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A person in mid-step. The figure itself does not move, so the caller has to move it."""
    return on_two_feet(rng, north, east, 0.42, glow)


def sitting(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A person sitting on the ground, with the legs stretched out and the hands on the knees."""
    jacket, trousers, heading = dressed(rng)
    part = body_part(north, east, heading, glow)
    text = part("body", ellipsoid(0.28, 0.44, 0.66), JACKETS[jacket], -0.2, 0, 0.35)
    text += part("head", ellipsoid(0.2, 0.17, 0.24), SKIN, -0.16, 0, 0.78)
    for name, side in (("left", 1), ("right", -1)):
        text += part(f"{name}_leg", capsule(0.68, 0.075), trousers, 0.2, side * 0.11, 0.09, flat=True)
        text += part(f"{name}_shoe", box(0.1, 0.1, 0.24), SHOES, 0.66, side * 0.11, 0.12)
        text += part(f"{name}_arm", capsule(0.4, 0.055), JACKETS[jacket], 0.05, side * 0.2, 0.3, flat=True)
    return text, jacket


def stranger(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """Someone unlike person(): from a child of 1.2 m to an adult of 1.95 m, curled up on one side.

    Tests whether a trained model has learned what a person is, or only what person() looks like.
    """
    size = rng.uniform(0.7, 1.15)
    jacket = list(OTHER_JACKETS)[rng.integers(len(OTHER_JACKETS))]
    colour, trousers, skin, hair = (
        OTHER_JACKETS[jacket],
        *(some[rng.integers(len(some))] for some in (OTHER_TROUSERS, OTHER_SKIN, HAIR)),
    )
    put = body_part(north, east, rng.uniform(0, 2 * np.pi), glow)

    def part(
        name: str,
        make: Callable[..., str],
        measures: Sequence[float],
        colour: Colour,
        along: float,
        aside: float,
        up: float,
        turn: float = 0.0,
    ) -> str:
        return put(
            name,
            make(*(size * m for m in measures)),
            colour,
            size * along,
            size * aside,
            size * up,
            turn,
            flat=make is capsule,
        )

    def limb(
        name: str, colour: Colour, start: np.ndarray, angle: float, length: float, thick: float, up: float
    ) -> tuple[str, np.ndarray]:
        """An arm or a leg from start, and where it ends. The angle is measured from the feet towards the front."""
        way = np.array([-np.cos(angle), np.sin(angle)])
        middle, end = start + way * length / 2, start + way * length
        return part(
            name, capsule, (length - thick, thick / 2), colour, *cast(Place, middle), up, np.arctan2(way[1], way[0])
        ), end

    text = part("chest", capsule, (0.28, 0.17), colour, 0.14, 0, 0.17)
    text += part("hip", ellipsoid, (0.36, 0.32, 0.3), trousers, -0.20, 0.02, 0.16)
    text += part("head", ellipsoid, (0.22, 0.19, 0.2), skin, 0.56, 0.05, 0.12)
    text += part("hair", ellipsoid, (0.21, 0.17, 0.2), hair, 0.60, 0.01, 0.15)
    for side, up in (("lower", 0.07), ("upper", 0.2)):
        fold = rng.uniform(0.9, 1.9)
        thigh, knee = limb(f"{side}_thigh", trousers, np.array([-0.24, 0.05]), fold, 0.44, 0.15, up)
        shin, foot = limb(f"{side}_shin", trousers, knee, fold - rng.uniform(1.2, 2.1), 0.42, 0.11, up)
        arm, elbow = limb(f"{side}_arm", colour, np.array([0.30, 0.08]), rng.uniform(1.0, 2.2), 0.30, 0.10, up)
        hand, _ = limb(f"{side}_hand", colour, elbow, rng.uniform(2.0, 3.6), 0.26, 0.08, up)
        text += (
            thigh
            + shin
            + arm
            + hand
            + part(f"{side}_shoe", ellipsoid, (0.25, 0.1, 0.1), OTHER_SHOES, *cast(Place, foot), up)
        )
    if rng.random() < 0.5:
        text += part("bag", box, (0.42, 0.2, 0.3), BAG, 0.12, -0.27, 0.16)
    return text, jacket


# Three things that are not a person. They lie where the person would, in the colours of the jackets, to test whether a
# trained model recognises people or takes any smooth thing of that size for one.


def heap(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """The parts of a person, scattered within an arm's length, so that they no longer form a body."""
    text, jacket = person(rng, north, east, glow=glow)

    def thrown(match: re.Match[str]) -> str:
        *_, up, roll, pitch, _ = map(float, match[1].split())
        away, way = 0.45 * np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
        return (
            f"<pose>{east + away * np.cos(way):.3f} {north + away * np.sin(way):.3f} {up:.3f} "
            f"{roll:.3f} {pitch:.3f} {rng.uniform(0, 2 * np.pi):.3f}</pose>"
        )

    return re.sub("<pose>(.*?)</pose>", thrown, text), jacket


def rucksack(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A large hiking rucksack, 0.7 m long, lying on its back with a rolled mat across the top."""
    colour, mat = list(JACKETS)[rng.integers(len(JACKETS))], TROUSERS[rng.integers(len(TROUSERS))]
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    text = part("bag", box(0.52, 0.32, 0.22), cloth, 0, 0, 0.11)
    text += part("front", ellipsoid(0.5, 0.3, 0.2), cloth, 0, 0, 0.22)
    text += part("lid", ellipsoid(0.24, 0.34, 0.24), 0.8 * cloth, 0.28, 0, 0.16)
    text += part("mat", capsule(0.4, 0.07), mat, 0.42, 0, 0.1, np.pi / 2, flat=True)
    for name, side in (("left", 1), ("right", -1)):
        text += part(f"{name}_pocket", ellipsoid(0.28, 0.12, 0.18), 0.8 * cloth, -0.08, side * 0.19, 0.1)
        text += part(f"{name}_strap", box(0.4, 0.05, 0.02), SHOES, -0.02, side * 0.1, 0.32)
    return text, colour


def tarpaulin(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A tarpaulin on the ground with a few folds in it, from 1.2 x 0.8 to 2.2 x 1.5 m."""
    colour, length, width = list(JACKETS)[rng.integers(len(JACKETS))], rng.uniform(1.2, 2.2), rng.uniform(0.8, 1.5)
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    text = part("sheet", box(length, width, 0.03), cloth, 0, 0, 0.02)
    for i in range(rng.integers(3, 6)):
        text += part(
            f"fold_{i}",
            ellipsoid(rng.uniform(0.4, 0.9) * width, rng.uniform(0.08, 0.2), rng.uniform(0.08, 0.2)),
            cloth * rng.uniform(0.85, 1),
            rng.uniform(-0.35, 0.35) * length,
            rng.uniform(-0.2, 0.2) * width,
            0.04,
            rng.uniform(0, np.pi),
        )
    text += part(
        "corner", box(0.35 * width, 0.35 * width, 0.04), 0.8 * cloth, 0.4 * length, 0.3 * width, 0.05, np.pi / 4
    )
    return text, colour


def odd_thing(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """Two to six shapes on top of each other, never the same twice. Only for training, so that the model learns what a
    person is and cannot memorise every other object."""
    colours = [np.array(some) for some in (*JACKETS.values(), *TROUSERS)]
    colour = list(JACKETS)[rng.integers(len(JACKETS))]
    cloth = [np.array(JACKETS[colour]), colours[rng.integers(len(colours))]]
    part, text = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), ""
    for i in range(rng.integers(2, 7)):
        long, wide, high = rng.uniform(0.2, 1.1), rng.uniform(0.08, 0.5), rng.uniform(0.05, 0.4)
        kind = rng.integers(4)
        shapes = box(long, wide, high), ellipsoid(long, wide, high), capsule(long, wide / 4), cylinder(long, wide / 4)
        text += part(
            f"part_{i}",
            shapes[kind],
            cloth[int(rng.random() < 0.4)] * rng.uniform(0.8, 1),
            *rng.uniform(-0.45, 0.45, 2),
            high / 2 if kind < 2 else wide / 4,
            rng.uniform(0, np.pi),
            flat=kind > 1,
        )
    return text, colour


# For training only: people and bags that are different every time, so that a model does not just learn the few figures
# above.


def cloth(rng: np.random.Generator) -> np.ndarray:
    """A random colour of cloth: from black to white, and from grey to bright."""
    return 255 * np.array(hsv_to_rgb(rng.random(), rng.random() ** 1.5, rng.uniform(0.08, 0.95)))


def as_turns(along: np.ndarray, aside: np.ndarray, up: np.ndarray) -> tuple[float, float, float]:
    """The rotation that Gazebo needs (roll, pitch and yaw) for a shape whose own axes point in these directions."""
    return np.arctan2(aside[2], up[2]), -np.arcsin(np.clip(along[2], -1, 1)), np.arctan2(along[1], along[0])


def bent(back: np.ndarray, front: np.ndarray, angle: float) -> np.ndarray:
    """The direction of a limb: towards the feet at angle 0, and straight ahead at a quarter of a turn."""
    return np.cos(angle) * back + np.sin(angle) * front


def as_shapes(
    parts: list[tuple[Any, ...]],
    axes: tuple[np.ndarray, np.ndarray, np.ndarray],
    size: float,
    turn: float,
    north: float,
    east: float,
    glow: bool,
) -> str:
    """The parts of a person as SDF. They are made around the hip, and are turned, scaled and put on the ground here."""
    # The lowest part touches the ground, even when the person sits on a stump or lies on their bag.
    low = min(
        min(start[2], start[2] if end is None else end[2]) - (thick if end is not None else min(thick)) / 2
        for *_, start, end, thick in parts
    )
    middle = np.mean([start for *_, start, _, _ in parts], axis=0) * (1, 1, 0) + (0, 0, low)
    text = ""
    around = np.array([[np.cos(turn), -np.sin(turn), 0], [np.sin(turn), np.cos(turn), 0], [0, 0, 1]])
    for name, kind, colour, start, end, thick in parts:
        if end is not None:
            way, long = around @ (end - start), np.linalg.norm(end - start)
            geometry, turns = (
                capsule(size * max(long - thick / 2, 0.01), size * thick / 2),
                (0, np.arccos(np.clip(way[2] / long, -1, 1)), np.arctan2(way[1], way[0])),
            )
        else:
            geometry, turns = (
                (box if kind == "box" else ellipsoid)(*(size * np.array(thick))),
                as_turns(*(around @ axis for axis in axes)),
            )
        put = size * (around @ ((start if end is None else (start + end) / 2) - middle)) + (east, north, 0)
        text += shape(f"person_{name}", geometry, colour, *cast(Spot, put), turns, glow)
    return text


def anybody(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A different person every time: from 1.1 to 1.95 m tall, thin or stout, lying on any side, sitting, crouching or
    standing, with random joint angles and clothes. The lengths below are for a person of 1.7 m."""
    size, stout = rng.uniform(0.65, 1.15), rng.uniform(0.8, 1.3)
    does = cast(str, rng.choice(["lies", "sits", "crouches", "stands"], p=[0.55, 0.15, 0.1, 0.2]))
    roll, lean = rng.uniform(-np.pi, np.pi), rng.uniform(-0.2, 0.6) if does != "stands" else rng.uniform(-0.05, 0.15)
    if does == "lies":  # with the head to the east, on the back when roll is 0
        head, front = np.array([1.0, 0, 0]), np.array([0, -np.sin(roll), np.cos(roll)])
    else:
        head, front = np.array([np.sin(lean), 0, np.cos(lean)]), np.array([np.cos(lean), 0, -np.sin(lean)])
    side = np.cross(front, head)
    thigh_bend, knee_bend = {
        "lies": ((0, 1.9), (0, 2.2)),
        "sits": ((1.3, 2.3), (0, 2.0)),
        "crouches": ((1.7, 2.3), (1.9, 2.5)),
        "stands": ((-0.3, 0.4), (0, 0.3)),
    }[does]
    jacket, trousers, shoes = cloth(rng), cloth(rng), cloth(rng)
    skin = np.array((62, 42, 34)) + rng.random() * (np.array((238, 198, 172)) - (62, 42, 34))
    forearm, shin = (skin if rng.random() < share else worn for share, worn in ((0.25, jacket), (0.15, trousers)))
    on_head = (
        jacket
        if rng.random() < 0.2
        else cloth(rng)
        if rng.random() < 0.25
        else np.array(HAIR[rng.integers(len(HAIR))]) * rng.uniform(0.6, 1.2)
    )
    parts: list[tuple[Any, ...]] = []

    def limb(
        name: str, colour: np.ndarray, start: np.ndarray, way: np.ndarray, length: float, thick: float
    ) -> np.ndarray:
        end = start + way / np.linalg.norm(way) * length
        if does == "lies":
            end[2] = max(end[2], thick / 2)  # not below the ground
        parts.append((name, "limb", colour, start, end, thick))
        return end

    hip = np.zeros(3) if does != "lies" else np.array([0, 0, 0.13])
    neck = hip + 0.5 * head
    parts.append(("body", "round", jacket, hip + 0.27 * head, None, (0.66, 0.42 * stout, 0.25 * stout)))
    parts.append(("hip", "round", trousers, hip, None, (0.3, 0.34 * stout, 0.23 * stout)))
    nod = bent(head, front, rng.uniform(-0.2, 0.6))
    parts.append(("head", "round", skin, neck + 0.17 * nod, None, (0.24, 0.17, 0.2)))
    parts.append(("on_head", "round", on_head, neck + 0.2 * nod - 0.03 * front, None, (0.22, 0.19, 0.2)))
    for name, way in (("left", 1), ("right", -1)):
        fold, spread = rng.uniform(*thigh_bend) * (rng.random() if does == "lies" else 1), rng.uniform(0, 0.35)
        knee = limb(
            f"{name}_thigh",
            trousers,
            hip + way * 0.1 * side,
            bent(-head, front, fold) + way * spread * side,
            0.42,
            0.16 * stout,
        )
        foot = limb(
            f"{name}_shin",
            shin,
            knee,
            bent(-head, front, fold - rng.uniform(*knee_bend) * (rng.random() if does == "lies" else 1))
            + 0.5 * way * spread * side,
            0.42,
            0.12 * stout,
        )
        parts.append((f"{name}_shoe", "round", shoes, foot, None, (0.12, 0.11, 0.26)))
        lift, spread = rng.uniform(-0.4, 2.6) * rng.random(), rng.uniform(0.05, 0.9)
        elbow = limb(
            f"{name}_arm",
            jacket,
            neck + way * 0.18 * stout * side - 0.05 * head,
            bent(-head, front, lift) + way * spread * side,
            0.29,
            0.11 * stout,
        )
        hand = limb(
            f"{name}_forearm",
            forearm,
            elbow,
            bent(-head, front, lift + rng.uniform(0, 2.2)) + way * rng.uniform(-0.8, 0.5) * side,
            0.26,
            0.09 * stout,
        )
        parts.append((f"{name}_hand", "round", skin, hand, None, (0.16, 0.08, 0.05)))
    if rng.random() < 0.2:
        parts.append(("bag", "box", cloth(rng), hip + 0.3 * head - 0.24 * front, None, (0.45, 0.3, 0.2)))

    return as_shapes(parts, (head, side, front), size, rng.uniform(0, 2 * np.pi), north, east, glow), does


def any_bag(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A rucksack or a sports bag, different every time: from 0.35 to 0.8 m long, lying or on end, with or without a
    mat, pockets and straps."""
    size, colour = rng.uniform(0.35, 0.8), cloth(rng)
    other = cloth(rng) if rng.random() < 0.5 else 0.8 * colour
    wide, deep, stands = rng.uniform(0.5, 0.75) * size, rng.uniform(0.3, 0.5) * size, rng.random() < 0.35
    turn = rng.uniform(0, 2 * np.pi)
    around = np.array([[np.cos(turn), -np.sin(turn), 0], [np.sin(turn), np.cos(turn), 0], [0, 0, 1]])
    along, aside, up = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]] if stands else np.eye(3)) @ around.T
    text, make = "", (box, ellipsoid)[rng.integers(2)]
    parts: list[tuple[str, Callable[..., str], tuple[float, ...], Colour, Spot]] = [
        ("bag", make, (size, wide, deep), colour, (0, 0, 0)),
        ("front", ellipsoid, (0.9 * size, 0.9 * wide, 0.8 * deep), colour, (0, 0, 0.4 * deep)),
        ("lid", ellipsoid, (0.4 * size, wide, deep), other, (0.45 * size, 0, 0.1 * deep)),
    ]
    parts += [
        (
            f"pocket_{i}",
            ellipsoid,
            (0.45 * size, 0.3 * wide, 0.7 * deep),
            other,
            (rng.uniform(-0.3, 0.1) * size, way * 0.55 * wide, 0),
        )
        for i, way in enumerate((-1, 1))
        if rng.random() < 0.6
    ]
    parts += [
        (f"strap_{i}", box, (0.8 * size, 0.05, 0.02), SHOES, (0, way * 0.28 * wide, 0.82 * deep))
        for i, way in enumerate((-1, 1))
        if rng.random() < 0.6
    ]
    if rng.random() < 0.5:
        parts.append(
            ("mat", ellipsoid, (0.16, rng.uniform(0.9, 1.4) * wide, 0.16), cloth(rng), (0.6 * size, 0, 0.2 * deep))
        )
    lift = size / 2 if stands else deep / 2
    for name, make, measures, dye, place in parts:
        put = np.column_stack((along, aside, up)) @ place + (east, north, lift)
        text += shape(
            f"person_{name}",
            make(*measures),
            dye,
            *cast(Place, put[:2]),
            max(put[2], 0.03),
            as_turns(along, aside, up),
            glow,
        )
    return text, "bag"


def any_seat(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A chair, a stool or a small table, different every time: cloth or a plate on a frame of thin tubes. It stands, has
    tipped over, or is folded flat."""
    long, wide, high = rng.uniform((0.3, 0.3, 0.25), (0.65, 0.65, 0.6))
    dye, tube, radius = cloth(rng), np.full(3, rng.uniform(20, 210)), rng.uniform(0.008, 0.025)
    folded, falls = rng.random() < 0.5, rng.choice(["not", "back", "side"], p=[0.3, 0.35, 0.35])
    lean = rng.uniform(-0.1, 0.3) if folded else rng.uniform(1.0, 1.9)  # of the back, from the plane of the seat
    tubes: list[tuple[Any, np.ndarray]]
    plates, tubes = [("seat", (long, wide, 0.03), dye, np.zeros(3), 0.0)], []
    if rng.random() < 0.75:
        tall = rng.uniform(0.3, 0.6)
        way = np.array([np.cos(lean), 0, np.sin(lean)])
        plates.append(("back", (tall, wide, 0.03), 0.9 * dye, (long / 2, 0, 0) + way * tall / 2, lean))
        tubes += [((long / 2, side * wide / 2, 0), (long / 2, side * wide / 2, 0) + way * tall) for side in (-1, 1)]
    down = rng.uniform(1.4, 1.75) if folded else rng.uniform(-0.5, 0.5)  # of the legs, from straight down
    for end in (-1, 1):
        for side in (-1, 1):
            top = np.array([end * 0.45 * long, side * 0.5 * wide, -0.02])
            tubes.append((top, top + high * np.array([-end * np.sin(down), 0, -np.cos(down)])))
    if falls == "not" or folded:
        tilt = np.eye(3)
    else:  # a quarter of a turn around one of the two axes on the ground, or a little less
        turn = rng.choice([-1, 1]) * rng.uniform(1.1, np.pi / 2)
        c, s = np.cos(turn), np.sin(turn)
        tilt = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]] if falls == "back" else [[1, 0, 0], [0, c, -s], [0, s, c]])
    c, s = np.cos(heading := rng.uniform(0, 2 * np.pi)), np.sin(heading)
    around = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ tilt
    corners = np.array([(a * long / 2, b * wide / 2, 0) for a in (-1, 1) for b in (-1, 1)])
    points = np.vstack([corners, *tubes]) @ around.T
    move = np.array([east, north, 0.02 - points[:, 2].min()]) - np.array([*points[:, :2].mean(axis=0), 0])
    text = ""
    for name, measures, colour, place, bend in plates:
        c, s = np.cos(bend), np.sin(bend)
        axes = around @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        text += shape(
            f"person_{name}", box(*measures), colour, *cast(Spot, around @ place + move), as_turns(*axes.T), glow
        )
    for i, (start, end) in enumerate(tubes):
        way, length = around @ (np.asarray(end) - start), np.linalg.norm(np.asarray(end) - start)
        turns = 0, np.arccos(np.clip(way[2] / length, -1, 1)), np.arctan2(way[1], way[0])
        middle = around @ ((np.asarray(start) + end) / 2) + move
        text += shape(f"person_tube_{i}", capsule(length, radius), tube, *cast(Spot, middle), turns, glow)
    return text, "seat"


# Three more things, never used in training, to test whether a model generalises.


def sacks(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A pile of two to four full rubbish sacks, each with a knot on top."""
    colour = list(JACKETS)[rng.integers(len(JACKETS))]
    part, cloth, text = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour]), ""
    for i in range(rng.integers(2, 5)):
        along, aside, size = *rng.uniform(-0.4, 0.4, 2), rng.uniform(0.45, 0.65)
        text += part(
            f"sack_{i}",
            ellipsoid(size, 0.8 * size, 0.7 * size),
            cloth * rng.uniform(0.85, 1),
            along,
            aside,
            0.3 * size,
            rng.uniform(0, np.pi),
        )
        text += part(f"knot_{i}", ellipsoid(0.1, 0.1, 0.14), 0.8 * cloth, along, aside, 0.68 * size)
    return text, colour


def chair(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A folding chair that has tipped over: a seat and a back of cloth, and a frame of thin tubes."""
    colour, tube = list(JACKETS)[rng.integers(len(JACKETS))], (120, 122, 125)
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    text = part("seat", box(0.5, 0.5, 0.03), cloth, -0.25, 0, 0.12)
    text += part("back", box(0.45, 0.5, 0.03), 0.9 * cloth, 0.27, 0, 0.2)
    for name, side in (("left", 1), ("right", -1)):
        text += part(f"{name}_side", capsule(1.0, 0.015), tube, 0, side * 0.27, 0.16, flat=True)
        text += part(
            f"{name}_leg", capsule(0.7, 0.015), tube, -0.25, side * 0.24, 0.08, side * rng.uniform(0.5, 0.9), flat=True
        )
    return text, colour


def tent(rng: np.random.Generator, north: float, east: float, glow: bool = False) -> tuple[str, str]:
    """A small one-person tent, 2.1 m long, with a porch and four pegs."""
    colour = list(JACKETS)[rng.integers(len(JACKETS))]
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    width = rng.uniform(0.8, 1.1)
    text = part("room", ellipsoid(2.1, width, 1.0), cloth, 0, 0, 0)
    text += part("porch", ellipsoid(0.7, 0.8 * width, 0.7), 0.8 * cloth, 0.75, 0, 0)
    text += part("pole", capsule(1.5, 0.02), (120, 122, 125), 0, 0, 0.49, flat=True)
    for i, (along, aside) in enumerate(((0.9, 0.5), (0.9, -0.5), (-0.9, 0.5), (-0.9, -0.5))):
        text += part(f"peg_{i}", box(0.12, 0.03, 0.03), SHOES, along, aside * width, 0.02)
    return text, colour


def is_free(place: Sequence[float], keep_free: Sequence[tuple[float, float, float]]) -> bool:
    """Whether a place is outside all the circles in keep_free, a list of (north, east, radius in metres)."""
    return all(np.hypot(place[0] - north, place[1] - east) >= metres for north, east, metres in keep_free)


def scatter(
    rng: np.random.Generator,
    number: int,
    north: tuple[float, float],
    east: tuple[float, float],
    keep_free: Sequence[tuple[float, float, float]],
) -> list[Place]:
    places: list[Place] = []
    while len(places) < number:
        place = float(rng.uniform(*north)), float(rng.uniform(*east))
        if is_free(place, keep_free):
            places.append(place)
    return places


def between(rng: np.random.Generator, dull: tuple[int, int, int], bright: tuple[int, int, int]) -> np.ndarray:
    """A random colour between the two, usually close to the dull one."""
    return np.array(dull) + rng.random() ** 3 * (np.array(bright) - dull)


def stone(rng: np.random.Generator, north: float, east: float, name: str) -> str:
    length = rng.uniform(0.3, 1.2)
    width = length * rng.uniform(0.6, 0.9)
    return shape(
        name,
        ellipsoid(length, width, 0.6 * width),
        between(rng, (92, 88, 76), (150, 144, 128)),
        east,
        north,
        0.1 * width,
        (0, 0, rng.uniform(0, np.pi)),
    )


def log(rng: np.random.Generator, north: float, east: float, name: str) -> str:
    radius = rng.uniform(0.10, 0.18)
    return shape(
        name,
        cylinder(rng.uniform(2, 5), radius),
        between(rng, (84, 72, 56), (138, 124, 100)),
        east,
        north,
        0.8 * radius,
        (0, np.pi / 2, rng.uniform(0, np.pi)),
    )


def bush(rng: np.random.Generator, north: float, east: float, name: str) -> str:
    """A bush of five round tufts, green or withered."""
    colour = between(rng, (62, 84, 38), (150, 112, 52))
    text = ""
    for i in range(5):
        size = rng.uniform(0.4, 0.9)
        text += shape(
            f"{name}_{i}",
            ellipsoid(size, size, 0.8 * size),
            colour * rng.uniform(0.8, 1.2),
            east + rng.uniform(-0.5, 0.5),
            north + rng.uniform(-0.5, 0.5),
            0.3 * size,
        )
    return text


def bench(rng: np.random.Generator, north: float, east: float, name: str) -> str:
    """A bench: a seat, a back and two legs."""
    wood, turn = np.array((128, 98, 66)) * rng.uniform(0.8, 1.2), rng.uniform(0, 2 * np.pi)
    c, s = np.cos(turn), np.sin(turn)
    text = ""
    for part, size, aside, along, up in (
        ("seat", (1.7, 0.42, 0.05), 0, 0, 0.45),
        ("back", (1.7, 0.05, 0.35), 0.24, 0, 0.75),
        ("leg_1", (0.08, 0.4, 0.43), 0, 0.7, 0.215),
        ("leg_2", (0.08, 0.4, 0.43), 0, -0.7, 0.215),
    ):
        text += shape(
            f"{name}_{part}",
            box(*size),
            wood,
            east + c * along - s * aside,
            north + s * along + c * aside,
            up,
            (0, 0, turn),
        )
    return text


def walk_around(model: str, truth: Thing, middle: Place) -> tuple[str, Walk]:
    """Makes the person in this forest walk in a circle, so that they are still in the forest when the drone comes.

    model is the text of all the models. Returns the new text, and the numbers that walking_at needs, for truth.json.
    """
    start = truth["north"], truth["east"]
    # Radians from east towards north.
    heading = float(
        re.search(r'name="person_body">\s*<pose>(.*?)</pose>', model)[1].split()[-1]  # type: ignore[index]
    )
    turn = turn_towards(middle, start, heading)
    before, rest = model.split('<model name="person">')
    body, after = rest.split("</model>", 1)
    body = re.sub(
        r"<pose>(\S+) (\S+) ",
        lambda pose: f"<pose>{float(pose[1]) - start[1]:.3f} {float(pose[2]) - start[0]:.3f} ",
        body,
    )
    body = body.replace("<static>true</static>", f"<pose>{start[1]} {start[0]} 0 0 0 0</pose>").replace(
        '<link name="link">', '<link name="link"><gravity>false</gravity>'
    )
    body += f"""  <plugin filename="gz-sim-velocity-control-system" name="gz::sim::systems::VelocityControl">
        <initial_linear>{WALKS * np.cos(heading):.4f} {WALKS * np.sin(heading):.4f} 0</initial_linear>
        <initial_angular>0 0 {turn * WALKS / ROUND:.5f}</initial_angular>
      </plugin>
    """
    return f'{before}<model name="person">{body}</model>{after}', {
        "speed": WALKS,
        "radius": ROUND,
        "heading": round(heading, 4),
        "turn": turn,
    }


def turn_towards(middle: Place, start: Place | np.ndarray, heading: float, radius: float = ROUND) -> int:
    """1 or -1: the way the circle turns towards the middle of the forest, so that they stay in it."""
    return max((1, -1), key=lambda side: -np.hypot(*np.subtract(middle_of_round(start, heading, side, radius), middle)))


def middle_of_round(start: Place | np.ndarray, heading: float, turn: int, radius: float) -> Place:
    return start[0] + turn * radius * np.cos(heading), start[1] - turn * radius * np.sin(heading)


def walking_at(start: Place, walks: Walk, time: float) -> Place:
    """The place north and east of a person who walks, at this time."""
    return cast(Place, tuple(map(float, way_of(start, walks, time))))


@overload
def way_of(start: Place | np.ndarray, walks: Walk, times: float) -> Place: ...
@overload
def way_of(start: Place | np.ndarray, walks: Walk, times: np.ndarray) -> tuple[np.ndarray, np.ndarray]: ...
def way_of(
    start: Place | np.ndarray, walks: Walk, times: float | np.ndarray
) -> tuple[float | np.ndarray, float | np.ndarray]:
    """The same for many times at once."""
    radius = walks["turn"] * walks["radius"]
    now = walks["heading"] + walks["speed"] / radius * times
    return (
        start[0] + radius * (np.cos(walks["heading"]) - np.cos(now)),
        start[1] - radius * (np.sin(walks["heading"]) - np.sin(now)),
    )
