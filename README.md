# Seekwing

A simulated drone that searches a forest for a missing person on its own. It looks for people in every picture as it
flies, goes back for a closer look at whatever it finds, reports the position and lands.

![The drone flies over the forest, draws a box around a person, and the leaves above them disappear when the pictures are put together](docs/pictures/search.webp)

*Seed 3083, sped up. The orange box is the drone's own.*

**[Play the whole flight in the browser](https://teksen42.github.io/seekwing/)**, or [download the film](docs/pictures/film.mp4?raw=true): one
minute, with sound, 39 MB.

## Results

**On 76 flights over 76 simulated forests it had never seen, the drone found 80 of 81 missing people and landed every time.**

| | People found |
|---|---|
| **lying down** (30 flights) | **30 of 30** |
| lying down, rucksack right beside them (6 flights) | 6 of 6 |
| lying down, under trees of up to 30 m (6 flights) | 6 of 6 |
| lying down, three people missing (5 flights) | 15 of 15 |
| lying down, wind of 8 m/s with gusts (6 flights) | 6 of 6 |
| lying down, a quarter of the light (6 flights) | 5 of 6 |
| standing (6 flights) | 6 of 6 |
| walking (6 flights) | 6 of 6 |
| nobody missing (5 flights) | nobody reported |

- **Rucksacks** are reported as bags whose owner may be near: 62 of 70. Each forest also contained rubbish sacks, a folding chair
  and a tent.
- **Position.** Half of the people lying down alone were reported within 10 cm, and all within 21 cm.
- **False alarms.** One on the 76 flights: a red folding chair half hidden under a tree.
- **Before these flights** the same detector flew over 134 other forests. The drone found 143 of 150 people there and gave four false
  alarms, all of them folding chairs half hidden by leaves.

[All flights, with uncertainty, failures and raw data](docs/results/flights-over-the-forest.md). `scripts/reproduce` counts the tables again.

## How it works

1. **Search.** The drone flies parallel tracks at 40 m over 200 × 200 m of forest. A detector, RF-DETR Nano, which I trained further on
   simulated forests and real drone photographs, looks at every picture. Each hit is turned into a place on the ground from the drone's own
   position and tilt, and is called a find.
2. **Second look.** From 40 m a person under a tree can be a few coloured spots, and so can a rucksack. So the drone returns to each
   find, measures the treetops, drops to just above them and flies a small square. The find only counts if the detector is sure enough on
   average over about 70 pictures from all sides.
3. **Second search.** If no find is a person, the drone searches once more, midway between the first tracks. On these flights that
   found two people who walked.
4. **Report.** The ground station shows the map, the camera picture and the finds, live or as a replay.

![The ground station: the route and the finds on a map, and the camera picture with a box around the person](docs/pictures/ground-station.jpg)

*Seed 3083. The drone has gone back to its surest find and looks at it from 25 m. Yellow is what it takes for a bag.*

![Three finds in one forest, from the search and from the second look](docs/pictures/look-again.jpg)

*Seed 2520. Top: three finds from 40 m, with the detector's score. Bottom: the same from 25 m, with the average score. The person is on
the right, and the find in the middle is a rucksack.*

As the drone moves, the leaves shift from picture to picture, but a person lying still does not. The colour that most of the pictures
agree on removes the tree. The ground station shows this picture to whoever has to judge the find:

![Three of 132 pictures, the mean of them all, and what most of them agree on](docs/pictures/without-leaves.jpg)

| Folder | |
|---|---|
| `flight/` | plans and flies the route: C++, MAVSDK, PX4 |
| `vision/drone/` | what looks at the pictures during a flight: the detector, the positions and the second look: Python |
| `vision/simulator/`, `vision/flights/` | make the forests, start the flights and count the results: Python |
| `vision/training/`, `vision/experiments/`, `vision/film/`, `vision/tests/` | train the detector, compare the methods, make the film and test it all |
| `ground/` | the ground station: TypeScript, React |

The simulator is Gazebo. One flight is one folder of files. The file with the right answers is opened only when the flight is over.

## Is one picture enough?

The project began with a question: is it better to look in each picture alone, to add up weak finds at the same spot, or to lay the
pictures on top of each other first (airborne optical sectioning)? In these forests one picture at a time is enough. It found 97 % of
the people, and so did adding up, but with more false alarms. The combined picture found 76 %. It fell behind where a person is visible
in only a few pictures, because averaging washes them out ([the comparison](docs/results/trained-model.md)). On photographs of a real
forest, with a simple colour method, adding up found the most: 22 of 35 people without a false alarm, against 20 for the combined
picture and 17 for one at a time ([results](docs/results/real-photographs.md)).

## Run it

You need an NVIDIA graphics card and Ubuntu 24.04, or a box with it, made with Distrobox. [`START_HERE.md`](START_HERE.md) has the
installation and the [trained model](https://github.com/Teksen42/seekwing/releases).

```
scripts/run --mission square --seed 1 --window     # a short flight you can watch
# a whole search, about ten minutes. --left puts a rucksack, rubbish bags, a folding chair and a tent in the forest
scripts/run --world forest --density 300 --mission search --seed 1 --left --detector trained --look-again --search-twice --faster 3
scripts/ground                                     # the ground station, at http://localhost:8130
```

## Limits

- Everything except the photographs is simulated: flat ground, two kinds of tree and one sun. The detector was trained in other forests from
  the same program. Over another forest floor and under another sun, an earlier detector gave about five times as many
  false alarms ([results](docs/results/trained-model.md)).
- The simulated position is more precise than an ordinary satellite receiver gives. With an error of 1.7 m each way, finds were 1.25 m
  off instead of 0.26: the median of 30 flights that searched by colour
  ([results](docs/results/earlier-flights.md#if-the-drone-is-more-wrong-about-its-position)).

## More

[How the code works](docs/code/00-overview.md) · [Results](docs/results/flights-over-the-forest.md) ·
[Decisions](docs/decisions.md) · [Problems along the way](docs/attempts.md) · [Sources](docs/research)

**Work by others:** [RF-DETR Nano](https://github.com/roboflow/rf-detr) (Apache-2.0). Training photographs from
[SARD](https://zenodo.org/records/24034563) by Sasa Sambolek and Marina Ivasic-Kos ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
[Photographs of a real forest](https://zenodo.org/records/5680949) by Nathan, Kurmi, Schedl and Bimber
([CC BY 3.0 AT](https://creativecommons.org/licenses/by/3.0/at/)), one of them cut out and made lighter in `docs/pictures/real-forest.png`.
Trees by OpenRobotics (CC0), drone from PX4 (BSD-3), voice in the film by ElevenLabs (https://elevenlabs.io).
[The full list](docs/research/06-pictures-and-licences.md).

**Licence:** [MIT](LICENSE) for what I made: use it as you like, as long as my name and the licence text follow. The trained model is
Apache-2.0.
