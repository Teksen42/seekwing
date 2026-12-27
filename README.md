# Seekwing (working name)

The goal is a simulated drone that searches a forest for a missing person with an ordinary colour
camera, reports the position and lands again.

**What works today is the calculation, not the drone.** Nothing flies yet. The code in `vision/` can:

- turn a pixel into a place on the ground and back, also when the drone leans (`geometry.py`)
- plan parallel search tracks and say how much of a field the camera sees (`tracks.py`)
- find colours that differ from the forest floor, in three ways (`finding.py`): in each picture alone
  (A), added up over many pictures (B), or in all the pictures combined into one (C)
- slide the pictures into place after each other when the drone was wrong about its position
  (`lining_up.py`); so far this helps at 300 trees per hectare and not at 600
- compare the three at the same rate of false alarms (`compare.py`, `scoring.py`, `table.py`)
- draw a simple forest from a seed to try them on (`simple_forest.py`)

![One picture, 14 pictures combined, and the same place without trees](docs/billeder/ideen.png)

*A drawn forest: seed 31, 300 trees per hectare. Left: one picture, where a third of the person is
visible. Middle: 14 pictures of the same place combined. Right: the same place without trees.*

The forest is our own simplified drawing. It is not a photograph and does not come from a drone
simulator. It has no branches, bushes, wind or lens errors, so its numbers do not say how well the
methods work in a real forest. In this drawing, looking in the combined picture (C) was never
measurably better than adding up the finds (B), which is not what we expected. The numbers, how they
were made and what they do not show are in `docs/resultater/regnedelen.md` (Danish).

## Run it

Python 3.12 or newer with NumPy and Pillow:

```
python3 -m unittest discover vision
python3 vision/tracks.py
python3 vision/figures.py idea --seed 31 --density 300 docs/billeder/ideen.png
```

On Windows, write `py -3` instead of `python3`.

## Documents (Danish)

- `PLAN.md`: the phases, `PROGRESS.md`: how far it is, `DECISIONS.md`: what was chosen and why
- `docs/forklaring/`: short explanations with worked examples
- `docs/forsoeg.md`: what did not work
- `docs/research/`: sources, formulas and licences
