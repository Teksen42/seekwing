import json
import tempfile
import unittest
from pathlib import Path

from vision.training.model_pictures import as_coco
from vision.training.train_model import together


class Together(unittest.TestCase):
    def test_every_box_still_belongs_to_its_picture(self):
        sources = {
            "one": [("a.jpg", "person", [(1, 1, 10, 10)]), ("b.jpg", "person", [])],
            "two": [("c.jpg", "bag", []), ("d.jpg", "bag", [(2, 2, 20, 20), (3, 3, 30, 30)])],
        }
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for source, pictures in sources.items():
                for part in ("train", "valid"):
                    (folder / source / part).mkdir(parents=True)
                    for name, *_ in pictures:
                        (folder / source / part / name).write_text(name)
                    (folder / source / part / "_annotations.coco.json").write_text(json.dumps(as_coco(pictures)))
            together([folder / source for source in sources], folder / "all")
            got = json.loads((folder / "all/train/_annotations.coco.json").read_text())
            names = {image["id"]: image["file_name"] for image in got["images"]}
            self.assertEqual(sorted(names.values()), ["a.jpg", "b.jpg", "c.jpg", "d.jpg"])
            self.assertEqual(
                [(names[one["image_id"]], one["bbox"][2]) for one in got["annotations"]],
                [("a.jpg", 10), ("d.jpg", 20), ("d.jpg", 30)],
            )
            self.assertEqual(len({one["id"] for one in got["annotations"]}), 3)
            self.assertEqual([one["category_id"] for one in got["annotations"]], [1, 2, 2])
            self.assertEqual([kind["name"] for kind in got["categories"]], ["person", "bag"])
            self.assertEqual((folder / "all/valid/d.jpg").read_text(), "d.jpg")

    def test_pictures_from_before_there_were_bags_can_still_be_used(self):
        """Their file has only one kind."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for part in ("train", "valid"):
                (folder / "old" / part).mkdir(parents=True)
                (folder / "old" / part / "_annotations.coco.json").write_text(
                    json.dumps(as_coco([]) | {"categories": [{"id": 1, "name": "person"}]})
                )
            together([folder / "old"], folder / "all")
            self.assertEqual(
                json.loads((folder / "all/train/_annotations.coco.json").read_text())["categories"],
                as_coco([])["categories"],
            )


if __name__ == "__main__":
    unittest.main()
