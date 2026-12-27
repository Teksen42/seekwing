"""What lies on the ground: a person, and things that are not a person. Built from simple shapes.

Every function returns <visual> elements, all in metres north and east from the middle of the
world. Gazebo calls east x and north y, and turns are measured from east towards north.
"""

import numpy as np

# The same clothes as in simple_forest.py, so the drawn forest and the simulator can be compared.
from simple_forest import JACKETS, SHOES, SKIN, TROUSERS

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
    look = (f"<ambient>{rgb} 1</ambient><diffuse>{rgb} 1</diffuse><specular>0 0 0 1</specular>" if not glow else
            f"<ambient>0 0 0 1</ambient><diffuse>0 0 0 1</diffuse><specular>0 0 0 1</specular><emissive>{GLOW} 1</emissive>")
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


def ellipsoid(length, width, height):
    return f"<ellipsoid><radii>{length / 2:.3f} {width / 2:.3f} {height / 2:.3f}</radii></ellipsoid>"


def person(rng, north, east, jacket=None, glow=False):
    """A grown person who lies on the ground, 1.7 m from head to shoes. Returns the jacket too.

    One who glows is easy to count the pixels of, and is only for measuring.
    """
    chosen = list(JACKETS)[rng.integers(len(JACKETS))]
    jacket = jacket or chosen
    trousers = TROUSERS[rng.integers(len(TROUSERS))]
    heading = rng.uniform(0, 2 * np.pi)
    c, s = np.cos(heading), np.sin(heading)

    def part(name, geometry, colour, along, aside, up, turn=0.0, flat=False):
        """along is metres towards the head, aside is metres to the left of the body."""
        pitch = np.pi / 2 if flat else 0  # a capsule stands up until it is tipped over
        return shape(f"person_{name}", geometry, colour, east + c * along - s * aside,
                     north + s * along + c * aside, up, (0, pitch, heading + turn), glow)

    text = part("body", ellipsoid(0.72, 0.44, 0.24), JACKETS[jacket], 0.28, 0, 0.12)
    text += part("head", ellipsoid(0.24, 0.17, 0.2), SKIN, 0.74, 0, 0.11)
    for name, side in (("left", 1), ("right", -1)):
        spread = rng.uniform(0.02, 0.25)  # radians between the leg and the line of the body
        hip, shoulder = 0.10, 0.18
        text += part(f"{name}_leg", capsule(0.68, 0.075), trousers, -0.38 * np.cos(spread),
                     side * (hip + 0.38 * np.sin(spread)), 0.08, -side * spread, flat=True)
        text += part(f"{name}_shoe", box(0.12, 0.10, 0.2), SHOES, -0.80 * np.cos(spread),
                     side * (hip + 0.80 * np.sin(spread)), 0.1, -side * spread)
        bent = rng.uniform(0.1, 0.9)
        text += part(f"{name}_arm", capsule(0.44, 0.055), JACKETS[jacket], 0.48 - 0.27 * np.cos(bent),
                     side * (shoulder + 0.27 * np.sin(bent)), 0.07, -side * bent, flat=True)
    return text, jacket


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
    return shape(name, ellipsoid(length, width, 0.6 * width), between(rng, (92, 88, 76), (150, 144, 128)),
                 east, north, 0.1 * width, (0, 0, rng.uniform(0, np.pi)))


def log(rng, north, east, name):
    radius = rng.uniform(0.10, 0.18)
    return shape(name, f"<cylinder><radius>{radius:.3f}</radius><length>{rng.uniform(2, 5):.3f}</length></cylinder>",
                 between(rng, (84, 72, 56), (138, 124, 100)), east, north, 0.8 * radius,
                 (0, np.pi / 2, rng.uniform(0, np.pi)))


def bush(rng, north, east, name):
    """Five round tufts, green or withered."""
    colour = between(rng, (62, 84, 38), (150, 112, 52))
    text = ""
    for i in range(5):
        size = rng.uniform(0.4, 0.9)
        text += shape(f"{name}_{i}", ellipsoid(size, size, 0.8 * size), colour * rng.uniform(0.8, 1.2),
                      east + rng.uniform(-0.5, 0.5), north + rng.uniform(-0.5, 0.5), 0.3 * size)
    return text


def bench(rng, north, east, name):
    """A plank to sit on, one to lean against, and two legs."""
    wood, turn = np.array((128, 98, 66)) * rng.uniform(0.8, 1.2), rng.uniform(0, 2 * np.pi)
    c, s = np.cos(turn), np.sin(turn)
    text = ""
    for part, size, aside, along, up in (("seat", (1.7, 0.42, 0.05), 0, 0, 0.45), ("back", (1.7, 0.05, 0.35), 0.24, 0, 0.75),
                                         ("leg_1", (0.08, 0.4, 0.43), 0, 0.7, 0.215), ("leg_2", (0.08, 0.4, 0.43), 0, -0.7, 0.215)):
        text += shape(f"{name}_{part}", box(*size), wood, east + c * along - s * aside, north + s * along + c * aside, up, (0, 0, turn))
    return text
