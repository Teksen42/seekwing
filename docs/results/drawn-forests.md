# A, B and C in a drawn forest

In drawn forests with neat, green crowns, looking in each picture alone (A) found at least as many people as adding up the finds from each picture (B). With a few pale leaves in the crowns, A lost more than half of its finds and B hardly any. Laying the pictures on top of each other first (C) was not measurably better than B in anything that I tried.

This was measured on 2026-12-25, before there was a simulator. The forest is a simple drawing made by the project's own program (`vision/simulator/simple_forest.py`), and what it leaves out is at the end. The same measurement was made again [in the simulator](forests-in-the-simulator.md).

## The answer in more detail

- **In an open field the three methods are equally good.**
- **C found 3-10 percentage points fewer than B** at 200-600 trees per hectare.
- **A varies the most.** When 0.5-5 % of the leaves in the crowns were pale, A fell from 48 % to 10-22 %, while B stayed at 36-44 %.
- **C suffers the most when the drone is wrong.** If the tilt is wrong by 1 degree from picture to picture, C finds 19 %, while A finds 46 % and B 42 %.
- **The clothes matter more than the method.** None of them finds very many people in a black, brown or green jacket.

So B was the safest choice at this point. It was at most 13 percentage points behind the best, while A was up to 32 behind when the crowns had pale leaves. B also still works with errors of up to 1 m and 1 degree. [A small calculation](../research/05-seeing-through-the-trees.md#a-small-calculation-before-anything-was-built) before the measurement had pointed to C.

## When the forest gets denser

![Share found at 0 to 600 trees per hectare](../pictures/density.png)

| Trees per hectare | Hidden ground | A | B | C | False alarms per hectare (A / B / C) |
|---|---|---|---|---|---|
| 0 | 0 % | 69 % (59-77) | 68 % (58-76) | 68 % (58-76) | 0.8 / 0.9 / 1.9 |
| 100 | 19 % | 65 % (55-74) | 59 % (49-68) | 55 % (45-64) | 1.5 / 0.9 / 1.1 |
| 200 | 34 % | 58 % (48-67) | 50 % (40-60) | 43 % (34-53) | 2.0 / 1.4 / 1.5 |
| 300 | 48 % | 48 % (38-58) | 39 % (30-49) | 35 % (26-45) | 1.9 / 1.1 / 1.4 |
| 400 | 58 % | 44 % (35-54) | 31 % (23-41) | 28 % (20-37) | 1.6 / 1.1 / 1.4 |
| 600 | 73 % | 40 % (31-50) | 31 % (23-41) | 21 % (14-30) | 1.4 / 1.4 / 1.4 |

There are 100 forests in each row, run once. They are made from seeds 1000-1099: a seed is the number that a forest is made from. The numbers in brackets are 95 % intervals, which show the uncertainty.

Each method has a limit, which is how strong a find must be to count. It was set on seeds 0-199, so that it gave at most one false alarm per hectare there. The intervals do not take into account that the limit is uncertain too. In the new forests it became 0.8-2.0, because 100 forests are only 7.4 hectares, that is 6-15 false alarms in total.

The three methods searched the same forests, so the difference can be measured forest by forest. In percentage points:

| Trees per hectare | B minus A | C minus A | C minus B |
|---|---|---|---|
| 0 | −1 (−4 to +2) | −1 (−4 to +2) | 0 |
| 100 | −6 (−11 to −2) | −10 (−17 to −3) | −4 (−10 to +2) |
| 200 | −8 (−14 to −2) | −15 (−23 to −7) | −7 (−13 to −2) |
| 300 | −9 (−16 to −3) | −13 (−20 to −6) | −4 (−8 to −1) |
| 400 | −13 (−20 to −6) | −16 (−24 to −8) | −3 (−8 to +1) |
| 600 | −9 (−17 to −2) | −19 (−28 to −10) | −10 (−16 to −5) |

`python3 -m vision.experiments.table docs/results/tuning.jsonl docs/results/final.jsonl`

**A check of the order, made afterwards.** A gave more false alarms than B in the new forests, so part of its lead was paid for with false alarms. If the limits are instead set on the final forests themselves, so that all three give exactly the same number, the differences become:

| Trees per hectare | B minus A | C minus A | C minus B |
|---|---|---|---|
| 0 | −2 (−5 to 0) | −3 (−7 to 0) | −1 (−3 to 0) |
| 100 | −4 (−9 to 0) | −9 (−16 to −2) | −5 (−11 to 0) |
| 200 | −9 (−16 to −2) | −16 (−25 to −8) | −7 (−13 to −2) |
| 300 | −2 (−8 to +3) | −7 (−13 to −1) | −5 (−9 to −1) |
| 400 | −4 (−11 to +3) | −8 (−16 to 0) | −4 (−9 to 0) |
| 600 | −5 (−12 to +2) | −15 (−24 to −6) | −10 (−16 to −5) |

C is still last. The difference between A and B is only certain at 200, so it cannot be said that A is better than B in the dense forests. `python3 -m vision.experiments.table docs/results/final.jsonl docs/results/final.jsonl`

## Why C loses here

The forests divided by how much of the person can be seen in the *best* of the pictures:

| Visible in the best picture | Forests | A | B | C |
|---|---|---|---|---|
| 0-25 % | 27 | 19 % | 0 % | 0 % |
| 25-50 % | 37 | 54 % | 19 % | 0 % |
| 50-75 % | 42 | 40 % | 17 % | 0 % |
| 75-100 % | 394 | 54 % | 50 % | 46 % |

In 394 of 500 forests there is at least one picture where three quarters of the person or more can be seen. Then one good picture is enough. C mixes it with the pictures where the person is hidden, and the colour gets weaker. In the other 106 forests C found nobody. A piece of a blue jacket in one picture can be enough for A, but disappears in the average.

## The clothes

| Jacket | Forests | A | B | C |
|---|---|---|---|---|
| blue | 75 | 99 % | 81 % | 71 % |
| white | 60 | 95 % | 75 % | 57 % |
| yellow | 70 | 80 % | 67 % | 59 % |
| red | 55 | 49 % | 40 % | 35 % |
| grey | 45 | 49 % | 49 % | 44 % |
| brown | 50 | 12 % | 10 % | 8 % |
| green | 60 | 10 % | 7 % | 10 % |
| black | 85 | 8 % | 5 % | 6 % |

These are all the forests with trees (100-600 per hectare). The same person lies in five forests, each with its own density, so the rows rest on 9-17 different people and not on 45-85. Red is lower than one would think. That is probably because the forest floor is brown and has a good deal of red in it.

## When the drone is wrong

![Share found when the position is wrong](../pictures/position-error.png)

300 trees per hectare. The error is new and random in each picture, and the number is the standard deviation, a measure of how large the errors usually are. The drone flies as before, and only what the calculation believes is wrong. The metres after each method show how close to the person a find must be to count as right.

| Error | A, 3 m | B, 3 m | C, 3 m | A, 8 m | B, 8 m | C, 8 m |
|---|---|---|---|---|---|---|
| none | 48 % | 39 % | 35 % | 50 % | 39 % | 39 % |
| position 0.1 m | 48 % | 38 % | 35 % | 48 % | 41 % | 37 % |
| position 0.25 m | 48 % | 40 % | 33 % | 48 % | 42 % | 36 % |
| position 0.5 m | 48 % | 43 % | 27 % | 48 % | 46 % | 31 % |
| position 1 m | 37 % | 45 % | 22 % | 45 % | 46 % | 23 % |
| position 2 m | 6 % | 6 % | 7 % | 43 % | 41 % | 17 % |
| tilt 0.5 degrees | 48 % | 39 % | 26 % | 48 % | 40 % | 29 % |
| tilt 1 degree | 46 % | 42 % | 19 % | 46 % | 42 % | 20 % |
| tilt 2 degrees | 12 % | 17 % | 14 % | 44 % | 43 % | 22 % |
| the same 2 m in all pictures | 45 % | 37 % | 33 % | 45 % | 38 % | 35 % |

100 forests in each row. The uncertainty of each number is about ±10 percentage points. `python3 -m vision.experiments.table docs/results/position-error-tuning.jsonl docs/results/position-error-final.jsonl` gives the columns with 3 m, and with `--within 8` after it the columns with 8 m.

**How to read this.** The rule is that a find must lie at most 3 m from the person. With an error of 2 m, all three fall to almost nothing. They can still *see* the person, but they report the person in several places, and the reports further away than 3 m count as false alarms. If everything within 8 m is counted as right, A and B are almost as they were. C is roughly halved, because there the picture itself has become blurred. (The 8 m was chosen on the practice forests, before the final ones had been looked at: [log 25](../decision-log.md).)

If all pictures are wrong in the same way, almost nothing happens. They still fit each other, and the place is only shifted.

The tilt matters more than it sounds, because 1 degree is 0.7 m on the ground. And if C is to be used, the pictures must probably first be moved into place so that they fit each other. That was tried on the practice forests afterwards. It [helped at 300 trees, but not at 600](../attempts.md#2026-12-25-the-pictures-moved-into-place-to-fit-each-other).

**A tilt that the drone knows about makes no difference.** Here the nose pointed 10 degrees down all the way, and the calculation knew it:

| | A | B | C |
|---|---|---|---|
| level | 48 % | 39 % | 35 % |
| nose 10 degrees down | 50 % | 46 % | 40 % |

There were also slightly more false alarms, about 2.5 per hectare for all three, so it is not better, only just as good. What costs is being wrong about the tilt. `python3 -m vision.experiments.table docs/results/nose-down-tuning.jsonl docs/results/nose-down-final.jsonl`

## When the crowns themselves look like a find

In the drawn forest the crowns are only green and yellow, and there is nothing in them that A can mistake for a person. In a real forest the sun can be reflected by the leaves, and dead branches can be almost white. So I made a few of the leaves almost white:

| Pale leaves | A | B | C | B minus A | C minus B | False alarms per hectare (A / B / C) |
|---|---|---|---|---|---|---|
| none | 48 % | 39 % | 35 % | −9 (−16 to −3) | −4 (−8 to −1) | 1.9 / 1.1 / 1.4 |
| 0.5 % | 10 % | 42 % | 36 % | +32 (+23 to +42) | −6 (−11 to −2) | 0.9 / 1.6 / 2.0 |
| 2 % | 19 % | 44 % | 37 % | +25 (+16 to +35) | −7 (−13 to −1) | 1.6 / 1.2 / 1.9 |
| 5 % | 22 % | 36 % | 38 % | +14 (+6 to +22) | +2 (−6 to +10) | 1.9 / 0.3 / 2.0 |

A falls to less than half, because one pale clump in one picture is enough for a false alarm, and the limit has to go up. B and C notice almost nothing, because the clump lies in a new place on the ground in each picture and disappears in the average. 0.5 % is worse for A than 5 %. That is probably because RX, the calculation that all three methods use to find colours that stand out, gives a higher number the rarer a colour is.

At 5 %, C is a couple of points above B, but B gave only 2 false alarms and C 15. If the limits are set so that they give the same number, it is B 40 % and C 33 %.

There are 100 forests with 300 trees per hectare in each row (seeds 1000-1099). The limits are from seeds 0-99, except in the first row, which is from the table at the top. `python3 -m vision.experiments.table docs/results/pale-leaves-tuning.jsonl docs/results/pale-leaves-final.jsonl` gives the row with 2 %. The two others are called `pale-leaves-half-` and `pale-leaves-five-`. They were added after I had seen the result with 2 %, to see whether it was only true for that one number.

## Check: a forest without a person

100 forests with 300 trees per hectare and no person (seeds 200-299) gave 10, 15 and 15 false alarms for A, B and C. With a person in the forest it was 14, 8 and 10. The level is the same, and there is no sign that anything other than the person, for example a shadow, reveals the place. `python3 -m vision.experiments.table docs/results/tuning.jsonl docs/results/nobody.jsonl` shows it per hectare: 1.4 / 2.0 / 2.0.

## What the numbers do not say

- **The forest is drawn.** It has no trunks and branches, no bushes, hills or haze, and the leaves stand still. The camera has no lens errors and no motion blur. The shadows are simpler than in reality.
- **How many are found depends on the forest floor.** I chose the number of stones and the colours of the jackets myself. The order of the methods is worth more than the percentages.
- **The order may be different in a real forest.** Articles that use a thermal camera find that the combined picture is far better than single pictures. That fits the test with pale leaves, where A also loses. One of the articles also finds that B beats C ([the research](../research/05-seeing-through-the-trees.md#what-the-research-says)).
- **C may be possible to improve,** for example by using only the pictures where the place is not covered by leaves. That has not been tried. Moving the pictures into place has only been tried on practice forests. It removes most of the loss from a wrong position at 300 trees, but does not lift C above B.
- The pictures are 640 × 480 pixels, half the width and height of those in the simulator.

## Run it again

The tables are made from the files in this folder in a second. The files themselves take about two and a half hours to make again with three processes (from the project folder):

```
python3 -m vision.experiments.compare --densities 0,100,200,300,400,600 --seeds 0-199 --out docs/results/tuning.jsonl
python3 -m vision.experiments.compare --densities 0,100,200,300,400,600 --seeds 1000-1099 --out docs/results/final.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 0-199 --errors all --out docs/results/position-error-tuning.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 1000-1099 --errors all --out docs/results/position-error-final.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 200-299 --no-person --out docs/results/nobody.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 0-99 --nose-down 10 --out docs/results/nose-down-tuning.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 1000-1099 --nose-down 10 --out docs/results/nose-down-final.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 0-99 --pale-share 0.02 --out docs/results/pale-leaves-tuning.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 1000-1099 --pale-share 0.02 --out docs/results/pale-leaves-final.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 0-99 --pale-share 0.005 --out docs/results/pale-leaves-half-tuning.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 1000-1099 --pale-share 0.005 --out docs/results/pale-leaves-half-final.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 0-99 --pale-share 0.05 --out docs/results/pale-leaves-five-tuning.jsonl
python3 -m vision.experiments.compare --densities 300 --seeds 1000-1099 --pale-share 0.05 --out docs/results/pale-leaves-five-final.jsonl
python3 -m vision.film.figures density docs/results/tuning.jsonl docs/results/final.jsonl docs/pictures/density.png
python3 -m vision.film.figures errors docs/results/position-error-tuning.jsonl docs/results/position-error-final.jsonl docs/pictures/position-error.png
```

The experiment with moving the pictures into place is two runs that were put together as `lined-up.jsonl`. They took about 10 and 6 minutes:

```
python3 -m vision.experiments.compare --densities 300 --seeds 0-99 --errors "none,position 0.5 m,tilt 1 deg" --line-up --out a.jsonl
python3 -m vision.experiments.compare --densities 600 --seeds 0-49 --errors "none,position 0.5 m,tilt 1 deg" --line-up --out b.jsonl
```

The other files were made in parts of 50 forests and put together afterwards. Each line in them is one forest and one kind of error, with the five strongest places for each method and the distance to the person.
