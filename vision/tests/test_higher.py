import unittest

from vision.experiments.higher import as_from, good_enough, own_bag_limit, own_limit, reported


def find(seed, metres, again, as_bag=0.0):
    """again has the confidence in a person from each height, and as_bag is the confidence in a bag."""
    return {
        "seed": seed,
        "find": [0.7, metres, 0, 0, ""],
        "again": {height: [[sure, None]] * 9 for height, sure in again.items()},
        "as_bag": {height: [as_bag] * 9 for height in again},
    }


class Higher(unittest.TestCase):
    limits = 0.6, 0.3, 0.6, 0.5

    def test_the_same_find_from_two_heights(self):
        lines = [find(1, 0.5, {"33": 0.4, "40": 0.2}), find(2, 0.5, {"33": 0.5, "40": 0.4})]
        self.assertEqual([reported(as_from(lines, height), self.limits) for height in ("33", "40")], [(2, 0), (1, 0)])

    def test_a_rucksack_can_be_a_person_or_a_bag(self):
        lines = [find(1, 0.5, {"25": 0.4}, 0.9), find(2, 0.5, {"25": 0.1}, 0.9), find(3, 0.5, {"25": 0.1}, 0.2)]
        self.assertEqual(reported(as_from(lines, "25"), self.limits), (1, 1))
        self.assertEqual(reported(as_from(lines, "25"), self.limits[:2]), (1, 0))  # a model without bags

    def test_when_the_limits_from_25_m_hold_from_higher_up(self):
        """The rule of docs/decision-log.md number 133: people, rucksacks taken for a person and rucksacks reported as a
        bag."""
        low = 140, 2, 45
        self.assertTrue(good_enough(low, (135, 4, 40)))
        self.assertEqual([good_enough(low, high) for high in ((134, 2, 45), (140, 5, 45), (140, 2, 39))], [False] * 3)

    def test_a_limit_of_its_own(self):
        """From 25 m one chair is taken for a person, so two may be from 33 and 40 m together. The third chair is at
        0.12. The person has only 0.1 from 40 m and is lost, but with 0.13 they are kept."""
        low = {"usual": [find(1, 0.5, {"25": 0.6})], "chair": [find(1, 0.5, {"25": 0.4}), find(2, 0.5, {"25": 0.2})]}
        high = {
            "usual": [find(1, 0.5, {"33": 0.25, "40": 0.1})],
            "chair": [find(1, 0.5, {"33": 0.2, "40": 0.17}), find(2, 0.5, {"33": 0.12, "40": 0.0})],
        }
        self.assertEqual(own_limit(low, high, self.limits), (1, 0, 0.24))
        high["usual"][0]["again"]["40"] = [[0.13, None]] * 9
        self.assertEqual(own_limit(low, high, self.limits), (2, 2, 0.12))

    def test_a_bag_gets_a_limit_of_its_own_too(self):
        """The rucksack is at 0.8 from 33 m and 0.6 from 40 m, and the chair at 0.5. A thing over the new limit for a
        person is not counted as a bag."""

        def seen(bag, person=0.1):
            return find(1, 0.5, {"33": person, "40": person}) | {"as_bag": {"33": [bag[0]] * 9, "40": [bag[1]] * 9}}

        high = {"rucksack": [seen((0.8, 0.6))], "chair": [seen((0.5, 0.5))]}
        self.assertEqual(own_bag_limit(high, self.limits, 0.2), (2, 0, 0.59))
        high["rucksack"].append(seen((0.9, 0.9), person=0.25) | {"seed": 2})
        self.assertEqual([own_bag_limit(high, self.limits, sure) for sure in (0.2, 0.3)], [(2, 0, 0.59), (4, 0, 0.59)])

    def test_what_is_reported_beside_the_thing_is_wrong_too(self):
        low, high = {"usual": [find(1, 9.0, {"25": 0.1})]}, {"usual": [find(1, 9.0, {"33": 0.2, "40": 0.1})]}
        self.assertEqual(own_limit(low, high, self.limits), (0, 0, 0.99))


if __name__ == "__main__":
    unittest.main()
