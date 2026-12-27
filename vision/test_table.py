import unittest

from table import without


class Without(unittest.TestCase):
    def test_only_that_kind_goes_away(self):
        lines = [{"seed": 1, "finds": {"A": [[9, 20, 1, 2, "bush"], [5, 0.3, 1, 1, ""]], "B": [[4, 8, 0, 0, "log"]]}}]
        self.assertEqual(without("bush", lines), [{"seed": 1, "finds": {"A": [[5, 0.3, 1, 1, ""]], "B": [[4, 8, 0, 0, "log"]]}}])


if __name__ == "__main__":
    unittest.main()
