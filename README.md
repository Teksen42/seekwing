# Seekwing (working name)

A simulated drone searches a forest for a missing person with an ordinary colour camera, reports where
the person is, and lands. Everything here is simulated, apart from one comparison on photographs of a
real forest that other people took.

[![The drone over the forest. Click to download and view the video](docs/billeder/film.jpg)](docs/billeder/film.mp4?raw=true)

*The film (57 seconds, with sound): one flight over the simulated forest from seed 2063, and the persons in
30 other forests. The orange boxes are the drone's own. What is seen from outside is drawn afterwards, along the
track the drone flew. The voice is computer generated.*

## What the drone does today

It takes off, searches 200 x 200 m of forest with 300 trees per hectare from 40 m, flies back to look at each find from
25 m, reports and lands, all on its own. A detector that we trained looks for people in every picture. "Found" means within
3 m of the middle of the body.

| | Flights | Landed | Persons found | False alarms per flight |
|---|---|---|---|---|
| forest | 30 | 30 | 30 of 30 | 0 (3.3 before the second look) |
| 30 other forests, with a rucksack, rubbish sacks, a chair and a tent left in each | 30 | 30 | 30 of 30 | 0.2 (4.3 before) |

The detector was trained in other forests from the same program, so this shows that the whole search works, on an RTX 3070
on the ground. It does not show how well it would do in a real forest. In the first row it was the detector before the one
used now.

**A second look.** With `--look-again` the drone flies back to each find after the search, goes from 40 m
down to 25 m, and flies around it in a square of 12 x 12 m. A find is dropped if the detector is not sure
enough on average over those pictures. The limit was chosen in 100 practice forests: 0.2 for the detector of
the first row, 0.1 for the one used now. In the 30 forests with nothing left in them it dropped all 100 false
alarms and none of the 30 persons. With so few, up to 4 % of the false alarms could
still get through and up to 11 % of the persons could be lost (95 % limits). Nearly all of the 30 were easy to
see for the search, so this says little about people who are hardly visible. It takes two and a half to four
minutes more in the air. It is safe only because the tallest tree here is known to be 20 m.

The drone looks at the find it is most sure of first, and then at the others. On all the flights in the table it
flew to the nearest one first. Calculated from where the finds of the 30 newest flights lay, the person is then
the first place on 28 of them instead of 7, and is confirmed after 65 seconds on average instead of 107. The
whole second look takes about 55 seconds more. Five flights have been flown that way, and the drone was at the
person first on all of them. There is one more change since the flights in the table: a find is judged only when
the drone has been at all four corners around it. More in `docs/resultater/ekstra-kig.md` (Danish).

![Six finds in one forest, from the search and from the second look](docs/billeder/ekstra-kig.jpg)

*The flight that was closest to losing its person, seed 2039. Above: each find as the search saw it from 40 m,
and how sure the detector was. Below: the clearest picture from 25 m, and how sure it was on average. The
person is on the far right, nearly hidden from 40 m.*

**Without the leaves.** On the second look the drone gets about 80 pictures of each find, from all sides. Laid on
the ground, the leaves are in a new place in each of them, but someone who lies still is not. So for each point the
program takes the colour that most of the pictures agree on. The ground station shows the result for each find:

![Three of 65 pictures, the mean of them all, and what most of them agree on](docs/billeder/uden-blade.jpg)

*Seed 2063. More than half of the person is hidden in 50 of these 65 pictures. All five are made equally much lighter.
`python3 vision/see_through.py FLIGHT-FOLDER --beside docs/billeder/uden-blade.jpg`*

This picture is for whoever has to decide whether to go there. The drone itself still judges the single pictures.

**A person or a thing.** With no person in the forest but a thing in the same place, in the colours of the
jackets, our first detector reported a person at 91 of 100 rucksacks. As it came, before our
training, it did so at 9. So it had learned to find what does not belong in the forest. We trained it
again with 300 more forests that had a thing in them and nobody to find, and wrote down beforehand what the new
model had to manage. Then both looked at 100 other forests, once with each of these in the same place:

| Reported as a person | Before | Now |
|---|---|---|
| the usual person | 99 of 100 | 99 of 100 |
| a figure neither was trained on | 97 of 100 | 94 of 100 |
| a rucksack | 95 of 100 | 31 of 100 |
| a tarpaulin | 77 of 100 | 21 of 100 |
| rubbish sacks, a folding chair and a tent, which neither was trained on | 245 of 300 | 67 of 300 |
| a heap of the figure's own parts | 98 of 100 | 93 of 100 |

