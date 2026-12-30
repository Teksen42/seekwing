"""What lies on the ground: a person, and things that are not a person. Built from simple shapes.

Every function returns <visual> elements, all in metres north and east from the middle of the
world. Gazebo calls east x and north y, and turns are measured from east towards north.
"""

import re
from colorsys import hsv_to_rgb

import numpy as np

# The same clothes as in simple_forest.py, so the drawn forest and the simulator can be compared.
from simple_forest import JACKETS, SHOES, SKIN, TROUSERS

# Nothing here is on the usual person. No model has seen any of it.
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
HAIR = ((38, 28, 24), (200, 168, 105), (135, 132, 130), (118, 58, 30))
BAG, OTHER_SHOES = (70, 85, 95), (150, 150, 145)

WALKS = 1.3  # metres in a second
ROUND = 15  # metres from the middle of the circle to someone who walks in it. In the 7 s the drone sees them it is nearly a line.

GLOW = "1 0 1"  # magenta, which nothing else here has. It is the same in the sun and in the shade.


def as_light(colour):
    """Gazebo wants the colour of a shape as amounts of light, from 0 to 1, and not as the numbers
    in a picture. Without this a black jacket is grey. The formula is the one in the sRGB standard.
    """
    share = np.clip(colour, 0, 255) / 255
    return np.where(share <= 0.04045, share / 12.92, ((share + 0.055) / 1.055) ** 2.4)


def shape(name, geometry, colour, east, north, up, turn=(0, 0, 0), glow=False):
    rgb = " ".join(f"{value:.4f}" for value in as_light(colour))
    roll, pitch, yaw = turn
    look = (
        f"<ambient>{rgb} 1</ambient><diffuse>{rgb} 1</diffuse><specular>0 0 0 1</specular>"
        if not glow
        else f"<ambient>0 0 0 1</ambient><diffuse>0 0 0 1</diffuse><specular>0 0 0 1</specular><emissive>{GLOW} 1</emissive>"
    )
    return f"""
        <visual name="{name}">
          <pose>{east:.3f} {north:.3f} {up:.3f} {roll:.3f} {pitch:.3f} {yaw:.3f}</pose>
          <geometry>{geometry}</geometry>
          <material>{look}</material>
        </visual>"""


def box(length, width, height):
    return f"<box><size>{length:.3f} {width:.3f} {height:.3f}</size></box>"


def capsule(length, radius):
    """length is the straight part. The two round ends come on top of it."""
    return f"<capsule><radius>{radius:.3f}</radius><length>{length:.3f}</length></capsule>"


def cylinder(length, radius):
    return f"<cylinder><radius>{radius:.3f}</radius><length>{length:.3f}</length></cylinder>"


def ellipsoid(length, width, height):
    return f"<ellipsoid><radii>{length / 2:.3f} {width / 2:.3f} {height / 2:.3f}</radii></ellipsoid>"


def body_part(north, east, heading, glow):
    """A function that puts one part of a body in its place."""
    c, s = np.cos(heading), np.sin(heading)

    def part(name, geometry, colour, along, aside, up, turn=0.0, flat=False):
        """along is metres towards the head, aside is metres to the left of the body."""
        pitch = np.pi / 2 if flat else 0  # a capsule stands up until it is tipped over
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


def person(rng, north, east, jacket=None, glow=False):
    """A grown person who lies on the ground, 1.7 m from head to shoes. Returns the jacket too.

    One who glows is easy to count the pixels of, and is only for measuring.
    """
    chosen = list(JACKETS)[rng.integers(len(JACKETS))]
    jacket = jacket or chosen
    trousers = TROUSERS[rng.integers(len(TROUSERS))]
    part = body_part(north, east, rng.uniform(0, 2 * np.pi), glow)
    text = part("body", ellipsoid(0.72, 0.44, 0.24), JACKETS[jacket], 0.28, 0, 0.12)
    text += part("head", ellipsoid(0.24, 0.17, 0.2), SKIN, 0.74, 0, 0.11)
    for name, side in (("left", 1), ("right", -1)):
        spread = rng.uniform(0.02, 0.25)  # radians between the leg and the line of the body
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


def dressed(rng):
    """The same clothes and direction as person() takes from the same numbers."""
    jacket, trousers = list(JACKETS)[rng.integers(len(JACKETS))], TROUSERS[rng.integers(len(TROUSERS))]
    return jacket, trousers, rng.uniform(0, 2 * np.pi)


