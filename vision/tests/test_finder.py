import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from vision.drone import finder
from vision.drone.finder import CAMERA, GRID, TRAINED, WEAKER, Find, Lines, Poses, Search, main, marks, those_who_walked
from vision.drone.geometry import Pose, pixel_to_place, place_to_pixel
from vision.drone.second_look import OVER, corners, how_low
from vision.drone.walkers import Walkers
from vision.simulator.worlds import CAMERA_ABOVE_FEET


class NewLines(unittest.TestCase):
    def test_a_half_written_line_waits_until_it_is_whole(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.jsonl"
            lines = Lines(path)
            self.assertEqual(lines.new(), [])
            path.write_text('{"a": 1}\n{"a": ')
            self.assertEqual(lines.new(), [{"a": 1}])
            path.write_text('{"a": 1}\n{"a": 2}\n')
            self.assertEqual(lines.new(), [{"a": 2}])
            self.assertEqual(lines.new(), [])


class PoseBetweenLines(unittest.TestCase):
    def test_half_way(self):
        poses = Poses()
        poses.add({"time": 1.0, "north": 10, "east": 0, "altitude": 40, "q": [1, 0, 0, 0]})
        poses.add({"time": 2.0, "north": 14, "east": 2, "altitude": 41, "q": [1, 0, 0, 0]})
        pose = poses.at(1.5)
        np.testing.assert_allclose((pose.north, pose.east, pose.altitude), (12, 1, 40.5 + CAMERA_ABOVE_FEET))

    def test_only_one_line_so_far(self):
        """The first picture can arrive before the second line, and that must not cause a division by zero."""
        poses = Poses()
        poses.add({"time": 1.0, "north": 10, "east": 0, "altitude": 40, "q": [1, 0, 0, 0]})
        for moment in (0.5, 1.0):
            pose = poses.at(moment)
            np.testing.assert_allclose((pose.north, pose.east, pose.altitude), (10, 0, 40 + CAMERA_ABOVE_FEET))


class DecidedWhenPassed(unittest.TestCase):
    """The drone flies north past a spot on (60, 50) that is odd in some of the pictures."""

    def fly(self, odd_until, last=100):
        search, (north, east) = Search("B", 100.0), GRID.places()
        spot = np.hypot(north - 60, east - 50) < 0.5
        found = []
        for i, position in enumerate(range(40, last)):
            pose = Pose(position, 50, 40)
            odd = np.zeros((CAMERA.height, CAMERA.width))
            if i < odd_until:
                u, v = place_to_pixel(CAMERA, pose, north[spot], east[spot])
                inside = (v >= 0) & (v < CAMERA.height)
                odd[v[inside].astype(int), u[inside].astype(int)] = 210 if i == 20 else 200
            found += [(position, find) for find in search.add(odd, pose, f"{i}.jpg")]
        return search, found

    def test_a_find_comes_when_the_spot_has_left_the_picture(self):
        """The picture reaches 14 m ahead of and behind the drone, so a spot at 60 leaves it at 74."""
        _, ((position, find),) = self.fly(odd_until=99)
        self.assertEqual(position, 74)
        self.assertLess(np.hypot(find.north - 60, find.east - 50), 0.3)
        self.assertEqual(find.file, "20.jpg")  # the only one with the highest score

    def test_a_spot_that_was_only_odd_at_first_is_no_find(self):
        search, found = self.fly(odd_until=17)  # 11 of 28 pictures, so the mean ends at 79
        self.assertEqual((found, search.candidates), ([], []))

    def test_what_is_in_the_last_picture_is_decided_at_the_end(self):
        search, found = self.fly(odd_until=99, last=65)
        self.assertEqual(found, [])
        self.assertEqual(len(search.decide(search.candidates)), 1)


class SideBySide(unittest.TestCase):
    def test_a_person_beside_something_else_has_a_find_of_their_own(self):
        """A rucksack at (60, 50) and a person 2.3 m from it. The second look only counts what is within 1.5 m of a
        find, so if they shared one, the person would be rejected together with the rucksack."""
        search, (north, east), found = Search("A", 100.0), GRID.places(), []
        for i, position in enumerate(range(40, 90)):
            pose, odd = Pose(position, 50, 40), np.zeros((CAMERA.height, CAMERA.width))
            for (n, e), score in (((60, 50), 210), ((60, 52.3), 200)):
                spot = np.hypot(north - n, east - e) < 0.4
                u, v = place_to_pixel(CAMERA, pose, north[spot], east[spot])
                inside = (v >= 0) & (v < CAMERA.height)
                odd[v[inside].astype(int), u[inside].astype(int)] = score
            found += search.add(odd, pose, f"{i}.jpg")
        self.assertEqual(sorted(round(find.east) for find in found), [50, 52])


class Marks(unittest.TestCase):
    """The boxes that the drone saves for each picture, for the ground station to draw."""

    def test_a_box_around_each_thing_over_the_threshold(self):
        """As shares of the picture: left, top, width and height, and then the confidence."""
        odd = np.zeros((CAMERA.height, CAMERA.width))
        odd[120:240, 320:480] = 0.7
        odd[150, 400] = 0.94
        odd[0:48, 0:64] = 0.9
        odd[400:410, 10:20] = 0.5
        self.assertEqual(sorted(marks(odd, 0.65)), [[0, 0, 0.1, 0.1, 0.9], [0.5, 0.25, 0.25, 0.25, 0.94]])

    def test_nothing(self):
        self.assertEqual(marks(np.zeros((CAMERA.height, CAMERA.width)), 0.65), [])


class ThoseWhoWalked(unittest.TestCase):
    """Someone walks east at 1.3 m/s, 3 m north of the start, from 70 s on. A stone lies at (9, 9)."""

    def setUp(self):
            (folder / "frames").mkdir()
            for i in range(pictures):
                Image.new("RGB", (2 * CAMERA.width, 2 * CAMERA.height)).save(folder / f"frames/{i}.png")
            lines = [{"time": float(i), "wall": 0.0, "file": f"frames/{i}.png"} for i in range(pictures)]
            (folder / "frames.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))
        self.walkers, self.drawn = Walkers(), {}
        for i in range(12):
            time, boxes = 70 + i / 4, [(0.7, 9.0, 9.0), (0.8, 3.0, 1.3 * i / 4)]
            self.walkers.add(time, [box[1:] for box in boxes])
            self.drawn[time] = f"{i}.jpg", boxes

    def test_they_are_found_where_they_were_last(self):
        old = Find(0.75, 3.0, 1.0, "old.jpg")
        self.assertEqual(
            those_who_walked(self.walkers, [old], {"old.jpg": 5.0}, self.drawn),
            [Find(0.8, 3.0, 1.3 * 11 / 4, "11.jpg")],
        )

    def test_nothing_new_when_they_have_a_find(self):
        self.assertEqual(
            those_who_walked(self.walkers, [Find(0.75, 3.0, 1.0, "3.jpg")], {"3.jpg": 70.75}, self.drawn), []
        )


def only_persons(seen):
    return {"person": seen, "bag": np.zeros_like(seen)}


class FailedOnTheGround(unittest.TestCase):
    def finds(self, pictures):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "config.json").write_text(json.dumps({"altitude_m": 40, "world": "field", "detector": "rx"}))
            (folder / "flight.jsonl").write_text(json.dumps({"time": 3.0, "event": "failed"}) + "\n")
            main(folder)
            return (folder / "finds.jsonl").read_text()

    def test_before_the_first_picture(self):
        self.assertEqual(self.finds(pictures=0), "")

    def test_before_the_drone_knew_where_it_was(self):
        """The camera runs from the start, but without a position no picture can be judged, and the finder must end."""
        self.assertEqual(self.finds(pictures=5), "")


class WholeFlight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Fifteen pictures of noisy grass along a line. The person is 1.7 m of red and blue at (60, 50)."""
        cls.pictures = Path(cls.enterClassContext(tempfile.TemporaryDirectory()))
        rng = np.random.default_rng(1)
        u, v = np.meshgrid(np.arange(CAMERA.width) + 0.5, np.arange(CAMERA.height) + 0.5)
        for i in range(15):
            picture = rng.normal((80, 100, 50), 8, (CAMERA.height, CAMERA.width, 3))
            on_the_ground = pixel_to_place(CAMERA, Pose(53 + i, 48, 40), u, v)
            along, aside = on_the_ground[0] - 60, on_the_ground[1] - 50
            picture[(np.abs(along - 0.4) < 0.45) & (np.abs(aside) < 0.3)] = (200, 30, 30)
            picture[(np.abs(along + 0.45) < 0.4) & (np.abs(aside) < 0.2)] = (30, 40, 90)
            picture[np.hypot(along, aside + 7) < 0.4] = (190, 190, 180)
            Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8).repeat(2, axis=0).repeat(2, axis=1)).save(
                cls.pictures / f"{i}.png"
            )

    def test_a_person_is_found_and_a_stone_is_not(self):
        (find,) = self.finds("rx")
        self.assertEqual([line["file"] for line in self.seen], [f"frames/{i}.png" for i in range(15)])
        self.assertLess(np.hypot(find["north"] - 60, find["east"] - 50), 0.5)
        self.assertIn(find["file"], [f"frames/{i}.png" for i in range(15)])
        self.assertGreaterEqual(find["late_s"], 0)

    def test_the_trained_model_has_its_own_threshold(self):
        """The fake model sees something in the middle of the picture, with lower confidence each time."""

        def eyes(confidence):
            def look_at(path):
                seen = np.zeros((CAMERA.height, CAMERA.width))
                if path.stem == "2":
                    seen[227:253, 307:333] = confidence
                return only_persons(seen)

            return lambda: (look_at, None)

        for confidence, number in ((0.9, 1), (TRAINED[1] - 0.1, 0)):
            with mock.patch.object(finder, "trained_eyes", eyes(confidence)):
                self.assertEqual(len(self.finds("trained")), number)
            self.assertEqual([len(line["boxes"]) for line in self.seen], [number if i == 2 else 0 for i in range(15)])

    def test_a_find_is_looked_at_again_when_the_route_is_flown(self):
        """The fake model sees something at (60, 50) from 40 m, and says what it is from lower down."""

        def eyes(confidence):
            def look_at(path):
                seen = np.zeros((CAMERA.height, CAMERA.width))
                if path.stem == "7":
                    seen[227:253, 372:398] = 0.9
                return only_persons(seen)

            def look_closer(path, corner):
                return {"person": ([np.array([310.0, 310.0, 330.0, 330.0])], [confidence]), "bag": ([], [])}

            return lambda: (look_at, look_closer)

        for confidence, person in ((0.9, True), (0.1, False)):
            with mock.patch.object(finder, "trained_eyes", eyes(confidence)):
                (find,), (answer,), places = self.finds("trained", lower=True)
            self.assertEqual(places, f"{find['north']} {find['east']}\n")
            self.assertEqual((answer["find"], answer["person"], answer["pictures"]), (0, person, 50))
            self.assertGreater(answer["time"], find["time"])
            self.assertEqual([len(line["boxes"]) for line in self.seen[15:]], [0] * 4 + [int(person)] * 50 + [0])
            if person:  # the fake model puts its box in the middle of the tile, which is where the find is
                ((left, top, wide, high, sure),) = self.seen[23]["boxes"]  # after the seven at the corners
                u, v = place_to_pixel(CAMERA, Pose(60, 50, 25), find["north"], find["east"])
                np.testing.assert_allclose(
                    (left + wide / 2, top + high / 2), (u / CAMERA.width, v / CAMERA.height), atol=0.003
                )
                self.assertEqual(sure, 0.9)

    def test_the_drone_comes_down_to_a_height_that_fits_the_trees_at_each_find(self):
        """There are two finds, and the last one has the highest confidence, so it is checked first. When the trees
        could not be measured, the drone stays at search altitude."""

        def eyes():
            def look_at(path):
                seen = np.zeros((CAMERA.height, CAMERA.width))
                for i, (north, east), sure in ((3, (60, 36), 0.8), (12, (60, 50), 0.9)):
                    if path.stem == str(i):
                        u, v = place_to_pixel(CAMERA, Pose(53 + i, 48, 40), north, east)
                        row, column = round(float(v)), round(float(u))
                        seen[row - 13 : row + 13, column - 13 : column + 13] = sure
                return only_persons(seen)

            return look_at, lambda path, corner: {"person": ([], []), "bag": ([], [])}

        # seen: how many pictures had been taken at search altitude when each height was chosen. They are from the four
        # corners and the way there, and in the second case also from the second look at the first find.
        for tallest, heights, seen in (((17.0, 27.0), (25, 35), (4, 9)), ((None, 17.0), (40, 25), (4, 59))):
            with mock.patch.object(finder, "trained_eyes", eyes):
                finds, answers, places = self.finds("trained", lower=True, tallest=tallest, around=[(60, 50), (60, 36)])
            np.testing.assert_allclose([find["east"] for find in finds], [36, 50], atol=1)
            np.testing.assert_allclose([float(line.split()[1]) for line in places.splitlines()], [50, 36], atol=1)
            self.assertEqual(self.heights, "".join(f"{metres:.1f}\n" for metres in heights))
            self.assertEqual([answer["find"] for answer in answers], [1, 0])
            self.assertTrue(all(round(pose.altitude) == 40 for pose in self.looked_at))
            self.assertEqual(self.asked, [(pictures, OVER) for pictures in seen])

    def test_it_searches_again_when_nobody_was_found(self):
        """The first search sees nothing, or only something that is no person. Someone at (60, 64) is first seen on the
        second search, and is looked at again like the others. Pictures 100-114 are from the second search."""

        def eyes(first):
            def look_at(path):
                seen = np.zeros((CAMERA.height, CAMERA.width))
                for i, north, east, track in ((7, 60, 50, 48), (107, 60, 64, 62)):
                    if path.stem == str(i) and (first or i > 100):
                        u, v = place_to_pixel(CAMERA, Pose(60, track, 40), north, east)
                        row, column = round(float(v)), round(float(u))
                        seen[row - 13 : row + 13, column - 13 : column + 13] = 0.9
                return only_persons(seen)

            def look_closer(path, corner):
                sure = 0.9 if path.stem == "second" else 0.1
                return {"person": ([np.array([310.0, 310.0, 330.0, 330.0])], [sure]), "bag": ([], [])}

            return lambda: (look_at, look_closer)

        for first in (True, False):
            with mock.patch.object(finder, "trained_eyes", eyes(first)):
                finds, answers, places = self.finds(
                    "trained", lower=True, around=[(60, 50)] if first else [], second=(60, 64)
                )
            self.assertEqual([round(find["east"]) for find in finds], [50, 64] if first else [64])
            self.assertEqual([answer["person"] for answer in answers], [False, True] if first else [True])
            self.assertEqual([answer["find"] for answer in answers], [0, 1] if first else [0])
            self.assertEqual(len(places.splitlines()), int(first))
            self.assertEqual(len(self.places_2.splitlines()), 1)
            self.assertEqual(len(self.heights.splitlines()), len(finds))
            self.assertEqual(self.answered, f"{len(finds)} 1\n")

    def test_the_owner_beside_a_rucksack_is_found_on_the_second_search(self):
        """The rucksack at (60, 50) is found first. Its owner 1.6 m away is only seen on the second search, and gets a
        find although a bag has been found less than APART from there. The bag does not get another one."""

        def look_at(path):
            seen = {kind: np.zeros((CAMERA.height, CAMERA.width)) for kind in ("person", "bag")}
            for i, kind, east, track in ((7, "bag", 50, 48), (107, "bag", 50, 62), (107, "person", 51.6, 62)):
                if path.stem == str(i):
                    u, v = place_to_pixel(CAMERA, Pose(60, track, 40), 60, east)
                    row, column = round(float(v)), round(float(u))
                    seen[kind][row - 5 : row + 5, column - 5 : column + 5] = 0.9
            return seen

        def look_closer(path, corner):
            sure = {"person": 0.9 if path.stem == "second" else 0.1, "bag": 0.0 if path.stem == "second" else 0.95}
            return {kind: ([np.array([310.0, 310.0, 330.0, 330.0])], [score]) for kind, score in sure.items()}

        with mock.patch.object(finder, "trained_eyes", lambda: (look_at, look_closer)):
            finds, answers, _ = self.finds("trained", lower=True, around=[(60, 50)], second=(60, 51.6))
        self.assertEqual([find.get("kind", "person") for find in finds], ["bag", "person"])
        self.assertAlmostEqual(finds[1]["east"], 51.6, delta=0.4)
        self.assertEqual([(answer["find"], answer["person"]) for answer in answers], [(0, False), (1, True)])

    def test_the_drone_can_read_how_many_people_were_found(self):
        """`fly` searches again when all finds have been answered and nobody was found."""
        blind = lambda: (lambda path: only_persons(np.zeros((CAMERA.height, CAMERA.width))), None)
        with mock.patch.object(finder, "trained_eyes", blind):
            finds, answers, places = self.finds("trained", lower=True, around=[])
        self.assertEqual((finds, answers, places, self.answered), ([], [], "", "0 0\n"))

    def test_a_drone_that_goes_home_before_it_has_seen_the_trees_never_goes_down(self):
        def eyes():
            def look_at(path):
                seen = np.zeros((CAMERA.height, CAMERA.width))
                if path.stem == "7":
                    seen[227:253, 372:398] = 0.9
                return only_persons(seen)

            return look_at, None

        with mock.patch.object(finder, "trained_eyes", eyes):
            finds, answers, _ = self.finds("trained", lower=True, tallest=())
        self.assertEqual((len(finds), answers, self.heights), (1, [], None))

    def test_a_bag_is_a_find_of_its_own_unless_a_person_was_found_there(self):
        """The fake model sees a bag at (60, 50), and in the second case also a person there, who wears it."""

        def eyes(person_too):
            def look_at(path):
                person, bag = np.zeros((2, CAMERA.height, CAMERA.width))
                if path.stem == "7":
                    bag[227:253, 372:398] = 0.9
                    person[227:253, 372:398] = 0.9 * person_too
                return {"person": person, "bag": bag}

            def look_closer(path, corner):
                box = [np.array([310.0, 310.0, 330.0, 330.0])]
                return {"person": (box, [0.9 * person_too]), "bag": (box, [0.9])}

            return lambda: (look_at, look_closer)

        for person_too, kind in ((False, "bag"), (True, "person")):
            with mock.patch.object(finder, "trained_eyes", eyes(person_too)):
                (find,), (answer,), _ = self.finds("trained", lower=True)
            self.assertEqual((find["kind"], answer["person"], answer["bag"]), (kind, person_too, not person_too))
            with mock.patch.object(finder, "trained_eyes", eyes(person_too)):
                (find,) = self.finds("trained", lower=True, broken_off=True)
            self.assertEqual(find["kind"], kind)

    def test_someone_who_walks_is_a_find_when_the_flight_is_broken_off(self):
        """The battery is low or the link is lost, so the route is not completed and there is no second look."""
        blind = lambda: (lambda path: only_persons(np.zeros((CAMERA.height, CAMERA.width))), None)
        walked = [Find(0.8, 61.0, 51.0, "frames/3.png")]
        with (
            mock.patch.object(finder, "trained_eyes", blind),
            mock.patch.object(finder, "those_who_walked", lambda *_: walked),
        ):
            (find,) = self.finds("trained", lower=True, broken_off=True)
        self.assertEqual((find["north"], find["east"], find["file"]), (61.0, 51.0, "frames/3.png"))

    def test_someone_who_walks_is_known_from_boxes_that_are_too_weak_for_a_find(self):
        """They walk east at 1.3 m/s, 62 m north. Boxes that are even weaker do not count."""

        def eyes(confidence):
            def look_at(path):
                seen, i = np.zeros((CAMERA.height, CAMERA.width)), int(path.stem)
                if 3 <= i <= 8:
                    u, v = place_to_pixel(CAMERA, Pose(53 + i, 48, 40), 62, 44 + 1.3 * i)
                    row, column = round(float(v)), round(float(u))
                    seen[row - 5 : row + 5, column - 5 : column + 5] = confidence
                return only_persons(seen)

            return lambda: (look_at, None)

        for confidence, number in ((WEAKER + 0.05, 1), (WEAKER - 0.05, 0)):
            with mock.patch.object(finder, "trained_eyes", eyes(confidence)):
                finds = self.finds("trained", lower=True, broken_off=True)
            self.assertEqual(len(finds), number)
            # Only boxes that are strong enough for a find are drawn.
            self.assertTrue(all(line["boxes"] == [] for line in self.seen))
            self.assertEqual(
                [len(line["weaker"]) for line in self.seen], [number if 3 <= i <= 8 else 0 for i in range(15)]
            )
            for find in finds:
                np.testing.assert_allclose((find["north"], find["east"]), (62, 44 + 1.3 * 8), atol=0.2)

    def test_a_bag_beside_somebody_is_a_find_too(self):
        bags = [Find(0.9, 10, 10, "1.png"), Find(0.9, 10, 13, "2.png")]
        self.assertEqual(finder.bags_alone(bags, [Find(0.7, 10, 11)]), [Find(0.9, 10, 13, "2.png", "bag")])

    def test_the_surest_find_is_looked_at_first(self):
        finds = [Find(0.6, 10, 20), Find(0.9, 30.123, 40), Find(0.95, 50, 60, kind="bag")]  # people come before bags
        with tempfile.TemporaryDirectory() as folder:
            finder.ask_for_a_second_look(Path(folder) / "again.txt", finds)
            self.assertEqual((Path(folder) / "again.txt").read_text(), "30.12 40\n10 20\n50 60\n")

    def finds(self, detector, lower=False, broken_off=False, tallest=(17.0,), around=((60, 50),), second=None):
        """What the finder writes on a flight past the person. second is a place that the drone goes back to after it has
        searched again."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "config.json").write_text(
                json.dumps({"altitude_m": 40, "world": "field", "detector": detector, "lower_m": 25 if lower else None})
            )
            (folder / "frames").symlink_to(self.pictures)
            flight, frames = [], []

            def picture(north, east, metres, file="frames/14.png"):
                time, altitude = float(len(frames)), metres - CAMERA_ABOVE_FEET
                flight.append({"time": time, "north": north, "east": east, "altitude": altitude, "q": [1, 0, 0, 0]})
                frames.append({"time": time, "wall": 0.0, "file": file})

            def event(name):
                flight.append({"time": len(frames) - 0.5, "event": name})

            def look_around(i, north, east, file="frames/14.png"):
                for corner in corners(north, east):
                    picture(*corner, 40)
                if not tallest:  # the drone goes home before the trees are measured
                    return
                event("seen from above")
                height = how_low(tallest[i], 40)
                *three, last = corners(north, east)
                for place in [*three, *[(north, east)] * 46, last]:
                    picture(*place, height, file)
                picture(20, east, 40)

            for i in range(15):
                picture(53 + i, 48, 40, f"frames/{i}.png")
            if lower and not broken_off:
                event("route flown")
                if not around:
                    picture(20, 48, 40)
                # To the four corners at 40 m, again lower down and over the find, and away. The later pictures all show
                # the same file, because the fake model does not look at them.
                for i, place in enumerate(around):
                    look_around(i, *place)
                if second:
                    event("searching again")
                    for i in range(15):
                        picture(53 + i, 62, 40, f"frames/{100 + i}.png")
                    event("searched again")
                    picture(20, 62, 40)
                    look_around(0, *second, "frames/second.png")
            event("landed")
            (folder / "flight.jsonl").write_text("".join(json.dumps(line) + "\n" for line in flight))
            (folder / "frames.jsonl").write_text("".join(json.dumps(line) + "\n" for line in frames))
            self.looked_at, self.asked = looked_at, asked = [], []

            class Trees:  # the grass is different in each picture, so the real Treetops could not follow any points
                def look(self, camera, path, pose):
                    looked_at.append(pose)

                def tallest(self, place, within):
                    asked.append((len(looked_at), within))
                    return tallest[int(np.argmin([np.hypot(*np.subtract(place, one)) for one in around or [second]]))]

            with mock.patch.object(finder, "Treetops", Trees):
                main(folder)
            self.seen = [json.loads(line) for line in (folder / "seen.jsonl").read_text().splitlines()]
            finds = [json.loads(line) for line in (folder / "finds.jsonl").read_text().splitlines()]
            if not lower or broken_off:
                return finds
            self.heights, self.answered, self.places_2 = (
                (folder / name).read_text() if (folder / name).exists() else None
                for name in ("heights.txt", "answered.txt", "again-2.txt")
            )
            return (
                finds,
                [json.loads(line) for line in (folder / "answers.jsonl").read_text().splitlines()],
                (folder / "again.txt").read_text(),
            )


if __name__ == "__main__":
    unittest.main()
