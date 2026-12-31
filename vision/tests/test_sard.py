import unittest

import numpy as np
from PIL import Image

from vision.training.sard import boxes_in, persons_in, tiles_from

XML = """<annotation><size><width>1920</width><height>1080</height></size>
<object><name>Walking</name><bndbox><xmin>100</xmin><ymin>50</ymin><xmax>140</xmax><ymax>130</ymax></bndbox></object>
<object><name>stands</name><bndbox><xmin>900</xmin><ymin>300</ymin><xmax>930</xmax><ymax>400</ymax></bndbox></object>
</annotation>"""


class PersonsIn(unittest.TestCase):
    def test_left_top_width_and_height_of_everyone_whatever_they_do(self):
        self.assertEqual(persons_in(XML), [(100, 50, 40, 80), (900, 300, 30, 100)])


class BoxesIn(unittest.TestCase):
    def test_a_whole_one_a_cut_one_and_one_outside(self):
        """The tile starts at (100, 100) and is 640 x 640 pixels, so it ends at 740."""
        boxes = [(200, 200, 40, 40), (720, 300, 40, 20), (735, 300, 40, 20), (900, 300, 30, 30)]
        self.assertEqual(boxes_in(100, 100, boxes), [(100, 100, 40, 40), (620, 200, 20, 20)])


class TilesFrom(unittest.TestCase):
    def test_one_with_a_person_and_one_without(self):
        picture, boxes = Image.new("RGB", (1920, 1080)), [(1500, 900, 40, 80), (1700, 100, 40, 80)]
        for seed in range(20):
            person, empty = tiles_from(picture, boxes, np.random.default_rng(seed), empty=True)
            self.assertTrue(boxes_in(*person, boxes))
            self.assertEqual(boxes_in(*empty, boxes), [])

    def test_no_room_for_an_empty_one(self):
        """The person is in the middle of a picture that is not much larger than one tile."""
        self.assertEqual(
            len(tiles_from(Image.new("RGB", (800, 700)), [(380, 330, 40, 40)], np.random.default_rng(1), empty=True)), 1
        )


if __name__ == "__main__":
    unittest.main()
