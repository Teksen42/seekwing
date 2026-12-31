import unittest

import numpy as np

from vision.drone.finding import Grid, look, search
from vision.drone.geometry import Camera, Pose
from vision.drone.ground_map import GroundMap

CAMERA = Camera(160, 120, 50)
GRID = Grid(north=(-10, 30), east=(-20, 20), cell=0.25)
SIZE = 2  # cells that the scores are averaged over: PERSON_WIDTH / cell


def flight(seed=0):
    """Pictures of noise from eight places along a line, all of them tilted."""
    rng = np.random.default_rng(seed)
    poses = [Pose(n, rng.normal(0, 1), 40, *rng.normal(0, 3, 2), rng.normal(0, 5)) for n in range(0, 16, 2)]
    return [rng.uniform(0, 255, (120, 160, 3)) for _ in poses], poses


class SameAsSearch(unittest.TestCase):
    def test_picture_by_picture_gives_the_same_as_all_at_once(self):
        """search() goes through the whole grid for every picture. The map only uses the part that the picture
        covers."""
        pictures, poses = flight()
        looks = look(CAMERA, pictures, 40)
        wanted, _ = search(CAMERA, pictures, looks, poses, GRID)
        ground = GroundMap(GRID)
        for odd, pose in zip(looks, poses):
            ground.add(CAMERA, odd, pose)
        np.testing.assert_allclose(ground.score("A"), wanted["A"], atol=1e-9)
        np.testing.assert_allclose(ground.score("B"), wanted["B"], atol=1e-9)

    def test_a_picture_beside_the_field_changes_nothing(self):
        pictures, _ = flight()
        ground = GroundMap(GRID)
        ground.add(CAMERA, look(CAMERA, pictures[:1], 40)[0], Pose(500, 500, 40))
        self.assertEqual(ground.times.sum(), 0)


class ClearestPicture(unittest.TestCase):
    def test_the_one_with_the_highest_score_of_the_place(self):
        """The drone hovers over (0, 0). The middle has its highest score in the second picture."""
        ground, pose = GroundMap(GRID), Pose(0, 0, 40)
        for score, file in ((50, "a.jpg"), (90, "b.jpg"), (70, "c.jpg")):
            odd = np.zeros((CAMERA.height, CAMERA.width))
            odd[50:70, 70:90] = score
            ground.add(CAMERA, odd, pose, file)
        self.assertEqual(ground.clearest(0.1, 0.1), "b.jpg")


class NewFinds(unittest.TestCase):
    def setUp(self):
        self.ground = GroundMap(GRID)
        self.ground.times[:] = 10
        self.ground.total[:] = 10.0  # a mean of 1 everywhere

    def new_finds(self, earlier=()):
        return self.ground.new_finds("B", threshold=20, least=5, apart=3, earlier=earlier, part=self.ground.changed)

    def test_only_in_one_part_of_the_map(self):
        self.ground.total[80, 80] = 500  # 10.1 m north, 0.1 m east
        self.ground.total[80, 100] = 400
        part = self.ground.around(12, 1, 3)
        finds = self.ground.new_finds("B", threshold=20, least=5, apart=3, earlier=(), part=part)
        self.assertEqual(finds, [(50, -10 + 80.5 * 0.25, -20 + 80.5 * 0.25)])
        self.assertEqual(self.ground.new_finds("B", 20, 5, 3, (), self.ground.around(-9, -19, 3)), [])

    def test_the_same_person_is_reported_once(self):
        self.ground.total[80, 80] = 500
        self.ground.total[82, 80] = 400  # half a metre away
        finds = self.new_finds()
        self.assertEqual(len(finds), 1)
        score, north, east = finds[0]
        self.assertEqual((score, north, east), (50, -10 + 80.5 * 0.25, -20 + 80.5 * 0.25))
        self.assertEqual(self.new_finds(finds), [])

    def test_two_people_are_two_finds(self):
        self.ground.total[80, 80] = 500
        self.ground.total[80, 100] = 400  # five metres away
        self.assertEqual(len(self.new_finds()), 2)

    def test_a_place_seen_too_few_times_must_wait(self):
        self.ground.total[80, 80] = 500
        self.ground.times[80, 80] = 4
        self.assertEqual(self.new_finds(), [])


if __name__ == "__main__":
    unittest.main()
