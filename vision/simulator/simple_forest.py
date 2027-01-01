"""Draws a simple forest seen from above, generated from a seed.

It uses neither Gazebo nor photographs, so the methods in finding.py can be tried without a simulator.

The ground is one large picture. The tree crowns are cut into flat sheets two metres apart, and each sheet has leaves
and holes. The ray of each pixel is followed down through the sheets. The first leaf it meets gives the colour, and if
it meets none it reaches the ground. fly() gives the poses of the camera, here and over the forests in the simulator.

Left out: trunks and branches, bushes, hills, lens distortion, blur, haze, moving leaves, and light scattered between
the trees. Every leaf is a flat patch with a sharp edge.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from PIL import Image

from vision.drone.geometry import Camera, Place, Pose, pixel_to_place

CELL = 0.05  # metres
NORTH, EAST = (-48.0, 48.0), (-30.0, 30.0)
SHAPE = (round((NORTH[1] - NORTH[0]) / CELL), round((EAST[1] - EAST[0]) / CELL))
HECTARES = (NORTH[1] - NORTH[0]) * (EAST[1] - EAST[0]) / 10_000
HEIGHTS = np.arange(4.0, 20.0, 2.0)  # one sheet of leaves at each height
PERSON_NORTH, PERSON_EAST = (-9.0, 9.0), (-17.5, 17.5)  # the area where the person can lie
SHADE = 0.45  # light in the shade compared with light in the sun
ALTITUDE = 40.0  # metres, of the camera

JACKETS = {
    "red": (190, 30, 35),
    "yellow": (225, 195, 40),
    "blue": (40, 70, 150),
    "white": (215, 215, 210),
    "black": (28, 28, 32),
    "grey": (120, 120, 122),
    "brown": (96, 68, 44),
    "green": (62, 84, 48),
}
TROUSERS = ((45, 55, 85), (30, 30, 32), (85, 65, 48), (100, 100, 100))
SKIN, SHOES = (190, 145, 120), (40, 35, 32)

SOIL, DRY_LEAVES, MOSS = (98, 78, 56), (126, 98, 62), (78, 92, 48)
STONES, LOGS, FERNS = 40, 30, 60  # per hectare
PINE, OAK, YELLOWING = (48, 68, 42), (82, 104, 48), (122, 116, 52)
PALE = 255  # the index of the pale leaves in the palette

Colour = Sequence[float] | np.ndarray
Inside = Callable[[np.ndarray, np.ndarray], np.ndarray]  # metres north and east of a place to whether it is inside


@dataclass
class Tree:
    north: float
    east: float
    kind: str
    top: float  # height of the highest leaf
    base: float  # height of the lowest leaf
    radius: float  # of the crown where it is widest
    tint: int


@dataclass
class Forest:
    ground: np.ndarray  # colours with sun and shade, rows go north and columns go east
    person: np.ndarray  # True where the person is
    # (height, leaves). In leaves, 0 is a hole and other numbers are indices in the palette.
    sheets: list[tuple[float, np.ndarray]]
    palette: np.ndarray
    trees: list[Tree]
    person_place: Place  # ground truth. Only the scoring may read it.
    clothes: str


@dataclass
class Shot:
    picture: np.ndarray
    person_pixels: int  # the pixels that the person would fill if there were no trees
    person_visible: int  # the pixels that show the person
    ground_visible: float  # the share of the picture that shows the ground


def to_cell(north: float, east: float) -> tuple[np.ndarray, np.ndarray]:
    row = np.clip((north - NORTH[0]) / CELL, 0, SHAPE[0] - 1)
    column = np.clip((east - EAST[0]) / CELL, 0, SHAPE[1] - 1)
    return np.asarray(row).astype(np.int32), np.asarray(column).astype(np.int32)


def blotches(rng: np.random.Generator, shape: tuple[int, int], size: int) -> np.ndarray:
    """Soft random spots about this many cells wide, with values spread evenly between 0 and 1."""
    small = rng.random((shape[0] // size + 2, shape[1] // size + 2)).astype(np.float32)
    large = np.asarray(Image.fromarray(small).resize((shape[1], shape[0]), Image.BICUBIC))
    order = np.empty(large.size, dtype=np.float32)
    order[np.argsort(large, axis=None)] = np.linspace(0, 1, large.size, dtype=np.float32)
    return order.reshape(shape)


def around(north: float, east: float, reach: float) -> tuple[tuple[slice, slice], np.ndarray, np.ndarray]:
    """The cells within reach of a place, and how far north and east of it each one is."""
    (row, column), far = to_cell(north, east), int(reach / CELL) + 1
    part = (
        slice(max(row - far, 0), min(row + far + 1, SHAPE[0])),
        slice(max(column - far, 0), min(column + far + 1, SHAPE[1])),
    )
    rows, columns = np.ogrid[part]
    return (part, NORTH[0] + (rows + 0.5) * CELL - north, EAST[0] + (columns + 0.5) * CELL - east)


def paint(
    ground: np.ndarray, north: float, east: float, reach: float, colour: Colour, inside: Inside
) -> tuple[tuple[slice, slice], np.ndarray]:
    """Colours the cells around a place where inside(metres north, metres east) is true."""
    part, metres_north, metres_east = around(north, east, reach)
    mask = inside(metres_north, metres_east)
    # Keeps the texture of the ground, so that nothing is a perfectly even patch.
    rough = ground[part].mean(axis=2, keepdims=True) / ground[part].mean()
    ground[part] = np.where(mask[..., None], np.array(colour) * (0.7 + 0.3 * rough), ground[part])
    return part, mask


def make_ground(rng: np.random.Generator) -> np.ndarray:
    kind, wet = blotches(rng, SHAPE, 90), blotches(rng, SHAPE, 50)
    litter = rng.random(SHAPE, dtype=np.float32)
    ground = np.where(
        (kind + 0.5 * litter < 0.55)[..., None], MOSS, np.where((wet + 0.6 * litter < 0.8)[..., None], SOIL, DRY_LEAVES)
    )
    light = 0.65 + 0.4 * blotches(rng, SHAPE, 6) + 0.3 * rng.random(SHAPE, dtype=np.float32)
    ground = (ground * light[..., None]).astype(np.float32)

    def ellipse(long: float, wide: float, angle: float) -> Inside:
        c, s = np.cos(angle), np.sin(angle)
        return lambda n, e: ((c * n + s * e) / long) ** 2 + ((c * e - s * n) / wide) ** 2 < 1

    def bar(long: float, wide: float, angle: float) -> Inside:
        c, s = np.cos(angle), np.sin(angle)
        return lambda n, e: (np.abs(c * n + s * e) < long) & (np.abs(c * e - s * n) < wide)

    for per_hectare, shape, long, wide, dull, bright in (
        (LOGS, bar, (1.0, 2.5), (0.10, 0.18), (84, 72, 56), (138, 124, 100)),
        (FERNS, ellipse, (0.3, 0.7), (0.3, 0.7), (92, 104, 40), (160, 112, 52)),
        (STONES, ellipse, (0.2, 0.6), (0.15, 0.4), (92, 88, 76), (150, 144, 128)),
    ):
        for _ in range(rng.poisson(per_hectare * HECTARES)):
            north, east, angle = rng.uniform(*NORTH), rng.uniform(*EAST), rng.uniform(0, np.pi)
            # Most are mossy and dull. Few are as pale as the brightest.
            colour = np.array(dull) + rng.random() ** 3 * (np.array(bright) - dull)
            size = rng.uniform(*long), rng.uniform(*wide)
            paint(ground, north, east, max(size), colour, shape(*size, angle))
    return ground


def lay_person(rng: np.random.Generator, ground: np.ndarray, place: Place) -> tuple[str, np.ndarray]:
    """Draws a person lying down, 1.7 m from head to shoes. Returns the clothes and the cells covered."""
    clothes = list(JACKETS)[rng.integers(len(JACKETS))]
    trousers = TROUSERS[rng.integers(len(TROUSERS))]
    angle = rng.uniform(0, 2 * np.pi)
    c, s = np.cos(angle), np.sin(angle)

    def part_of_body(start: float, end: float, half_width: float, sideways: float = 0.0) -> Inside:
        def inside(north: np.ndarray, east: np.ndarray) -> np.ndarray:
            along, across = c * north + s * east, c * east - s * north
            return (along > start) & (along < end) & (np.abs(across - sideways) < half_width)

        return inside

    covered = np.zeros(SHAPE, dtype=bool)
    for colour, inside in (
        (trousers, part_of_body(-0.78, 0.05, 0.09, -0.12)),
        (trousers, part_of_body(-0.78, 0.05, 0.09, 0.12)),
        (SHOES, part_of_body(-0.85, -0.72, 0.20)),
        (JACKETS[clothes], part_of_body(0.0, 0.60, 0.26)),
        (SKIN, part_of_body(0.62, 0.85, 0.10)),
    ):
        part, mask = paint(ground, *place, 1.0, colour, inside)
        covered[part] |= mask
    return clothes, covered


def plant(rng: np.random.Generator, number: int, person_place: Place) -> list[Tree]:
    """Random trees, at least 1.5 m apart, with no trunk within a metre of the person."""
    trees: list[Tree] = []
    while len(trees) < number:
        north, east = rng.uniform(*NORTH), rng.uniform(*EAST)
        near = any(np.hypot(north - t.north, east - t.east) < 1.5 for t in trees)
        if near or np.hypot(north - person_place[0], east - person_place[1]) < 1:
            continue
        top = rng.uniform(12, 20)
        kind, radius, base = (
            ("pine", rng.uniform(1.4, 2.4), 0.3) if rng.random() < 0.5 else ("oak", rng.uniform(2.5, 4.5), 0.4)
        )
        trees.append(Tree(north, east, kind, top, base * top, radius, int(rng.integers(5))))
    return trees


def make_palette() -> np.ndarray:
    """The colours of the leaves. Indices 1 to 240 are 3 leaf colours x 5 tints x 16 steps from dark to light."""
    palette = np.zeros((256, 3), dtype=np.uint8)
    for i, colour in enumerate((PINE, OAK, YELLOWING)):
        for tint in range(5):
            for step in range(16):
                palette[1 + 80 * i + 16 * tint + step] = np.array(colour) * (0.85 + 0.075 * tint) * (0.5 + 0.05 * step)
    palette[PALE] = (190, 195, 185)
    return palette


def grow_leaves(
    rng: np.random.Generator, trees: list[Tree], leaf_share: float, pale_share: float
) -> list[tuple[float, np.ndarray]]:
    """One sheet of leaves for each height, lowest first. leaf_share is the share of a crown that is leaves.

    pale_share of the clumps are nearly white, like leaves that reflect the sun, or a dead branch. They are the only
    things in the crowns that do not have the colour of leaves.
    """
    leaves = np.zeros((len(HEIGHTS), *SHAPE), dtype=np.uint8)
    pattern = blotches(rng, (600, 600), 8)  # clumps of leaves about 40 cm wide
    for tree in trees:
        family = 0 if tree.kind == "pine" else 2 if rng.random() < 0.1 else 1
        first = 1 + 80 * family + 16 * tree.tint
        part, metres_north, metres_east = around(tree.north, tree.east, 1.25 * tree.radius)
        from_trunk = np.hypot(metres_north, metres_east)
        for level in np.nonzero((HEIGHTS >= tree.base) & (HEIGHTS <= tree.top))[0]:
            up = (HEIGHTS[level] - tree.base) / (tree.top - tree.base)
            radius = tree.radius * (1 - up if tree.kind == "pine" else np.sqrt(1 - (2 * up - 1) ** 2))
            clumps, ragged, pale = (
                pattern[r : r + from_trunk.shape[0], c : c + from_trunk.shape[1]]
                for r, c in rng.integers(600 - max(from_trunk.shape), size=(3, 2))
            )
            leaf = (clumps < leaf_share) & (from_trunk < radius * (0.75 + 0.5 * ragged))
            step = 7 * up + 4 * clumps / leaf_share + 4 * rng.random(leaf.shape, dtype=np.float32)
            sheet = leaves[level][part]
            sheet[leaf] = first + step[leaf].astype(np.uint8)
            sheet[leaf & (pale < pale_share)] = PALE
    return [(height, sheet) for height, sheet in zip(HEIGHTS, leaves) if sheet.any()]


def sunlight(rng: np.random.Generator, sheets: list[tuple[float, np.ndarray]]) -> np.ndarray:
    """How much light each place on the ground gets, with the shadows of the crowns."""
    direction, elevation = rng.uniform(0, 2 * np.pi), np.radians(rng.uniform(35, 60))
    sun = np.ones(SHAPE, dtype=bool)
    for height, sheet in sheets:
        away = height / np.tan(elevation) / CELL
        shift = (round(away * np.cos(direction)), round(away * np.sin(direction)))
        sun &= np.roll(sheet, shift, axis=(0, 1)) == 0
    # The sun is not a point, so a shadow cast from 15 m up has an edge about 15 cm wide.
    soft = (
        np.asarray(Image.fromarray((sun * 255).astype(np.uint8)).reduce(3).resize((SHAPE[1], SHAPE[0]), Image.BILINEAR))
        / 255
    )
    return SHADE + (1 - SHADE) * soft.astype(np.float32)


def make_forest(
    seed: int, trees_per_hectare: float, leaf_share: float = 0.4, pale_share: float = 0.0, person: bool = True
) -> Forest:
    # Separate random streams, so that the ground and the person are the same at every density.
    for_ground, for_person, for_trees, for_leaves, for_sun = (np.random.default_rng([seed, i]) for i in range(5))
    ground = make_ground(for_ground)
    place = for_person.uniform(*PERSON_NORTH), for_person.uniform(*PERSON_EAST)
    clothes, covered = "none", np.zeros(SHAPE, dtype=bool)
    if person:
        clothes, covered = lay_person(for_person, ground, place)
    trees = plant(for_trees, round(trees_per_hectare * HECTARES), place)
    sheets = grow_leaves(for_leaves, trees, leaf_share, pale_share)
    ground = np.clip(ground * sunlight(for_sun, sheets)[..., None], 0, 255).astype(np.uint8)
    if not person:
        place = np.inf, np.inf  # infinitely far from every find
    return Forest(ground, covered, sheets, make_palette(), trees, place, clothes)


def draw(forest: Forest, camera: Camera, pose: Pose, rng: np.random.Generator, noise: float = 3.0) -> Shot:
    """The picture that the camera takes. noise is the standard deviation in pixel values, from 0 to 255."""
    u, v = np.meshgrid(np.arange(camera.width) + 0.5, np.arange(camera.height) + 0.5)
    north, east = pixel_to_place(camera, pose, u.ravel(), v.ravel())
    if north.min() < NORTH[0] or north.max() >= NORTH[1] or east.min() < EAST[0] or east.max() >= EAST[1]:
        raise ValueError("the picture reaches outside the drawn forest")
    # From here on in cells and 32-bit floats, because this is the slow part.
    below_row, below_column = (pose.north - NORTH[0]) / CELL, (pose.east - EAST[0]) / CELL
    rows = ((north - pose.north) / CELL).astype(np.float32)
    columns = ((east - pose.east) / CELL).astype(np.float32)

    def cells_at(height: float) -> np.ndarray:
        # A ray that ends 10 m to the side on the ground is only 5 m to the side halfway down.
        part_of_way = np.float32(1 - height / pose.altitude)
        row = (np.float32(below_row) + part_of_way * rows).astype(np.intp)
        return row * SHAPE[1] + (np.float32(below_column) + part_of_way * columns).astype(np.int32)

    on_ground = cells_at(0)
    leaf = np.zeros(len(rows), dtype=np.uint8)
    # From the lowest sheet upwards, so that the highest leaf is the one that remains.
    for height, sheet in forest.sheets:
        here = sheet.ravel().take(cells_at(height))
        np.copyto(leaf, here, where=here > 0)

    is_open = leaf == 0
    colour = np.where(
        is_open[:, None], forest.ground.reshape(-1, 3).take(on_ground, axis=0), forest.palette.take(leaf, axis=0)
    )
    picture = colour.reshape(camera.height, camera.width, 3)
    if noise:
        grain = rng.standard_normal(picture.shape, dtype=np.float32) * noise
        picture = np.clip(picture + grain, 0, 255).astype(np.uint8)
    person = forest.person.ravel().take(on_ground)
    return Shot(picture, int(person.sum()), int((person & is_open).sum()), float(is_open.mean()))


def fly(rng: np.random.Generator, step: float, nose_down: float) -> list[Pose]:
    """The true pose at each picture. A drone is never completely still, so there is some random movement."""
    # With the nose down the camera looks backwards, so the line starts further ahead.
    ahead = ALTITUDE * np.tan(np.radians(nose_down))
    return [
        Pose(
            north + rng.normal(0, 0.2),
            rng.normal(0, 0.2),
            ALTITUDE + rng.normal(0, 0.2),
            roll=rng.normal(0, 1),
            pitch=rng.normal(-nose_down, 1),
            yaw=rng.normal(0, 1),
        )
        for north in np.arange(-24, 24.1, step) + ahead
    ]
