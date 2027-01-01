# Simulated forests that already exist

What was found about forests in the simulator before this project made its own. Written 2026-12-25. How the forest is made here is in [A forest from a number](../code/07-a-forest-from-a-number.md).

PX4 (the flight software) has a small forest, `forest.sdf`, with 25 oaks, 5 pines and a little grass on about 40 × 40 m [1]. It is always the same, so it cannot be used for measuring.

The research group in Linz that developed method C used 300, 400 and 500 trees per hectare in their simulated forest [2]. This project measures from 0 to 600.

The tree models in Gazebo Fuel, Gazebo's online collection, have three properties that matter for a large forest:

- They are small, about 5-6.5 m, and have to be scaled to 12-20 m.
- They have collision on every leaf: the simulator checks whether something bumps into it, which is slow. The trees here have none.
- The graphics card only needs to hold each model in its memory once, so the whole forest uses the same two.

300 trees per hectare does not in itself say how much can be seen from above. The size of the crowns matters just as much, so the visible share of the person is measured in each forest (`vision/simulator/visibility.py`).

## Sources

1. https://github.com/PX4/PX4-gazebo-models/blob/main/worlds/forest.sdf
2. https://arxiv.org/abs/2304.13590
