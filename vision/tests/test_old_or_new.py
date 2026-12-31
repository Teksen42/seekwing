import unittest

from vision.experiments.old_or_new import verdict, verdict_upright


class Verdict(unittest.TestCase):
    """The rule of docs/decision-log.md number 79, in forests out of 100."""

    old = {"usual": 98, "person": 97, "sacks": 90, "chair": 60, "tent": 50}

    def test_as_good_at_people_and_quieter_about_things(self):
        self.assertEqual(
            verdict(self.old, {"usual": 95, "person": 94, "sacks": 60, "chair": 30, "tent": 10}), [True, True, True]
        )

    def test_one_person_too_many_is_lost(self):
        self.assertEqual(
            verdict(self.old, {"usual": 94, "person": 97, "sacks": 0, "chair": 0, "tent": 0}), [False, True, True]
        )
        self.assertEqual(
            verdict(self.old, {"usual": 98, "person": 93, "sacks": 0, "chair": 0, "tent": 0}), [True, False, True]
        )

    def test_the_three_things_are_added_up(self):
        self.assertEqual(verdict(self.old, self.old | {"sacks": 81, "chair": 10, "tent": 10})[2], False)
        self.assertEqual(verdict(self.old, self.old | {"sacks": 80, "chair": 10, "tent": 10})[2], True)

    def test_the_rest_does_not_count(self):
        self.assertEqual(
            verdict(
                self.old | {"heap": 10}, {"usual": 98, "person": 97, "sacks": 0, "chair": 0, "tent": 0, "heap": 99}
            ),
            [True] * 3,
        )


class VerdictUpright(unittest.TestCase):
    """Parts 1 to 3 of the rule of docs/decision-log.md number 95, and number 100. low is the lower end of the interval for
    the first of them."""

    old = {
        "usual": 98,
        "person": 97,
        "rucksack": 10,
        "tarpaulin": 10,
        "sacks": 10,
        "chair": 10,
        "tent": 10,
        "fetched": 90,
    }

    def test_as_good_as_it_may_just_be(self):
        self.assertEqual(
            verdict_upright(self.old, self.old | {"usual": 95, "person": 94, "fetched": 87, "rucksack": 25}, low=0.1),
            [True] * 5,
        )

    def test_each_part_on_its_own(self):
        self.assertEqual(verdict_upright(self.old, self.old, low=0), [False, True, True, True, True])
        self.assertEqual(verdict_upright(self.old, self.old | {"usual": 94}, low=1), [True, False, True, True, True])
        self.assertEqual(verdict_upright(self.old, self.old | {"person": 93}, low=1), [True, True, False, True, True])
        self.assertEqual(
            verdict_upright(self.old, self.old | {"tent": 20, "chair": 16}, low=1), [True, True, True, False, True]
        )
        self.assertEqual(verdict_upright(self.old, self.old | {"fetched": 86}, low=1), [True, True, True, True, False])


if __name__ == "__main__":
    unittest.main()
