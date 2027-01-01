import unittest

from vision.experiments.both_looks import (
    not_looked_at,
    together,
    told,
    told_bags,
    verdict,
    verdict_bags,
    verdict_varied,
)


def find(seed, score, metres, again):
    """One line from closer.py. again is the confidence in the eight pictures around the find. The one from directly
    above is 1, and must not count."""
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


class Bags(unittest.TestCase):
    """The search took the rucksack in forest 1 for a person, and the one in forest 2 for a bag."""

    lines = [
        find(1, 0.7, 0.5, 0.1) | {"as_bag": {"25": [0.8] * 9}},
        find(2, 0.6, 0.5, 0.1) | {"kind": "bag", "as_bag": {"25": [0.8] * 9}},
    ]

    def test_the_drone_goes_back_to_what_it_took_for_a_bag_too(self):
        self.assertEqual(told_bags(self.lines, 0.5, 0.3, 0.5, 0.7), ({1, 2}, 0))
        # The confidence in the second is below this limit for the search.
        self.assertEqual(told_bags(self.lines, 0.5, 0.3, 0.65, 0.7), ({1}, 0))
        self.assertEqual(told_bags(self.lines, 0.5, 0.3, 0.5, 0.9), (set(), 0))

    def test_the_two_clearest_of_the_eight_count_for_a_bag(self):
        """Leaves hide it in the others. The middle one is from directly above, where the drone does not fly."""
        seen = [0.0, 0.9, 0.0, 0.0, 1.0, 0.0, 0.7, 0.1, 0.0]
        line = find(1, 0.7, 0.5, 0.1) | {"as_bag": {"25": seen}}
        self.assertEqual([told_bags([line], 0.5, 0.3, 0.5, sure) for sure in (0.79, 0.81)], [({1}, 0), (set(), 0)])

    def test_a_person_is_never_a_bag(self):
        self.assertEqual(told_bags(self.lines, 0.5, 0.05, 0.5, 0.7), (set(), 0))
        self.assertEqual(told(self.lines, 0.5, 0.05, 0.5), ({1, 2}, 0))
        self.assertEqual(told(self.lines, 0.5, 0.05), ({1}, 0))  # without bags, only finds of people are checked

    def test_what_looks_like_a_bag_counts_against_a_person(self):
        """0.3 as a person and 0.8 as a bag. With a weight of 0.2, 0.3 - 0.2 x 0.8 = 0.14 is left."""
        line = find(1, 0.7, 0.5, 0.3) | {"as_bag": {"25": [0.8] * 9}}
        self.assertEqual(told([line], 0.5, 0.2, 0.5), ({1}, 0))
        self.assertEqual([told([line], 0.5, sure, 0.5, 0.2) for sure in (0.13, 0.15)], [({1}, 0), (set(), 0)])
        self.assertEqual([told_bags([line], 0.5, sure, 0.5, 0.7, 0.2) for sure in (0.13, 0.15)], [(set(), 0), ({1}, 0)])

    def test_an_older_model_has_no_name_for_a_bag(self):
        self.assertEqual(told([find(1, 0.9, 0.5, [0.6] * 9) | {"as_bag": {}}], 0.5, 0.3), ({1}, 0))

    def test_a_bag_right_beside_a_person_is_no_find_of_its_own(self):
        bag = {"kind": "bag", "as_bag": {"25": [0.8] * 9}}

        def lines(north):
            return [
                find(1, 0.7, 9.0, 0.6) | {"find": [0.7, 9.0, 10, 20, ""], "as_bag": {"25": [0.0] * 9}},
                find(1, 0.6, 0.5, 0.1) | bag | {"find": [0.6, 0.5, north, 20, ""]},
            ]

        self.assertEqual(
            [told_bags(lines(north), 0.5, 0.3, 0.5, 0.7) for north in (11.9, 12.1)], [(set(), 0), ({1}, 0)]
        )
        # With this limit the search does not report the person.
        self.assertEqual(told_bags(lines(11.9), 0.75, 0.3, 0.5, 0.7), ({1}, 0))

    def test_and_cannot_be_reported_as_a_person_either(self):
        """The confidence in a person at the rucksack is 0.2 in the second look at the first find, and 0.4 at the
        second."""

        def lines(north):
            return [
                find(1, 0.7, 0.5, 0.2) | {"find": [0.7, 0.5, 10, 20, ""]},
                find(1, 0.6, 0.5, 0.4) | {"kind": "bag", "find": [0.6, 0.5, north, 20, ""]},
            ]

        self.assertEqual([told(lines(north), 0.5, 0.3, 0.5) for north in (10.1, 12.1)], [(set(), 0), ({1}, 0)])

    def test_the_rule_for_a_model_that_knows_bags(self):
        """The rule of docs/decision-log.md number 125, in forests out of 100. bag is how many rucksacks are reported as
        bags."""
        old = {
            "usual": 98,
            "person": 97,
            "standing": 88,
            "sitting": 91,
            "fetched": 95,
            "laid": 96,
            "walking": 98,
            "rucksack": 8,
            "tarpaulin": 0,
            "sacks": 1,
            "chair": 0,
            "tent": 0,
        }

        def yes(bag=80, **changes):
            return verdict_bags(old, old | changes, {"rucksack": bag})

        self.assertEqual(yes(), [True] * 4)
        self.assertEqual([yes(usual=90)[0], yes(usual=89)[0]], [True, False])
        self.assertEqual([yes(rucksack=9)[1], yes(tent=5)[1], yes(tent=6)[1]], [False, True, False])
        self.assertEqual([yes(bag=79)[2], yes(walking=95)[3], yes(walking=94)[3]], [False, True, False])

    def test_a_bag_where_there_is_none(self):
        self.assertEqual(
            told_bags([find(1, 0.7, 9.0, 0.1) | {"as_bag": {"25": [0.8] * 9}}], 0.5, 0.3, 0.5, 0.7), (set(), 1)
        )


