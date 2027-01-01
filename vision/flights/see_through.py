"""Makes a picture of a place without the leaves above it, from all the pictures of the second look.

    python3 -m vision.flights.see_through <run folder>                          a picture of each find, in <run folder>/clear
    python3 -m vision.flights.see_through <run folder> --beside pictures.jpg    the first person, beside some of the originals

The drone flies around a find, so a leaf covers a different place on the ground in each picture, while the ground itself
stays in place. For each point, the colour that most pictures agree on is therefore the ground, and the rest is leaves.
The plain mean of the pictures is method C, in which the leaves remain as a green haze.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from vision.drone.finder import Poses
from vision.drone.finding import Grid
from vision.drone.geometry import Pose, place_to_pixel
from vision.flights.measure import read_lines
from vision.drone.poses import Frame
from vision.drone.second_look import CAMERA, looked_from

AROUND = 2.0  # metres to each side of the find
CELL = 0.0125  # metres per pixel. The camera has 0.018 from 25 m, but many pictures together show a little more detail.
ABOVE = 0.15  # metres. A person lying down is about this high, so the pictures are aligned at this height.
SAME = 8.0  # the largest difference in colour at a point between two pictures that agree about it
NEAR = 9  # pixels in half size. The agreement is over a square of this size, because one leaf can look like another.
FIRM = 4  # the exponent on the votes. A higher value gives the majority more weight.
LIGHTER = 1.7  # the brightness factor in the film, because the forest floor lies in the shade
IN_PRINT = 2.2  # the same in the documents, where the pictures are small and stand still


def laid_out(folder: Path, pictures: list[tuple[str, Pose]], north: float, east: float) -> np.ndarray:
    """Each picture as seen from directly above the place, with north up. pictures is (file, pose) for each. A picture
    that does not show the whole place is left out."""
    grid = Grid((north - AROUND, north + AROUND), (east - AROUND, east + AROUND), CELL)
    places, laid = grid.places(), []
    for file, pose in pictures:
        u, v = place_to_pixel(CAMERA, pose, *places, ABOVE)
        if u.min() >= 0 and v.min() >= 0 and u.max() < CAMERA.width and v.max() < CAMERA.height:
            photo = np.asarray(Image.open(folder / file).convert("RGB"))
            # The middle of the first pixel is 0.5 to the camera and 0 to OpenCV.
            across, down = (u - 0.5).astype(np.float32), (v - 0.5).astype(np.float32)
            laid.append(cv2.remap(photo, across, down, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[::-1])
    return np.array(laid)


def votes(laid: np.ndarray) -> np.ndarray:
    """For each point in each picture: how many pictures agree with it. In half size."""
    small = [
        cv2.resize(picture, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA).astype(np.float32) for picture in laid
    ]
    total = np.ones((len(small), *small[0].shape[:2]), np.float32)  # starts at 1: each picture agrees with itself
    for i, one in enumerate(small):
        for j in range(i):
            apart = cv2.blur(((one - small[j]) ** 2).sum(axis=2), (NEAR, NEAR))
            agree = np.exp(-apart / (2 * SAME**2))
            total[i] += agree
            total[j] += agree
    return total


def blend(laid: np.ndarray, total: np.ndarray) -> np.ndarray:
    """The colour that most of the pictures agree on at each point."""
    share = (total / total.max(axis=0)) ** FIRM
    height, width = laid[0].shape[:2]
    colours, weights = np.zeros((height, width, 3)), np.zeros((height, width, 1))
    for picture, weight in zip(laid, share):
        weight = cv2.resize(weight, (width, height))[..., None]
        colours += weight * picture
        weights += weight
    return colours / weights


def without_leaves(laid: np.ndarray) -> np.ndarray:
    return blend(laid, votes(laid))


def of_a_find(folder: Path, poses: Poses, frames: list[Frame], north: float, east: float) -> np.ndarray:
    """The pictures from the second look that show this place, as laid_out gives them."""
    seen = [(frame["file"], poses.at(frame["time"])) for frame in frames]
    height = looked_from(folder, north, east)
    return laid_out(
        folder,
        [(file, pose) for file, pose in seen if abs(pose.altitude - height) <= 2 and (folder / file).exists()],
        north,
        east,
    )


def lighter(picture: Image.Image | np.ndarray, times: float = LIGHTER) -> Image.Image:
    """Brightens the whole picture by the same factor, so that nothing stands out more than before."""
    return Image.fromarray(np.clip(np.asarray(picture, float) * times, 0, 255).astype(np.uint8))


def beside(laid: np.ndarray, side: int = 480, gap: int = 12, above: int = 48) -> Image.Image:
    """Three of the pictures, their mean and the one without leaves, side by side."""
    from vision.film.figures import INK, PAPER, font

    one, two, three = (i * len(laid) // 3 for i in range(3))
    shown = [(f"Picture {i + 1} of {len(laid)}", laid[i]) for i in (one, two, three)]
    shown += [(f"The mean of all {len(laid)}", laid.mean(axis=0)), ("What most of them agree on", without_leaves(laid))]
    sheet = Image.new("RGB", (len(shown) * (side + gap) - gap, side + above), INK)
    pen = ImageDraw.Draw(sheet)
    for i, (words, picture) in enumerate(shown):
        pen.text((i * (side + gap) + 8, 8), words, PAPER, font(26))
        sheet.paste(lighter(picture, IN_PRINT).resize((side, side), Image.LANCZOS), (i * (side + gap), above))
    return sheet


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--beside", type=Path)
    arguments = parser.parse_args()
    folder = arguments.folder
    poses = Poses.of_flight(folder)
    answers, frames = read_lines(folder / "answers.jsonl"), read_lines(folder / "frames.jsonl")
    if arguments.beside:
        person = next(answer for answer in answers if answer["person"])
        beside(of_a_find(folder, poses, frames, person["north"], person["east"])).save(arguments.beside, quality=90)
        return
    (folder / "clear").mkdir(exist_ok=True)
    for answer in answers:
        laid = of_a_find(folder, poses, frames, answer["north"], answer["east"])
        if len(laid):
            path = folder / "clear" / f"{answer['find']}.jpg"
            Image.fromarray(np.clip(without_leaves(laid), 0, 255).astype(np.uint8)).save(path, quality=92)
            print(
                json.dumps(
                    {"find": answer["find"], "person": answer["person"], "pictures": len(laid), "file": str(path)}
                )
            )


if __name__ == "__main__":
    main()
