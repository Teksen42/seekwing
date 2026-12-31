import unittest
import xml.etree.ElementTree as ElementTree

import numpy as np

from vision.simulator.forest import LINE, SEARCH, forest, plant
from vision.simulator.things import chair, sacks, stranger, tent
from vision.simulator.worlds import world


def trunks(root):
    """The east and north of every tree in a world. A tree has two meshes, the trunk and the branches."""
    parts = root.findall("world/model[@name='trees']/link/visual")
    return np.array(
        [[float(x) for x in part.findtext("pose").split()[:2]] for part in parts if part.get("name").startswith("Bark")]
    )


class Plant(unittest.TestCase):
    TREES = plant(np.random.default_rng(1), 300, (-48, 48), (-30, 30), keep_free=[(2, 3, 1), (-20, 10, 6)])

    def test_trunks_stand_apart_and_not_on_the_person(self):
        places = np.array([(tree.north, tree.east) for tree in self.TREES])
        self.assertEqual(len(places), 300)
        between = np.hypot(*(places[:, None] - places[None]).transpose(2, 0, 1)) + 99 * np.eye(300)
        self.assertGreaterEqual(between.min(), 1.5)
        self.assertGreaterEqual(np.hypot(*(places - (2, 3)).T).min(), 1)
        self.assertGreaterEqual(np.hypot(*(places - (-20, 10)).T).min(), 6)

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
        self.assertEqual(len(trunks(root)), 173)

    def test_only_the_trees_change_with_the_density(self):
        """Then the densities can be compared on the same people."""
        self.assertEqual(forest(7, 0)[1] | {"trees": None}, forest(7, 600)[1] | {"trees": None})
        bare, dense = (forest(7, density)[0] for density in (0, 600))
        self.assertTrue(dense.startswith(bare))

    def test_the_right_answers_say_where_the_things_are(self):
        models, truth = forest(7, 0)
        poses = {
            visual.get("name"): visual.findtext("pose", "").split()
            for visual in ElementTree.fromstring(world("forest", models)).iter("visual")
        }
        stones = [thing for thing in truth["things"] if thing["kind"] == "stone"]
        for i, stone in enumerate(stones):
            east, north, *_ = map(float, poses[f"stone_{i}"])
            self.assertAlmostEqual(stone["north"], north, places=1)
            self.assertAlmostEqual(stone["east"], east, places=1)
        self.assertEqual({thing["kind"] for thing in truth["things"]}, {"stone", "log", "bush"})

    def test_a_forest_with_taller_trees_is_the_same_forest(self):
        """A tree halfway between 12 and 20 m is then halfway between 12 and 30 m."""
        usual, tall = (plant(np.random.default_rng(1), 50, (-48, 48), (-30, 30), [], tallest) for tallest in (20, 30))
        for one, other in zip(usual, tall):
            self.assertEqual((one.kind, one.north, one.radius), (other.kind, other.north, other.radius))
            self.assertAlmostEqual((one.height - 12) / 8, (other.height - 12) / 18)
        self.assertEqual(forest(7, 0)[1]["trees"], [])
        self.assertAlmostEqual(max(height for _, _, height, _ in forest(7, 300, tallest=30)[1]["trees"]), 30, delta=0.5)

    def test_no_trunk_on_top_of_the_person_and_no_clearing_around_it_either(self):
        nearest = []
        for seed in range(40):
            models, truth = forest(seed, 600)
            person = truth["persons"][0]
            places = trunks(ElementTree.fromstring(world("forest", models)))
            nearest.append(np.hypot(places[:, 1] - person["north"], places[:, 0] - person["east"]).min())
        self.assertGreaterEqual(min(nearest), 1)
        # A circle of 2 m is 12.6 m2. At 600 trees per hectare there is a trunk in half of them.
        self.assertGreater(sum(metres < 2 for metres in nearest), 10)

    def test_somebody_else_lies_in_the_same_place_among_the_same_trees(self):
        usual, other = forest(3, 200), forest(3, 200, somebody=stranger)
        self.assertEqual(
            (other[1]["persons"][0]["north"], other[1]["things"]), (usual[1]["persons"][0]["north"], usual[1]["things"])
        )
        np.testing.assert_array_equal(
            *(trunks(ElementTree.fromstring(world("forest", models))) for models, _ in (usual, other))
        )
        self.assertNotEqual(other[0], usual[0])

    def test_nobody_there(self):
        self.assertEqual(forest(7, 100, persons=0)[1]["persons"], [])

    def test_the_person_lies_in_the_middle_field(self):
        for seed in range(30):
            person = forest(seed, 0)[1]["persons"][0]
            self.assertTrue(LINE.person_north[0] <= person["north"] <= LINE.person_north[1])
            self.assertTrue(LINE.person_east[0] <= person["east"] <= LINE.person_east[1])

    def test_the_glowing_person_is_the_only_difference(self):
        """The visible share is measured on a copy of the world in which the person glows."""
        plain, glowing = (forest(7, 100, glow=glow)[0].splitlines() for glow in (False, True))
        changed = [line for line, other in zip(plain, glowing) if line != other]
        self.assertEqual(len(plain), len(glowing))
        self.assertTrue(changed and all("<material>" in line for line in changed))


