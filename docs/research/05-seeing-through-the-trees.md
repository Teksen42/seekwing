# Seeing through the trees

The method behind C, which lays many pictures on top of each other to see through the trees, and what the research says about it. Written 2026-12-25, before anything was built. The papers have been read, and their code has not been used.

## The idea

The drone takes a picture for every metre. All the pictures are projected onto the ground, so that each place on the ground lies at the same point in all of them. Then the average is taken.

The person lies on the ground and ends up at the same spot every time. A branch 10 m up does not. Seen from a camera that moves 28 m, it slides 9.3 m across the ground. The branch turns into a faint blur, and the person stays. This is called airborne optical sectioning (AOS), and it comes from Johannes Kepler University in Linz.

How far a branch slides: `camera movement · height of the branch / (flight height − height of the branch)`. Example: 28 · 10 / (40 − 10) = 9.3 m.

Two rough rules follow:

- The drone has to move so far that the treetop slides at least its own width. A crown 6 m wide, 10 m up, needs 18 m. A picture from 40 m covers 28 m in the direction of flight, so this is possible.
- Low bushes hardly slide at all. This method cannot see through them.

## What the research says

| Paper | What it found |
|---|---|
| Statistical model, 2019 [1] | A combined picture made of 50 pictures gives most of the gain. More help only a little. The gain is largest when about half is hidden. |
| Nature Machine Intelligence 2020 [2] | Thermal camera: 92 % average precision (a score for how well things are found) on combined pictures against 25 % on single pictures. |
| Science Robotics 2021 [3] | 38 of 42 people found in 17 trials in real forest. Thermal camera. 30 pictures in a straight line are enough. |
| Colour camera, 2021 [4] | RX (a method that looks for colours that stand out): 97 % precision (the share of reports that are right) on combined pictures against 42 % on single ones. The authors themselves write that greenish clothes will probably not be found. |
| The same group, 2023 [5] | **Looking in each picture and adding up the finds was better than looking in the combined picture.** Measured on thermal pictures in simulated forest. |

The last paper is the reason why the project compares three methods and not two: A looks in each picture alone, B looks in each picture and adds up the finds, and C looks once in the combined picture.

## With an ordinary camera and an ordinary computer

**For:** the calculation from a pixel to a place on the ground has to be built anyway, and the rest is short. It needs no training and no large graphics card. In the simulator the drone's true position is known, so it is possible to see how much error the method tolerates. There are also real colour photographs to try it on.

**Against:**

- The strongest numbers come from thermal cameras. A warm body stands out. A brown jacket does not.
- When the crowns are large and dense with gaps between them, the person is either fully visible or completely gone in the single picture. Then one good picture is enough, and the combined picture only becomes less clear.
- It is dark under dense trees. Gazebo (the simulator) draws it lighter than it is in reality.
- The trees in Gazebo stand still. Real leaves move.
- The simulated leaves are flat cards with a picture on them, so the gaps between them are not like those in a real crown.

The aim of the project is therefore the comparison, and not that C has to win.

## A small calculation before anything was built

A simple calculation was made to see whether the idea has any visible effect at all with the planned tree models. **This is not Gazebo.** It is flat ground, drawn from above in Python with the outlines of the two tree models, simple shadows, a person in a random colour and the drone's position known exactly. 10 pictures with 2 m between them, 40 m height, RX. Found here means that the strongest point in the picture lay at most 1.2 m from the person.

| Trees per hectare | Forests | Hidden ground | A: a single picture | B: added up | C: combined picture |
|---|---|---|---|---|---|
| 100 | 48 | 25 % | 92 % | 96 % (46) | 98 % (47) |
| 200 | 48 | 42 % | 69 % | 73 % (35) | 88 % (42) |
| 400 | 18 | 64 % | 50 % | 56 % (10) | 67 % (12) |

The number in brackets is how many forests that is. At 200 trees there were 7 forests where C found the person and B did not, and none the other way round. At 400 the run was stopped early, and 18 forests are too few to say anything.

The table is only kept because it was the reason to try. The number for A is the average over the single pictures. A drone gets 10 tries, so A is better than here. B was only tried in simple versions, and the code has not been saved.

The measurement was then built with fixed rules and more forests, first in [a drawn forest](../results/drawn-forests.md) and then [in Gazebo](../results/forests-in-the-simulator.md). In the drawn forest C is not measurably better than B at any density, and in Gazebo it found the fewest at all six.

## RX on the nearest surroundings

RX measures how far a colour is from the average colour, taking into account how the colours normally vary. A red jacket is far from the browns and greens of the forest floor. The group in Linz found that a version that compares with the nearest surroundings, with colours written as HSV (hue, saturation and brightness), worked best in forest [6]. This project compares with the nearest 3 metres, in red, green and blue. [Three ways to search](../code/02-three-ways-to-search.md) shows how A, B and C are built.

## Rights

The code from Linz is on GitHub with a licence that allows research and teaching, but not commercial use [7]. The project does not use it and refers to the papers. A search on the web found no patent, but the patent database could not be read, and this is not a legal investigation. One must be made before anyone uses the method commercially.

Their data may be used when the source is named ([Pictures, models and licences](06-pictures-and-licences.md)).

## Sources

1. https://arxiv.org/abs/1906.06600
2. https://arxiv.org/abs/2009.08835
3. https://arxiv.org/abs/2105.04328
4. https://arxiv.org/abs/2111.06959
5. https://arxiv.org/abs/2304.13590
6. https://arxiv.org/abs/2211.04293
7. https://github.com/JKU-ICG/AOS
