import unittest

from vision.experiments.limits import best, best_for_bags, common, few_visits, reported, visits


def find(seed, score, again, metres=0.5):
    return {"seed": seed, "find": [score, metres, 0, 0, ""], "again": {"25": [[again, None]] * 9}}


class Reported(unittest.TestCase):
    def test_a_forest_counts_once_and_both_limits_must_be_passed(self):
        lines = {
            "usual": [find(1, 0.7, 0.5), find(1, 0.8, 0.5), find(2, 0.7, 0.2), find(3, 0.4, 0.5)],
            "standing": [find(1, 0.7, 0.5)],
        }
        self.assertEqual(reported(lines, 0.5, 0.3), 2)
        self.assertEqual(reported(lines, 0.5, 0.1), 3)
        self.assertEqual(reported(lines, 0.3, 0.1), 4)

    def test_what_the_search_took_for_a_bag_counts_too(self):
        lines = {"rucksack": [find(1, 0.7, 0.5) | {"kind": "bag"}]}
        self.assertEqual([reported(lines, 0.5, 0.3, bag_limit) for bag_limit in (0.6, 0.8)], [1, 0])


class Best(unittest.TestCase):
    """Two people and a thing. The thing has 0.65 in the search and 0.30 in the second look."""

    persons = {"usual": [find(1, 0.70, 0.60), find(2, 0.55, 0.40)]}
    things = {"rucksack": [find(1, 0.65, 0.30)]}

    def test_the_second_look_goes_as_high_as_it_can_before_the_search_does(self):
        # Both people can be kept without the thing: with a limit from 0.30 to 0.39 in the second look, and up to 0.54
        # in the search.
        self.assertEqual(best(self.persons, self.things, 0), (2, 0, 0.54, 0.39))

    def test_a_person_is_worth_more_than_a_high_limit(self):
        # Here the second person can only be kept together with the thing.
        self.assertEqual(best(self.persons, {"rucksack": [find(1, 0.65, 0.50)]}, 0), (1, 0, 0.69, 0.59))
        self.assertEqual(best(self.persons, {"rucksack": [find(1, 0.65, 0.50)]}, 1), (2, 1, 0.54, 0.39))

    def test_a_bag_that_can_be_taken_for_a_person_moves_the_limits(self):
        """The search has a separate limit for bags, so only the second look can keep it out. That takes a limit over
        0.45, and then one person is lost."""
        bag = {"rucksack": [find(1, 0.65, 0.45) | {"kind": "bag"}]}
        self.assertEqual(best(self.persons, bag, 0), (2, 0, 0.54, 0.39))  # without a second look at bags
        self.assertEqual(best(self.persons, bag, 0, 0.6), (1, 0, 0.69, 0.59))


class Visits(unittest.TestCase):
    """How many finds the drone checks in a flight. A practice forest is 20 x 37 m, and a flight covers 200 x 200 m,
    which is 54 times as much."""

    forests = [{"finds": {"A": [[0.9, 0.2], [0.55, 9.0], [0.35, 9.0]]}}] + [{"finds": {"A": []}}] * 99

    def test_a_find_in_a_hundred_practice_forests_is_half_a_visit_on_a_flight(self):
        self.assertAlmostEqual(visits(self.forests, 0.30), 2 * 40_000 / 740 / 100)
        self.assertAlmostEqual(visits(self.forests, 0.40), 40_000 / 740 / 100)
        self.assertEqual(visits(self.forests, 0.60), 0)  # the one at 0.9 is at the person

    def test_the_lowest_limit_with_no_more_visits_than_that(self):
        self.assertEqual([few_visits(self.forests, most) for most in (2, 1, 0.5)], [0.30, 0.35, 0.55])


class Bags(unittest.TestCase):
    def test_a_rucksack_that_is_missed_weighs_as_much_as_two_wrong_bags(self):
        """Three rucksacks at 0.9, 0.6 and 0.3. Including the third also includes one, two or three chairs."""

        def lines(*all_sure):
            return [find(seed, 0.7, 0.1) | {"as_bag": {"25": [sure] * 9}} for seed, sure in enumerate(all_sure)]

        for chairs, right, wrong, bag_sure in (
            ((0.5,), 3, 1, 0.29),
            ((0.5, 0.4), 2, 0, 0.59),
            ((0.5, 0.45, 0.4), 2, 0, 0.59),
            ((0.2,), 3, 0, 0.29),
        ):
            self.assertEqual(
                best_for_bags([{"rucksack": lines(0.9, 0.6, 0.3), "chair": lines(*chairs)}], 0.5, 0.3, 0.5),
                (right, wrong, bag_sure),
            )
        # The same forests seen from two heights count twice, and the limit must work for both.
        self.assertEqual(
            best_for_bags(
                [{"rucksack": lines(0.9), "chair": lines(0.4)}, {"rucksack": lines(0.6), "chair": lines(0.5)}],
                0.5,
                0.3,
                0.5,
            ),
            (2, 0, 0.59),
        )

    def test_the_finds_of_a_search_for_bags_have_their_own_visits(self):
        forests = [{"finds": {"A": [], "bag": [[0.8, 9.0]]}}] + [{"finds": {"A": []}}] * 99
        self.assertAlmostEqual(visits(forests, 0.5, "bag"), 40_000 / 740 / 100)
        self.assertEqual(visits(forests, 0.5), 0)


class Common(unittest.TestCase):
    def test_only_the_forests_that_both_have_seen(self):
        old, new = [{"seed": 1}, {"seed": 2}], [{"seed": 2}, {"seed": 3}]
        self.assertEqual(common(old, new), {2})


if __name__ == "__main__":
    unittest.main()
