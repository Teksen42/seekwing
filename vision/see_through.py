"""One picture of a place without the leaves above it, from all the pictures of the second look.

    python3 vision/see_through.py <run folder>                          a picture of each find, in <run folder>/clear
    python3 vision/see_through.py <run folder> --beside pictures.jpg    the first person, beside what it is made of

The drone flies around a find, so a leaf is in a new place on the ground in each picture, but the ground is where
it was. So for each point on the ground, the colour that most pictures agree about is the ground, and the rest is
leaves. The mean of the pictures is method C, and there the leaves are left as a green fog.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from finder import Poses
from finding import Grid
from geometry import place_to_pixel
from measure import read_lines
from second_look import CAMERA, looked_from

AROUND = 2.0  # metres to each side of the find
CELL = 0.0125  # metres in a pixel. From 25 m the camera has 0.018, and in many pictures there is a little more to see.
ABOVE = 0.15  # metres. The top of somebody who lies down is that high, and it is what should be sharp.
SAME = 8.0  # two pictures agree about a point if their colours there are this near each other
NEAR = (
    9  # pixels in half size. They have to agree about a square of this size, because one leaf can look like the next.
)
FIRM = 4  # the higher, the less those who are nearly outvoted count
LIGHTER = 1.7  # the forest floor lies in the shade, and in the film and the documents it is shown this much lighter


def laid_out(folder, pictures, north, east):
    """Each picture as seen from straight above the place, with north up. pictures is (file, pose), and one that does not
    show all of it is left out."""
    grid = Grid((north - AROUND, north + AROUND), (east - AROUND, east + AROUND), CELL)
    places, laid = grid.places(), []
    for file, pose in pictures:
        u, v = place_to_pixel(CAMERA, pose, *places, ABOVE)
        if u.min() >= 0 and v.min() >= 0 and u.max() < CAMERA.width and v.max() < CAMERA.height:
            photo = np.asarray(Image.open(folder / file).convert("RGB"))
            laid.append(photo[v.astype(int), u.astype(int)][::-1])
    return np.array(laid)


def votes(laid):
    """For each point in each picture: how many of the others show the same there. In half size."""
    small = [
        cv2.resize(picture, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA).astype(np.float32) for picture in laid
    ]
    total = np.ones((len(small), *small[0].shape[:2]), np.float32)  # everyone agrees with themselves
    for i, one in enumerate(small):
        for j in range(i):
            apart = cv2.blur(((one - small[j]) ** 2).sum(axis=2), (NEAR, NEAR))
            agree = np.exp(-apart / (2 * SAME**2))
            total[i] += agree
            total[j] += agree
    return total


def blend(laid, total):
    """The colour that most of the pictures agree about at each point."""
    share = (total / total.max(axis=0)) ** FIRM
    height, width = laid[0].shape[:2]
    colours, weights = np.zeros((height, width, 3)), np.zeros((height, width, 1))
    for picture, weight in zip(laid, share):
        weight = cv2.resize(weight, (width, height))[..., None]
        colours += weight * picture
        weights += weight
    return colours / weights


def without_leaves(laid):
    return blend(laid, votes(laid))


def of_a_find(folder, poses, frames, north, east):
    """The pictures from the second look that show this place, laid out."""
    seen = [(frame["file"], poses.at(frame["time"])) for frame in frames]
    height = looked_from(folder, north, east)
    return laid_out(
        folder,
        [(file, pose) for file, pose in seen if abs(pose.altitude - height) <= 2 and (folder / file).exists()],
        north,
        east,
    )


def lighter(picture, times=LIGHTER):
    """All of it by the same amount, so that nothing stands out that did not before."""
    return Image.fromarray(np.clip(np.asarray(picture, float) * times, 0, 255).astype(np.uint8))


def beside(laid, side=300, gap=8, above=30):
    """Three of the pictures, their mean and the one without leaves."""
    from figures import INK, PAPER, font

    one, two, three = (i * len(laid) // 3 for i in range(3))
    shown = [(f"Picture {i + 1} of {len(laid)}", laid[i]) for i in (one, two, three)]
    shown += [(f"The mean of all {len(laid)}", laid.mean(axis=0)), ("What most of them agree on", without_leaves(laid))]
    sheet = Image.new("RGB", (len(shown) * (side + gap) - gap, side + above), PAPER)
    pen = ImageDraw.Draw(sheet)
    for i, (words, picture) in enumerate(shown):
        pen.text((i * (side + gap), 4), words, INK, font(17))
        sheet.paste(lighter(picture).resize((side, side), Image.LANCZOS), (i * (side + gap), above))
    return sheet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--beside", type=Path)
    arguments = parser.parse_args()
    folder = arguments.folder
    poses = Poses()
    for line in read_lines(folder / "flight.jsonl"):
        if "q" in line:
            poses.add(line)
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