def on_two_feet(rng, north, east, stride, glow):
    """1.7 m tall. stride is the angle of each leg from straight down, one to the front and one to the back."""
    jacket, trousers, heading = dressed(rng)
    c, s = np.cos(heading), np.sin(heading)

    def part(name, geometry, colour, ahead, aside, up, tip=0.0):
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


def standing(rng, north, east, glow=False):
    return on_two_feet(rng, north, east, 0.0, glow)


def walking(rng, north, east, glow=False):
    """In the middle of a step. Whoever takes the pictures has to move them."""
    return on_two_feet(rng, north, east, 0.42, glow)


def sitting(rng, north, east, glow=False):
    """On the ground, with the legs stretched out and the hands on the knees."""
    jacket, trousers, heading = dressed(rng)
    part = body_part(north, east, heading, glow)
    text = part("body", ellipsoid(0.28, 0.44, 0.66), JACKETS[jacket], -0.2, 0, 0.35) + part(
        "head", ellipsoid(0.2, 0.17, 0.24), SKIN, -0.16, 0, 0.78
    )
    for name, side in (("left", 1), ("right", -1)):
        text += part(f"{name}_leg", capsule(0.68, 0.075), trousers, 0.2, side * 0.11, 0.09, flat=True)
        text += part(f"{name}_shoe", box(0.1, 0.1, 0.24), SHOES, 0.66, side * 0.11, 0.12)
        text += part(f"{name}_arm", capsule(0.4, 0.055), JACKETS[jacket], 0.05, side * 0.2, 0.3, flat=True)
    return text, jacket


def stranger(rng, north, east, glow=False):
    """Someone unlike the usual person: from a child of 1.2 m to a tall one of 1.95 m, curled up on one side.

    It is for asking whether a trained model has learned what a person is, or only what person() looks like.
    """
    size = rng.uniform(0.7, 1.15)
    jacket = list(OTHER_JACKETS)[rng.integers(len(OTHER_JACKETS))]
    colour, trousers, skin, hair = (
        OTHER_JACKETS[jacket],
        *(some[rng.integers(len(some))] for some in (OTHER_TROUSERS, OTHER_SKIN, HAIR)),
    )
    put = body_part(north, east, rng.uniform(0, 2 * np.pi), glow)

    def part(name, make, measures, colour, along, aside, up, turn=0.0):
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

    def limb(name, colour, start, angle, length, thick, up):
        """A stretched part from start, and where it ends. The angle is from the feet towards the front."""
        way = np.array([-np.cos(angle), np.sin(angle)])
        middle, end = start + way * length / 2, start + way * length
        return part(name, capsule, (length - thick, thick / 2), colour, *middle, up, np.arctan2(way[1], way[0])), end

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
        text += thigh + shin + arm + hand + part(f"{side}_shoe", ellipsoid, (0.25, 0.1, 0.1), OTHER_SHOES, *foot, up)
    if rng.random() < 0.5:
        text += part("bag", box, (0.42, 0.2, 0.3), BAG, 0.12, -0.27, 0.16)
    return text, jacket


# Three things that are not a person. They lie where the person would, in the colours of the jackets, for asking
# whether a trained model knows a person or takes any smooth thing of that size for one.


def heap(rng, north, east, glow=False):
    """The parts of a person, but thrown about within an arm's length, so that they no longer make a body."""
    text, jacket = person(rng, north, east, glow=glow)

    def thrown(match):
        *_, up, roll, pitch, _ = map(float, match[1].split())
        away, way = 0.45 * np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
        return (
            f"<pose>{east + away * np.cos(way):.3f} {north + away * np.sin(way):.3f} {up:.3f} "
            f"{roll:.3f} {pitch:.3f} {rng.uniform(0, 2 * np.pi):.3f}</pose>"
        )

    return re.sub("<pose>(.*?)</pose>", thrown, text), jacket


def rucksack(rng, north, east, glow=False):
    """A large one for hiking, 0.7 m long, that lies on its back with a rolled mat across the top."""
    colour, mat = list(JACKETS)[rng.integers(len(JACKETS))], TROUSERS[rng.integers(len(TROUSERS))]
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    text = part("bag", box(0.52, 0.32, 0.22), cloth, 0, 0, 0.11) + part(
        "front", ellipsoid(0.5, 0.3, 0.2), cloth, 0, 0, 0.22
    )
    text += part("lid", ellipsoid(0.24, 0.34, 0.24), 0.8 * cloth, 0.28, 0, 0.16) + part(
        "mat", capsule(0.4, 0.07), mat, 0.42, 0, 0.1, np.pi / 2, flat=True
    )
    for name, side in (("left", 1), ("right", -1)):
        text += part(f"{name}_pocket", ellipsoid(0.28, 0.12, 0.18), 0.8 * cloth, -0.08, side * 0.19, 0.1)
        text += part(f"{name}_strap", box(0.4, 0.05, 0.02), SHOES, -0.02, side * 0.1, 0.32)
    return text, colour


