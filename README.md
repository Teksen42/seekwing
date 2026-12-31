# Seekwing

A simulated drone that searches a forest for a missing person on its own. It flies over the trees with an ordinary
colour camera, looks for people in every picture as it flies, goes back for a closer look at whatever it finds, reports
the position and lands.

[![The drone over the forest. Click to download and view the video](docs/pictures/film.jpg)](docs/pictures/film.mp4?raw=true)

*One minute, with sound. One flight over the simulated forest from seed 2063, then the person in each of 30
other forests (seeds 2510-2539). The orange boxes are the drone's own. The outside views were rendered afterwards along the track it
flew. The flight is sped up, some pictures are brightened, and where leaves cover the person, the most hidden pictures are
shown first. The voice is computer generated.*

## Results

**On 100 flights over 100 simulated forests it had never seen, the drone found 113 of 120 missing people, raised no false alarms, and landed
every time.** Each forest also contained a rucksack, a heap of rubbish sacks, a folding chair and a tent.

| | Flights | People found | False alarms |
|---|---|---|---|
| **person lying down** | **30** | **28 of 30** | **0** |
| with their rucksack right beside them | 10 | 9 of 10 | 0 |
| under trees of up to 30 m | 10 | 10 of 10 | 0 |
| three people missing | 10 | 30 of 30 | 0 |
| wind of 8 m/s with gusts | 10 | 10 of 10 | 0 |
| a quarter of the light | 10 | 10 of 10 | 0 |
| standing | 10 | 9 of 10 | 0 |
| walking | 10 | 7 of 10 | 0 |

- A rucksack is reported as a bag whose owner may be near: 77 of the 90 that lay by themselves, and 10 other places.
- The reported position was 11 cm from the middle of the body (median of the 30 flights with one person lying down, 17 cm at most).
- Searching 200 x 200 m with 300 trees per hectare, measuring the trees and checking every find, takes about 22 minutes.

"Found" means reported within 3 m of the person or, if they were walking, of where they were when the picture was taken. 113 of 120 means
that the true rate over a mix like this is between 88 and 97 % (95 % confidence interval).
The last five rows were flown just before the final adjustments of the second look, and counted again with the new limits they give the same.
The second and third rows were flown in new forests after two corrections. The 20 flights that led to them, with 19 of 20 people found and one
false alarm, are on [the results page](docs/results/flights-over-the-forest.md).
On one flight the detector did not start. The drone landed, and the person counts as not found. Now it waits for the detector before it takes off.

```
~/drone-build/venv/bin/python -m vision.flights.evaluate --read docs/results/flights/{lying-final,beside-final,tall-trees-final,three-persons-bags,wind-bags,dim-light-bags,standing-bags,walking-bags}.jsonl
```

## A second look

From 40 m, a person under a tree can be a few coloured spots between the leaves, and so can a rucksack. So after the search
the drone returns to each find, the most likely one first, and flies a 12 x 12 m square around it at 40 m to measure the treetops.
Then it drops to 6-8 m above the tallest, but never below 25 m, and flies the square again. The find only counts if the detector is
sure enough on average over about 70 pictures from all sides. On the 100 flights this removed 367 false alarms, and one
of the 114 people that the search had seen.

![Three finds in one forest, from the search and from the second look](docs/pictures/look-again.jpg)

*Seed 2520. Top: three finds as seen from 40 m, with the detector's score. Bottom: the clearest picture of each from 25 m, with the
average score. The person is on the right, and the find in the middle is a rucksack.*

On 27 of the 28 flights where it found somebody lying down, that person was the first place it returned to.
More in [`docs/results/second-look.md`](docs/results/second-look.md).

## Seeing through the leaves

As the drone circles, the leaves shift from picture to picture, but a person lying still does not. Taking the colour that most of the
pictures agree on at each point removes the tree and leaves the person:

![Three of 132 pictures, the mean of them all, and what most of them agree on](docs/pictures/without-leaves.jpg)

*Seed 2063. Three of the 132 pictures of the place, their mean, and the colour most of them agree on. All are brightened equally.*

The ground station shows this picture for each find, to help the person who has to judge it. The drone itself decides from the single
pictures.

## The detector

The detector is RF-DETR Nano, which I trained further on 14,525 pictures: simulated forests and real drone photographs. It runs on an
RTX 3070 on the ground, fast enough to keep up with the camera in the air.

- **People it was not trained on.** In 100 new forests it found a woman and a man modelled by others every time, and a figure built
  differently from the training figures 97 times.
- **Things that are not people.** Of 500 rucksacks, tarpaulins, rubbish sacks, chairs and tents in 100 new forests, it took 5 for a
  person, 4 of them rucksacks.
- **A rucksack is a clue.** Its owner may be near, so the detector has a name for bags too. It reports 88 of 100 rucksacks as a bag.
- **Real photographs.** On 263 drone photographs of a quarry it finds 92 % of the 548 people, with one false alarm for every ten
  pictures. It was trained on other photographs from the same collection, with similar people, but none from the quarry.

![Five finds in one forest, from the search and from the second look](docs/pictures/rucksack.jpg)

*Seed 2540. The rucksack lies 2 m from its owner. The drone reports the owner (first column) and rejects the rucksack (second column)
and three other places.*

More in [`docs/results/trained-model.md`](docs/results/trained-model.md).

## Which method finds the most people?

This is the question the project started with. As the trees get denser, is it best to

- **A**: look for the person in each picture alone,
- **B**: look in each picture and add up the finds at the same spot on the ground, or
- **C**: lay the pictures on top of each other first and look once (airborne optical sectioning)?

