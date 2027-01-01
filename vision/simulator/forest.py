"""Generates a forest for the simulator from a seed and a density.

    scripts/make-forest --density 300 --seed 7

The size and spacing of the trees and the number of things on the ground are the same as in simple_forest.py, so that
the two can be compared. The trees are two models by OpenRobotics (CC0) that are scaled and turned, so the graphics card
has to hold each of them only once.
"""

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from vision.drone.geometry import Place
from vision.simulator.simple_forest import EAST, FERNS, LOGS, NORTH, PERSON_EAST, PERSON_NORTH, STONES
from vision.simulator.things import Thing, Truth, bush, is_free, log, person, scatter, stone
from vision.simulator.worlds import FIELD, draw_textures, ground_tiles, model, world

Maker = Callable[..., tuple[str, str]]  # a function in things.py that makes a person or a thing: its text and colour


@dataclass(frozen=True)
class Site:
    """Where a forest stands, and where people can lie in it. Metres north and east."""

    north: tuple[float, float]
    east: tuple[float, float]
    person_north: tuple[float, float]
    person_east: tuple[float, float]
    ground: tuple[float, float]  # from and to, the same for north and east
    clearing: float = 0  # metres around (0, 0) without trunks, for a drone to take off from

    @property
    def hectares(self) -> float:
        return np.ptp(self.north) * np.ptp(self.east) / 10_000


# The 96 x 60 m that the camera sees along a line of 48 m. Every place where the person can lie is in about 28 pictures.
LINE = Site(NORTH, EAST, PERSON_NORTH, PERSON_EAST, ground=(-60, 60))
# The same field as in worlds.py. The forest continues for 20 m outside it, because the camera sees that far.
WITH_EDGE = (-20, FIELD + 20)
SEARCH = Site(WITH_EDGE, WITH_EDGE, (5, FIELD - 5), (5, FIELD - 5), ground=WITH_EDGE, clearing=6)

MODELS = Path.home() / "drone-data/fuel"
# The original size of each model in metres: the width of the crown, and the height.
SIZES = {"pine": (3.2, 5.1), "oak": (9.5, 6.5)}
BRANCHES = {"pine": "branch_2_diffuse.png", "oak": "branch_diffuse.png"}


@dataclass(frozen=True)
class Tree:
    kind: str
    north: float
    east: float
    height: float
    radius: float  # of the crown
    turn: float
    light: float  # the brightness of its leaves, at most 1. It varies, so that the trees differ in colour.


def plant(
    rng: np.random.Generator,
    number: int,
    north: tuple[float, float],
    east: tuple[float, float],
    keep_free: Sequence[tuple[float, float, float]],
    tallest: float = 20,
) -> list[Tree]:
    """Random trees, at least 1.5 m apart and from 12 m to tallest. keep_free is the places without a trunk, as in
    things.is_free."""
    trees: list[Tree] = []
    places = np.full((number, 2), np.inf)
    while len(trees) < number:
        place = rng.uniform(*north), rng.uniform(*east)
        away = np.hypot(places[:, 0] - place[0], places[:, 1] - place[1])
        if away.min(initial=np.inf) < 1.5 or not is_free(place, keep_free):
            continue
        kind, radius = ("pine", rng.uniform(1.4, 2.4)) if rng.random() < 0.5 else ("oak", rng.uniform(2.5, 4.5))
        places[len(trees)] = place
        trees.append(
            Tree(kind, *place, rng.uniform(12, tallest), radius, rng.uniform(0, 2 * np.pi), rng.uniform(0.7, 1.0))
        )
    return trees


def draw_tree(tree: Tree, number: int) -> str:
    width, height = SIZES[tree.kind]
    folder = MODELS / f"{tree.kind}_tree"
    scale = f"{2 * tree.radius / width:.3f} {2 * tree.radius / width:.3f} {tree.height / height:.3f}"
    parts = ""
    for part, picture, light in (("Branch", BRANCHES[tree.kind], tree.light), ("Bark", "bark_diffuse.png", 1)):
        texture = f"{folder}/materials/textures/{picture}"
        parts += f"""
        <visual name="{part}_{number}">
          <pose>{tree.east:.3f} {tree.north:.3f} 0 0 0 {tree.turn:.3f}</pose>
          <geometry><mesh>
            <uri>{folder}/meshes/{tree.kind}_tree.dae</uri><submesh><name>{part}</name></submesh><scale>{scale}</scale>
          </mesh></geometry>
          <material>
            <double_sided>true</double_sided>
            <diffuse>{light:.2f} {light:.2f} {light:.2f} 1</diffuse><specular>0 0 0 1</specular>
            <pbr><metal>
              <albedo_map>{texture}</albedo_map><metalness>0</metalness><roughness>1</roughness>
            </metal></pbr>
          </material>
        </visual>"""
    return parts


def draw_trees(trees: list[Tree]) -> str:
    """The model with all the trees. They share one link, because Gazebo takes minutes to start with a link for each of
    1,728 trees."""
    return model("trees", "".join(draw_tree(tree, i) for i, tree in enumerate(trees))) if trees else ""


