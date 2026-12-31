import unittest

import numpy as np

from vision.simulator import simple_forest
from vision.drone.geometry import Camera, Pose, place_to_pixel
from vision.simulator.simple_forest import draw, make_forest, to_cell

CAMERA = Camera(width=320, height=240, fov_deg=50)


class MakeForest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.forest = make_forest(seed=7, trees_per_hectare=300)

    def test_same_seed_same_forest_and_other_seed_another(self):
        again, other = make_forest(7, 300), make_forest(8, 300)
        np.testing.assert_array_equal(self.forest.ground, again.ground)
        for (_, sheet), (_, same) in zip(self.forest.sheets, again.sheets, strict=True):
            np.testing.assert_array_equal(sheet, same)
        self.assertNotEqual(self.forest.person_place, other.person_place)

    def test_number_of_trees(self):
        """96 x 60 m is 0.576 hectares, so 300 per hectare is 173 trees."""
        self.assertEqual(len(self.forest.trees), 173)

    def test_trunks_keep_their_distance(self):
        trees = np.array([(tree.north, tree.east) for tree in self.forest.trees])
        apart = np.hypot(*(trees[:, None] - trees[None]).transpose(2, 0, 1))
        np.fill_diagonal(apart, np.inf)
        self.assertGreaterEqual(apart.min(), 1.5)

    def test_density_does_not_move_the_person_or_change_the_clothes(self):
        bare = make_forest(7, 0)
        self.assertEqual(bare.person_place, self.forest.person_place)
        self.assertEqual(bare.clothes, self.forest.clothes)

    def test_without_a_person_every_find_is_a_false_alarm(self):
        forest = make_forest(7, 200, person=False)
        self.assertFalse(forest.person.any())
        self.assertEqual(np.hypot(*forest.person_place), np.inf)

    def test_without_a_person_the_trees_stand_in_the_same_places(self):
        self.assertEqual(make_forest(7, 200, person=False).trees, make_forest(7, 200).trees)


class Draw(unittest.TestCase):
    def test_same_seed_same_picture(self):
        forest = make_forest(3, 200)
        first = draw(forest, CAMERA, Pose(0, 0, 40), np.random.default_rng(1))
        second = draw(forest, CAMERA, Pose(0, 0, 40), np.random.default_rng(1))
        np.testing.assert_array_equal(first.picture, second.picture)

    def test_a_mark_on_the_ground_and_a_leaf_in_the_air_land_where_geometry_says(self):
        forest = make_forest(3, 0, person=False)
        forest.ground[:] = 0
        forest.ground[to_cell(6.0, -9.0)] = 255
        height = 12.0
        sheet = np.zeros(simple_forest.SHAPE, dtype=np.uint8)
        sheet[to_cell(-5.0, 7.0)] = 200
        forest.sheets.append((height, sheet))
        forest.palette[200] = (0, 0, 255)
        camera = Camera(1280, 960, 50)
        pose = Pose(1, 2, 40, roll=4, pitch=-6)
        shot = draw(forest, camera, pose, np.random.default_rng(0), noise=0).picture
        # The centre of a cell of 5 cm is half a cell from its corner.
        for colour, place in ((0, (6.0, -9.0, 0)), (2, (-5.0, 7.0, height))):
            other = shot[..., 0] if colour == 2 else np.zeros(shot.shape[:2])
            rows, columns = np.nonzero((shot[..., colour] == 255) & (other == 0))
            u, v = place_to_pixel(camera, pose, place[0] + 0.025, place[1] + 0.025, place[2])
            self.assertAlmostEqual(columns.mean() + 0.5, u, delta=1.0)
            self.assertAlmostEqual(rows.mean() + 0.5, v, delta=1.0)

    def test_a_picture_outside_the_forest_is_refused(self):
        with self.assertRaises(ValueError):
            draw(make_forest(3, 0), CAMERA, Pose(40, 0, 40), np.random.default_rng(0))

    def test_the_person_is_all_there_in_the_open_and_partly_hidden_among_trees(self):
        shares = []
        for density in (0, 400):
            forest = make_forest(5, density)
            shot = draw(forest, CAMERA, Pose(*forest.person_place, 40), np.random.default_rng(0))
            self.assertGreater(shot.person_pixels, 20)
            shares.append(shot.person_visible / shot.person_pixels)
        self.assertEqual(shares[0], 1.0)
        self.assertLess(shares[1], 1.0)


if __name__ == "__main__":
    unittest.main()
