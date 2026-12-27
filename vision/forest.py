"""A forest for the simulator, made from a seed and a density.

    scripts/make-forest --density 300 --seed 7

The numbers are the same as in simple_forest.py, so that the two can be compared: how tall and
wide the trees are, how far apart they stand, and how much lies on the ground. The trees are two
models by OpenRobotics (CC0) that are stretched and turned, so the graphics card only has to hold
each of them once.
"""

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from simple_forest import EAST, FERNS, LOGS, NORTH, PERSON_EAST, PERSON_NORTH, STONES
from things import bush, log, person, scatter, stone
from worlds import draw_textures, ground_tiles, model, world

AREA = NORTH, EAST  # metres, 96 x 60: all that the camera sees from a line of 48 m
PERSON_AREA = PERSON_NORTH, PERSON_EAST  # where every place is in about 28 pictures

MODELS = Path.home() / "drone-data/fuel"
# The size of each model as it comes, in metres: how wide the crown is, and how tall it is.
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
    light: float  # how bright its leaves are, so that not all trees have the same colour. At most 1.


def plant(rng, number, north, east, keep_free):
    """Trees at random, 1.5 m apart, and no trunk within a metre of the person."""
    trees = []
    places = np.full((number + 1, 2), np.inf)
    places[number] = keep_free
    while len(trees) < number:
        place = rng.uniform(*north), rng.uniform(*east)
        away = np.hypot(places[:, 0] - place[0], places[:, 1] - place[1])
        if away[:number].min(initial=np.inf) < 1.5 or away[number] < 1:
            continue
        kind, radius = ("pine", rng.uniform(1.4, 2.4)) if rng.random() < 0.5 else ("oak", rng.uniform(2.5, 4.5))
        places[len(trees)] = place
        trees.append(Tree(kind, *place, rng.uniform(12, 20), radius, rng.uniform(0, 2 * np.pi), rng.uniform(0.7, 1.0)))
    return trees


def draw_tree(tree, number):
    width, height = SIZES[tree.kind]
    folder = MODELS / f"{tree.kind}_tree"
    scale = f"{2 * tree.radius / width:.3f} {2 * tree.radius / width:.3f} {tree.height / height:.3f}"
    parts = ""
    for part, picture, light in (("Branch", BRANCHES[tree.kind], tree.light), ("Bark", "bark_diffuse.png", 1)):
        parts += f"""
        <visual name="{part}">
          <geometry><mesh>
            <uri>{folder}/meshes/{tree.kind}_tree.dae</uri><submesh><name>{part}</name></submesh><scale>{scale}</scale>
          </mesh></geometry>
          <material>
            <double_sided>true</double_sided>
            <diffuse>{light:.2f} {light:.2f} {light:.2f} 1</diffuse><specular>0 0 0 1</specular>
            <pbr><metal>
              <albedo_map>{folder}/materials/textures/{picture}</albedo_map><metalness>0</metalness><roughness>1</roughness>
            </metal></pbr>
          </material>
        </visual>"""
    return f"""
      <link name="tree_{number}">
        <pose>{tree.east:.3f} {tree.north:.3f} 0 0 0 {tree.turn:.3f}</pose>{parts}
      </link>"""


def forest(seed, density, glow=False):
    """What stands in the forest, and where the person is. density is trees per hectare."""
    # A stream for each part, so that the ground and the person are the same at every density.
    for_person, for_things, for_trees = (np.random.default_rng([seed, i]) for i in range(3))
    (north, east), hectares = AREA, np.ptp(AREA[0]) * np.ptp(AREA[1]) / 10_000
    place = tuple(round(float(for_person.uniform(*side)), 2) for side in PERSON_AREA)
    body, jacket = person(for_person, *place, glow=glow)
    things = "".join(make(for_things, *where, f"{make.__name__}_{i}")
                     for make, per_hectare in ((stone, STONES), (log, LOGS), (bush, FERNS))
                     for i, where in enumerate(scatter(for_things, round(per_hectare * hectares), north, east, place, 1.5)))
    trees = "".join(draw_tree(tree, i) for i, tree in enumerate(plant(for_trees, round(density * hectares), north, east, place)))
    models = (ground_tiles("forest floor", seed, -60, 60) + model("things", things) + model("person", body)
              + (f"""
    <model name="trees">
      <static>true</static>{trees}
    </model>""" if trees else ""))
    return models, {"persons": [{"north": place[0], "east": place[1], "jacket": jacket}]}


def main():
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
