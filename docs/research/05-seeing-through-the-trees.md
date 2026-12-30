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

## Can it be done with an ordinary camera and an ordinary computer?

Yes, with reservations.

**For:** once the program can calculate from a pixel to a place on the ground, which has to be built anyway, the rest is short. It needs no training and no large graphics card. RX is only a few lines. In the simulator the drone's true position is known, so it is possible to see how much error the method tolerates. And there are real colour photographs to try it on afterwards.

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

**Correction the same day:** the calculation was then built properly, with fixed rules and more forests, and there C is not measurably better than B at any density (`docs/results/drawn-forests.md`). The table here is only kept because it was the reason to try.

The number for A is the average over the single pictures. A drone gets 10 tries, so A is better in reality than here. B was only tried in simple versions. The calculation therefore says that the idea is worth trying, and not that C wins. The code has not been saved, and the numbers must not be used elsewhere. The measurement in Gazebo starts again from the beginning, with fixed rules (`docs/results/forests-in-the-simulator.md`).

## How to build it

1. Make a grid on the ground with 3 cm between the points.
2. For each point and each picture, find the pixel that sees it. This is the calculation from `03-search-and-geometry.md` run backwards.
3. Read the colour. Only count the pictures that have the point inside their edges.
4. **C:** take the average of the colours, and run RX on the result.
5. **B:** first run RX on each picture, and then add up those numbers on the grid. Try at least two ways: the average, and the number of pictures over a limit.

**RX** measures how far a colour is from the average colour, taking into account how the colours normally vary. A red jacket is far from the browns and greens of the forest floor. The group in Linz found that a version that compares with the nearest surroundings, with colours written as HSV (hue, saturation and brightness), worked best in forest [6]. The simple version comes first.

When the code is tested, the person should lie in a corner of the picture and not in the middle, where mistakes in the axes do not show.

## The plan if it does not work

- **The combined pictures are blurred on the ground:** the position or the time is wrong. First try with the true position and a mark on the ground.
- **C is not better than A:** then that is the answer. Show how little of the person can be visible before each method stops working. The drone then uses B.
- **None of them works above 200 trees per hectare:** use a thinner forest, and say where the limit is.

## Rights

The code from Linz is on GitHub with a licence that allows research and teaching, but not commercial use [7]. The project does not use it and refers to the papers. A search on the web found no patent, but the patent database could not be read, and this is not a legal investigation. One must be made before anyone uses the method commercially.

Their data may be used when the source is named. See `06-pictures-and-licences.md`.

## Sources

1. https://arxiv.org/abs/1906.06600
2. https://arxiv.org/abs/2009.08835
3. https://arxiv.org/abs/2105.04328
4. https://arxiv.org/abs/2111.06959
5. https://arxiv.org/abs/2304.13590
6. https://arxiv.org/abs/2211.04293
7. https://github.com/JKU-ICG/AOS
