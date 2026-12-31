import re
import unittest
import xml.etree.ElementTree as ElementTree

import numpy as np

from vision.simulator.things import (
    JACKETS,
    any_bag,
    any_seat,
    anybody,
    SKIN,
    as_light,
    bench,
    bush,
    chair,
    heap,
    log,
    odd_thing,
    person,
    rucksack,
    sacks,
    scatter,
    sitting,
    standing,
    stone,
    stranger,
    tarpaulin,
    tent,
    walk_around,
    walking,
    walking_at,
)
from vision.simulator.worlds import model


def visuals(text):
    return ElementTree.fromstring(f"<link>{text}</link>").findall("visual")


def middle(visual):
    return np.array([float(value) for value in visual.findtext("pose").split()[:3]])


class Person(unittest.TestCase):
    def test_a_grown_person_who_lies_down(self):
        """1.7 m from head to shoes in any posture, and nothing far above the ground."""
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
        """Children and tall people, curled up on one side, with clothes, skin and hair that the usual person never
        has."""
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
            usual = {
                part.findtext("material/diffuse") for part in visuals(person(np.random.default_rng(seed), 0, 0)[0])
            }
            self.assertFalse(usual & {part.findtext("material/diffuse") for part in parts})
        self.assertGreater(max(lengths) / min(lengths), 1.4)


class NotLyingDown(unittest.TestCase):
    def parts(self, make, seed):
        text, jacket = make(np.random.default_rng(seed), 10, 20)
        return {part.get("name"): middle(part) for part in visuals(text)}, jacket

    def test_the_head_is_as_high_as_it_should_be_and_above_the_place(self):
        for make, low, high in ((standing, 1.5, 1.65), (walking, 1.5, 1.65), (sitting, 0.7, 0.9)):
            for seed in range(20):
                parts, _ = self.parts(make, seed)
                self.assertTrue(low < parts["person_head"][2] < high)
                self.assertLess(np.hypot(*(parts["person_head"][:2] - (20, 10))), 0.3)
                self.assertGreater(min(place[2] for place in parts.values()), 0.03)

    def test_the_feet_are_apart_only_when_walking(self):
        def stride(make, seed):
            parts, _ = self.parts(make, seed)
            return np.hypot(*(parts["person_left_shoe"] - parts["person_right_shoe"])[:2])

        for seed in range(20):
            self.assertLess(stride(standing, seed), 0.3)
            self.assertGreater(stride(walking, seed), 0.5)

    def test_the_same_seed_gives_the_same_clothes_as_lying_down(self):
        """Then two postures can be compared with the same person in the same forest."""
        for make in (standing, walking, sitting):
            for seed in range(20):
                self.assertEqual(self.parts(make, seed)[1], person(np.random.default_rng(seed), 10, 20)[1])


class Anybody(unittest.TestCase):
    """The figures for training, which are varied so that the model does not learn what one person looks like."""

    def parts(self, make, seed):
        parts = visuals(make(np.random.default_rng(seed), 10, 20)[0])
        names = [part.get("name") for part in parts]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(name.startswith("person_") for name in names))
        return dict(zip(names, parts))

    def test_they_are_on_the_ground_at_their_place_and_no_part_is_far_from_the_rest(self):
        for seed in range(200):
            middles = np.array([middle(part) for part in self.parts(anybody, seed).values()])
            self.assertLess(np.hypot(*(middles[:, :2] - (20, 10)).T).max(), 1.2)
            self.assertGreater(middles[:, 2].min(), 0.0)
            self.assertLess(middles[:, 2].min(), 0.35)
            self.assertLess(middles[:, 2].max(), 2.0)

    def test_some_lie_down_and_some_do_not_and_they_are_from_a_child_to_a_tall_one(self):
        heads = np.array([middle(self.parts(anybody, seed)["person_head"])[2] for seed in range(300)])
        self.assertTrue(0.4 < (heads < 0.45).mean() < 0.7)  # lying down
        self.assertGreater((heads > 1.4).mean(), 0.08)  # standing adults
        self.assertGreater(((heads > 0.45) & (heads < 1.0)).mean(), 0.1)  # sitting, crouching or a small child
        self.assertGreater(heads.max(), 1.65)

    def test_the_legs_hang_together(self):
        """A shin begins where the thigh ends, so their middles are half of each length apart, or less if the knee is
        bent."""
        for seed in range(100):
            parts = self.parts(anybody, seed)
            for side in ("left", "right"):
                thigh, shin = parts[f"person_{side}_thigh"], parts[f"person_{side}_shin"]
                reach = sum(
                    float(part.findtext("geometry/capsule/length")) / 2
                    + float(part.findtext("geometry/capsule/radius"))
                    for part in (thigh, shin)
                )
                self.assertLess(np.linalg.norm(np.subtract(middle(thigh), middle(shin))), reach + 0.01)

    def test_no_two_have_the_same_clothes(self):
        jackets = {self.parts(anybody, seed)["person_body"].findtext("material/diffuse") for seed in range(100)}
        self.assertEqual(len(jackets), 100)

    def test_a_bag_is_new_every_time_and_smaller_than_a_grown_person(self):
        looks = set()
        for seed in range(100):
            parts = self.parts(any_bag, seed)
            middles = np.array([middle(part) for part in parts.values()])
            self.assertLess(np.hypot(*(middles[:, :2] - (20, 10)).T).max(), 0.7)
            self.assertTrue(0 < middles[:, 2].min() and middles[:, 2].max() < 1.0)
            looks.add(parts["person_bag"].findtext("material/diffuse"))
        self.assertEqual(len(looks), 100)

    def test_a_seat_is_new_every_time_and_has_thin_tubes_and_something_to_sit_on(self):
        looks, heights = set(), []
        for seed in range(200):
            parts = self.parts(any_seat, seed)
            middles = np.array([middle(part) for part in parts.values()])
            self.assertLess(np.hypot(*(middles[:, :2] - (20, 10)).T).max(), 1.2)
            self.assertTrue(0 < middles[:, 2].min() and middles[:, 2].max() < 1.3)
            tubes = [part for name, part in parts.items() if "tube" in name]
            self.assertGreaterEqual(len(tubes), 3)
            self.assertLess(max(float(tube.findtext("geometry/capsule/radius")) for tube in tubes), 0.03)
            looks.add(parts["person_seat"].findtext("material/diffuse"))
            heights.append(middle(parts["person_seat"])[2])
        self.assertEqual(len(looks), 200)
        self.assertGreater((np.array(heights) < 0.15).mean(), 0.2)  # folded or tipped flat
        self.assertGreater((np.array(heights) > 0.25).mean(), 0.2)  # standing or on its side


