"""Fine-tunes a small detector, RF-DETR Nano, on pictures with a box around each person.

    cd ~/drone-data/model
    PYTHONPATH=~/drone ~/drone-build/venv-model/bin/python -m vision.training.train_model trained simulated real

The first folder gets the trained model. The others have pictures from model_pictures.py and sard.py.

The training starts from the published model, which was trained on ordinary photographs (COCO). The model and its code
are Apache-2.0: https://github.com/roboflow/rf-detr
"""

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

os.environ.setdefault("RF_HOME", str(Path.home() / "drone-data/model/downloaded"))

from vision.drone.detector import TILE
from vision.training.model_pictures import as_coco


def together(sources: list[Path], out: Path) -> None:
    """Links all the pictures into one folder, because the training reads only one."""
    for part in ("train", "valid"):
        (out / part).mkdir(parents=True)
        images: list[dict[str, Any]]
        people: list[dict[str, Any]]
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


def train(pictures: str, out: str) -> None:
    # Imported here because RF_HOME must be set first, and because the tests run without this package.
    from rfdetr import RFDETRNano

    RFDETRNano(resolution=TILE).train(
        dataset_dir=pictures,
        output_dir=out,
        seed=1,
        # 16 pictures per step, four at a time, because the graphics card has 8 GB.
        batch_size=4,
        grad_accum_steps=4,
        num_workers=2,
        lr=1e-4,
        epochs=12,
        early_stopping=True,
        early_stopping_patience=4,
        # From a given height a person always has about the same size, so the pictures are not scaled.
        multi_scale=False,
        scale_jitter=False,
        augmentation_backend="torchvision",
        run_test=False,
        tensorboard=False,
        wandb=False,
    )


def main(out: str, *sources: str) -> None:
    with tempfile.TemporaryDirectory() as folder:
        together([Path(source) for source in sources], Path(folder) / "all")
        train(str(Path(folder) / "all"), out)


if __name__ == "__main__":
    main(*sys.argv[1:])
