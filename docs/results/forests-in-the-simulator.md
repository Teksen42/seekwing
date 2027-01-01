# A, B and C in the simulator

Looking in each picture alone (A) found the most: 41 % of the people on average at 300 and 400 trees per hectare. Adding up the finds from each picture (B) found 34 %, and laying the pictures on top of each other first (C) found 26 %. The lead of A over B is uncertain, C came last at every density, and the clothes matter more than the method.

All three use RX here, a calculation that finds colours that are rare in the picture. With [a detector trained on simulated forests](trained-model.md#a-b-and-c-with-the-first-detectors) they find far more, and there A and B are equally good.

Measured on 2026-12-27 in the simulator Gazebo. No drone flies: the camera is moved along a line at a height of 40 m, with one picture for each metre. [The rules](../research/04-measurement.md), and what counts as the answer ([log 55](../decision-log.md)), were written down beforehand. [Comparing A, B and C in the simulator](../code/08-what-finds-most.md) explains the code.

## The answer in more detail

- **The drone uses A.** The rule from before the measurement looks at the 100 new forests alone, and takes the method that finds most if its difference from B is certain. A is 7 percentage points ahead of B (1 to 14).
- **The lead over B is uncertain.** On the 200 practice forests the difference is 1 point, and over all 300 forests it is 2 (−2 to +7). With exactly the same number of false alarms in the new forests it is 5 (−1 to +14). These numbers come from `table.py` with the same file in both places: the practice forests, all 300, and the new ones.
- **C is last** at all six densities, in the practice forests as well as in the new ones.
- **A wins on those who are almost hidden.** If less than a quarter is visible on average, A finds 33 %, B 9 % and C none. If the person is not hidden, the three are equally good.
- **The clothes decide the most.** A blue, red or yellow jacket is found in almost all forests with A. Black, brown and green are almost never found by any of the methods.

## When the forest gets denser

![Share found at 0 to 600 trees per hectare](../pictures/forest-density.png)

| Trees per hectare | Hidden from the camera | A | B | C | False alarms per hectare (A / B / C) |
|---|---|---|---|---|---|
| 0 | 0 % | 57 % (47-66) | 57 % (47-66) | 50 % (40-60) | 1.9 / 1.9 / 1.2 |
| 100 | 21 % | 51 % (41-61) | 44 % (35-54) | 38 % (29-48) | 1.2 / 1.4 / 0.9 |
| 200 | 33 % | 43 % (34-53) | 39 % (30-49) | 34 % (25-44) | 0.9 / 1.1 / 1.6 |
| 300 | 45 % | 43 % (34-53) | 35 % (26-45) | 29 % (21-39) | 1.6 / 1.1 / 1.2 |
| 400 | 54 % | 39 % (30-49) | 33 % (25-43) | 23 % (16-32) | 1.5 / 1.4 / 1.5 |
| 600 | 67 % | 35 % (26-45) | 25 % (18-34) | 15 % (9-23) | 2.0 / 1.9 / 1.1 |

There are 100 forests in each row, measured once. They are made from seeds 1000-1099: a seed is the number that a forest is made from. The 95 % interval, which shows the uncertainty, is in brackets.

Each method has a limit, which is how strong a find must be to count. It was set on 200 other forests (seeds 0-199) at the same density, so that it gave at most one false alarm per hectare there. In the new forests it became 0.9 to 2.0, because 100 forests are only 7.4 hectares.

Only 57 % are found with no trees at all. That is because of the clothes, see below.

## The difference in the same forests

In percentage points, with a 95 % interval. The limits are fixed here, so the intervals are slightly too narrow.

| Trees per hectare | B minus A | C minus A | C minus B |
|---|---|---|---|
| 0 | 0 (−4 to +4) | −7 (−12 to −2) | −7 (−12 to −2) |
| 100 | −7 (−13 to −2) | −13 (−20 to −7) | −6 (−11 to −2) |
| 200 | −4 (−10 to +2) | −9 (−16 to −2) | −5 (−9 to −1) |
| 300 | −8 (−15 to −1) | −14 (−22 to −6) | −6 (−11 to −2) |
| 400 | −6 (−12 to 0) | −16 (−24 to −8) | −10 (−16 to −5) |
| 600 | −10 (−16 to −5) | −20 (−28 to −13) | −10 (−16 to −5) |

The main question is the mean of 300 and 400 trees. There the forests are drawn at random many times, with new limits in each draw, to see how uncertain the answer is:

| B minus A | C minus A | C minus B |
|---|---|---|
| −7 (−14 to −1) | −15 (−23 to −7) | −8 (−13 to −3) |

## What the false alarms are

The false alarms are bushes and stones that I put in the forest myself. In dense forest they are mostly bushes, and without trees they are mostly white stones. Counted for each method at each density there are 188, and not one of them lies in a place where there is nothing.

The crowns gave none. In the earlier measurement in [a drawn forest](drawn-forests.md), they were what could make A fail: a few pale leaves in the crowns made A fall from 48 to 10-22 %. Gazebo's two tree models have nothing that stands out in that way. **So the answer holds for a forest where the crowns are uniform.** In a real forest the sun can be reflected by the leaves, and on [real photographs](real-photographs.md) B found the most.

The bushes are smooth balls in one colour. Without the finds that lie on a bush, the order is the same, and A's lead over B grows to 9 percentage points (3 to 15). Then all the false alarms are stones.

## When A is best

All forests with trees, divided by how much of the person the pictures show on average:

| The person is visible | Forests | A | B | C |
|---|---|---|---|---|
| 0-25 % | 117 | 33 % | 9 % | 0 % |
| 25-50 % | 118 | 40 % | 31 % | 13 % |
| 50-75 % | 78 | 49 % | 45 % | 41 % |
| 75-100 % | 187 | 47 % | 51 % | 49 % |

If the person is hidden most of the time, there may be one picture where a piece of the jacket can be seen. That is enough for A. B spreads that score over all the pictures, and C mixes the colour with leaves before the search is made. The same person is in five densities, so it is 100 people and not 500.

## The clothes

| Jacket | People | Forests | A | B | C |
|---|---|---|---|---|---|
| red | 7 | 35 | 100 % | 97 % | 63 % |
| yellow | 11 | 55 | 98 % | 69 % | 60 % |
| blue | 18 | 90 | 92 % | 76 % | 60 % |
| white | 9 | 45 | 62 % | 47 % | 40 % |
| grey | 9 | 45 | 16 % | 13 % | 11 % |
| green | 20 | 100 | 2 % | 5 % | 3 % |
| brown | 12 | 60 | 2 % | 2 % | 2 % |
| black | 14 | 70 | 1 % | 4 % | 4 % |

RX asks whether a colour is rare in the picture. Green, brown and black are the most common colours in a forest, also when the person lies completely in the open.

## Calculated again

The numbers were calculated again from the raw results with separate code, written without knowing the answer. They came out the same. The check also showed that the lead is uncertain, as described above, and this:

- The 300 forests were divided at random into 200 for practice and 100 for measuring, 300 times. The rule chose B 277 times, A 23 times and C never. The new forests were denser around the person than the practice forests (45 % hidden against 36 % at 300 trees), and that is where A is best. It looks like a coincidence, because the code is the same.
- 12 people were found by A and not by B, and 3 the other way round. If the one of the 12 who counts most for A is left out, the interval just reaches zero.
- 300 and 400 trees are not two separate tests. They are the same people and the same trees, only with more trees added.
- Without false alarms on any of the things that I put in the forest, A's lead disappears completely. So the order is about how RX handles smooth things in one colour.

## The same order as in the drawn forest

The drawn forest and Gazebo's forest are made in different ways and have no people in common. Even so, the methods come in the same order:

| Mean at 300 and 400 trees | A | B | C | B minus A |
|---|---|---|---|---|
| Drawn forest | 46 % | 35 % | 32 % | −11 (−18 to −3) |
| Gazebo | 41 % | 34 % | 26 % | −7 (−14 to −1) |

There too, the lead shrinks when all of them get exactly the same number of false alarms (−3, from −13 to +3). `python3 -m vision.experiments.table docs/results/tuning.jsonl docs/results/final.jsonl` and the same with `final.jsonl` twice.

## Check: no person

100 forests without any person (seeds 400-499), with the same limits. If something in the forest revealed the person, for example a little free space around them every time, there would be fewer alarms here.

| Trees | False alarms per hectare A / B / C, with a person | Without |
|---|---|---|
| 300 | 1.6 / 1.1 / 1.2 | 1.4 / 2.0 / 1.5 |
| 400 | 1.5 / 1.4 / 1.5 | 1.2 / 1.5 / 1.1 |

The level is the same. One false alarm more or less moves the number by 0.14. `python3 -m vision.experiments.table docs/results/forest-tuning.jsonl docs/results/forest-nobody.jsonl`

## What the numbers do not say

- The forest is simulated: flat ground, one sun, two tree models, stones and bushes in one colour, and a doll that lies still.
- Only five different pictures of the forest floor are used again and again, so the forests are not completely independent.
- The camera is exactly where it is believed to be. What happens when the drone is wrong was measured on [whole flights](earlier-flights.md#if-the-drone-is-more-wrong-about-its-position).
- A limit of at most one false alarm per hectare is my choice.

## Run it again

```
scripts/compare --densities 0,100,200,300,400,600 --seeds 0-199 --out docs/results/forest-tuning.jsonl
scripts/compare --densities 0,100,200,300,400,600 --seeds 1000-1099 --out docs/results/forest-final.jsonl
scripts/compare --densities 300,400 --seeds 400-499 --no-person --out docs/results/forest-nobody.jsonl
python3 -m vision.experiments.table docs/results/forest-tuning.jsonl docs/results/forest-final.jsonl
python3 -m vision.experiments.table docs/results/forest-tuning.jsonl docs/results/forest-final.jsonl --leave-out bush
python3 -m vision.film.figures density docs/results/forest-tuning.jsonl docs/results/forest-final.jsonl docs/pictures/forest-density.png
```

They were run in parts and put together afterwards. Each line in the files is one forest at one density, with the five strongest places for each method: the score, the distance to the person, north, east and what lies there.
