import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from vision.drone.detector import TILE
from vision.drone.geometry import Pose, place_to_pixel
from vision.drone.second_look import CAMERA, LOWER, SecondLook, how_low, looked_from, sees, tile_at
from vision.drone.walkers import Walkers
from vision.experiments.closer import around
from vision.simulator.worlds import HEIGHT, WIDTH


class Around(unittest.TestCase):
    def test_nine_places_with_the_find_in_the_middle(self):
        poses = around(100, 50, 25)
        self.assertEqual(len(poses), 9)
        self.assertAlmostEqual(np.mean([pose.north for pose in poses]), 100)
        self.assertAlmostEqual(np.mean([pose.east for pose in poses]), 50)
        self.assertEqual({pose.altitude for pose in poses}, {25})

    def test_the_find_is_in_every_picture(self):
        """From 25 m the picture is 23.3 x 17.5 m, so a place 6 m away is still 2.7 m inside the nearest edge."""
        for pose in around(0, 0, 25):
            self.assertTrue(sees(pose, 0, 0))
            u, v = place_to_pixel(CAMERA, pose, 0, 0)
            left, top = tile_at(CAMERA, pose, 0, 0)
            self.assertTrue(left < u < left + TILE and top < v < top + TILE)


class TileAt(unittest.TestCase):
    def test_right_below_is_the_middle_of_the_picture(self):
        self.assertEqual(tile_at(CAMERA, Pose(5, 5, 25), 5, 5), (WIDTH // 2 - TILE // 2, HEIGHT // 2 - TILE // 2))

    def test_it_stays_inside_the_picture(self):
        self.assertEqual(tile_at(CAMERA, Pose(0, 0, 25), 8, -11), (0, 0))  # far to the north-west


class Sees(unittest.TestCase):
    """From 25 m a picture is 23.3 m across and 17.5 m along, and half of that is 11.7 and 8.7 m."""

    def test_a_metre_inside_the_edge(self):
        for north, east, there in ((0, 0, True), (7.5, 0, True), (8, 0, False), (0, 10.5, True), (0, 11, False)):
            self.assertEqual(sees(Pose(0, 0, 25), north, east), there, (north, east))


class HowLow(unittest.TestCase):
    def test_a_little_over_the_tallest_tree_but_never_under_25_metres_or_over_the_search(self):
        for tallest, metres in ((19.0, 25.0), (12.0, 25.0), (22.0, 28.0), (27.5, 35.5), (30.0, 38.0), (30.1, 40.0)):
            self.assertEqual(how_low(tallest, 40.0), metres)
        self.assertEqual(how_low(None, 40.0), 40.0)  # the trees could not be measured
        self.assertEqual(how_low(22.5, 28.0), 28.0)  # never above the search

    def test_the_flights_from_before_always_looked_from_25_metres(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(looked_from(Path(folder), 10, 20), 25)
            (Path(folder) / "again.txt").write_text("30.12 40\n10 20\n50 60\n")
            self.assertEqual(looked_from(Path(folder), 10, 20), 25)
            (Path(folder) / "heights.txt").write_text("31.5\n26.0\n")  # it did not reach the last one
            self.assertEqual([looked_from(Path(folder), *place) for place in ((30.4, 39), (10.5, 20))], [31.5, 26])
            # The finds of a second search are in a file of their own, and their heights come after the first ones.
            (Path(folder) / "again-2.txt").write_text("60 70\n")
            (Path(folder) / "heights.txt").write_text((Path(folder) / "heights.txt").read_text() + "28.0\n")
            self.assertEqual([looked_from(Path(folder), *place) for place in ((60, 70), (30.4, 39))], [28, 31.5])


class TheSecondLook(unittest.TestCase):
    """A picture for each metre round a find at (0, 0), on a square with sides of 12 m, and then away."""

    ROUND = [(-6, -20), (-6, 6), (6, 6), (6, -20)]
    PAST = [(-7, -20), (-7, 20)]  # a straight line, 7 m from the find
    BESIDE = [(-6, -20), (-6, -1), (6, -1), (6, -20)]  # round another find 7 m to the west

    def fly(
        self,
        sure,
        route=ROUND,
        altitude=LOWER,
        box_at=(0.0, 0.0),
        leaning=0,
        walkers=None,
        when=0.0,
        bag=lambda i: 0.0,
        lower=LOWER,
    ):
        """leaning is how many degrees the camera is tilted away from the find just after each corner."""
        look, answers, number = SecondLook([(0.0, 0.0)], [when], walkers, [lower]), [], 0
        for (north, east), (to_north, to_east) in zip(route, route[1:]):
            steps = abs(to_north - north) + abs(to_east - east)
            for i in range(steps):
                pose = Pose(
                    north + (to_north - north) * i / steps,
                    east + (to_east - east) * i / steps,
                    altitude,
                    pitch=leaning * np.sign(north) if number and i < 3 else 0,
                )

                def closer(file, corner):
                    middle = np.array(place_to_pixel(CAMERA, pose, *box_at)) - corner
                    boxes = [[*(middle - 30), *(middle + 30)]]
                    return {"person": (boxes, [sure(number)]), "bag": (boxes, [bag(number)])}

                answers += [(pose.east, one) for one in look.add(pose, f"{number}.jpg", closer)]
                number += 1
        return look, answers

    def test_the_answer_comes_when_the_drone_has_left(self):
        _, ((east, answer),) = self.fly(lambda _: 0.9)
        self.assertEqual(east, -9)  # 3 m past the last corner
        self.assertEqual((answer["find"], answer["person"], answer["score"]), (0, True, 0.9))
        self.assertEqual(answer["pictures"], 16 + 12 + 15)  # in from -10, across, and out to -8

    def test_a_find_that_is_out_of_the_picture_in_a_corner_is_not_decided_there(self):
        """The drone brakes and leans in each corner, and for a moment the find is outside the picture. In the trial
        flight every find was decided there, after one side of the square and half of the pictures."""
        leaning = 12  # degrees, which moves the picture 5 m on the ground
        self.assertFalse(sees(Pose(6, 6, LOWER, pitch=leaning), 0, 0))
        _, ((east, answer),) = self.fly(lambda _: 0.9, leaning=leaning)
        self.assertEqual(east, -9)
        self.assertEqual(answer["pictures"], 43 - 2 * 3)

    def test_the_way_around_it_as_high_as_the_search_does_not_count(self):
        """First at 40 m, before the height is chosen, then at 33, and away again at 40."""
        look, answers = SecondLook([(0.0, 0.0)], lower=[None]), []

        def fly(route, altitude):
            for north, east in route:
                answers.extend(
                    look.add(Pose(north, east, altitude), "", lambda *_: {"person": ([], []), "bag": ([], [])})
                )

        square = [corner for corner in ((-6, -6), (-6, 6), (6, 6), (6, -6)) for _ in range(10)]
        fly(square, 40)
        look.lower[0] = 33
        fly(square, 33)
        self.assertEqual(answers, [])
        fly([(6, -6), (6, -20)], 40)
        self.assertEqual([(answer["pictures"], answer["person"]) for answer in answers], [(40, False)])

    def test_nothing_like_a_person_from_lower_down(self):
        _, ((_, answer),) = self.fly(lambda _: 0.1)
        self.assertFalse(answer["person"])

    def test_someone_who_walked_is_gone_and_still_a_person(self):
        """They walked past the find at 1.3 m/s, and on to 9 m north of it. Another one walked 20 m away from it, and a
        third one passed a minute before the picture of the find."""
        for east, when, person in ((0, 1.0, True), (20, 1.0, False), (0, 60.0, False)):
            walkers = Walkers()
            for i in range(28):
                walkers.add(i / 4, [(1.3 * i / 4, east)])
            _, ((_, answer),) = self.fly(lambda _: 0.02, walkers=walkers, when=when)
            self.assertEqual((answer["person"], "walked" in answer), (person, person))
        self.assertEqual(len(walkers.found), 1)

    def test_a_bag_that_somebody_walked_past_is_still_a_bag(self):
        """The person who walked has a find of their own (those_who_walked in finder.py). A find without a time is from
        the search for bags."""
        walkers = Walkers()
        for i in range(28):
            walkers.add(i / 4, [(1.3 * i / 4, 0)])
        _, ((_, answer),) = self.fly(lambda _: 0.05, walkers=walkers, when=None, bag=lambda _: 0.93)
        self.assertEqual((answer["person"], answer["bag"], "walked" in answer), (False, True, False))

    def test_a_bag_that_seemed_to_walk_is_still_a_bag(self):
        """Weak boxes on a person who lies beside a rucksack, now on one and now on the other, look like a walk. What is
        still there afterwards is clearly a bag, and somebody who walked would be gone."""
        for as_bag, person in ((0.93, False), (0.04, True)):
            walkers = Walkers()
            for i in range(28):
                walkers.add(i / 4, [(1.3 * i / 4, 0)])
            _, ((_, answer),) = self.fly(lambda _: 0.05, walkers=walkers, when=1.0, bag=lambda _: as_bag)
            self.assertEqual((answer["person"], answer["bag"], "walked" in answer), (person, not person, person))

    def test_a_box_beside_the_find_is_something_else(self):
        _, ((_, answer),) = self.fly(lambda _: 0.9, box_at=(3.0, 0.0))
        self.assertEqual((answer["person"], answer["score"]), (False, 0))

    def test_every_picture_is_written_down_so_that_another_rule_can_be_tried_later(self):
        look, ((_, answer),) = self.fly(lambda i: 0.9 if i % 2 else 0.1, bag=lambda i: 0.4)
        self.assertEqual(len(answer["each"]), len(look.seen[0]))
        self.assertEqual(sorted({(person, bag) for person, bag, *_ in answer["each"]}), [(0.1, 0.4), (0.9, 0.4)])
        for _, _, north, east in answer["each"]:
            self.assertLess(np.hypot(north, east), 0.01)

    def test_the_place_is_corrected(self):
        """The find was 0.8 m off, and the boxes show where the person is."""
        _, ((_, answer),) = self.fly(lambda _: 0.9, box_at=(0.8, 0.0))
        self.assertEqual((answer["north"], answer["east"]), (0.8, 0.0))

    def test_the_picture_to_show_is_the_clearest(self):
        _, ((_, answer),) = self.fly(lambda number: 0.95 if number == 22 else 0.8)
        self.assertEqual(answer["file"], "22.jpg")

    def test_a_bag_is_a_clue_and_not_a_person(self):
        _, ((_, answer),) = self.fly(lambda i: 0.1, bag=lambda i: 0.9)
        self.assertEqual((answer["person"], answer["bag"], answer["as_bag"]), (False, True, 0.9))

    def test_a_bag_that_is_seen_clearly_from_a_quarter_of_the_way_around_is_a_bag(self):
        """Leaves hide it from everywhere else. A person must instead be clear on average."""

        def clear(pictures):  # number 10 is the first where the find is seen
            return lambda number: 0.9 if number < 10 + pictures else 0.0

        _, ((_, answer),) = self.fly(clear(11), bag=clear(11))
        self.assertEqual((answer["person"], answer["bag"], answer["as_bag"]), (False, True, 0.9))
        _, ((_, answer),) = self.fly(clear(0), bag=clear(4))
        self.assertFalse(answer["bag"])

    def test_a_person_with_a_rucksack_on_is_a_person(self):
        _, ((_, answer),) = self.fly(lambda i: 0.9, bag=lambda i: 0.95)
        self.assertEqual((answer["person"], answer["bag"]), (True, False))

    def test_what_looks_like_a_bag_counts_against_a_person(self):
        """0.3 as a person is enough by itself. With 0.7 as a bag, 0.3 - 0.2 x 0.7 = 0.16 is left. The two numbers are
        reported as they were measured."""
        with patch.multiple("vision.drone.second_look", SURE=0.2, AGAINST=0.2):
            answers = [self.fly(lambda i: 0.3, bag=lambda i: bag)[1][0][1] for bag in (0.1, 0.7)]
        self.assertEqual([answer["person"] for answer in answers], [True, False])
        self.assertEqual([(answer["score"], answer["as_bag"]) for answer in answers], [(0.3, 0.1), (0.3, 0.7)])

    def test_over_tall_trees_it_looks_from_higher_up(self):
        _, answers = self.fly(lambda i: 0.9, altitude=33, lower=33)
        self.assertEqual(len(answers), 1)

    def test_the_round_of_a_neighbour_at_the_same_altitude_does_not_count(self):
        """Over trees of more than 30 m the drone is at 40 m all the time. From its own round this person gets 0.3, and
        nothing from the round of the next find, 9 m to the west."""
        route = [*self.ROUND[:-1], (6, -6), (6, -3), (-6, -3), (-6, -15), (6, -15), (6, -26)]
        own = 26 + 12 + 12 + 3  # to each of the last three corners, and until the drone has left the last one
        _, ((_, answer),) = self.fly(lambda i: 0.3 if i < own else 0.0, route=route, altitude=40, lower=40)
        self.assertEqual((answer["person"], answer["score"]), (True, 0.3))

    def test_from_higher_up_less_is_enough_for_a_person(self):
        """People are smaller in the picture from there, and the model has less confidence in everything."""
        with patch.multiple("vision.drone.second_look", SURE=0.28, SURE_HIGH=0.2):
            persons = [
                answer["person"]
                for height in (25, 33)
                for _, answer in self.fly(lambda i: 0.25, altitude=height, lower=height)[1]
            ]
        self.assertEqual(persons, [False, True])

    def test_from_higher_up_a_bag_has_a_limit_of_its_own_too(self):
        with patch.multiple("vision.drone.second_look", SURE_BAG=0.7, SURE_BAG_HIGH=0.5):
            bags = [
                answer["bag"]
                for height in (25, 33)
                for _, answer in self.fly(lambda i: 0.1, altitude=height, lower=height, bag=lambda i: 0.6)[1]
            ]
        self.assertEqual(bags, [False, True])

    def test_from_the_altitude_of_the_search_nothing_is_decided(self):
        look, answers = self.fly(lambda _: 0.9, altitude=40)
        self.assertEqual((answers, look.decide()), ([], []))

    def test_straight_past_is_not_enough(self):
        """The drone is on its way to another find, and will come back to this one later."""
        look, answers = self.fly(lambda _: 0.9, route=self.PAST)
        self.assertEqual((answers, look.decide()), ([], []))

    def test_around_the_find_beside_it_is_not_enough(self):
        """In practice forest 11 a find was judged by 53 pictures from one side, on the way round its neighbour. A
        person can be hidden from that side, so a find has to wait for its own round."""
        look, answers = self.fly(lambda _: 0.9, route=self.BESIDE)
        self.assertEqual(answers, [])
        self.assertEqual(len(look.seen[0]), 9 + 12 + 10)
        _, ((_, answer),) = self.fly(lambda _: 0.9, route=self.BESIDE + self.ROUND)
        self.assertEqual(answer["pictures"], 31 + 43)

    def test_past_on_both_sides_is_not_a_round(self):
        """The drone has been at all four corners, but while passing on the way to other finds. In forest 2098 a find
        was judged like that from 36 pictures, four minutes before its own round."""
        both = [(-6, -20), (-6, 20), (6, 20), (6, -20)]
        look, answers = self.fly(lambda _: 0.9, route=both)
        self.assertEqual((answers, look.decide()), ([], []))
        _, ((_, answer),) = self.fly(lambda _: 0.9, route=both + self.ROUND)
        self.assertGreater(answer["pictures"], 45)

    def test_a_find_that_never_got_its_round_gets_no_answer(self):
        """The search reported it, and pictures from one side are not enough to reject it."""
        look, _ = self.fly(lambda _: 0, route=self.BESIDE)
        self.assertEqual(look.decide(), [])


if __name__ == "__main__":
    unittest.main()
