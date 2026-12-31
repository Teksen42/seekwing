import unittest

import numpy as np

from vision.experiments.model_on_real import judge, once_each, share_found


class OnceEach(unittest.TestCase):
    def test_the_same_person_in_two_tiles_counts_once(self):
        boxes = [np.array(box) for box in ((100, 100, 140, 180), (102, 98, 141, 176), (400, 100, 440, 180))]
        self.assertEqual(once_each(boxes, [0.5, 0.9, 0.3]), [(0.9, (102, 98, 141, 176)), (0.3, (400, 100, 440, 180))])


class Judge(unittest.TestCase):
    def test_two_boxes_on_one_person_and_one_on_a_stone(self):
        """The people are given as left, top, width and height, and the boxes as two corners."""
        finds = [(0.9, (100, 100, 140, 180)), (0.6, (105, 120, 130, 170)), (0.4, (400, 100, 440, 180))]
        self.assertEqual(judge(finds, [(98, 101, 42, 80), (700, 700, 40, 40)]), ([0.9, 0.0], [0.4]))


class ShareFound(unittest.TestCase):
    def test_the_threshold_is_the_one_that_gives_this_many_false_alarms(self):
        persons, wrong = [0.9, 0.5, 0.3, 0.0], [0.8, 0.4, 0.2]
        self.assertEqual(share_found(persons, wrong, allowed=0), 0.25)
        self.assertEqual(share_found(persons, wrong, allowed=1), 0.5)
        self.assertEqual(share_found(persons, wrong, allowed=2), 0.75)
        self.assertEqual(share_found(persons, wrong, allowed=9), 0.75)  # a person without a box is never found


if __name__ == "__main__":
    unittest.main()
