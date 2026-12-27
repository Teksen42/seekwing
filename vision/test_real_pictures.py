import unittest

import cv2
import numpy as np

from real_pictures import PIXELS_PER_METRE, SIZE, fit, found_at, judge


class Fit(unittest.TestCase):
    def test_a_picture_that_was_moved_and_turned(self):
        """The corners of the middle must land within a pixel of where they were moved to."""
        rng = np.random.default_rng(1)
        whole = cv2.GaussianBlur(rng.uniform(0, 255, (SIZE, SIZE, 3)).astype(np.float32), (0, 0), 3) * 8 - 900
        moved = np.vstack([cv2.getRotationMatrix2D((512, 512), 2.4, 1.01), [0, 0, 1]])
        moved[:2, 2] += 150, -80
        picture = cv2.warpPerspective(whole, moved, (SIZE, SIZE), borderValue=(100, 100, 100))
        matrix = fit(picture, whole, turned=-2)
        corners = np.array([[300, 300, 1], [700, 300, 1], [300, 700, 1], [700, 700, 1.0]]).T
        got, right = matrix @ corners, moved @ corners
        np.testing.assert_allclose(got[:2] / got[2], right[:2] / right[2], atol=1)


class Judge(unittest.TestCase):
    def test_a_person_a_false_alarm_and_the_lamp(self):
        """One person at (100, 60), found 0.4 m wrong. Something stronger at the lamp does not count."""
        score = np.zeros((200, 300)) - np.inf
        for right, down, strength in ((100 + 0.4 * PIXELS_PER_METRE, 60, 5), (250, 150, 9), (30, 150, 3)):
            score[int(down), int(right)] = strength
        self.assertEqual(judge(score, [(100, 60)], lamp=(250, 150)), [(5.0, 0), (3.0, None)])

    def test_the_same_person_only_counts_once(self):
        """The second find is 1.2 m from the person: too far to be right, too near to be a false alarm."""
        score = np.zeros((200, 300)) - np.inf
        score[60, 110], score[60, int(100 - 1.2 * PIXELS_PER_METRE)] = 5, 4
        self.assertEqual(judge(score, [(100, 60)], lamp=(250, 150)), [(5.0, 0)])


class FoundAt(unittest.TestCase):
    def test_the_threshold_is_the_same_in_all_sets(self):
        """In order: person, person, false, person, false."""
        lines = [{"finds": {"A": [(9, 0), (5, None), (2, None)]}}, {"finds": {"A": [(7, 1), (4, 0)]}}]
        self.assertEqual([found_at(lines, "A", allowed) for allowed in (0, 1, 2)], [2, 3, 3])


if __name__ == "__main__":
    unittest.main()
