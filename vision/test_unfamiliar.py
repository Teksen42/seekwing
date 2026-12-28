import unittest

import numpy as np

from forest import forest
from geometry import Pose
from things import walking
from unfamiliar import walk


class Walk(unittest.TestCase):
    def test_they_reach_their_place_with_the_drone_and_go_where_their_body_points(self):
        """The drone flies 4 m in a second and they walk 1.3 m, so when it is 4 m further north they are 1.3 m further on."""
        models = forest(3, 0, somebody=walking)[0]
        before, there, after = walk(models, [Pose(-4, 0, 40), Pose(0, 0, 40), Pose(4, 0, 40)])
        np.testing.assert_allclose(there, (0, 0))
        np.testing.assert_allclose(before, -np.array(after))
        self.assertAlmostEqual(float(np.hypot(*after)), 1.3)


if __name__ == "__main__":
    unittest.main()
