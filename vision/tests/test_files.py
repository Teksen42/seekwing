import tempfile
import unittest
from pathlib import Path
from unittest import mock

from vision.files import Lines, write_at_once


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


class WriteAtOnce(unittest.TestCase):
    def test_the_file_is_never_half_written(self):
        """The reader sees the old text until all of the new is on the disk."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "result.json"
            write_at_once(path, "old")
            with mock.patch.object(Path, "rename", side_effect=InterruptedError), self.assertRaises(InterruptedError):
                write_at_once(path, "new")
            self.assertEqual(path.read_text(), "old")
            write_at_once(path, "new")
            self.assertEqual(path.read_text(), "new")
            self.assertEqual([one.name for one in Path(folder).iterdir()], ["result.json"])


if __name__ == "__main__":
    unittest.main()
