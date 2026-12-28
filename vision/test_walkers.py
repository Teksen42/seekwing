import unittest

import numpy as np

from walkers import Walkers, off_the_way

SPEED, HEIGHT = 4.0, 40.0  # the drone flies north


def seen(place, seconds=7, every=0.25, missing=()):
    """What the drone has of each picture: the time, where it is, and the boxes. place(time) is where a box is on the ground."""
    rng = np.random.default_rng(3)
    return [(time, (SPEED * time - 14, 0.0), [] if i in missing else [tuple(np.add(place(time), rng.normal(0, 0.1, 2)))])
            for i, time in enumerate(np.arange(0, seconds, every))]


def found(pictures):
    walkers = Walkers()
    for picture in pictures:
        walkers.add(*picture)
    return walkers.found


class SomeoneWhoWalks(unittest.TestCase):
    def test_someone_who_walks_across_the_way_the_drone_flies(self):
        """1.3 m/s to the east, from 3 m north and 2 m west."""
        walker, = found(seen(lambda time: (3, -2 + 1.3 * time)))
        self.assertAlmostEqual(walker.speed, 1.3, delta=0.1)
        self.assertAlmostEqual(walker.heading, 90, delta=5)
        np.testing.assert_allclose(walker.way[-1], (3, -2 + 1.3 * 6.75), atol=0.3)  # where they were last
        self.assertGreater(walker.pictures, 20)

    def test_leaves_are_in_the_way_in_two_pictures_of_three(self):
        self.assertEqual(len(found(seen(lambda time: (3 + 0.9 * time, 0.9 * time), missing=[i for i in range(28) if i % 3]))), 1)

    def test_someone_who_lies_still(self):
        self.assertEqual([], found(seen(lambda time: (3, -2))))

    def test_a_branch_ten_metres_up_slides_across_the_ground_but_does_not_walk(self):
        """The line from the drone through it meets the ground 40 / 30 times as far away. So the place goes 4 / 3 m a second to the south."""
        self.assertEqual([], found(seen(lambda time: ((SPEED * time - 14) + (5 - (SPEED * time - 14)) * 4 / 3, 2 * 4 / 3))))

    def test_someone_who_walks_against_the_drone_looks_like_the_branch(self):
        """This is what it cannot tell, and it is not guessed at."""
        self.assertEqual([], found(seen(lambda time: (5 - 1.3 * time, 0))))

    def test_two_things_that_lie_still_beside_each_other(self):
        """A line from one to the other at walking pace passes close to the first for some pictures and then to the second."""
        for apart in (1.5, 2, 3, 4, 6, 8):
            pictures = [(time, drone, boxes + [(3 + apart, -2.0)]) for time, drone, boxes in seen(lambda time: (3, -2))]
            self.assertEqual([], found(pictures), apart)

    def test_two_things_that_are_only_seen_one_after_the_other(self):
        """The first in the first two seconds and the second in the last two, 4 m further to the east."""
        self.assertEqual([], found(seen(lambda time: (3, -2) if time < 3 else (3, 2), missing=range(8, 20))))

    def test_wrong_boxes_here_and_there(self):
        rng = np.random.default_rng(1)
        for _ in range(20):
            self.assertEqual([], found([(time, (SPEED * time - 14, 0.0), [tuple(rng.uniform(-14, 14, 2)) for _ in range(rng.integers(0, 3))])
                                            for time in np.arange(0, 7, 0.25)]))

    def test_someone_who_lies_still_and_someone_who_walks(self):
        pictures = [(time, drone, boxes + [(8.0, 1.0)]) for time, drone, boxes in seen(lambda time: (3, -2 + 1.3 * time))]
        self.assertEqual(len(found(pictures)), 1)

    def test_a_find_on_their_way_was_them(self):
        walkers = Walkers()
        for picture in seen(lambda time: (3, -2 + 1.3 * time)):
            walkers.add(*picture)
        self.assertIsNotNone(walkers.who_passed((4, 2), 3))
        self.assertIsNone(walkers.who_passed((8, 2), 3))
        self.assertIsNone(walkers.who_passed((4, 2), 90))  # on the next track


class OffTheWay(unittest.TestCase):
    def test_beside_it_and_past_the_end(self):
        way = [(0, 0), (10, 0), (10, 5)]
        self.assertEqual([off_the_way(place, way) for place in ((5, 1), (13, 9), (10, 3))], [1, 5, 0])


if __name__ == "__main__":
    unittest.main()
