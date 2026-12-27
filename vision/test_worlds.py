import unittest
import xml.etree.ElementTree as ElementTree

from worlds import marker_world, middle_of


class MarkerWorld(unittest.TestCase):
    def test_the_same_seed_gives_the_same_file(self):
        self.assertEqual(marker_world(7, 1), marker_world(7, 1))
        self.assertNotEqual(marker_world(7, 1)[0], marker_world(8, 1)[0])

    def test_north_and_east_are_the_right_way_round(self):
        """Gazebo writes east first and north second."""
        text, truth = marker_world(7, 1)
        root = ElementTree.fromstring(text)
        for name, (north, east) in truth["markers"].items():
            pose = root.find(f"world/model[@name='{name}']").findtext("pose").split()
            self.assertAlmostEqual(float(pose[0]), east)
            self.assertAlmostEqual(float(pose[1]), north)

    def test_no_two_markers_are_near_each_other(self):
        for seed in range(50):
            places = list(marker_world(seed, 1)[1]["markers"].values())
            for i, (n1, e1) in enumerate(places):
                for n2, e2 in places[i + 1:]:
                    self.assertGreater((n1 - n2) ** 2 + (e1 - e2) ** 2, 5 ** 2)

    def test_the_middle_of_the_world(self):
        latitude, longitude = middle_of(ElementTree.fromstring(marker_world(7, 1)[0]))
        self.assertAlmostEqual(latitude, 47.397971057728974)
        self.assertAlmostEqual(longitude, 8.546163739800146)


if __name__ == "__main__":
    unittest.main()