class NotLookedAt(unittest.TestCase):
    """If closer.py is interrupted, its file is short. The finds it did not reach must not count as rejected."""

    forests = [
        {"seed": 1, "finds": {"A": [[0.6, 0.5, 0, 0, ""], [0.4, 9, 0, 0, ""]]}},
        {"seed": 2, "finds": {"A": [[0.7, 0.5, 0, 0, ""]]}},
    ]

    def test_also_the_finds_of_a_search_for_bags(self):
        forests = [{"seed": 1, "finds": {"A": [], "bag": [[0.7, 0.5, 0, 0, ""]]}}]
        self.assertEqual(
            [
                not_looked_at(forests, [], 0.5),
                not_looked_at(forests, [], 0.5, 0.6),
                not_looked_at(forests, [], 0.5, 0.8),
            ],
            [0, 1, 0],
        )

    def test_all_of_them(self):
        self.assertEqual(not_looked_at(self.forests, [find(1, 0.6, 0.5, 0.3), find(2, 0.7, 0.5, 0.3)], 0.5), 0)

    def test_one_is_missing(self):
        self.assertEqual(not_looked_at(self.forests, [find(1, 0.6, 0.5, 0.3)], 0.5), 1)
        self.assertEqual(not_looked_at(self.forests, [find(1, 0.6, 0.5, 0.3), find(2, 0.7, 0.5, 0.3)], 0.3), 1)


class Verdict(unittest.TestCase):
    """The rule of docs/decision-log.md number 105, in forests out of 100. low is the lower end of the interval for
    standing and sitting people."""

    old = {
        "usual": 98,
        "person": 72,
        "fetched": 80,
        "walking": 89,
        "rucksack": 14,
        "tarpaulin": 4,
        "sacks": 6,
        "chair": 4,
        "tent": 6,
    }

    def test_as_good_as_it_may_just_be(self):
        self.assertEqual(
            verdict(
                self.old,
                {
                    "usual": 95,
                    "person": 69,
                    "fetched": 77,
                    "walking": 86,
                    "rucksack": 24,
                    "tarpaulin": 4,
                    "sacks": 6,
                    "chair": 4,
                    "tent": 6,
                },
                low=0.1,
            ),
            [True] * 6,
        )

    def test_each_part_on_its_own(self):
        self.assertEqual(verdict(self.old, self.old, low=0), [False, True, True, True, True, True])
        for i, change in enumerate(
            ({"usual": 94}, {"person": 68}, {"fetched": 76}, {"tent": 10, "chair": 11}, {"walking": 85}), 1
        ):
            self.assertEqual(verdict(self.old, self.old | change, low=1), [part != i for part in range(6)])

    def test_those_who_lie_may_count_together(self):
        # 3 + 2 + 0 = 5 fewer are allowed in total, no matter which of the three groups they are in.
        self.assertTrue(
            together(self.old, self.old | {"usual": self.old["usual"] - 3, "person": self.old["person"] - 2})
        )
        self.assertTrue(
            together(self.old, self.old | {"usual": self.old["usual"] - 9, "fetched": self.old["fetched"] + 4})
        )
        self.assertFalse(together(self.old, self.old | {"person": self.old["person"] - 6}))


class Varied(unittest.TestCase):
    """The rule of docs/decision-log.md number 113, in forests out of 100. low is the lower end of the interval for the
    stranger."""

    old = {
        "usual": 100,
        "person": 73,
        "standing": 94,
        "sitting": 97,
        "fetched": 97,
        "laid": 80,
        "walking": 97,
        "rucksack": 13,
        "tarpaulin": 0,
        "sacks": 1,
        "chair": 2,
        "tent": 0,
    }

    def test_as_good_as_it_may_just_be(self):
        self.assertEqual(
            verdict_varied(self.old, self.old | {"standing": 90, "laid": 76, "walking": 94, "tent": 10}, low=0.1),
            [True] * 4,
        )

    def test_each_part_on_its_own(self):
        self.assertEqual(verdict_varied(self.old, self.old, low=0), [False, True, True, True])
        for i, change in enumerate(({"standing": 90, "laid": 75}, {"tent": 11}, {"walking": 93}), 1):
            self.assertEqual(verdict_varied(self.old, self.old | change, low=1), [part != i for part in range(4)])


if __name__ == "__main__":
    unittest.main()
