import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from vision.simulator import worlds
from vision.simulator.worlds import FIELD, draw_textures, field, markers, middle_of, texture, world


class MarkerWorld(unittest.TestCase):
    def test_the_same_seed_gives_the_same_file(self):
        self.assertEqual(markers(7), markers(7))
        self.assertNotEqual(markers(7)[0], markers(8)[0])

    def test_north_and_east_are_the_right_way_round(self):
        """Gazebo writes east first and north second."""
        models, truth = markers(7)
        root = ElementTree.fromstring(world("markers", models))
        for name, (north, east) in truth["markers"].items():
            pose = root.find(f"world/model[@name='{name}']").findtext("pose").split()
            self.assertAlmostEqual(float(pose[0]), east)
            self.assertAlmostEqual(float(pose[1]), north)

    def test_no_two_markers_are_near_each_other(self):
        for seed in range(50):
            places = list(markers(seed)[1]["markers"].values())
            for i, (n1, e1) in enumerate(places):
                for n2, e2 in places[i + 1 :]:
                    self.assertGreater((n1 - n2) ** 2 + (e1 - e2) ** 2, 5**2)

    def test_the_middle_of_the_world(self):
        latitude, longitude = middle_of(ElementTree.fromstring(world("empty")))
        self.assertAlmostEqual(latitude, 47.397971057728974)
        self.assertAlmostEqual(longitude, 8.546163739800146)


class FieldWorld(unittest.TestCase):
    def test_the_grass_reaches_as_far_as_the_camera_sees(self):
        """From 40 m the picture reaches 18.7 m to each side of the drone."""
        root = ElementTree.fromstring(world("field", field(1)[0]))
        middles = [
            [float(value) for value in visual.findtext("pose").split()[:2]]
            for visual in root.findall("world/model[@name='grass']/link/visual")
        ]
        self.assertEqual(len(middles), 36)
        self.assertEqual(min(min(place) for place in middles) - 20, -20)
        self.assertEqual(max(max(place) for place in middles) + 20, FIELD + 20)

    def test_the_same_seed_gives_the_same_field(self):
        self.assertEqual(field(3), field(3))

    def test_the_person_lies_where_the_answer_says(self):
        for seed in range(10):
            models, truth = field(seed)
            body = ElementTree.fromstring(world("field", models)).find(
                "world/model[@name='person']/link/visual[@name='person_body']"
            )
            east, north = map(float, body.findtext("pose").split()[:2])
            answer = truth["persons"][0]
            self.assertLess(((north - answer["north"]) ** 2 + (east - answer["east"]) ** 2) ** 0.5, 0.5)
            self.assertTrue(0 < answer["north"] < FIELD and 0 < answer["east"] < FIELD)


class GroundPictures(unittest.TestCase):
    """Several programs can start with the same seed at the same time, and they share these files."""

    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(worlds, "TEXTURES", self.folder))
        self.make = self.enterContext(mock.patch.object(worlds, "make_ground"))
        self.make.return_value = np.full((4, 4, 3), 90, np.uint8)

    def test_they_are_made_once(self):
        for _ in range(2):
            draw_textures(3)
        self.assertEqual(self.make.call_count, len(worlds.KINDS))
        self.assertEqual(sorted(self.folder.iterdir()), sorted(texture(kind, 3) for kind in worlds.KINDS))
        self.assertEqual(np.asarray(Image.open(texture("grass", 3))).tolist(), self.make.return_value.tolist())

    def test_a_half_written_picture_never_has_the_name_that_others_look_for(self):
        seen = []

        def save(picture, path, *_):
            seen.append(Path(path))
            Path(path).write_bytes(b"half")
            raise InterruptedError

        with mock.patch.object(Image.Image, "save", save), self.assertRaises(InterruptedError):
            draw_textures(3)
        self.assertEqual(len(seen), 1)
        self.assertFalse(any(texture(kind, 3).exists() for kind in worlds.KINDS))
        draw_textures(3)  # the next one makes them after all
        self.assertTrue(all(texture(kind, 3).exists() for kind in worlds.KINDS))


if __name__ == "__main__":
    unittest.main()
