"""Tests of the pictures from Gazebo. They need the Distrobox box, and are skipped everywhere else."""

import tempfile
import unittest
from pathlib import Path

import numpy as np

from vision.drone.geometry import Camera, Pose, pixel_to_place
from vision.simulator.markers import find_markers
from vision.simulator.worlds import FOV_DEG, HEIGHT, WIDTH, markers, world

try:
    from vision.simulator.rig import RIG, STEP, take_pictures
except ImportError:
    take_pictures = None


@unittest.skipIf(take_pictures is None, "Gazebo is not installed here")
class TakePictures(unittest.TestCase):
    def test_every_picture_belongs_to_its_pose(self):
        """The poses are far apart and tilted in all directions, so a picture that is one step early or late would be
        metres wrong."""
        models, truth = markers(1)
        rng = np.random.default_rng(0)
        poses = [
            Pose(*rng.uniform(10, 30, 2), 40 + rng.normal(), *rng.uniform(-8, 8, 2), rng.uniform(0, 360))
            for _ in range(20)
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "markers.sdf"
            path.write_text(world("markers", models, 0, STEP, RIG))
            pictures = list(take_pictures(path, poses, at_a_time=7))
        errors = [
            np.hypot(*np.subtract(pixel_to_place(Camera(WIDTH, HEIGHT, FOV_DEG), pose, *pixel), truth["markers"][name]))
            for picture, pose in zip(pictures, poses)
            for name, pixel in find_markers(picture).items()
        ]
        self.assertGreater(len(errors), 20)
        self.assertLess(max(errors), 0.05)

    def test_the_same_seed_gives_the_same_pictures(self):
        """That includes the noise. The camera does not move, so with another seed only the noise is different."""

        def pictures(seed):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "markers.sdf"
                path.write_text(world("markers", markers(1)[0], 0, STEP, RIG))
                return np.array(list(take_pictures(path, [Pose(20, 20, 40)] * 5, seed=seed)))

        first = pictures(1)
        np.testing.assert_array_equal(first, pictures(1))
        self.assertGreater(np.abs(first - pictures(2).astype(float)).mean(), 1)


if __name__ == "__main__":
    unittest.main()
