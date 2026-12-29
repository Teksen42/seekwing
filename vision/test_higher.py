import unittest

from higher import as_from, good_enough, reported


def find(seed, metres, again, as_bag=0.0):
    """again and as_bag are how sure the model was from each height."""
    return {"seed": seed, "find": [0.7, metres, 0, 0, ""], "again": {height: [[sure, None]] * 9 for height, sure in again.items()},
            "as_bag": {height: [as_bag] * 9 for height in again}}


class Higher(unittest.TestCase):
    limits = 0.6, 0.3, 0.6, 0.5

    def test_the_same_find_from_two_heights(self):
        lines = [find(1, 0.5, {"33": 0.4, "40": 0.2}), find(2, 0.5, {"33": 0.5, "40": 0.4})]
        self.assertEqual([reported(as_from(lines, height), self.limits) for height in ("33", "40")], [(2, 0), (1, 0)])

    def test_a_rucksack_can_be_a_person_or_a_bag(self):
        lines = [find(1, 0.5, {"25": 0.4}, 0.9), find(2, 0.5, {"25": 0.1}, 0.9), find(3, 0.5, {"25": 0.1}, 0.2)]
        self.assertEqual(reported(as_from(lines, "25"), self.limits), (1, 1))
        self.assertEqual(reported(as_from(lines, "25"), self.limits[:2]), (1, 0))  # a model that knows no bags

    def test_the_rule_of_number_133(self):
        """Persons, rucksacks as a person and rucksacks as a bag, from 25 m and from higher up."""
        low = 140, 2, 45
        self.assertTrue(good_enough(low, (135, 4, 40)))
        self.assertEqual([good_enough(low, high) for high in ((134, 2, 45), (140, 5, 45), (140, 2, 39))], [False] * 3)


if __name__ == "__main__":
    unittest.main()
