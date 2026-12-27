"""Trains a small detector, RF-DETR Nano, on pictures with a box around each person.

    ~/drone-build/venv-model/bin/python vision/train_model.py ~/drone-data/model/simulated ~/drone-data/model/trained

It has already learned to see from millions of ordinary photographs (COCO), and only the last part of
the way is new. The model and its code are Apache-2.0: https://github.com/roboflow/rf-detr
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("RF_HOME", str(Path.home() / "drone-data/model/downloaded"))

from rfdetr import RFDETRNano

from model_pictures import TILE


def main(pictures, out):
    RFDETRNano(resolution=TILE).train(
        dataset_dir=pictures, output_dir=out, seed=1,
        # 16 pictures for each step, four at a time because the card has 8 GB.
        batch_size=4, grad_accum_steps=4, num_workers=2, lr=1e-4,
        epochs=30, early_stopping=True, early_stopping_patience=6,
        # A person is always about the same size from 40 m, so the pictures are not made larger or smaller.
        multi_scale=False, scale_jitter=False, augmentation_backend="torchvision",
        run_test=False, tensorboard=False, wandb=False)


if __name__ == "__main__":
    main(*sys.argv[1:])
