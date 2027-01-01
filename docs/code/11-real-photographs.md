# Real photographs

The methods A, B and C, tried on 20 sets of photographs from a real forest. A looks in each picture alone, B adds up the finds from all the pictures, and C lays the pictures on top of each other first (`02-three-ways-to-search.md`). The numbers are in `docs/results/real-photographs.md`.

| Function | What it does |
|---|---|
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `fit` | finds how a picture must be moved to fit on the combined one |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `score_maps` | A, B and C, with a shift for each picture instead of a position |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `lamp_moves` | the check: the lamp must land in the same place in all ten |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `pixels_per_metre` | the scale |
| [`real_pictures.py`](../../vision/experiments/real_pictures.py) `judge` `found_at` | finds and false alarms, compared with the list of people |

![One picture and ten pictures of the same real forest](../pictures/real-forest.png)

*Set 8, made a little lighter. The photographs from Zenodo must be in `~/drone-data/aos/sets/data`. The rings are two people in blue, and the white thing is a lamp. The lower one is in too few of the pictures and does not count in the measurement. Photographs: Nathan, Kurmi, Schedl and Bimber, [zenodo.org/records/5680949](https://zenodo.org/records/5680949), [CC BY 3.0 AT](https://creativecommons.org/licenses/by/3.0/at/). I made the picture on the right from their ten. `python3 -m vision.experiments.real_pictures --show SET8 docs/pictures/real-forest.png`*

## Why

The rest of the comparison is simulated. The trees in the simulator have clean colours and two kinds of leaves. If a method wins only in a forest I made myself, I have measured my own imagination. So the methods are also tried on pictures that others have taken over a real forest.

## The cameras have no address

The calculation from pixel to ground has to know where the camera was, and the photographs do not say. But the authors included a picture where they had put the ten together themselves. The single pictures can be moved around until they fit on it.

To find the right shift among a million possible ones, the picture is laid on top of the combined one, and the pixels that lie on each other are multiplied, pair by pair. If the patterns fit, the sum is large. A small example with five pixels:

```
   combined: 0  0  9  1  0
   picture:  9  1  0  0  0      no shift:        0·9 + 0·1 + 9·0 + 1·0 = 0
                9  1  0  0  0   shift 1:         0·9 + 9·1 + 1·0       = 9
                   9  1  0  0   shift 2:         9·9 + 1·1             = 82   <- here
```

This is called **correlation**. A Fourier transform (a way of calculating with whole patterns at once) works out all the shifts in one go. Afterwards OpenCV, a library for working with pictures, corrects the last small turns. For camera 0 in set 1 the answer was 249 pixels to the left and 382 up.

A lamp on the ground shows whether this can be trusted. The lamp does not move, so if the pictures were laid correctly, it must land in the same place in all ten. It lands 0.12 m from the middle (median).

The same calculation also gives the scale. The cameras are 1 m apart. If the ground moves 60 pixels from one picture to the next, there are 60 pixels to a metre.

## What happened

Without false alarms, A finds 17, B 22 and C 20 of 35 people. B is best, also when more false alarms are allowed.

The light matters a lot. Ten of the sets are dark, and ten are bright. In the dark ones there is a yellow treetop that gets a high number in A. To avoid it, A's limit has to be set high, and then A misses people in the bright ones. If each kind of light gets its own limit, A and B are almost equally good. **So a part of B's advantage is that the same limit works in both places.** The treetop only looks strange from some angles, and in an average that counts for less. A with two limits would require the drone to know what the light is like, and the light can change in the middle of a flight.

C's mistake is mostly a tree trunk. It lies on the ground and is sharp in all the pictures. Adding pictures together removes what is there by chance, but not what stands out in every one of them.

In the drawn forest the order was another one: there A was best as long as the treetops were green, and only with pale leaves did it fall behind B. So the real forest is like the drawn one with pale leaves.

## Two mistakes in the right answers

At first A found only 8 people without false alarms, and C found 24. That looked like a big win for C. But A's false alarms turned out to be real people who were not on the list. The list had been made by looking in the *combined* picture, which is the way C looks. People who can only be seen in one or two of the pictures were missing, and those are the ones that A finds.

I corrected the list and thought that it was now in order. A second check found the same mistake the other way round: C's strongest false alarm was also a person, who had been sorted out because they were in too few pictures. **A false alarm is only false when somebody has looked at it.**
