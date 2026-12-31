import unittest

import numpy as np

from vision.flights.see_through import without_leaves


def under_leaves(rng, ground, number, covered):
    """The same ground in every picture, under square branches of 0.6 m in different shades of green, at new places each
    time."""
    pictures = []
    for _ in range(number):
        picture, hidden = ground.copy(), np.zeros(ground.shape[:2], bool)
        while hidden.mean() < covered:
            top, left = rng.integers(-40, 160, 2)
            leaf = slice(max(top, 0), max(top + 48, 0)), slice(max(left, 0), max(left + 48, 0))
            picture[leaf] = rng.uniform(20, 200) * np.array((0.7, 1, 0.3)) + rng.normal(0, 8, 3)
            hidden[leaf] = True
        pictures.append(picture + rng.normal(0, 3, picture.shape))
    return np.clip(pictures, 0, 255).astype(np.uint8)


class WithoutLeaves(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(1)
        self.ground = np.full((160, 160, 3), (90.0, 70.0, 45.0))
        self.ground[50:106, 62:98] = 200, 30, 30  # a red jacket, 0.7 x 0.45 m, because a pixel is 0.0125 m

    def wrong(self, picture):
        """The mean error in the colours of the person."""
        return float(np.abs(picture[54:102, 66:94] - self.ground[54:102, 66:94]).mean())

    def test_a_person_who_is_hidden_in_two_of_three_pictures_is_seen(self):
        pictures = under_leaves(self.rng, self.ground, 60, covered=0.67)
        self.assertGreater(self.wrong(pictures.mean(axis=0)), 25)  # the plain mean, for comparison
        self.assertLess(self.wrong(without_leaves(pictures)), 8)

    def test_nothing_is_seen_that_no_picture_shows(self):
        """Leaves that cover a place in every picture must stay. The method must not invent any ground."""
        pictures = np.repeat(under_leaves(self.rng, self.ground, 1, covered=0.99), 20, axis=0)
        np.testing.assert_allclose(without_leaves(pictures), pictures[0], atol=6)

    def test_one_picture_is_itself(self):
        pictures = under_leaves(self.rng, self.ground, 1, covered=0.3)
        np.testing.assert_allclose(without_leaves(pictures), pictures[0], atol=1)


if __name__ == "__main__":
    unittest.main()
