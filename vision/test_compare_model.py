import unittest

from types import SimpleNamespace

import numpy as np

from compare_model import SMALL, TILE, Detector, confidence_map, corners, name_of, one_ahead


class Corners(unittest.TestCase):
    def test_six_tiles_cover_a_flight_picture(self):
        """1280 x 960: three across and two down, each half over the next one."""
        self.assertEqual(corners(960, 1280), [(0, 0), (0, 320), (0, 640), (320, 0), (320, 320), (320, 640)])

    def test_every_pixel_of_any_picture_is_in_a_tile(self):
        for shape in ((960, 1280), (700, 1300), (640, 640)):
            covered = np.zeros(shape, bool)
            for top, left in corners(*shape):
                self.assertTrue(top + TILE <= shape[0] and left + TILE <= shape[1])
                covered[top : top + TILE, left : left + TILE] = True
            self.assertTrue(covered.all())


class ConfidenceMap(unittest.TestCase):
    def test_the_surest_box_counts_and_boxes_are_in_full_size(self):
        boxes = [(100, 200, 160, 220), (110, 200, 150, 220)]
        got = confidence_map((480, 640), boxes, [0.3, 0.8])
        self.assertEqual(got[210 // SMALL, 102 // SMALL], np.float32(0.3))
        self.assertEqual(got[210 // SMALL, 130 // SMALL], np.float32(0.8))
        self.assertEqual(got[0, 0], 0)
        self.assertEqual((got > 0).sum(), 30 * 10)


class TwoKinds(unittest.TestCase):
    def test_persons_and_bags_are_kept_apart_and_each_box_comes_to_its_place_in_the_picture(self):
        """One picture is six tiles. A stand-in for the model sees a person in the first of them and a bag in the last."""

        def predict(tiles, **_):
            seen = [[("person", 0.9)], [], [], [], [], [("bag", 0.7)]]
            return [
                SimpleNamespace(
                    data={"class_name": np.array([name for name, _ in some])},
                    confidence=np.array([sure for _, sure in some]),
                    xyxy=np.array([[10, 20, 30, 40]] * len(some), float).reshape(-1, 4),
                )
                for some in seen
            ]

        detector = Detector.__new__(Detector)
        detector.model = SimpleNamespace(predict=predict)
        (found,) = detector.found([np.zeros((960, 1280, 3), np.uint8)])
        np.testing.assert_array_equal(found["person"][0], [[10, 20, 30, 40]])
        np.testing.assert_array_equal(found["bag"][0], [[650, 340, 670, 360]])
        self.assertEqual((found["person"][1], found["bag"][1]), ([0.9], [0.7]))
        ((boxes, _),) = detector.persons([np.zeros((960, 1280, 3), np.uint8)])
        self.assertEqual(len(boxes), 1)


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