def tarpaulin(rng, north, east, glow=False):
    """Left on the ground with a few folds in it, from 1.2 x 0.8 to 2.2 x 1.5 m."""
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


def odd_thing(rng, north, east, glow=False):
    """Two to six shapes on top of each other, never the same twice. Only for training: with these the model has to
    learn what a person is, because it cannot know everything else by heart."""
    colours = [np.array(some) for some in (*JACKETS.values(), *TROUSERS)]
    colour = list(JACKETS)[rng.integers(len(JACKETS))]
    cloth = [np.array(JACKETS[colour]), colours[rng.integers(len(colours))]]
    part, text = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), ""
    for i in range(rng.integers(2, 7)):
        long, wide, high = rng.uniform(0.2, 1.1), rng.uniform(0.08, 0.5), rng.uniform(0.05, 0.4)
        kind = rng.integers(4)
        made = (box(long, wide, high), ellipsoid(long, wide, high), capsule(long, wide / 4), cylinder(long, wide / 4))[
            kind
        ]
        text += part(
            f"part_{i}",
            made,
            cloth[int(rng.random() < 0.4)] * rng.uniform(0.8, 1),
            *rng.uniform(-0.45, 0.45, 2),
            high / 2 if kind < 2 else wide / 4,
            rng.uniform(0, np.pi),
            flat=kind > 1,
        )
    return text, colour


# For training only. With these a model has to learn what a person is, and not what the few figures above look like.


def cloth(rng):
    """Any colour that cloth comes in: from black to white and from grey to bright."""
    return 255 * np.array(hsv_to_rgb(rng.random(), rng.random() ** 1.5, rng.uniform(0.08, 0.95)))


def as_turns(along, aside, up):
    """The turns that Gazebo wants for a shape whose own three directions point these ways."""
    return np.arctan2(aside[2], up[2]), -np.arcsin(np.clip(along[2], -1, 1)), np.arctan2(along[1], along[0])


def bent(back, front, angle):
    """Straight down along the body at 0, straight ahead at a quarter of a turn."""
    return np.cos(angle) * back + np.sin(angle) * front


def anybody(rng, north, east, glow=False):
    """Someone new every time: from 1.1 to 1.95 m tall, thin or stout, lying on any side, sitting, crouching or standing, with
    any bend in every joint and any clothes. The measures below are for someone of 1.7 m."""
    size, stout = rng.uniform(0.65, 1.15), rng.uniform(0.8, 1.3)
    does = rng.choice(["lies", "sits", "crouches", "stands"], p=[0.55, 0.15, 0.1, 0.2])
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
    parts = []

    def limb(name, colour, start, way, length, thick):
        end = start + way / np.linalg.norm(way) * length
        if does == "lies":
            end[2] = max(end[2], thick / 2)  # the ground stops it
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

    # The lowest part touches the ground, also when someone sits on a stump or lies on their bag.
    low = min(
        min(start[2], start[2] if end is None else end[2]) - (thick if end is not None else min(thick)) / 2
        for *_, start, end, thick in parts
    )
    middle = np.mean([start for *_, start, _, _ in parts], axis=0) * (1, 1, 0) + (0, 0, low)
    turn, text = rng.uniform(0, 2 * np.pi), ""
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
                as_turns(around @ head, around @ side, around @ front),
            )
        put = size * (around @ ((start if end is None else (start + end) / 2) - middle)) + (east, north, 0)
        text += shape(f"person_{name}", geometry, colour, *put, turns, glow)
    return text, does


def any_bag(rng, north, east, glow=False):
    """A rucksack or a sports bag, new every time: from 0.35 to 0.8 m long, lying or on end, with or without a mat, pockets and straps."""
    size, colour = rng.uniform(0.35, 0.8), cloth(rng)
    other = cloth(rng) if rng.random() < 0.5 else 0.8 * colour
    wide, deep, stands = rng.uniform(0.5, 0.75) * size, rng.uniform(0.3, 0.5) * size, rng.random() < 0.35
    turn = rng.uniform(0, 2 * np.pi)
    around = np.array([[np.cos(turn), -np.sin(turn), 0], [np.sin(turn), np.cos(turn), 0], [0, 0, 1]])
    along, aside, up = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]] if stands else np.eye(3)) @ around.T
    text, make = "", (box, ellipsoid)[rng.integers(2)]
    parts = [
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
            f"person_{name}", make(*measures), dye, *put[:2], max(put[2], 0.03), as_turns(along, aside, up), glow
        )
    return text, "bag"


