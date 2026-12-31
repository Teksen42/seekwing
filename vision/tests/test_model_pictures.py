import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from vision.training import model_pictures
from vision.drone.detector import TILE
from vision.training.model_pictures import LOWER_PICTURES, around_somebody, as_coco, box_around, one_seed, tile_with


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


class OneSeed(unittest.TestCase):
    """Three pictures of a forest: the thing is in the middle of the first, partly visible in the second, and missing in
    the third."""

    shown, seed = 20, 701

    def take(self, who, *altitudes):
        shown = [np.zeros((960, 1280, 3), np.uint8) for _ in range(3)]
        shown[0][400 : 400 + self.shown, 600:620], shown[1][400:402, 600:602] = 255, 255
        with (
            mock.patch.object(model_pictures, "pictures_of", lambda *_: iter(shown)),
            mock.patch.object(model_pictures, "glowing", lambda picture: picture[..., 0] > 0),
            mock.patch.object(model_pictures, "along_the_line", lambda *_: [None] * 3),
            mock.patch.object(model_pictures.Image.Image, "save"),
        ):
            return one_seed(self.seed, Path("nowhere"), who, *altitudes)

    def test_a_person_gets_a_box(self):
        saved = self.take("person")
        self.assertEqual(
            [(kind, [box[2:] for box in boxes]) for _, kind, boxes in saved], [("person", [(20, 20)]), ("person", [])]
        )

    def test_a_thing_is_shown_without_a_box(self):
        """That teaches the model that it is not a person. The picture without the thing is left out, because there are
        enough of those already."""
        ((name, _, boxes),) = self.take("things")  # a tarpaulin in forest 700 + 1
        self.assertEqual(boxes, [])
        self.assertTrue(name.endswith("-0.jpg"))

    def test_a_rucksack_gets_a_box_of_its_own_kind(self):
        """The owner of a rucksack may be nearby, so the model has to report it."""
        self.seed = 700
        for who in ("things", "bags"):  # the first kind of both is a bag
            ((_, kind, ((*_, width, height),)),) = self.take(who)
            self.assertEqual((kind, width, height), ("bag", 20, 20))

    def test_someone_on_their_feet_may_show_less_because_only_the_head_and_shoulders_are_seen_from_above(self):
        """20 x 5 pixels are too few for a person lying down. The file name is different, because the same forest has a
        picture with someone who does."""
        self.shown = 5
        self.assertEqual([boxes for *_, boxes in self.take("person")], [[]])  # only the picture without the person
        ((name, _, ((*_, width, height),)),) = self.take("upright")
        self.assertEqual((width, height), (20, 5))
        self.assertTrue(name.startswith("upright-701-"))

    def test_from_lower_down_the_person_is_seen_from_the_square_that_the_drone_flies(self):
        """At 25 m a person is 40 / 25 times as long in the picture, and shows 2.56 times as many pixels."""
        places = []
        self.shown = 10

        def around(rng, north, east):
            places.append((north, east))
            return [None] * 3

        with mock.patch.object(model_pictures, "around_somebody", around):
            # 200 pixels are too few, because it takes 384.
            self.assertEqual([boxes for *_, boxes in self.take("person", (25,))], [[]])
            self.shown = 20
            (first, *_), _ = self.take("person", (25,))
        self.assertEqual(len(set(places)), 1)
        self.assertIn("-25-", first)

    def test_the_places_around_somebody(self):
        poses = around_somebody(np.random.default_rng(1), 10, 20)
        self.assertEqual(len({(pose.north, pose.east) for pose in poses}), LOWER_PICTURES)
        for pose in poses:
            self.assertEqual((pose.altitude, max(abs(pose.north - 10), abs(pose.east - 20))), (25, 6))


class AsCoco(unittest.TestCase):
    def test_one_picture_with_a_person_and_one_without(self):
        got = as_coco([("a.jpg", "person", [(10, 5, 40, 20)]), ("b.jpg", "person", [])])
        self.assertEqual([picture["file_name"] for picture in got["images"]], ["a.jpg", "b.jpg"])
        (person,) = got["annotations"]
        self.assertEqual(
            (person["image_id"], person["bbox"], person["area"]), (got["images"][0]["id"], [10, 5, 40, 20], 800)
        )
        self.assertEqual(person["category_id"], got["categories"][0]["id"])

    def test_a_bag_is_another_kind(self):
        got = as_coco([("a.jpg", "bag", [(10, 5, 40, 20)]), ("b.jpg", "person", [(10, 5, 40, 20)])])
        names = {kind["id"]: kind["name"] for kind in got["categories"]}
        self.assertEqual([names[one["category_id"]] for one in got["annotations"]], ["bag", "person"])


if __name__ == "__main__":
    unittest.main()
