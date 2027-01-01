# Real photographs

The methods A, B and C, tried on 20 sets of photographs from a real forest. A looks in each picture alone, B adds up the finds from all the pictures, and C lays the pictures on top of each other first ([how they work](02-three-ways-to-search.md)). On these photographs B found the most people, and a part of its lead is that one limit works in both dark and bright pictures. The numbers are in [A, B and C on real photographs](../results/real-photographs.md).

| Function | What it does |
|---|---|
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `fit` | finds how a picture must be moved to fit on the combined one |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `score_maps` | A, B and C, with a shift for each picture instead of a position |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `lamp_moves` | the check: the lamp must land in the same place in all ten |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `pixels_per_metre` | the scale |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `judge` `found_at` | finds and false alarms, compared with the list of people |

![One picture and ten pictures of the same real forest](../pictures/real-forest.png)

*Set 8, made a little lighter. The photographs from Zenodo must be in `~/drone-data/aos/sets/data`. The rings are two people in blue, and the white thing is a lamp. The lower one is in too few of the pictures and does not count in the measurement. Photographs: Nathan, Kurmi, Schedl and Bimber, [zenodo.org/records/5680949](https://zenodo.org/records/5680949), [CC BY 3.0 AT](https://creativecommons.org/licenses/by/3.0/at/). I made the picture on the right from their ten. `python3 -m vision.experiments.real_pictures --show SET8 docs/pictures/real-forest.png`*

## Why real photographs

The rest of the comparison is simulated. The trees in the simulator have clean colours and two kinds of leaves, and the order of the methods may depend on that. So the methods are also tried on pictures that others have taken over a real forest.

## Finding where the cameras were

The calculation from pixel to ground has to know where the camera was, and the photographs do not say. But the authors included a picture where they had put the ten together themselves. The single pictures can be moved around until they fit on it.

To find the right shift among a million possible ones, the picture is laid on top of the combined one, and the pixels that lie on each other are multiplied, pair by pair. If the patterns fit, the sum is large. A small example with five pixels:

```
   combined: 0  0  9  1  0
   picture:  9  1  0  0  0      no shift:        0·9 + 0·1 + 9·0 + 1·0 = 0
                9  1  0  0  0   shift 1:         0·9 + 9·1 + 1·0       = 9
                   9  1  0  0   shift 2:         9·9 + 1·1             = 82   <- here
```

This is called **correlation**. A Fourier transform (a way of calculating with whole patterns at once) works out all the shifts in one go. Afterwards OpenCV, a library for working with pictures, corrects the last small turns. For camera 0 in set 1 the answer was 249 pixels to the left and 382 up.

A lamp on the ground is the check. The lamp does not move, so if the pictures were laid correctly, it must land in the same place in all ten. It lands 0.12 m from the middle (median).

The same calculation also gives the scale. The cameras are 1 m apart. If the ground moves 60 pixels from one picture to the next, there are 60 pixels to a metre.

## People who were missing from the list

The right answers are a list of people that I marked by hand. In the first version, A found only 8 people without false alarms, and C found 24. But A's false alarms turned out to be real people who were not on the list. I had made the list by looking in the *combined* picture, which is the way C looks. People who can only be seen in one or two of the pictures were missing, and those are the ones that A finds.

I then searched every single picture and corrected the list. A second check found the same mistake the other way round: C's strongest false alarm was also a person, who had been left out because they were in too few pictures.
