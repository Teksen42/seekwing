"""Trains a small detector, RF-DETR Nano, on pictures with a box around each person.

    cd ~/drone-data/model
    ~/drone-build/venv-model/bin/python ~/drone/vision/train_model.py trained simulated real

The first folder is where it ends. The others hold pictures from model_pictures.py and sard.py.

It has already learned to see from millions of ordinary photographs (COCO), and only the last part of
the way is new. The model and its code are Apache-2.0: https://github.com/roboflow/rf-detr
"""

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("RF_HOME", str(Path.home() / "drone-data/model/downloaded"))

from model_pictures import TILE, as_coco


def together(sources, out):
    """All the pictures in one folder, as links, because the training reads one folder."""
    for part in ("train", "valid"):
        (out / part).mkdir(parents=True)
        images, people = [], []
        for source in sources:
            about = json.loads((source / part / "_annotations.coco.json").read_text())
            first_image, first_person = len(images), len(people)
            for image in about["images"]:
                (out / part / image["file_name"]).symlink_to((source / part / image["file_name"]).resolve())
            images += [image | {"id": image["id"] + first_image} for image in about["images"]]
            people += [
                one | {"id": one["id"] + first_person, "image_id": one["image_id"] + first_image}
                for one in about["annotations"]
            ]
        (out / part / "_annotations.coco.json").write_text(
            json.dumps(as_coco([]) | {"images": images, "annotations": people})
        )


def train(pictures, out):
    from rfdetr import RFDETRNano  # after RF_HOME is set. The test of this file does not have it.

    RFDETRNano(resolution=TILE).train(
        dataset_dir=pictures,
        output_dir=out,
        seed=1,
        # 16 pictures for each step, four at a time because the card has 8 GB.
        batch_size=4,
        grad_accum_steps=4,
        num_workers=2,
        lr=1e-4,
        epochs=12,
        early_stopping=True,
        early_stopping_patience=4,
        # A person is always about the same size from 40 m, so the pictures are not made larger or smaller.
        multi_scale=False,
        scale_jitter=False,
        augmentation_backend="torchvision",
        run_test=False,
        tensorboard=False,
        wandb=False,
    )


def main(out, *sources):
    with tempfile.TemporaryDirectory() as folder:
        together([Path(source) for source in sources], Path(folder) / "all")
        train(str(Path(folder) / "all"), out)


if __name__ == "__main__":
    main(*sys.argv[1:])