The drone now flies with the new one. It still takes about one thing in four for a person, and blue things most
often: 42 of the 66 blue sacks, chairs and tents, and 25 of the 234 in other colours. The rule allowed 3 fewer
of the figure it was not trained on, and it lost exactly 3, so it may be slightly worse at people who look
different.

Then the drone flew over 30 new forests with one person, a rucksack, rubbish sacks, a folding chair and a tent in
each. The search took 19 of the 120 things for a person, and 6 were left after the second look: 5 of the 12 blue
ones and 1 of the 108 others, a brown rucksack with a blue mat. One figure in four wears blue trousers, and no
bush, stone or tree is blue. That may be why, but we have not tested it. All 30 persons were found and kept. No
thing lay closer to the person than 12 m, so a rucksack right beside its owner is not tested.

On 263 photographs of a quarry that no training used, the new model finds 91 % of 548 persons with one false
alarm for every ten pictures, the one before it 93 % and the untrained one 82 %. There are no trees in those
photographs.

## Which method finds most?

The question that the project began with: when the trees get denser, what finds people best?

- **A**: look for the person in each picture alone
- **B**: look in each picture, and add up the finds at the same spot on the ground
- **C**: lay the pictures on top of each other on the ground first, and look once (airborne optical
  sectioning)

![One picture, all pictures of the place combined, and the same place without trees](docs/billeder/skoven.png)

*A simulated forest from seed 8, 300 trees per hectare. Left: one picture, where a third of a person in a
yellow jacket can be seen. Middle: all pictures of the place averaged on the ground. Right: the same place
without trees.*

100 simulated forests at each density, with the camera moved along a line at
40 m. Each method has a threshold that gave at most one false alarm per hectare in 200 other forests.

| Trees per hectare | A | B | C |
|---|---|---|---|
| 0 | 57 % | 57 % | 50 % |
| 100 | 51 % | 44 % | 38 % |
| 200 | 43 % | 39 % | 34 % |
| 300 | 43 % | 35 % | 29 % |
| 400 | 39 % | 33 % | 23 % |
| 600 | 35 % | 25 % | 15 % |

With 100 forests each number can be about 10 points off. The false alarms in these forests were 0.9 to
2.0 per hectare.

Before measuring we wrote down one question: the mean at 300 and 400 trees per hectare. A found 41 %,
B 34 % and C 26 %. A is 7 percentage points ahead of B (95 % interval 1 to 14), and that lead is
uncertain: over the practice forests as well it is 2 points and could be chance. C came last both times.
A wins on people who are nearly hidden, where one glimpse of a jacket is enough and an average washes it
out. Clothes matter more than the method: blue, red and yellow jackets are nearly always found by A;
black, brown and green ones almost never by any of them.

**Whole flights with the colour detector.** The first flights used method A with a detector that only looks for odd colours
(RX), and had no second look. The forests have 300 trees per hectare.

| | Flights | Landed | Persons found | False alarms per flight |
|---|---|---|---|---|
| open field, no trees | 20 | 20 | 19 of 20 | 0.25 |
| forest, no trouble | 30 | 30 | 16 of 30 | 6.5 |
| the same forests with the trained detector | 30 | 30 | 30 of 30 | 4.0 |
| wind, 8 m/s | 10 | 10 | 5 of 10 | 7.1 |
| dim light, a quarter of the light | 10 | 10 | 5 of 10 | 3.7 |
| two persons | 10 | 10 | 9 of 20 | 5.6 |
| three persons | 10 | 10 | 14 of 30 | 6.0 |
| low battery, flies home early | 5 | 5 | 2 of 5 | 4.4 |
| lost connection, flies home early | 5 | 5 | 1 of 5 | 3.4 |

A person who was found was reported 0.26 m from the right place (median of 16, at most 0.54 m). The jacket
decided it: on the 30 forest flights without trouble all 16 in red, yellow, white or blue were found, and
none of the 14 in green, brown, black or grey. The trained detector found all 30, those 14 too, 0.15 m from
the right place (median, at most 0.63 m). It has been trained in other forests from the same program, so the
row shows that it keeps up in the air, on an RTX 3070 on the ground, and that the whole search works with it.
It does not show how well it would do in a real forest.

Thirteen more flights were disturbed: the computer was busy, the graphics card failed, or the disk was full.
They were flown again and do not count (`docs/forsoeg.md`). The rows with trouble fly ten of the same
forests, or five of them, and in wind and dim light the same five persons were found as without. Ten flights
can only show a collapse, not a small difference.

"Found" means within 3 m of the middle of the body.