class ForestToSearch(unittest.TestCase):
    """The forest that the drone searches: 200 x 200 m, and 20 m more on each side."""

    def test_it_reaches_everything_the_camera_sees(self):
        """240 x 240 m is 5.76 hectares, so 100 per hectare is 576 trees."""
        root = ElementTree.fromstring(world("forest", forest(7, 100, SEARCH)[0]))
        places = trunks(root)
        self.assertEqual(len(places), 576)
        self.assertTrue((places.min(axis=0) > -20).all() and (places.min(axis=0) < -15).all())
        self.assertTrue((places.max(axis=0) < 220).all() and (places.max(axis=0) > 215).all())
        self.assertGreaterEqual(np.hypot(*places.T).min(), 6, "the drone takes off from a clearing")

    def test_three_persons_who_lie_apart(self):
        persons = forest(7, 0, SEARCH, persons=3)[1]["persons"]
        places = np.array([(person["north"], person["east"]) for person in persons])
        self.assertEqual(len(places), 3)
        between = np.hypot(*(places[:, None] - places[None]).transpose(2, 0, 1)) + 999 * np.eye(3)
        self.assertGreaterEqual(between.min(), 10)
        self.assertTrue(((places >= 5) & (places <= 195)).all())

    def test_the_first_person_is_the_same_when_there_are_more(self):
        self.assertEqual(forest(7, 0, SEARCH, persons=3)[1]["persons"][0], forest(7, 0, SEARCH)[1]["persons"][0])

    def test_things_that_somebody_left_lie_apart_and_the_person_is_the_same(self):
        models, truth = forest(7, 100, SEARCH, left=(sacks, chair, tent))
        self.assertEqual(truth["persons"], forest(7, 100, SEARCH)[1]["persons"])
        self.assertEqual([one["kind"] for one in truth["left"]], ["sacks", "chair", "tent"])
        places = [(one["north"], one["east"]) for one in truth["left"] + truth["persons"]]
        self.assertGreater(
            min(np.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(places) for b in places[:i]), 10
        )
        root = ElementTree.fromstring(world("forest", models))
        names = [visual.get("name") for visual in root.findall("world/model[@name='left']/link/visual")]
        self.assertEqual({name.split("_")[0] for name in names}, {"left0", "left1", "left2"})
        self.assertEqual(len(names), len(set(names)))
        east, north = map(
            float, root.find("world/model[@name='left']/link/visual[@name='left2_room']/pose").text.split()[:2]
        )
        self.assertEqual((north, east), places[2])

    def test_the_first_of_them_can_lie_beside_the_person(self):
        """Close enough to belong to them, but not on top of them. The others are at the usual distance."""
        for seed in range(20):
            truth = forest(seed, 0, SEARCH, left=(sacks, chair, tent), beside=True)[1]
            person, away = (
                truth["persons"][0],
                [
                    np.hypot(one["north"] - truth["persons"][0]["north"], one["east"] - truth["persons"][0]["east"])
                    for one in truth["left"]
                ],
            )
            self.assertEqual(person, forest(seed, 0, SEARCH)[1]["persons"][0])
            self.assertTrue(1.49 <= away[0] <= 2.51 and min(away[1:]) >= 10, away)

    def test_without_them_nothing_is_different(self):
        self.assertNotIn("left", forest(7, 0, SEARCH)[1])


if __name__ == "__main__":
    unittest.main()