# Three more that no model is trained on. They are for asking if it has learned more than the things it was shown.


def sacks(rng, north, east, glow=False):
    """Two to four full rubbish bags in a pile, each with a knot on top."""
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


def chair(rng, north, east, glow=False):
    """A folding chair that has tipped over: a seat and a back of cloth, and a frame of thin tubes."""
    colour, tube = list(JACKETS)[rng.integers(len(JACKETS))], (120, 122, 125)
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    text = part("seat", box(0.5, 0.5, 0.03), cloth, -0.25, 0, 0.12) + part(
        "back", box(0.45, 0.5, 0.03), 0.9 * cloth, 0.27, 0, 0.2
    )
    for name, side in (("left", 1), ("right", -1)):
        text += part(f"{name}_side", capsule(1.0, 0.015), tube, 0, side * 0.27, 0.16, flat=True)
        text += part(
            f"{name}_leg", capsule(0.7, 0.015), tube, -0.25, side * 0.24, 0.08, side * rng.uniform(0.5, 0.9), flat=True
        )
    return text, colour


def tent(rng, north, east, glow=False):
    """A small one for one person, 2.1 m long, with a porch and four pegs."""
    colour = list(JACKETS)[rng.integers(len(JACKETS))]
    part, cloth = body_part(north, east, rng.uniform(0, 2 * np.pi), glow), np.array(JACKETS[colour])
    width = rng.uniform(0.8, 1.1)
    text = part("room", ellipsoid(2.1, width, 1.0), cloth, 0, 0, 0) + part(
        "porch", ellipsoid(0.7, 0.8 * width, 0.7), 0.8 * cloth, 0.75, 0, 0
    )
    text += part("pole", capsule(1.5, 0.02), (120, 122, 125), 0, 0, 0.49, flat=True)
    for i, (along, aside) in enumerate(((0.9, 0.5), (0.9, -0.5), (-0.9, 0.5), (-0.9, -0.5))):
        text += part(f"peg_{i}", box(0.12, 0.03, 0.03), SHOES, along, aside * width, 0.02)
    return text, colour


def is_free(place, keep_free):
    """keep_free is a list of (north, east, metres): the places that nothing may be too close to."""
    return all(np.hypot(place[0] - north, place[1] - east) >= metres for north, east, metres in keep_free)


def scatter(rng, number, north, east, keep_free):
    places = []
    while len(places) < number:
        place = float(rng.uniform(*north)), float(rng.uniform(*east))
        if is_free(place, keep_free):
            places.append(place)
    return places


def between(rng, dull, bright):
    """Most are dull. Few are as pale as the brightest."""
    return np.array(dull) + rng.random() ** 3 * (np.array(bright) - dull)


def stone(rng, north, east, name):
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


def log(rng, north, east, name):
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


def bush(rng, north, east, name):
    """Five round tufts, green or withered."""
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


def bench(rng, north, east, name):
    """A plank to sit on, one to lean against, and two legs."""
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


def walk_around(model, truth, middle):
    """The person in this forest starts to walk, in a circle, so that they are still in the forest when the drone comes.
    model is the text of all the models. Returns it, and what walking_at needs to know, for the truth about the person."""
    start = truth["north"], truth["east"]
    heading = float(
        re.search(r'name="person_body">\s*<pose>(.*?)</pose>', model)[1].split()[-1]
    )  # from east towards north
    # Around to the side where the middle of the forest is, so that they stay in it.
    turn = max((1, -1), key=lambda side: -np.hypot(*np.subtract(middle_of_round(start, heading, side), middle)))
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


def middle_of_round(start, heading, turn):
    return start[0] + turn * ROUND * np.cos(heading), start[1] - turn * ROUND * np.sin(heading)


def walking_at(start, walks, time):
    """North and east after some seconds."""
    radius = walks["turn"] * walks["radius"]
    now = walks["heading"] + walks["speed"] / radius * time
    return (
        float(start[0] + radius * (np.cos(walks["heading"]) - np.cos(now))),
        float(start[1] - radius * (np.sin(walks["heading"]) - np.sin(now))),
    )
