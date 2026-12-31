import unittest

from vision.experiments.compare_model import name_of, one_ahead


class OneAhead(unittest.TestCase):
    def test_everything_comes_in_order_and_only_one_is_made_ahead(self):
        begun = []

        def work(job):
            begun.append(job)
            return 10 * job

        got = []
        for answer in one_ahead(work, [1, 2, 3, 4]):
            got.append(answer)
            self.assertLessEqual(len(begun), len(got) + 1)
        self.assertEqual(got, [10, 20, 30, 40])
        self.assertEqual(list(one_ahead(work, [])), [])


class NameOf(unittest.TestCase):
    def test_a_trained_model_has_the_name_of_its_folder(self):
        self.assertEqual(name_of("ordinary"), "ordinary")
        self.assertEqual(name_of("/data/trained-real/checkpoint_best_total.pth"), "trained-real")


if __name__ == "__main__":
    unittest.main()