def somewhere(rng: np.random.Generator, site: Site) -> Place:
    """A random place where a person can lie."""
    north, east = (round(float(rng.uniform(*side)), 2) for side in (site.person_north, site.person_east))
    return north, east


def somewhere_near(rng: np.random.Generator, one: Thing) -> Place:
    """A random place 1.5 to 2.5 m from a person."""
    way, metres = rng.uniform(0, 2 * np.pi), rng.uniform(1.5, 2.5)
    return (
        round(float(one["north"] + metres * np.cos(way)), 2),
        round(float(one["east"] + metres * np.sin(way)), 2),
    )


def places_of(things: list[Thing], metres: float) -> list[tuple[float, float, float]]:
    """The places to keep free around these things, as in things.is_free."""
    return [(thing["north"], thing["east"], metres) for thing in things]


def put_persons(
    rng: np.random.Generator, site: Site, number: int, somebody: Maker, glow: bool
) -> tuple[str, list[Thing]]:
    bodies = ""
    persons: list[Thing] = []
    while len(persons) < number:
        place = somewhere(rng, site)
        if is_free(place, places_of(persons, 10)):
            body, jacket = somebody(rng, *place, glow=glow)
            bodies += body.replace('"person_', f'"person{len(persons)}_') if persons else body
            persons.append({"north": place[0], "east": place[1], "jacket": jacket})
    return bodies, persons


def put_left_behind(
    rng: np.random.Generator, site: Site, left: Sequence[Maker], persons: list[Thing], beside: bool
) -> tuple[str, list[Thing]]:
    litter = ""
    lies: list[Thing] = []
    while len(lies) < len(left):
        beside_somebody = beside and not lies
        place = somewhere_near(rng, persons[0]) if beside_somebody else somewhere(rng, site)
        if beside_somebody or is_free(place, places_of(persons + lies, 10)):
            thing = left[len(lies)]
            text, colour = thing(rng, *place)
            litter += text.replace('"person_', f'"left{len(lies)}_')
            lies.append({"kind": thing.__name__, "north": place[0], "east": place[1], "colour": colour})
    return litter, lies


def put_stones_logs_and_bushes(
    rng: np.random.Generator, site: Site, keep_free: list[tuple[float, float, float]]
) -> tuple[str, list[Thing]]:
    visuals = ""
    things: list[Thing] = []
    for make, per_hectare in ((stone, STONES), (log, LOGS), (bush, FERNS)):
        places = scatter(rng, round(per_hectare * site.hectares), site.north, site.east, keep_free)
        for i, where in enumerate(places):
            visuals += make(rng, *where, f"{make.__name__}_{i}")
            things.append({"kind": make.__name__, "north": round(where[0], 2), "east": round(where[1], 2)})
    return visuals, things


def forest(
    seed: int,
    density: int,
    site: Site = LINE,
    persons: int = 1,
    glow: bool = False,
    somebody: Maker = person,
    left: Sequence[Maker] = (),
    beside: bool = False,
    tallest: float = 20,
) -> tuple[str, Truth]:
    """The models in the forest, and the ground truth: where the people, the things and the trees are.

    density: trees per hectare.
    somebody: the function that makes a person, such as things.person.
    left: things that somebody has left behind, such as (tent, chair). Each lies in one place, at least 10 m from
    everybody. beside: puts the first of them 1.5 to 2.5 m from the first person instead.
    """
    # Each part has its own random stream, so that the ground and the person are the same at every density. The order of
    # the draws within a stream decides the world, so a change to it gives every seed another one.
    for_persons, for_things, for_trees, for_left = (np.random.default_rng([seed, i]) for i in range(4))
    bodies, found = put_persons(for_persons, site, persons, somebody, glow)
    litter, lies = put_left_behind(for_left, site, left, found, beside)
    visuals, things = put_stones_logs_and_bushes(for_things, site, places_of(found + lies, 1.5))
    # 1 m, although a root may then touch a person. 2 m makes a clearing around everyone, and then 68 % of a person is
    # visible among 300 trees per hectare instead of 58 %.
    without_trunks = [(0, 0, site.clearing), *places_of(found + lies, 1)]
    trees = plant(for_trees, round(density * site.hectares), site.north, site.east, without_trunks, tallest)
    models = (
        ground_tiles("forest floor", seed, *site.ground)
        + model("things", visuals)
        + model("person", bodies)
        + (model("left", litter) if left else "")
        + draw_trees(trees)
    )
    truth: Truth = {
        "persons": found,
        "things": things,
        "trees": [[round(number, 2) for number in (tree.north, tree.east, tree.height, tree.radius)] for tree in trees],
    }
    if left:
        truth["left"] = lies
    return models, truth


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--density", type=int, required=True, help="trees per hectare")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, help="the world file")
    arguments = parser.parse_args()
    out = arguments.out or Path.home() / f"drone-data/worlds/forest-{arguments.density}-{arguments.seed}.sdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    draw_textures(arguments.seed)
    out.write_text(world("forest", forest(arguments.seed, arguments.density)[0]))
    print(out)


if __name__ == "__main__":
    main()
