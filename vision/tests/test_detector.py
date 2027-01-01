import unittest
from types import SimpleNamespace

import numpy as np

from vision.drone.detector import SMALL, TILE, Detector, confidence_map, tile_corners, with_middles
from vision.drone.finding import average_nearby


class Corners(unittest.TestCase):
    def test_six_tiles_cover_a_flight_picture(self):
        """1280 x 960: three across and two down, each overlapping the next by half."""
        self.assertEqual(tile_corners(960, 1280), [(0, 0), (0, 320), (0, 640), (320, 0), (320, 320), (320, 640)])

    def test_every_pixel_of_any_picture_is_in_a_tile(self):
        for shape in ((960, 1280), (700, 1300), (640, 640)):
            covered = np.zeros(shape, bool)
            for top, left in tile_corners(*shape):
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


class WithMiddles(unittest.TestCase):
    def test_the_highest_place_is_the_middle_of_the_box(self):
        """A box of 60 x 40 pixels is 30 x 20 in the small map, from column 50 and row 20. Its centre is (65, 30)."""
        boxes, confidences = with_middles([(100, 40, 160, 80)], [0.8])
        score = average_nearby(confidence_map((100, 200), boxes, confidences), 9)
        rows, columns = np.nonzero(score == score.max())
        self.assertAlmostEqual(rows.mean(), 29.5, delta=1)
        self.assertAlmostEqual(columns.mean(), 64.5, delta=1)
        self.assertAlmostEqual(score.max(), 0.8, delta=0.002)

    def test_no_boxes(self):
        self.assertEqual(with_middles([], []), ([], []))


class TwoKinds(unittest.TestCase):
    def test_persons_and_bags_are_kept_apart_and_each_box_comes_to_its_place_in_the_picture(self):
        """One picture is six tiles. The fake model sees a person in the first of them and a bag in the last."""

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


if __name__ == "__main__":
    unittest.main()
