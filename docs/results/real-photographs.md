# A, B and C on real photographs

On photographs of a real forest, B found the most people and A the fewest at the same number of false alarms. Much of B's lead comes from its limit, which holds when the light changes, while A's does not. The 35 people are too few to settle whether B is better than C.

- **A** looks in each picture alone.
- **B** looks in each picture and adds up the finds at the same spot on the ground.
- **C** lays the pictures on top of each other first and then looks once.

The material is 20 sets of ten pictures. Each set was taken at the same moment by ten cameras on a 9 m long rod under a drone. The pictures are by Nathan, Kurmi, Schedl and Bimber: https://zenodo.org/records/5680949, with the article at https://arxiv.org/abs/2111.06959. Zenodo's page gives the licence as CC BY 3.0 AT, and the package's own README as CC BY 4.0. Both require that the authors are named.

Measured on 2026-12-27 with `python3 -m vision.experiments.real_pictures --out docs/results/real-photographs.jsonl`, which takes about 30 seconds. The numbers were corrected the same day after a review (see the end).

## The result

35 people are in at least four pictures. The table shows how many of them each method finds when the limit, which is how strong a find must be to count, is the same in all 20 sets.

| False alarms in total | A | B | C |
|---|---|---|---|
| at most 0 | 17 | 22 | 20 |
| at most 1 | 18 | 22 | 20 |
| at most 2 | 18 | 23 | 20 |
| at most 5 | 19 | 23 | 22 |
| at most 10 | 19 | 26 | 22 |
| at most 20 | 19 | 28 | 26 |

B is best in every row. Why A is behind can only be seen when the sets are divided by light. The ten dark and the ten bright sets are clearly different (average brightness 40-47 and 113-133 of 255):

| False alarms in total | Dark sets, 17 people: A / B / C | Bright sets, 18 people: A / B / C |
|---|---|---|
| at most 0 | 8 / 8 / 8 | 13 / 17 / 12 |
| at most 1 | 9 / 8 / 8 | 15 / 17 / 13 |
| at most 5 | 9 / 8 / 8 | 17 / 17 / 14 |

With one limit for dark and another for bright, A and B are almost equally good. So part of B's lead is that **B's limit holds when the light changes, and A's does not**. That matters for a drone, which does not know the light beforehand. But it is not the same as B seeing more people.

What raises the limit of A is a yellow treetop that only looks strange from some angles. In an average, which B uses, that counts for less. In [the drawn forest](drawn-forests.md) A was best as long as the treetops were green, and fell behind B when they had pale leaves, so these photographs are like the drawn forest with pale leaves. What C takes for a person is mostly a tree trunk on the ground, which is sharp in all the pictures. Adding pictures together removes what is there by chance, but not what stands out in every one of them.

The difference between B and C is one to four people. So few cannot settle which of them is better.

## How it was done

- **Where the cameras were.** This does not come with the pictures, so each picture was moved until it fitted the authors' own combined picture. A lamp that lies still on the ground serves as a check: it lands 0.12 m from the middle (median), and at most 0.41 m from it in 90 % of 172 pictures.
- **The scale.** The cameras are 1 m apart, so when the ground moves 60 pixels from one to the next, there are 60 pixels per metre. In the 20 sets it is 52 to 77.
- **The search.** All three methods use RX, a calculation that finds colours that stand out. The window of half a metre and the surroundings of 3 m are the same as in `vision/drone/finding.py`. Nothing was adjusted for these pictures. A find is right within 1 m of the person.
- **Two more people** are in fewer than four pictures. They count neither as found nor as a false alarm.

## What it does not show

- **The people were marked by hand in this project, and not by the authors** (`docs/results/real-persons.json`). A person who is hidden in all ten pictures is not known.
- **There is only one kind of clothes.** Everyone wears something blue, and blue is easy to tell from a forest.
- **It is not 20 forests and 35 different people.** It is the same forest and the same two people walking around. The false alarms also come again: A's are mostly the same yellow tree crown, and C's are mostly the same tree trunk and the same crown. That is why no uncertainty is given: it would look smaller than it is.
- **B and C get help that a drone does not have.** The pictures were put in place with a finished combined picture. A drone has to manage with its own position.
- **There is no wind and no movement.** The ten pictures were taken at the same moment.
- **The order of A and C depends on the scale.** With 40 pixels per metre in all sets, A finds 25, B 26 and C 26 at zero false alarms. B came first or shared first place at zero false alarms with every scale that was tried (40, 50, 60 and measured for each set), whether a place had to be in at least 2, 4 or 6 pictures.

The authors measure something else: how large a share of the pixels that were pointed out are right. They get 42 % for single pictures and 97 % for the combined one (table 1). They do not try B.

## Corrected after the review

The first version estimated 50 pixels per metre from the width of a person's shoulders, which gave A 20, B 25 and C 23 people at zero false alarms. C's strongest "false alarm" was a real person, who was in too few pictures to count.
