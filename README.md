# Seekwing (working name)

A simulated drone that searches a forest for a missing person on its own. It flies over the trees with an ordinary
colour camera, looks at every picture while it flies, goes down for a second look at what it found, reports the
position and lands.

[![The drone over the forest. Click to download and view the video](docs/billeder/film.jpg)](docs/billeder/film.mp4?raw=true)

*The film (one minute, with sound): one flight over the simulated forest from seed 2063, and the person
in each of the 30 forests in the first row below. The orange boxes are the drone's own. What is seen from outside, also the look
down at the person, is drawn afterwards along the track the drone flew. The drone decides from the single pictures. The one without
leaves is for whoever looks at its finds, and those where the person is hidden are put in first. The flight is shown faster than it
was, and some pictures are made lighter. The voice is computer generated.*

## What the drone does today

On 30 flights over 30 simulated forests that neither the drone nor its detector had seen before, it found the missing
person every time, reported nothing else, and landed. In each of them somebody had left a rucksack, rubbish sacks, a chair and
a tent.

| | Flights | Landed | Persons found | False alarms per flight |
|---|---|---|---|---|
| the person lies on the ground | 30 | 30 | 30 of 30 | 0 |
| their rucksack lies right beside them | 10 | 10 | 10 of 10 | 0 |
| the person stands | 10 | 10 | 10 of 10 | 0.2 |
| the person walks around | 10 | 10 | 9 of 10 | 0.1 |
| there is a wind of 8 m/s with gusts | 10 | 10 | 10 of 10 | 0 |
| there is a quarter of the light | 10 | 10 | 10 of 10 | 0 |
| three persons are missing | 10 | 10 | 30 of 30 | 0 |

- It searches 200 x 200 m with 300 trees per hectare from 40 m, in about 13 minutes with the second look.
- The reported position is 0.09 m from the middle of the body (median, at most 0.16 m, on the 30 flights).
- I trained the detector. It runs on an RTX 3070 on the ground, fast enough to keep up with the camera in the air.

"Found" means within 3 m of the middle of the body. Someone who walks is gone when the drone comes back.
The drone knows them by how they moved from picture to picture, and reports where they were last seen, which way they went and how
fast. For them "found" means within 3 m of where they were in the picture. The three false alarms in the table are all a rucksack.
The last three rows are ten forests that earlier versions had flown over, and the rest were new. With 30 of 30 the true share in
forests like these is at least 89 % (95 % limits).
`~/drone-build/venv/bin/python vision/evaluate.py --read docs/resultater/ture/{ting-ny,ved-siden,staaende-ny,gaaende-ny,vind-model,svagt-lys-model,tre-personer-model}.jsonl`

## A second look

With `--look-again` the drone flies back to each find after the search, goes from 40 m down to 25 m, and flies around it in
a square of 12 x 12 m. A find stays only if the detector is sure enough on average over some 80 pictures from all sides.
On the 30 flights this removed all 95 false alarms and none of the persons.

![Three finds in one forest, from the search and from the second look](docs/billeder/kig-igen.jpg)

*Seed 2520. Above: each find as the search saw it from 40 m, and how sure the detector was. Below: the clearest picture from
25 m, and how sure it was on average. From 40 m the person on the right is a few red spots between the leaves. In the middle is a rucksack.*

The drone goes to the find it is most sure of first. On all 30 flights that was the person, confirmed 63 seconds after the end
of the search on average (at most 83). More in `docs/resultater/ekstra-kig.md` (Danish).

**Without the leaves.** Laid on the ground, the leaves are in a new place in each picture, but someone who lies still is
not. For each point the program takes the colour that most of the pictures agree on, and the person comes out from under
the tree. The ground station shows this for each find. It is for the person who looks: the drone has decided from the single pictures.

![Three of 132 pictures, the mean of them all, and what most of them agree on](docs/billeder/uden-blade.jpg)

*Seed 2063. Three of the 132 pictures that show the place, their mean, and what most of them agree on, all made equally much lighter.
There are more than 80, because the drone also flew around another find 8 m away.
`~/drone-build/venv/bin/python vision/see_through.py FLIGHT-FOLDER --beside docs/billeder/uden-blade.jpg`*

## A person or a thing

A rucksack in a jacket colour looks a lot like a person from 40 m. So the detector was also trained on 300 forests with a
thing in them and nobody to find, and then on 5,253 more pictures, with people and bags where no two are alike. On the 30 flights
the search still marked 40 of the 120 things, and after the second look all 120 were let be: 30 rucksacks, 30 heaps of rubbish sacks,
30 folding chairs and 30 tents. In 100 more forests, photographed without flying, it reported 9 of 500 such
things, 8 of them rucksacks. When the rucksack lay 2 m from its owner, the drone still reported only the owner:

