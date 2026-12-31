import unittest
import xml.etree.ElementTree as ElementTree

from vision.simulator.worlds import FIELD, field, markers, middle_of, world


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


if __name__ == "__main__":
    unittest.main()
