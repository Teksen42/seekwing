import re
import unittest

import numpy as np

from vision.simulator.forest import forest
from vision.drone.geometry import Pose, place_to_pixel
from vision.simulator.things import walking
from vision.experiments.unfamiliar import CAMERA, FETCHED, LAID, away_from_walker, forest_with, laid, walk


class Walk(unittest.TestCase):
    def test_they_reach_their_place_with_the_drone_and_go_where_their_body_points(self):
        """The drone flies 4 m in a second and they walk 1.3 m, so when it is 4 m further north they are 1.3 m further
        along."""
        models = forest(3, 0, somebody=walking)[0]
        before, there, after = walk(models, [Pose(-4, 0, 40), Pose(0, 0, 40), Pose(4, 0, 40)])
        np.testing.assert_allclose(there, (0, 0))
        np.testing.assert_allclose(before, -np.array(after))
        self.assertAlmostEqual(float(np.hypot(*after)), 1.3)


class AwayFromWalker(unittest.TestCase):
    def test_they_have_to_be_there_in_the_picture_that_shows_the_find(self):
        """They walk 5 m east from 1 m north and 2 m east. The model sees something at the end of the path, in the last
        picture or already in the first."""
        poses, steps = [Pose(0, 0, 40), Pose(2, 0, 40)], [(0, 0), (0, 5)]
        for clearest, metres in ((1, 0), (0, 5)):
            looks = [np.zeros((CAMERA.height, CAMERA.width)) for _ in poses]
            u, v = place_to_pixel(CAMERA, poses[clearest], 1, 7)
            looks[clearest][int(v) - 5 : int(v) + 5, int(u) - 5 : int(u) + 5] = 0.8
            self.assertEqual(away_from_walker(looks, poses, (1, 2), steps, 1, 7), metres)


class Fetched(unittest.TestCase):
    def test_they_are_where_the_usual_person_would_be_in_the_same_forest(self):
        for seed in range(3):
            (usual, usual_truth), (models, truth) = forest_with("usual", seed), forest_with("fetched", seed)
            there, person = truth["persons"][0], usual_truth["persons"][0]
            self.assertEqual((there["north"], there["east"]), (person["north"], person["east"]))
            mesh, up = FETCHED[there["jacket"]]
            self.assertIn(f"<pose>{there['east']:.3f} {there['north']:.3f} {up} 0 0", models)
            self.assertEqual([mesh in models, models.count("/meshes/")], [True, usual.count("/meshes/") + 1])

    def test_the_one_who_sits_is_put_down_on_the_ground(self):
        """The lowest point of that mesh is 0.618 m above its origin. The other two start at 0."""
        self.assertEqual({who: up for who, (_, up) in FETCHED.items()}, {"woman": 0, "man": 0, "dummy": -0.624})

    def test_all_three_are_used(self):
        self.assertEqual({forest_with("fetched", seed)[1]["persons"][0]["jacket"] for seed in range(20)}, set(FETCHED))


class Laid(unittest.TestCase):
    """The two standing figures by others, lying down. They are 1.7 and 1.9 m tall. As meshes they stand with their feet
    at 0 and face south."""

    def test_the_middle_of_the_body_is_at_the_place_and_the_back_or_the_face_is_up(self):
        seen = set()
        for seed in range(40):
            text, who = laid(np.random.default_rng(seed), 10, 20)
            east, north, up, roll, pitch, yaw = map(float, re.search("<pose>(.*?)</pose>", text)[1].split())
            turned = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]) @ np.array(
                [[1, 0, 0], [0, np.cos(roll), -np.sin(roll)], [0, np.sin(roll), np.cos(roll)]]
            )
            np.testing.assert_allclose((east, north) + (turned @ (0, 0, 0.85))[:2], (20, 10), atol=0.01)
            face = (turned @ (0, -1, 0))[2]
            self.assertAlmostEqual(face, 1 if who.endswith("on the back") else -1, places=2)
            self.assertEqual(pitch, 0)
            self.assertTrue(0.1 < up < 0.3)
            seen.add(who)
        self.assertEqual(seen, {f"{who} on the {side}" for who in LAID for side in ("back", "front")})


if __name__ == "__main__":
    unittest.main()
