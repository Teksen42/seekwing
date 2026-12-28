import unittest

from try_walkers import judge


class Judge(unittest.TestCase):
    def pictures(self, box):
        """The drone flies north past someone who walks 1.3 m/s to the east. box is the place of the box at a time."""
        return [{"time": i / 4, "drone": [i - 14, 0], "person": [3, 1.3 * i / 4], "boxes": [[*box(i / 4), 0.6]]} for i in range(28)]

    def test_the_walker_is_the_person(self):
        self.assertEqual(judge(self.pictures(lambda time: (3, 1.3 * time)), 0.5), (28, 1, 0))

    def test_somebody_else_walks(self):
        seen, right, wrong = judge(self.pictures(lambda time: (12, 1.3 * time)), 0.5)
        self.assertEqual((seen, right), (0, 0))
        self.assertEqual(wrong, 1)

    def test_boxes_under_the_threshold_do_not_count(self):
        self.assertEqual(judge(self.pictures(lambda time: (3, 1.3 * time)), 0.7), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
