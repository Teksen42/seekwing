import unittest

from vision.experiments.table import false_alarms_by_kind, without


class Without(unittest.TestCase):
    def test_only_that_kind_goes_away(self):
        lines = [{"seed": 1, "finds": {"A": [[9, 20, 1, 2, "bush"], [5, 0.3, 1, 1, ""]], "B": [[4, 8, 0, 0, "log"]]}}]
        self.assertEqual(
            without("bush", lines), [{"seed": 1, "finds": {"A": [[5, 0.3, 1, 1, ""]], "B": [[4, 8, 0, 0, "log"]]}}]
        )


class FalseAlarmsByKind(unittest.TestCase):
    def test_only_those_over_the_threshold_and_not_the_person(self):
        """The first find is the person, who lies beside a bush. The last one is too weak."""
        lines = [
            {"finds": {"A": [[9, 0.4, 1, 2, "bush"], [8, 20, 1, 2, "bush"], [7, 9, 1, 1, ""]]}},
            {"finds": {"A": [[8, 12, 1, 2, "bush"], [3, 14, 0, 0, "log"]]}},
        ]
        self.assertEqual(false_alarms_by_kind(lines, "A", threshold=5, within=3), {"bush": 2, "": 1})


if __name__ == "__main__":
    unittest.main()
