import unittest

from both_looks import told


def find(seed, score, metres, again):
    """One line from closer.py. again is how sure the model was in the eight pictures around the find. The one over it is 1 and must not count."""
    around = [[again, None]] * 4 + [[1.0, None]] + [[again, None]] * 4
    return {"seed": seed, "find": [score, metres, 0, 0, ""], "again": {"25": around}}


class Told(unittest.TestCase):
    def test_a_find_has_to_be_over_both_limits(self):
        lines = [find(1, 0.6, 0.5, 0.3), find(2, 0.5, 0.5, 0.3), find(3, 0.6, 0.5, 0.2)]
        self.assertEqual(told(lines, 0.5, 0.2), ({1}, 0))

    def test_it_is_the_mean_all_the_way_round(self):
        line = find(1, 0.6, 0.5, 0.0)
        line["again"]["25"][0] = [0.88, None]  # 0.88 / 8 = 0.11
        self.assertEqual(told([line], 0.5, 0.1), ({1}, 0))
        self.assertEqual(told([line], 0.5, 0.12), (set(), 0))

    def test_what_is_far_away_is_another_false_alarm(self):
        lines = [find(1, 0.6, 3.0, 0.3), find(1, 0.6, 3.1, 0.3), find(1, 0.6, 9, 0.1), find(2, 0.6, 9, 0.3)]
        self.assertEqual(told(lines, 0.5, 0.2), ({1}, 2))

    def test_a_forest_counts_once(self):
        self.assertEqual(told([find(1, 0.6, 0.5, 0.3), find(1, 0.7, 1.5, 0.3)], 0.5, 0.2), ({1}, 0))


if __name__ == "__main__":
    unittest.main()
