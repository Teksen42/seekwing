import unittest

from vision.flights.count_again import count, judged


def find(score, as_bag=0.0, person=None, height=25.0, seed=1, walked=False, reported="nothing"):
    return {
        "seed": seed,
        "person": person,
        "height": height,
        "score": score,
        "as_bag": as_bag,
        "walked": walked,
        "reported": reported,
    }


class CountAgain(unittest.TestCase):
    def test_the_limits_in_the_drone_now(self):
        """0.279 is over 0.21, also when a fifth of 0.3 is taken away. A rucksack with 0.29 and 0.6 comes down to 0.17."""
        self.assertEqual(judged(find(0.279, 0.3)), "person")
        self.assertEqual(judged(find(0.29, 0.6)), "nothing")
        self.assertEqual(judged(find(0.29, 0.8)), "bag")
        self.assertEqual([judged(find(0.19, height=height)) for height in (25.0, 33.0)], ["nothing", "person"])
        self.assertEqual(judged(find(0.0, walked=True)), "person")
        self.assertEqual(judged(find(0.06, 0.94, walked=True)), "bag")

    def test_a_person_counts_once_and_everything_else_is_a_false_alarm(self):
        lines = [
            find(0.9, person=0, reported="person"),
            find(0.8, person=0, reported="person"),
            find(0.25, person=1),
            find(0.7, reported="person"),
            find(0.9, person=0, seed=2, reported="person"),
        ]
        self.assertEqual(count(lines, lambda line: line["reported"]), (2, 1))
        self.assertEqual(count(lines, judged), (3, 1))


if __name__ == "__main__":
    unittest.main()
