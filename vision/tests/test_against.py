import unittest

from vision.experiments.against import best, lowest
from vision.tests.test_both_looks import find


def looks(seed, person, bag):
    return find(seed, 0.7, 0.5, person) | {"as_bag": {"25": [bag] * 9}}


class Lowest(unittest.TestCase):
    """The person in forest 1 is clear, and the one in forest 2 is nearly hidden. The rucksack in forest 3 looks more
    like a person than the hidden one does, but it also looks like a bag."""

    persons = {"usual": [looks(1, 0.6, 0.0), looks(2, 0.25, 0.1)]}
    things = {"rucksack": [looks(3, 0.3, 0.9)]}

    def test_without_the_bag_the_hidden_person_is_lost(self):
        self.assertEqual(lowest(self.persons, self.things, 0, 0.0, 0.5, 0.5), (1, 0, 0.3))

    def test_with_it_the_limit_can_be_lower(self):
        """The rucksack is left with 0.3 - 0.2 x 0.9 = 0.12, and the hidden person with 0.25 - 0.2 x 0.1 = 0.23."""
        self.assertEqual(lowest(self.persons, self.things, 0, 0.2, 0.5, 0.5), (2, 0, 0.12))

    def test_a_false_report_that_was_there_before_may_stay(self):
        self.assertEqual(lowest(self.persons, self.things, 1, 0.0, 0.5, 0.5), (2, 1, 0.01))


class Best(unittest.TestCase):
    def test_the_middle_one_of_those_with_the_most_people(self):
        self.assertEqual(best({0.0: (5, 2, 0.3), 0.1: (7, 2, 0.2), 0.2: (7, 1, 0.2), 0.3: (7, 2, 0.1)}), 0.2)
        self.assertEqual(best({0.0: (5, 2, 0.3), 0.1: (8, 2, 0.2), 0.2: (7, 1, 0.2)}), 0.1)
