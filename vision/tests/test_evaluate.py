import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from queue import Queue
from types import SimpleNamespace
from unittest import mock

from vision.flights import evaluate
from vision.flights.evaluate import (
    bags_of,
    before_second_look,
    counted,
    fly,
    forest_by_forest,
    left_behind,
    second_look,
    second_search,
    seeds_in,
    summary,
    table,
    walked_or_not,
)


class SeedsIn(unittest.TestCase):
    def test_single_seeds_and_rows_of_them(self):
        self.assertEqual(seeds_in("2,7,10-12"), [2, 7, 10, 11, 12])
        self.assertEqual(seeds_in("0-3"), [0, 1, 2, 3])


def flight(seed, metres, disturbed=False, jackets=("red",)):
    return {
        "seed": seed,
        "disturbed": disturbed,
        "finds": {
            "persons": len(metres),
            "found": sum(m is not None for m in metres),
            "metres_wrong": list(metres),
            "jackets": list(jackets),
        },
    }


class Counted(unittest.TestCase):
    def test_a_disturbed_flight_gives_way_to_the_one_that_was_flown_later_and_is_never_counted(self):
        first, again, never = flight(1, [None], disturbed=True), flight(1, [0.3]), flight(2, [None], disturbed=True)
        self.assertEqual(counted([first, never, flight(3, [0.1]), again]), ([again, flight(3, [0.1])], [2]))

    def test_a_flight_that_failed_cannot_be_replaced_by_a_better_one(self):
        self.assertEqual(counted([flight(1, [None]), flight(1, [0.3])]), ([flight(1, [None])], []))


class SecondLook(unittest.TestCase):
    """Two flights with a second look. In the first it rejected the person, and in the second two false alarms."""

    def setUp(self):
        def seen_again(before, after, asked, alarms):
            return after | {
                "seconds_in_air": 800 + asked,
                "finds": after["finds"] | {"false_alarms": alarms[1]},
                "second_look": {
                    "asked": asked,
                    "answers": asked,
                    "finds_before": before["finds"] | {"false_alarms": alarms[0]},
                },
            }

        self.flights = [
            seen_again(flight(1, [0.3]), flight(1, [None]), 1, (0, 0)),
            seen_again(flight(2, [0.5]), flight(2, [0.1]), 4, (3, 1)),
        ]

    def test_what_it_changed(self):
        self.assertEqual(
            second_look(self.flights),
            {"asked": 5, "answers": 5, "walked": 0, "persons_lost": [1], "alarms_gone": 2, "seconds_in_air": 802.5},
        )

    def test_what_the_second_search_gave(self):
        """It only happens when nobody has been found, so everything that such a flight reports comes from it."""
        again = [one | {"searched_again": True} for one in self.flights]
        self.assertEqual(second_search(again), {"flights": 2, "found": 1, "false_alarms": 1})
        self.assertEqual(second_search([self.flights[0], again[1]]), {"flights": 1, "found": 1, "false_alarms": 1})
        self.assertEqual(second_search(self.flights), {"flights": 0, "found": 0, "false_alarms": 0})

    def test_forests_with_nobody_in_them(self):
        empty = flight(1, [], jackets=())
        empty |= {"passed": True, "finds": empty["finds"] | {"false_alarms": 0, "found_after_s": []}}
        self.assertEqual(summary([empty])["found"], "0 of 0 (0-100 %)")

    def test_a_flight_that_ends_in_the_second_look_loses_its_person_there(self):
        crashed = {key: value for key, value in self.flights[1].items() if key != "finds"}
        walked = [one | {"second_look": one["second_look"] | {"walked": 1}} for one in self.flights]
        self.assertEqual(second_look(walked)["walked"], len(walked))
        self.assertEqual((second_look([crashed])["persons_lost"], second_look([crashed])["alarms_gone"]), ([2], 0))
        self.assertEqual(before_second_look([crashed])[0]["finds"]["found"], 1)

    def test_the_things_that_were_taken_for_a_person(self):
        flights = [one | {"config": {"left": True}} for one in self.flights]
        for one, before, after in zip(flights, (["tent", "chair"], ["tent"]), (["tent"], [])):
            one["second_look"] = one["second_look"] | {
                "finds_before": one["second_look"]["finds_before"] | {"taken": before, "at_nothing": 3}
            }
            one["finds"] = one["finds"] | {"taken": after, "at_nothing": 1}
        expected = {
            "rucksack": (2, 0, 0),
            "sacks": (2, 0, 0),
            "chair": (2, 1, 0),
            "tent": (2, 2, 1),
            "nothing": (2, 6, 2),
        }
        self.assertEqual(left_behind(flights), expected)
        # A flight without finds says nothing about what the second look would keep.
        crashed = {key: value for key, value in flights[0].items() if key != "finds"}
        self.assertEqual(left_behind([*flights, crashed, {"config": {"left": True}}]), expected)
        self.assertEqual(left_behind(self.flights), {})

    def test_the_bags_that_were_reported_as_bags(self):
        flights = [
            one | {"second_look": one["second_look"] | {"bags": bags}}
            for one, bags in zip(
                self.flights, ({"lay": 1, "found": 1, "elsewhere": 2}, {"lay": 1, "found": 0, "elsewhere": 0})
            )
        ]
        self.assertEqual(bags_of(flights), {"lay": 2, "found": 1, "elsewhere": 2})
        # These are like the flights from before bags were reported.
        self.assertEqual(bags_of(self.flights), {"lay": 0, "found": 0, "elsewhere": 0})

    def test_what_the_search_alone_had_found(self):
        self.assertEqual([one["finds"]["metres_wrong"] for one in before_second_look(self.flights)], [[0.3], [0.5]])
        self.assertEqual(before_second_look([flight(3, [0.2])]), [flight(3, [0.2])])