class NotPeople(unittest.TestCase):
    """The things that can lie in the place of a person, to test whether the model can tell the difference."""

    def parts(self, make, seed):
        text, name = make(np.random.default_rng(seed), 10, 20)
        parts = visuals(text)
        names = [part.get("name") for part in parts]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(one.startswith("person_") for one in names))  # forest() puts it where the person would be
        return parts, name

    def test_each_is_on_the_ground_at_its_place(self):
        for make, reach in (
            (rucksack, 0.5),
            (tarpaulin, 1.3),
            (heap, 0.6),
            (sacks, 0.7),
            (chair, 0.6),
            (tent, 1.1),
            (odd_thing, 0.7),
        ):
            for seed in range(30):
                places = np.array([middle(part) for part in self.parts(make, seed)[0]])
                self.assertLess(np.hypot(*(places[:, :2] - (20, 10)).T).max(), reach)
                self.assertLess(places[:, 2].max(), 0.6)

    def test_an_odd_thing_is_new_every_time_and_has_no_skin(self):
        """Otherwise a model could learn a few things by heart, or learn that skin does not belong to a person."""
        made = [self.parts(odd_thing, seed)[0] for seed in range(100)]
        self.assertEqual({len(parts) for parts in made}, {2, 3, 4, 5, 6})
        self.assertEqual(
            {part.find("geometry")[0].tag for parts in made for part in parts},
            {"box", "capsule", "ellipsoid", "cylinder"},
        )
        skin = " ".join(f"{value:.4f}" for value in as_light(SKIN))
        self.assertFalse(any(part.findtext("material/diffuse").startswith(skin) for parts in made for part in parts))

    def test_a_heap_is_the_parts_of_a_person(self):
        """It has the same shapes in the same colours, so only their arrangement is different."""

        def shapes(parts):
            return sorted(
                (ElementTree.tostring(part.find("geometry")), part.findtext("material/diffuse")) for part in parts
            )

        for seed in range(20):
            somebody, jacket = person(np.random.default_rng(seed), 10, 20)
            parts, name = self.parts(heap, seed)
            self.assertEqual((shapes(parts), name), (shapes(visuals(somebody)), jacket))

    def test_the_colours_are_those_of_the_jackets(self):
        """The colour alone must not tell a person from a thing."""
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


class WalkAround(unittest.TestCase):
    """They start 20 m north and 30 m east, and the middle of the forest is north of them."""

    def setUp(self):
        self.start = {"north": 20.0, "east": 30.0}
        text, _ = walking(np.random.default_rng(4), 20, 30)
        self.text, self.walks = walk_around(model("person", text) + model("trees", ""), self.start, (100, 30))

    def test_the_figure_is_built_around_its_own_middle_and_put_in_the_same_place(self):
        poses = [tuple(map(float, pose.split()[:2])) for pose in re.findall("<pose>(.*?)</pose>", self.text)]
        self.assertEqual(poses[0], (30, 20))
        self.assertLess(np.abs(poses[1:]).max(), 1)
        self.assertEqual(self.text.count("VelocityControl"), 1)
        self.assertEqual(self.text.count("<static>"), 1)  # the trees

    def test_where_they_are_after_a_while(self):
        """After one second they are 1.3 m straight ahead, and after half a circle 30 m from the start, further
        north."""
        start = 20, 30
        np.testing.assert_allclose(walking_at(start, self.walks, 0), start, atol=1e-9)
        a_second = np.subtract(walking_at(start, self.walks, 1), start)
        np.testing.assert_allclose(
            a_second, 1.3 * np.array([np.sin(self.walks["heading"]), np.cos(self.walks["heading"])]), atol=0.07
        )
        half = walking_at(start, self.walks, np.pi * 15 / 1.3)
        self.assertAlmostEqual(np.hypot(*np.subtract(half, start)), 30)
        self.assertGreater(half[0], 20)


if __name__ == "__main__":
    unittest.main()
