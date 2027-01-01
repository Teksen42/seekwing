import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from vision.drone.detector import TILE
from vision.drone.second_look import CAMERA, LOWER
from vision.experiments.clearer import as_from_the_drone, chosen, in_the_middle
from vision.flights.see_through import SHOWN


class Chosen(unittest.TestCase):
    def test_the_person_and_the_surest_of_the_others(self):
        answers = [
            {"find": 0, "north": 90, "east": 90, "score": 0.02},
            {"find": 1, "north": 50, "east": 51, "score": 0.4},
            {"find": 2, "north": 10, "east": 10, "score": 0.08},
        ]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "truth.json").write_text(json.dumps({"persons": [{"north": 50, "east": 50}]}))
            (folder / "answers.jsonl").write_text("".join(json.dumps(answer) + "\n" for answer in answers))
            self.assertEqual([(answer["find"], person) for answer, person in chosen(folder)], [(1, True), (2, False)])


class AsFromTheDrone(unittest.TestCase):
    def test_a_metre_is_as_many_pixels_as_in_the_camera(self):
        """The left half of the laid-out picture is white. A metre is focal / 25 pixels, and the picture is 2 * SHOWN
        metres wide."""
        laid = np.zeros((200, 200, 3), np.uint8)
        laid[:, :100] = 255
        tile = as_from_the_drone(laid)
        self.assertEqual(tile.shape, (TILE, TILE, 3))
        self.assertAlmostEqual(
            (tile[TILE // 2, : TILE // 2, 0] > 128).sum(), min(TILE / 2, 2 * SHOWN * CAMERA.focal / LOWER), delta=2
        )


class InTheMiddle(unittest.TestCase):
    def test_only_a_box_near_the_middle_counts(self):
        half = TILE / 2
        boxes = [[half - 10, half - 10, half + 10, half + 10], [0, 0, 20, 20]]
        self.assertEqual(in_the_middle(boxes, [0.3, 0.9]), 0.3)
        self.assertEqual(in_the_middle(boxes[1:], [0.9]), 0)


if __name__ == "__main__":
    unittest.main()