![Five finds in one forest, from the search and from the second look](docs/billeder/rygsaek.jpg)

*Seed 2540. The first two are the person and the rucksack beside them. `scripts/reproduce` prints the 9 of 500, and the 100 and 98 of 100 below.*

## Someone it has never seen

The detector was trained on people of many heights, in many clothes, who lie, sit and stand. It was also tried in 100 new
forests on figures that it was never trained on. After the second look it reported a woman and a man modelled by others 100 times of
100, and a figure that I put together in another way 98 times. On 263 photographs of a real quarry it finds 91 % of 548 persons, with
one false alarm for every ten pictures. It was trained on other photographs from the same collection, but on none from the quarry. More in
`docs/resultater/traenet-model.md` (Danish).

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

The answer in these forests: **looking in each picture alone is enough, and laying them on top of each other first finds
fewest.** A and B found 97 % of the persons and C 76 %, with an earlier detector, in 100 simulated forests
at 300 and at 400 trees per hectare. An average washes out someone who can only be glimpsed in a few of the pictures.

On photographs of a real forest that others took (by Nathan, Kurmi, Schedl and Bimber, CC BY,
https://zenodo.org/records/5680949) B came first and A last, but 35 persons are too few to settle the order (tried with an
earlier detector). More in `docs/resultater/` (Danish), and `scripts/reproduce` makes the tables from the simulator again
from the raw results.

## How it works

1. `flight/` (C++, MAVSDK) plans parallel tracks over the area and sends them to the flight software PX4,
   which flies them in the simulator Gazebo.
2. `vision/finder.py` looks at each picture while the drone flies. It takes how sure the detector is of a person at
   every pixel, places it on the ground from the drone's own position and tilt, and reports a spot when it has left the
   picture. Then `vision/second_look.py` judges each find again from lower down before the landing.
3. `vision/measure.py` compares the finds with the right answers after the landing. Nothing before that
   step can read them.
4. `ground/` (TypeScript, React) replays a flight, or follows one that is in the air. On the camera
   picture it draws a box around what the drone itself takes for a person. Beside each find is the chance that
   it is one: how often a find with that score was a person on 15 of the 30 flights (`vision/chance.py`). When the
   drone has looked again, its answer stands there instead. It can also show where the person is, which the drone never knows.

The parts share files. One flight is one folder with the route, the pictures, the finds and PX4's own log.

## Run it

It needs Ubuntu 24.04 (a Distrobox box is fine) and a graphics card. `START_HER.md` (Danish) has the
installation step by step.

```
scripts/run --world forest --density 300 --mission search --seed 1 --left --detector trained --look-again
                                                               # one search as in the first row. The trained model is
                                                               # not in here: docs/resultater/traenet-model.md makes it
scripts/ground                                                 # http://localhost:8130
scripts/make-film FLIGHT-FOLDER film.mp4                       # the film, from the folder of the flight in it
scripts/reproduce                                              # the tables, from the raw results
```

## What the numbers rest on

- Everything is measured in simulation, apart from the photographs.
- The forest has flat ground, two tree models and one sun, and the detector was trained in other forests from the same
  program.
- The detector was trained on single pictures and not on combined ones, which is to the disadvantage of C.
- The drone's own position is 0.03 m wrong (median, at most 0.3 m). With 1.7 m each way, as from an ordinary satellite receiver, the finds lay
  1.25 m from the right place instead of 0.26 m (median), and some more than 3 m (tried with an earlier detector).
- The drone measures the treetops at each find from 40 m before it goes down, and stays 6 m over the tallest one it measured. The
  flights in the first table were flown just before that, always from 25 m, over trees of up to 20 m. It now takes about 50 s more
  for each find (two test flights).
- Flights that were disturbed by the computer were flown again and do not count (`docs/forsoeg.md`).

## Made with work by others

- The photographs of a real forest: Nathan, Kurmi, Schedl and Bimber, CC BY, https://zenodo.org/records/5680949.
  One cut-out of them is in `docs/billeder/rigtig-skov.png`.
- SARD, the photographs of people seen from a drone: CC BY 4.0, https://zenodo.org/records/24034563. Used
  for training and testing, and not shown here.
- The trees are models by OpenRobotics (CC0), and the drone is PX4's x500 (BSD-3).
- The voice in the film is made with ElevenLabs (https://elevenlabs.io).
- The rest, with licences, is in `docs/research/06-billeder-og-licenser.md` (Danish).

## Documents (Danish)

- `PLAN.md`: the phases, `DECISIONS.md`: what was chosen and why
- `docs/koden/`: how the code works, part by part. Begin with `00-overblik.md`
- `docs/resultater/`: the numbers, how they were made, and the raw results
- `docs/forsoeg.md`: what did not work
- `docs/research/`: sources, formulas and licences
