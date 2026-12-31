import unittest
from dataclasses import replace

import numpy as np

from vision.drone.geometry import Camera, Pose
from vision.experiments.lining_up import line_up
from vision.simulator.simple_forest import draw, make_forest


class LineUp(unittest.TestCase):
    def test_pictures_in_wrong_places_are_moved_back(self):
        camera = Camera(320, 240, 50)
        rng = np.random.default_rng(1)
        forest = make_forest(3, 100)
        true = [Pose(north, 0, 40) for north in range(-12, 13, 3)]
        pictures = [draw(forest, camera, pose, rng).picture for pose in true]
        wrong = [replace(p, north=p.north + rng.normal(0, 0.5), east=p.east + rng.normal(0, 0.5)) for p in true]

        def apart(poses):
            """Metres between where a picture is laid and where it belongs, relative to the group."""
            error = np.array([(p.north - t.north, p.east - t.east) for p, t in zip(poses, true)])
            return np.hypot(*(error - error.mean(axis=0)).T).max()

        self.assertGreater(apart(wrong), 0.5)
        self.assertLess(apart(line_up(camera, pictures, wrong, 40.0)), 0.2)


if __name__ == "__main__":
    unittest.main()