class ForestByForest(unittest.TestCase):
    def test_only_forests_that_were_flown_more_than_once_are_shown(self):
        rows = forest_by_forest(
            {
                "plain": [flight(1, [0.3]), flight(2, [None]), flight(9, [0.1])],
                "two": [flight(1, [0.3, None], jackets=("red", "grey"))],
                "wind": [flight(2, [0.42])],
            }
        )
        self.assertEqual(rows, [(1, "red", ["1/1", "1/2", ""]), (2, "red", ["0/1", "", "1/1"])])


class Fly(unittest.TestCase):
    """run.py is replaced by a fake that only leaves the folder of a flight, or nothing."""

    def fly(self, flights):
        """flights has the result of each try. None is a try that stopped before it made a folder, and "stopped" is one
        that made a folder but no result."""
        numbers, flights = Queue(), iter(enumerate(flights, 1))
        numbers.put(0)
        with tempfile.TemporaryDirectory() as runs:

            def leave(name, result):
                folder = Path(runs) / f"2026-01-01_00000{name}-field-search-7"
                folder.mkdir()
                (folder / "config.json").write_text('{"times_real_time": 3}')
                if result != "stopped":
                    (folder / "result.json").write_text(json.dumps(result))

            def run(*_, **__):
                name, result = next(flights)
                if result is not None:
                    leave(name, result)
                return SimpleNamespace(stderr="unknown word", returncode=result is None)

            leave(0, {"passed": True, "landed": True, "finds": "old"})
            with (
                mock.patch.object(evaluate, "RUNS", Path(runs)),
                mock.patch.object(evaluate.subprocess, "run", run),
                redirect_stdout(io.StringIO()),
            ):
                return fly(7, "field", [], numbers)

    def test_an_old_flight_is_never_taken_for_a_new_one(self):
        with self.assertRaisesRegex(RuntimeError, "unknown word"):
            self.fly([None])

    def test_a_disturbed_flight_is_flown_again_and_every_try_is_kept(self):
        disturbed, good = {"passed": False, "disturbed": True}, {"passed": True, "disturbed": False}
        first, second = self.fly([disturbed, good])
        self.assertEqual((first["tries"], first["passed"]), (1, False))
        self.assertEqual((second["tries"], second["passed"], second["config"]["times_real_time"]), (2, True, 3))
        self.assertEqual(len(self.fly([disturbed] * 5)), 3)

    def test_a_flight_without_a_result_has_failed_and_is_not_flown_again(self):
        """The program that flies the drone may have crashed, and that must show in the results."""
        (got,) = self.fly(["stopped", {"passed": True, "disturbed": False}])
        self.assertEqual(
            (got["tries"], got["passed"], got["landed"], got["wrong"]), (1, False, False, ["no result: unknown word"])
        )
        self.assertEqual(counted([got]), ([got], []))

    def test_a_flight_that_is_only_bad_is_not_flown_again(self):
        self.assertEqual(len(self.fly([{"passed": False, "disturbed": False}] * 2)), 1)


