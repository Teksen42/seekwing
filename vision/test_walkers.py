import unittest

import numpy as np

from walkers import Walkers


def seen(place, seconds=7, every=0.25, missing=()):
    """What the drone has of each picture: the time and the boxes. place(time) is where a box is on the ground."""
    rng = np.random.default_rng(3)
    return [
        (time, [] if i in missing else [tuple(np.add(place(time), rng.normal(0, 0.1, 2)))])
        for i, time in enumerate(np.arange(0, seconds, every))
    ]


def found(pictures):
    walkers = Walkers()
    for picture in pictures:
        walkers.add(*picture)
    return walkers.found


class SomeoneWhoWalks(unittest.TestCase):
    def test_someone_who_walks_across_the_way_the_drone_flies(self):
        """1.3 m/s to the east, from 3 m north and 2 m west."""
        (walker,) = found(seen(lambda time: (3, -2 + 1.3 * time)))
        self.assertAlmostEqual(walker.speed, 1.3, delta=0.1)
        self.assertAlmostEqual(walker.heading, 90, delta=5)
        np.testing.assert_allclose(walker.way[-1], (3, -2 + 1.3 * 6.75), atol=0.3)  # where they were last
        self.assertGreater(walker.pictures, 20)

    def test_leaves_are_in_the_way_in_two_pictures_of_three(self):
        self.assertEqual(
            len(found(seen(lambda time: (3 + 0.9 * time, 0.9 * time), missing=[i for i in range(28) if i % 3]))), 1
        )

    def test_someone_who_is_only_seen_between_two_trees(self):
        """In 7 pictures from 0 to 1.5 s, as in forest 2098. In one second it is too little to go by."""
        self.assertEqual(len(found(seen(lambda time: (3, 1.3 * time), seconds=1.6))), 1)
        self.assertEqual([], found(seen(lambda time: (3, 1.3 * time), seconds=1.1)))

    def test_someone_who_lies_still(self):
        self.assertEqual([], found(seen(lambda time: (3, -2))))

    def test_someone_who_walks_against_the_drone_and_a_thing_ten_metres_up(self):
        """The drone flies 4 m/s to the north, 40 m up. The line from it through the thing meets the ground 40 / 30 times as far
        away, so that place goes 4 / 3 m a second to the south. The two look the same, and both are taken for somebody who walks."""
        for place in (
            lambda time: (5 - 4 / 3 * time, 0),
            lambda time: ((4 * time - 14) + (5 - (4 * time - 14)) * 4 / 3, 0),
        ):
            (walker,) = found(seen(place))
            self.assertAlmostEqual(walker.heading, 180, delta=5)

    def test_two_things_that_lie_still_beside_each_other(self):
        """A line from one to the other at walking pace passes close to the first for some pictures and then to the second."""
        for apart in (1.5, 2, 3, 4, 6, 8):
            pictures = [(time, boxes + [(3 + apart, -2.0)]) for time, boxes in seen(lambda time: (3, -2))]
            self.assertEqual([], found(pictures), apart)

    def test_two_things_that_are_only_seen_one_after_the_other(self):
        """The first in the first two seconds and the second in the last two, 4 m further to the east."""
        self.assertEqual([], found(seen(lambda time: (3, -2) if time < 3 else (3, 2), missing=range(8, 20))))

    def test_wrong_boxes_here_and_there(self):
        rng = np.random.default_rng(1)
        for _ in range(20):
            self.assertEqual(
                [],
                found(
                    [
                        (time, [tuple(rng.uniform(-14, 14, 2)) for _ in range(rng.integers(0, 3))])
                        for time in np.arange(0, 7, 0.25)
                    ]
                ),
            )

    def test_someone_who_lies_still_and_someone_who_walks(self):
        pictures = [(time, boxes + [(8.0, 1.0)]) for time, boxes in seen(lambda time: (3, -2 + 1.3 * time))]
        self.assertEqual(len(found(pictures)), 1)

    def test_two_who_walk_at_the_same_time(self):
        """10 m apart and in opposite ways. The first is in every picture and the second in two of three."""
        first = seen(lambda time: (3, -2 + 1.3 * time))
        second = seen(lambda time: (13, 5 - 1.3 * time), missing=range(0, 28, 3))
        walkers = found([(time, boxes + other) for (time, boxes), (_, other) in zip(first, second)])
        self.assertEqual(sorted(round(walker.way[-1][0]) for walker in walkers), [3, 13])

    def test_a_find_on_their_way_was_them(self):
        walkers = Walkers()
        for picture in seen(lambda time: (3, -2 + 1.3 * time)):
            walkers.add(*picture)
        self.assertIsNotNone(walkers.who_passed((4, 2), 3))
        self.assertIsNone(walkers.who_passed((8, 2), 3))
        self.assertIsNone(walkers.who_passed((4, 2), 90))  # on the next track

    def test_a_thing_beside_their_way_is_not_them_when_they_are_gone(self):
        """They passed it after 2 s, and its picture is from 6.5 s, when they were 6 m further on."""
        walkers = Walkers()
        for picture in seen(lambda time: (3, -2 + 1.3 * time)):
            walkers.add(*picture)
        self.assertIsNotNone(walkers.who_passed((3.5, 0.5), 2))
        self.assertIsNone(walkers.who_passed((3.5, 0.5), 6.5))


class WithoutAFind(unittest.TestCase):
    """One who walked past (3, 0) after 71 s. There is only one find for each place, and somebody can have been found there before."""

    def setUp(self):
        self.walkers = Walkers()
        for time, boxes in seen(lambda time: (3, -2 + 1.3 * time)):
            self.walkers.add(time + 70, boxes)

    def test_a_find_from_long_before_is_not_them(self):
        self.assertEqual(self.walkers.without_a_find([((3, 0), 5.0)]), self.walkers.found)
        self.assertEqual(len(self.walkers.found), 1)

    def test_a_find_from_then_is_them(self):
        self.assertEqual(self.walkers.without_a_find([((3, 0), 5.0), ((3, 0), 71.5)]), [])


if __name__ == "__main__":
    unittest.main()
