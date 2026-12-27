import unittest
import xml.etree.ElementTree as ElementTree

import numpy as np

from forest import AREA, PERSON_AREA, forest, plant
from worlds import world


class Plant(unittest.TestCase):
    TREES = plant(np.random.default_rng(1), 300, (-48, 48), (-30, 30), keep_free=(2, 3))

    def test_trunks_stand_apart_and_not_on_the_person(self):
        places = np.array([(tree.north, tree.east) for tree in self.TREES])
        self.assertEqual(len(places), 300)
        between = np.hypot(*(places[:, None] - places[None]).transpose(2, 0, 1)) + 99 * np.eye(300)
        self.assertGreaterEqual(between.min(), 1.5)
        self.assertGreaterEqual(np.hypot(*(places - (2, 3)).T).min(), 1)

    def test_half_are_pines_and_all_have_the_right_size(self):
        pines = [tree for tree in self.TREES if tree.kind == "pine"]
        self.assertTrue(120 < len(pines) < 180)
        self.assertTrue(all(12 <= tree.height <= 20 for tree in self.TREES))
        self.assertTrue(all(1.4 <= tree.radius <= 2.4 for tree in pines))
        self.assertTrue(all(2.5 <= tree.radius <= 4.5 for tree in self.TREES if tree.kind == "oak"))


class Forest(unittest.TestCase):
    def test_the_same_seed_gives_the_same_forest(self):
        self.assertEqual(forest(7, 300), forest(7, 300))
        self.assertNotEqual(forest(7, 300)[0], forest(8, 300)[0])

    def test_the_density_is_trees_per_hectare(self):
        """96 x 60 m is 0.576 hectares, so 300 per hectare is 173 trees."""
        root = ElementTree.fromstring(world("forest", forest(7, 300)[0]))
        self.assertEqual(len(root.findall("world/model[@name='trees']/link")), 173)

    def test_the_person_is_the_same_with_and_without_trees(self):
        """So that the same person can be found at one density and not at the next."""
        self.assertEqual(forest(7, 0)[1], forest(7, 600)[1])

    def test_the_person_lies_in_the_middle_field(self):
        for seed in range(30):
            person = forest(seed, 0)[1]["persons"][0]
            self.assertTrue(PERSON_AREA[0][0] <= person["north"] <= PERSON_AREA[0][1])
            self.assertTrue(PERSON_AREA[1][0] <= person["east"] <= PERSON_AREA[1][1])

    def test_the_glowing_person_is_the_only_difference(self):
        """The share that can be seen is counted on a copy where the person glows."""
        plain, glowing = (forest(7, 100, glow=glow)[0].splitlines() for glow in (False, True))
        changed = [line for line, other in zip(plain, glowing) if line != other]
        self.assertEqual(len(plain), len(glowing))
        self.assertTrue(changed and all("<material>" in line for line in changed))


if __name__ == "__main__":
    unittest.main()
