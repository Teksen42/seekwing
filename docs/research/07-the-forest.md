# A forest from a number

What was looked up and planned before the simulated forest was built. Written 2026-12-25. How the forest is made in the finished project is in [`07-a-forest-from-a-number.md`](../code/07-a-forest-from-a-number.md).

## What already exists

PX4 (the flight software) has a small forest, `forest.sdf`, with 25 oaks, 5 pines and a little grass on about 40 × 40 m [1]. It is useful for testing whether the computer can keep up. It is always the same, so it cannot be used for measuring.

## The plan for the project's own forest

A Python program takes a seed (a starting number for the random choices) and a density (trees per hectare) and writes a world as an `.sdf` file, the format that the simulator Gazebo reads. Everything random comes from that one seed.

1. **Number of trees:** density times area. 300 trees per hectare on 60 × 60 m is 108.
2. **Placing:** random, but with at least 1.5 m between the trunks. No trunk may stand on the person.
3. **Size:** the trees from Fuel (Gazebo's online collection of models) are small, about 5-6.5 m. They are scaled to 12-20 m.
4. **Ground:** a picture of grass and soil laid over the surface, with patches, stones, branches and a tree stump. A surface in one colour makes the task too easy.
5. **Light:** the direction and strength of the sun also come from the seed. Shadows must be switched on.
6. **Person:** which one, where, how they lie, and the colour of the clothes.

The research group in Linz that developed method C used 300, 400 and 500 trees per hectare in their simulated forest [2]. The project goes from 0 to 600, so that the curve can be seen from start to end.

## Pitfalls

- The trees on Fuel have collision on every leaf, so the simulator checks whether something bumps into it. That is slow and not needed. The project's own versions should be without it, or have a cylinder around the trunk.
- Use the same two or three tree files for the whole forest. The graphics card then only needs to hold each model in its memory once.
- The shadows of the trees can disappear far from the camera. This has to be checked in the pictures.
- The visible share has to be measured. 300 trees per hectare does not in itself say how much can be seen. The size of the crowns matters just as much.

## How to measure what is visible

Give the person a colour that is found nowhere else, and draw the forest without shadows, once with trees and once without. The visible share is the person's pixels with trees divided by those without. Gazebo also has a segmentation camera, which gives each thing its own colour. It was considered as an easier way, but is not what the project uses (`vision/simulator/visibility.py`).

## Sources

1. https://github.com/PX4/PX4-gazebo-models/blob/main/worlds/forest.sdf
2. https://arxiv.org/abs/2304.13590