class WalkedOrNot(unittest.TestCase):
    def test_the_words(self):
        flights = [
            {"config": {"who": "walking"}, "finds": {"finds_of_each": some}} for some in ([[0, 1, 3]], [[2, 4]], [[]])
        ]
        self.assertEqual(walked_or_not(flights), ". The same person was found 2.5 times on average.")
        self.assertEqual(walked_or_not([{"config": {"who": "standing"}}]), ", but nobody walked.")
        self.assertEqual(walked_or_not(flights[2:]), ", but nobody was found.")


class Summary(unittest.TestCase):
    def test_a_failed_flight_counts_as_not_found(self):
        good = {
            "passed": True,
            "landed": True,
            "finds": {
                "persons": 1,
                "found": 1,
                "metres_wrong": [0.4],
                "false_alarms": 2,
                "jackets": ["red"],
                "found_after_s": [200.0],
            },
        }
        missed = {
            "passed": True,
            "landed": True,
            "finds": {
                "persons": 1,
                "found": 0,
                "metres_wrong": [None],
                "false_alarms": 0,
                "jackets": ["green"],
                "found_after_s": [None],
            },
        }
        crashed = {"passed": False, "landed": False, "config": {"persons": 2}}
        got = summary([good, good, missed, crashed])
        self.assertTrue(got["found"].startswith("2 of 5"))
        self.assertEqual(
            (got["passed"], got["landed"], got["false_alarms"], got["most_false_alarms_in_a_flight"]), (3, 3, 4, 2)
        )
        self.assertEqual(got["jackets_not_found"], ["?", "?", "green"])
        self.assertEqual((got["median_metres_wrong"], got["median_seconds_to_find"]), (0.4, 200.0))

    def test_no_flights_at_all(self):
        """Every flight can be disturbed when the computer is busy."""
        got = summary([])
        self.assertEqual(
            (got["flights"], got["found"], got["most_false_alarms_in_a_flight"]), (0, "0 of 0 (0-100 %)", 0)
        )


class Table(unittest.TestCase):
    def test_a_file_where_no_flight_counts_has_no_row(self):
        good = flight(1, [0.3]) | {"passed": True, "landed": True, "config": {"world": "field"}}
        good["finds"] |= {"false_alarms": 2, "found_after_s": [100.0]}
        with tempfile.TemporaryDirectory() as folder:
            files = {
                Path(folder) / "good.jsonl": [good],
                Path(folder) / "busy.jsonl": [flight(7, [None], disturbed=True)],
                Path(folder) / "empty.jsonl": [],
            }
            for path, lines in files.items():
                path.write_text("".join(json.dumps(line) + "\n" for line in lines))
            with redirect_stdout(io.StringIO()) as printed:
                table(list(files))
        rows = [line for line in printed.getvalue().splitlines() if line.startswith("| ")]
        self.assertEqual(len(rows), 2)  # the heading and the good one
        self.assertIn("| good | 1 | 1 | 1 of 1", rows[1])
        self.assertIn("busy: no flights count.", printed.getvalue())
        self.assertIn("empty: no flights count.", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
