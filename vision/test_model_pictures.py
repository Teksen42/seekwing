import unittest

import numpy as np

from model_pictures import TILE, as_coco, box_around, tile_with


class BoxAround(unittest.TestCase):
    def test_left_top_width_and_height(self):
        mask = np.zeros((20, 30), bool)
        mask[5:8, 10:20] = True
        self.assertEqual(box_around(mask), (10, 5, 10, 3))


class TileWith(unittest.TestCase):
    def test_the_whole_box_is_in_the_tile_and_the_tile_in_the_picture(self):
        rng = np.random.default_rng(0)
        corners = set()
        for box in ((0, 0, 60, 20), (1220, 940, 60, 20), (600, 500, 20, 60)) * 20:
            left, top = tile_with(rng, box)
            self.assertTrue(0 <= left <= box[0] and box[0] + box[2] <= left + TILE <= 1280)
            self.assertTrue(0 <= top <= box[1] and box[1] + box[3] <= top + TILE <= 960)
            corners.add((left, top))
        self.assertGreater(len(corners), 10)  # so that the person is not always in the middle


class AsCoco(unittest.TestCase):
    def test_one_picture_with_a_person_and_one_without(self):
        got = as_coco([("a.jpg", [(10, 5, 40, 20)]), ("b.jpg", [])])
        self.assertEqual([picture["file_name"] for picture in got["images"]], ["a.jpg", "b.jpg"])
        (person,) = got["annotations"]
        self.assertEqual((person["image_id"], person["bbox"], person["area"]), (got["images"][0]["id"], [10, 5, 40, 20], 800))
        self.assertEqual(person["category_id"], got["categories"][0]["id"])


if __name__ == "__main__":
    unittest.main()
