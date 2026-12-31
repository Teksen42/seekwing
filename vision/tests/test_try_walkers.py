import unittest

from vision.drone.geometry import Pose
from vision.drone.second_look import CAMERA
from vision.experiments.try_walkers import WEAKEST, judge, on_the_ground


class Judge(unittest.TestCase):
    def pictures(self, box):
        """The drone flies north past someone who walks east at 1.3 m/s. box(time) is the place of the box."""
        return [{"time": i / 4, "person": [3, 1.3 * i / 4], "boxes": [[*box(i / 4), 0.6]]} for i in range(28)]

    def test_the_walker_is_the_person(self):
        self.assertEqual(judge(self.pictures(lambda time: (3, 1.3 * time)), 0.5), (28, 1, 0))

    def test_somebody_else_walks(self):
        seen, right, wrong = judge(self.pictures(lambda time: (12, 1.3 * time)), 0.5)
        self.assertEqual((seen, right), (0, 0))
        self.assertEqual(wrong, 1)

    def test_boxes_under_the_threshold_do_not_count(self):
        self.assertEqual(judge(self.pictures(lambda time: (3, 1.3 * time)), 0.7), (0, 0, 0))


class OnTheGround(unittest.TestCase):
    def test_the_middle_of_each_box_that_is_not_too_weak(self):
        """The camera looks straight down from 40 m, so the middle of the picture shows the place directly below it."""
        u, v = CAMERA.width / 2, CAMERA.height / 2
        boxes = [[u - 9, v - 20, u + 9, v + 20], [0, 0, 10, 10]]
        self.assertEqual(on_the_ground(Pose(30, 50, 40), boxes, [0.7, WEAKEST - 0.01]), [[30.0, 50.0, 0.7]])


if __name__ == "__main__":
    unittest.main()