**With a trained detector instead of the colour detector.** RF-DETR Nano, trained further on photographs of
people seen from a drone (SARD) and on 300 other simulated forests, with the same pictures and rules as
above, at 300 and 400 trees per hectare:

| Detector | A | B | C |
|---|---|---|---|
| colour (RX) | 41 % | 34 % | 26 % |
| RF-DETR Nano as it comes | 56 % | 39 % | 21 % |
| trained on real photographs | 14 % | 11 % | 15 % |
| trained on simulated forests | 98 % | 97 % | 75 % |
| trained on both | 97 % | 97 % | 76 % |

The high numbers are for this simulator only. The detector was trained in forests from the same program, with
the same figure in the same set of clothes. On a figure it had never seen, curled up and from 1.2 to 1.95 m,
it found 98 of 100 as well. On another forest floor under a lower sun it also found 98 of 100, with about
five times as many false alarms.

**On photographs of a real forest** (20 sets of ten pictures, 35 persons, by Nathan, Kurmi, Schedl and
Bimber, CC BY, https://zenodo.org/records/5680949) B found 22, C 20 and A 18 with at most one false
alarm in all. The order is not the one from the simulator, and 35 persons are too few to settle it.

## How it works

1. `flight/` (C++, MAVSDK) plans parallel tracks over the area and sends them to the flight software PX4,
   which flies them in the simulator Gazebo.
2. `vision/finder.py` looks at each picture while the drone flies. It scores how much every pixel differs
   from its surroundings (RX), or how sure the trained detector is of a person, places the score on the
   ground from the drone's own position and tilt, and reports a spot when it has left the picture.
   With `--look-again`, `vision/second_look.py` judges each find again from lower down before the landing.
3. `vision/measure.py` compares the finds with the right answers after the landing. Nothing before that
   step can read them.
4. `ground/` (TypeScript, React) replays a flight, or follows one that is in the air. On the camera
   picture it draws a box around what the drone itself takes for a person. Beside each find is the chance that
   it is one: how often a find with that score was a person on 15 of the flights (`vision/chance.py`). When the
   drone has looked again, its answer stands there instead. It can also show where the person is, which the drone never knows.

The parts share files. One flight is one folder with the route, the pictures, the finds and PX4's own log.

## Run it

It needs Ubuntu 24.04 (a Distrobox box is fine) and a graphics card. `START_HER.md` (Danish) has the
installation step by step.

```
scripts/run --world field --mission search --seed 1            # one search over an open field
scripts/run --world forest --density 300 --mission search --seed 1   # add --detector trained for the model
                                                               # and --look-again for the second look
scripts/ground                                                 # http://localhost:8130
scripts/make-film FLIGHT-FOLDER film.mp4                       # the film, when the flights are flown
scripts/reproduce                                              # the tables above, from the raw results
```

## What it does not show

- Nothing here has flown outside a simulator, and nothing here says how many people a real drone would find.
- The forest has flat ground, two tree models, one sun, no leaves that glitter, and people who lie still.
- The detector still takes some things for a person, mostly blue ones, and the second look asks the same
  detector.
- Every false alarm in the comparison was a bush or a stone that we placed there, in one plain colour.
  With other clutter the order of A and B could change.
- The simulated position is about 0.2 m wrong. A real satellite receiver is metres wrong. With
  the same pictures and a position 1.7 m wrong each way, 14 of the 30 persons were found instead of 16, and
  the median error was 1.25 m instead of 0.26 m.
- The colours of the clothes are drawn from a list, so the share found depends on that list.

## Made with work by others

- The photographs of a real forest: Nathan, Kurmi, Schedl and Bimber, CC BY, https://zenodo.org/records/5680949.
  One cut-out of them is in `docs/billeder/rigtig-skov.png`.
- SARD, the photographs of people seen from a drone: CC BY 4.0, https://zenodo.org/records/24034563. Used
  for training and testing, and not shown here.
- The trees are models by OpenRobotics (CC0), and the drone is PX4's x500 (BSD-3).
- The voice in the film is made with ElevenLabs (https://elevenlabs.io).
- The rest, with licences, is in `docs/research/06-billeder-og-licenser.md` (Danish).

## Documents (Danish)

- `PLAN.md`: the phases, `PROGRESS.md`: how far it is, `DECISIONS.md`: what was chosen and why
- `docs/koden/`: how the code works, part by part. Begin with `00-overblik.md`
- `docs/resultater/`: the numbers, how they were made, and the raw results
- `docs/forsoeg.md`: what did not work
- `docs/research/`: sources, formulas and licences