![One picture, all pictures of the place combined, and the same place without trees](docs/pictures/forest.png)

*Seed 8, 300 trees per hectare. Left: one picture, with a third of the person visible. Middle: all pictures of the place averaged.
Right: the same place without trees.*

**In these forests, looking in each picture alone is enough.** A and B found 97 % of the people and C 76 %, in 100 simulated forests at
300 and at 400 trees per hectare. Averaging washes out someone who is visible in only a few of the pictures. The rule for choosing a
method was written down before the numbers existed.

On photographs of a real forest, taken by Nathan, Kurmi, Schedl and Bimber, B came first and A last, but 35 people are too few to
settle the order. Both comparisons used an earlier version of the detector.

## How it works

1. `flight/` (C++, MAVSDK) plans parallel tracks over the area and sends them to the flight software PX4, which flies them in the
   simulator Gazebo.
2. `vision/drone/finder.py` runs the detector on each picture during the flight, works out where on the ground each hit is from the
   drone's own position and tilt, and reports a find once the place is out of view. `vision/drone/second_look.py` then judges each
   find from lower down.
3. `vision/flights/measure.py` compares the finds with the right answers after the landing. Nothing before this step can read them.
4. `ground/` (TypeScript, React) is the ground station: a map, the camera picture with the drone's boxes, and the list of finds. It
   replays a flight or follows one in the air.

![The ground station: the map with the track and the finds, the camera picture, and the list of finds](docs/pictures/ground-station.jpg)

*The flight in the film, seed 2063, during the second look. The first find is confirmed and the fifth is turned down.*

The parts share files. One flight is one folder with the route, the pictures, the finds and PX4's own log.

## Run it

You need an NVIDIA graphics card and Ubuntu 24.04, or another Ubuntu or Debian with Ubuntu 24.04 in a Distrobox box.
[`START_HERE.md`](START_HERE.md) has the installation step by step.

```
scripts/run --mission square --seed 1 --window                      # a short flight you can watch
scripts/run --world forest --density 300 --mission search --seed 1  # a search with the simple colour detector
scripts/ground                                                      # the ground station, at http://localhost:8130
scripts/reproduce                                                   # the tables, counted again from the raw results
```

With the trained detector, a search like those in the first row of the table is:

```
scripts/run --world forest --density 300 --mission search --seed 1 --left --detector trained --look-again
```

The trained model (122 MB) is a [separate download](https://github.com/Teksen42/seekwing/releases), and [`START_HERE.md`](START_HERE.md) says where to put it.
[`docs/results/trained-model.md`](docs/results/trained-model.md) shows how to train it yourself.
How to run the tests is in [`docs/code/00-overview.md`](docs/code/00-overview.md#the-tests).

## Limits

- Everything except the photographs is simulated. The forests have flat ground, two kinds of tree and one sun, and the detector was
  trained in other forests from the same program. With a different forest floor and a lower sun, an earlier detector gave about five times
  as many false alarms.
- The simulated satellite receiver is very precise: the drone's own position is 0.03 m wrong (median). With an error of 1.7 m each way, as
  from an ordinary receiver, the median error of the finds rose from 0.26 to 1.25 m, and 3 of 16 people were reported more than 3 m away
  (tested with an earlier detector).
- The detector was trained on single pictures and not on combined ones, which puts C at a disadvantage.
- The treetops are measured from the camera alone, and tall ones up to 4.2 m too low, so the drone keeps 6-8 m of air above them. On the
  100 flights it was never closer than 4.2 m to a treetop.
- Flights disturbed by the computer were flown again and do not count ([`docs/attempts.md`](docs/attempts.md)).

## Work by others

- Detector: [RF-DETR Nano](https://github.com/roboflow/rf-detr) (Apache-2.0), trained further here.
- Photographs of a real forest: [Through-Foliage Tracking with Airborne Optical Sectioning](https://zenodo.org/records/5680949) by
  Nathan, Kurmi, Schedl and Bimber, [CC BY 3.0 AT](https://creativecommons.org/licenses/by/3.0/at/). One cut-out, made lighter, is in
  `docs/pictures/real-forest.png`.
- [SARD](https://zenodo.org/records/24034563), photographs of people seen from a drone: Sasa Sambolek and Marina Ivasic-Kos,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Used for training and testing, and not shown here.
- Trees: OpenRobotics (CC0). Drone: PX4's x500 (BSD-3).
- Voice in the film: ElevenLabs (https://elevenlabs.io).
- The rest, with licences: [`docs/research/06-pictures-and-licences.md`](docs/research/06-pictures-and-licences.md).

## Documents

- [`START_HERE.md`](START_HERE.md): install it and fly
- [`docs/code/`](docs/code/00-overview.md): how the code works, part by part
- [`docs/results/`](docs/results/flights-over-the-forest.md): the numbers, how they were made, and the raw results
- [`docs/attempts.md`](docs/attempts.md): problems and ideas along the way, and what came of each
- [`docs/decisions.md`](docs/decisions.md): the most important choices and why. Every choice with its date is in the [log](docs/decision-log.md)
- [`docs/research/`](docs/research): sources, formulas and licences

## Licence

[MIT](LICENSE): anyone may use, change and share the code, also commercially, as long as the copyright line with my name and the text of
the licence go with it. It covers what I made myself. The trained model is Apache-2.0,
like the RF-DETR weights it started from. What others made is listed under "Work by others" and keeps its own licence.
