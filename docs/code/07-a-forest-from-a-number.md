# A forest from a number

The forest is written as a world file for the simulator, from two numbers: a seed and a density.

| Function | What it does |
|---|---|
| [`forest.py`](../../vision/simulator/forest.py) `forest` | the whole forest as text for Gazebo, and the right answers with everything that lies in it |
| [`forest.py`](../../vision/simulator/forest.py) `plant` | the places of the trees, at least 1.5 m apart |
| [`forest.py`](../../vision/simulator/forest.py) `Site` | the size: `LINE` for the measurement and `SEARCH` for the drone's flights |
| [`things.py`](../../vision/simulator/things.py) `person` `stone` `log` `bush` | the person and the things on the ground, built from simple shapes |
| [`rig.py`](../../vision/simulator/rig.py) `take_pictures` | pictures from chosen places, without flying |
| [`visibility.py`](../../vision/simulator/visibility.py) `person_in` `shares` | how many pixels of the person can be seen, and how large a share that is |

## Random, but the same every time

The computer works out each "random" number from the one before it. If it starts with the same number, the same series comes out every time. The number it starts with is called the **seed**.

"Seed 7, 300 trees per hectare" is one particular forest, with every tree and every stone in the same place. An error can be found again, and two methods can be tried on exactly the same forest.

`forest` uses one series for each kind of thing: one for the person, one for the things on the ground, one for the trees and one for what somebody has left behind (`--left`). With a single series for everything, a change in one place would shift all the numbers after it. As it is, only the trees change when the forest gets denser.

The number of trees is density times area. The forest for the measurement is 96 × 60 m, which is 0.576 hectares. At 300 trees per hectare that is `300 · 0.576 = 173` trees. Half are pine and half are oak, 12 to 20 m tall and with crowns of 2.8 to 9 m.

## How much of the person can be seen

To judge the methods, it must be known how hidden the person is in each picture. For this the person is made to glow in a colour that does not exist in the forest, and the glowing pixels are counted, first without trees and then with them:

```
   without trees:  886 glowing pixels
   with trees:     306 glowing pixels      306 / 886 = 35 % visible
```

![Forest 8: one picture, 28 pictures combined and the same place without trees](../pictures/forest.png)

*Simulated forest, seed 8, 300 trees per hectare: `scripts/compare --densities 300 --seeds 8-8 --show docs/pictures/forest.png`. The numbers are from the picture on the left. In the 28 pictures that have the person in them, between 9 and 100 % of the person is visible. The forest was chosen because it shows the idea well.*

The pictures are then taken once more with ordinary clothes, and those are the ones that the methods get.

## One picture or many

![How much of the person the camera can see](../pictures/visible.png)

The figure is made from `docs/results/visible.jsonl` (`python3 -m vision.simulator.visibility --densities 0,100,200,300,400,600 --seeds 0-29 --out FILE`, 30 forests at each density).

At 300 trees per hectare the camera sees 58 % of the person on average. But the dots are spread from 1 % to 100 %, because it also matters whether a tree happens to stand right there.

The best picture is much better than the average. In 25 of the 30 forests there is at least one picture where 90 % or more of the person can be seen. At 600 trees it is 16 of 30.

When the drone moves, the crown moves across the person. A crown at a height of 15 m slides `15 / (40 - 15) = 0.6 m` across the ground each time the drone flies 1 m. Seen from 40 m, a crown of 7 m covers `7 · 40 / 25 = 11.2 m` of ground, so it is gone again after `11.2 / 0.6 = 19 m`. The person is in the picture for 28 m. One crown can cover the person for two thirds of the time, but not all the time. It helps to fly on and look in under it at an angle.

## Without flying

An actual flight takes two minutes or more, and hundreds of forests are needed. So the camera is hung in the air and moved 1 m for each picture. The simulator draws the same picture that the drone would have taken in the same place. 40 forests with 49 pictures each took 3 minutes (`scripts/compare --densities 300 --seeds 0-39 --out FILE`).

The crowns are branches from two ready-made tree models that have been stretched and turned. The ground is flat, the sun is always in the same place, and stones and bushes each have only one colour. How close this is to a real forest has not been measured, so the percentages are for this simulated forest and not for a particular real one.

The camera is also always exactly where the program believes it is, and it does not sway in the wind. Wind and wrong positions are in [When something goes wrong](09-when-something-goes-wrong.md).
