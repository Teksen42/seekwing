# Three ways to search

The code on this page turns the pictures from a flight into a map of how much each place on the ground stands out. It can do so in three ways. The forest in the example is drawn by the project's own code (`vision/simulator/simple_forest.py`). It is neither the simulator nor a photograph.

| Function | What it does |
|---|---|
| [`finding.py`](../../vision/drone/finding.py) `rx` | how rare each colour is in the picture |
| [`finding.py`](../../vision/drone/finding.py) `oddness` | the same, but compared with the nearest 3 metres |
| [`finding.py`](../../vision/drone/finding.py) `look` | `oddness` for each picture. This is the first part of A and B |
| [`finding.py`](../../vision/drone/finding.py) `Grid` `search` | the grid on the ground, and the three maps A, B and C |
| [`finding.py`](../../vision/drone/finding.py) `peaks` | the highest places on a map, with some distance between them |
| [`lining_up.py`](../../vision/experiments/lining_up.py) `line_up` | moves the pictures so that they fit each other before C |

![One picture, 14 pictures combined and the same place without trees](../pictures/the-idea.png)

*Drawn forest, seed 31, 300 trees per hectare: `python3 -m vision.film.figures idea --seed 31 --density 300 docs/pictures/the-idea.png`. The forest was chosen because it shows the idea well.*

## RX: colours that stand out

RX does not know what a person is. It looks for colours that are unlike their surroundings, which takes no training.

Two things are done for each pixel:

1. Subtract the mean colour of the nearest 3 metres, so that only the difference is left.
2. Measure how unusual that difference is. A difference of 10 is nothing if the colours usually vary by 20, and a lot if they usually vary by 2.

An example with one colour: five pixels have the values 0, 0, 0, 0 and 10. The mean is 2, and the mean squared distance from it (the variance) is 16. The last pixel gets `(10 − 2)² / 16 = 4`. The others get `(0 − 2)² / 16 = 0.25`.

With three colours the calculation also takes into account that they change together. In the forest, red, green and blue all get lighter where the sun hits. A pixel where only blue goes up breaks the pattern and gets a high number. A lighter patch of ground does not, even if it is just as far from the mean.

At the end the numbers are averaged over half a metre, because a person is larger than a pixel.

## A, B and C

The ground is divided into a grid. For each cell, the program looks up which pixel sees it in every picture.

- **A:** The highest number that the cell has in any picture.
- **B:** The mean of the numbers that the cell has in all the pictures.
- **C:** The mean of the *colours* first. RX is then run once on the combined picture.

The only difference is when the pictures are put together.

## Real numbers from the forest in the picture

The table shows the highest number within a metre of the person, in seven of the 14 pictures:

| The drone is at (m north) | Person visible | Number at the person | Highest number elsewhere |
|---|---|---|---|
| −18 | 100 % | 499 | 37 |
| −10 | 100 % | 576 | 42 |
| −8 | 51 % | 265 | 42 |
| −4 | 33 % | 486 | 40 |
| −2 | 6 % | 32 | 50 |
| 2 | 15 % | 49 | 26 |
| 4 | 0 % | 10 | 18 |

At −4 only a third of the person is visible, but it is the blue jacket, so the number is high. At −2 something else in the picture gets a higher number than the person.

With all the pictures put together, the three methods give:

| Method | At the person | The next place on the list |
|---|---|---|
| A | 576 | 50 |
| B | 246 | 35 |
| C | 570 | 119 |

The numbers cannot be compared from one method to another. What can be compared is how far the person is above the next place: 12 times in A, 7 times in B and 5 times in C. All three find the person here, and C has the smallest margin.

## Why the trees disappear in C

A branch 10 m up slides across the ground when the drone moves. If the drone moves 28 m, the branch slides `28 · 10 / (40 − 10) = 9.3 m`. It is mixed with something new in each picture and turns into a green fog, while a person who lies still stays in place. A bush of 1 m slides only 0.7 m, less than its own width, so it stays visible.

The drawback is that the person is mixed with other things too. If they are hidden in half of the pictures, half of the colour is leaves. In the drawn forests that cost more than it gave: C was [not measurably better than B](../results/drawn-forests.md) in anything that was tried.

If the drone is wrong about where it was, the person lands in a new place in each picture, and C is blurred. `vision/experiments/lining_up.py` tries to correct this by moving the pictures until they fit together. It works when enough of the ground can be seen. In a dense forest it is the leaves that are fitted together, and the result [gets worse](../attempts.md#2026-12-25-the-pictures-moved-into-place-to-fit-each-other).
