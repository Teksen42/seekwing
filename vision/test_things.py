import unittest
import xml.etree.ElementTree as ElementTree

import numpy as np

from things import (JACKETS, SKIN, as_light, bench, bush, chair, heap, log, odd_thing, person, rucksack, sacks, scatter, stone, stranger,
                    tarpaulin, tent)


def visuals(text):
    return ElementTree.fromstring(f"<link>{text}</link>").findall("visual")


def middle(visual):
    return np.array([float(value) for value in visual.findtext("pose").split()[:3]])


class Person(unittest.TestCase):
    def test_a_grown_person_who_lies_down(self):
        """1.7 m from head to shoes, whichever way they lie, and nothing far above the ground."""
        for seed in range(20):
            text, _ = person(np.random.default_rng(seed), 10, 20)
            middles = np.array([middle(visual) for visual in visuals(text)])
            longest = max(np.hypot(*(a - b)[:2]) for a in middles for b in middles)
            self.assertGreater(longest, 1.3)
            self.assertLess(longest, 1.75)
            self.assertLess(middles[:, 2].max(), 0.3)

    def test_the_place_is_the_middle_of_the_body(self):
        text, _ = person(np.random.default_rng(3), 10, 20)
        east, north, _ = np.mean([middle(visual) for visual in visuals(text)], axis=0)
        self.assertLess(np.hypot(north - 10, east - 20), 0.4)

    def test_every_jacket_is_used(self):
        worn = {person(np.random.default_rng(seed), 0, 0)[1] for seed in range(100)}
        self.assertEqual(worn, set(JACKETS))

    def test_the_jacket_can_be_chosen(self):
        self.assertEqual(person(np.random.default_rng(1), 0, 0, jacket="red")[1], "red")


class Stranger(unittest.TestCase):
    def test_nothing_is_as_on_the_usual_person(self):
        """Children and tall people, curled up on one side, in clothes, skin and hair that the usual one never has."""
        lengths = []
        for seed in range(40):
            text, jacket = stranger(np.random.default_rng(seed), 10, 20)
            parts = visuals(text)
            middles = np.array([middle(part) for part in parts])
            self.assertLess(np.hypot(*(middles[:, :2] - (20, 10)).T).max(), 1.1)
            self.assertLess(middles[:, 2].max(), 0.4)
            self.assertNotIn(jacket, JACKETS)
            names = [part.get("name") for part in parts]
            self.assertEqual(len(names), len(set(names)))
            self.assertTrue(all(name.startswith("person_") for name in names))
            lengths.append(max(np.hypot(*(a - b)[:2]) for a in middles for b in middles))
            usual = {part.findtext("material/diffuse") for part in visuals(person(np.random.default_rng(seed), 0, 0)[0])}
            self.assertFalse(usual & {part.findtext("material/diffuse") for part in parts})
        self.assertGreater(max(lengths) / min(lengths), 1.4)


class NotPeople(unittest.TestCase):
    """What can lie where a person could, to ask whether the model knows a person from a thing."""

    def parts(self, make, seed):
        text, name = make(np.random.default_rng(seed), 10, 20)
        parts = visuals(text)
        names = [part.get("name") for part in parts]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(one.startswith("person_") for one in names))  # forest() puts it where the person would be
        return parts, name

    def test_each_is_on_the_ground_at_its_place(self):
        for make, reach in ((rucksack, 0.5), (tarpaulin, 1.3), (heap, 0.6), (sacks, 0.7), (chair, 0.6), (tent, 1.1), (odd_thing, 0.7)):
            for seed in range(30):
                places = np.array([middle(part) for part in self.parts(make, seed)[0]])
                self.assertLess(np.hypot(*(places[:, :2] - (20, 10)).T).max(), reach)
                self.assertLess(places[:, 2].max(), 0.6)

    def test_an_odd_thing_is_new_every_time_and_has_no_skin(self):
        """A model must not get by with learning a few things by heart, or learn that a face is not a person."""
        made = [self.parts(odd_thing, seed)[0] for seed in range(100)]
        self.assertEqual({len(parts) for parts in made}, {2, 3, 4, 5, 6})
        self.assertEqual({part.find("geometry")[0].tag for parts in made for part in parts}, {"box", "capsule", "ellipsoid", "cylinder"})
        skin = " ".join(f"{value:.4f}" for value in as_light(SKIN))
        self.assertFalse(any(part.findtext("material/diffuse").startswith(skin) for parts in made for part in parts))

    def test_a_heap_is_the_parts_of_a_person(self):
        """The same shapes in the same colours, so only how they lie is different."""
        def shapes(parts):
            return sorted((ElementTree.tostring(part.find("geometry")), part.findtext("material/diffuse")) for part in parts)
        for seed in range(20):
            somebody, jacket = person(np.random.default_rng(seed), 10, 20)
            parts, name = self.parts(heap, seed)
            self.assertEqual((shapes(parts), name), (shapes(visuals(somebody)), jacket))

    def test_the_colours_are_those_of_the_jackets(self):
        """A colour must not give the answer away."""
        for make in (rucksack, tarpaulin, sacks, chair, tent, odd_thing):
            self.assertEqual({self.parts(make, seed)[1] for seed in range(100)}, set(JACKETS))


class AsLight(unittest.TestCase):
    def test_known_values(self):
        """https://en.wikipedia.org/wiki/SRGB: half of the light is 188 of 255, not 128."""
        np.testing.assert_allclose(as_light([0, 188, 255]), [0, 0.5, 1], atol=0.005)
        np.testing.assert_allclose(as_light([128, 28]), [0.2159, 0.0116], atol=0.0005)


class Scatter(unittest.TestCase):
    def test_nothing_lies_on_the_person(self):
        rng = np.random.default_rng(1)
        places = scatter(rng, 500, (0, 50), (0, 50), keep_free=[(25, 25, 2), (10, 40, 5)])
        self.assertEqual(len(places), 500)
        self.assertGreaterEqual(min(np.hypot(n - 25, e - 25) for n, e in places), 2)
        self.assertTrue(all(0 <= value <= 50 for place in places for value in place))


class Things(unittest.TestCase):
    def test_they_are_valid_and_near_their_place(self):
        for make in (stone, log, bush, bench):
            parts = visuals(make(np.random.default_rng(1), 10, 20, "a"))
            self.assertGreater(len(parts), 0)
            for part in parts:
                east, north, _ = middle(part)
                self.assertLess(np.hypot(north - 10, east - 20), 1.5)

    def test_no_two_parts_have_the_same_name(self):
        rng = np.random.default_rng(1)
        text = "".join(make(rng, i, i, f"{make.__name__}{i}") for make in (stone, log, bush, bench) for i in range(5))
        names = [part.get("name") for part in visuals(text + person(rng, 0, 0)[0])]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
