import unittest

from both_looks import not_looked_at, together, told, verdict, verdict_varied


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


class NotLookedAt(unittest.TestCase):
    """If closer.py stops halfway, its file is short, and the finds it never came to must not count as turned down."""
    forests = [{"seed": 1, "finds": {"A": [[0.6, 0.5, 0, 0, ""], [0.4, 9, 0, 0, ""]]}}, {"seed": 2, "finds": {"A": [[0.7, 0.5, 0, 0, ""]]}}]

    def test_all_of_them(self):
        self.assertEqual(not_looked_at(self.forests, [find(1, 0.6, 0.5, 0.3), find(2, 0.7, 0.5, 0.3)], 0.5), 0)

    def test_one_is_missing(self):
        self.assertEqual(not_looked_at(self.forests, [find(1, 0.6, 0.5, 0.3)], 0.5), 1)
        self.assertEqual(not_looked_at(self.forests, [find(1, 0.6, 0.5, 0.3), find(2, 0.7, 0.5, 0.3)], 0.3), 1)


class Verdict(unittest.TestCase):
    """The rule of DECISIONS.md number 105, in forests out of 100. low is the lower end of the interval for those who stand and sit."""
    old = {"usual": 98, "person": 72, "fetched": 80, "walking": 89, "rucksack": 14, "tarpaulin": 4, "sacks": 6, "chair": 4, "tent": 6}

    def test_as_good_as_it_may_just_be(self):
        self.assertEqual(verdict(self.old, {"usual": 95, "person": 69, "fetched": 77, "walking": 86, "rucksack": 24, "tarpaulin": 4, "sacks": 6, "chair": 4, "tent": 6}, low=0.1),
                         [True] * 6)

    def test_each_part_on_its_own(self):
        self.assertEqual(verdict(self.old, self.old, low=0), [False, True, True, True, True, True])
        for i, change in enumerate(({"usual": 94}, {"person": 68}, {"fetched": 76}, {"tent": 10, "chair": 11}, {"walking": 85}), 1):
            self.assertEqual(verdict(self.old, self.old | change, low=1), [part != i for part in range(6)])


    def test_those_who_lie_may_count_together(self):
        # 3 + 2 + 0 fewer is the most, and it does not matter who they are.
        self.assertTrue(together(self.old, self.old | {"usual": self.old["usual"] - 3, "person": self.old["person"] - 2}))
        self.assertTrue(together(self.old, self.old | {"usual": self.old["usual"] - 9, "fetched": self.old["fetched"] + 4}))
        self.assertFalse(together(self.old, self.old | {"person": self.old["person"] - 6}))


class Varied(unittest.TestCase):
    """The rule of DECISIONS.md number 113, in forests out of 100. low is the lower end of the interval for the stranger."""
    old = {"usual": 100, "person": 73, "standing": 94, "sitting": 97, "fetched": 97, "laid": 80, "walking": 97, "rucksack": 13, "tarpaulin": 0, "sacks": 1, "chair": 2, "tent": 0}

    def test_as_good_as_it_may_just_be(self):
        self.assertEqual(verdict_varied(self.old, self.old | {"standing": 90, "laid": 76, "walking": 94, "tent": 10}, low=0.1), [True] * 4)

    def test_each_part_on_its_own(self):
        self.assertEqual(verdict_varied(self.old, self.old, low=0), [False, True, True, True])
        for i, change in enumerate(({"standing": 90, "laid": 75}, {"tent": 11}, {"walking": 93}), 1):
            self.assertEqual(verdict_varied(self.old, self.old | change, low=1), [part != i for part in range(4)])


if __name__ == "__main__":
    unittest.main()
