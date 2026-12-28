import unittest

from old_or_new import verdict


class Verdict(unittest.TestCase):
    """The rule of DECISIONS.md number 79, in forests out of 100."""
    old = {"usual": 98, "person": 97, "sacks": 90, "chair": 60, "tent": 50}

    def test_as_good_at_people_and_quieter_about_things(self):
        self.assertEqual(verdict(self.old, {"usual": 95, "person": 94, "sacks": 60, "chair": 30, "tent": 10}), [True, True, True])

    def test_one_person_too_many_is_lost(self):
        self.assertEqual(verdict(self.old, {"usual": 94, "person": 97, "sacks": 0, "chair": 0, "tent": 0}), [False, True, True])
        self.assertEqual(verdict(self.old, {"usual": 98, "person": 93, "sacks": 0, "chair": 0, "tent": 0}), [True, False, True])

    def test_the_three_things_are_added_up(self):
        self.assertEqual(verdict(self.old, self.old | {"sacks": 81, "chair": 10, "tent": 10})[2], False)
        self.assertEqual(verdict(self.old, self.old | {"sacks": 80, "chair": 10, "tent": 10})[2], True)

    def test_the_rest_does_not_count(self):
        self.assertEqual(verdict(self.old | {"heap": 10}, {"usual": 98, "person": 97, "sacks": 0, "chair": 0, "tent": 0, "heap": 99}), [True] * 3)


if __name__ == "__main__":
    unittest.main()
