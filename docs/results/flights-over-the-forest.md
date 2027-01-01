# Whole flights over the forest

On 76 flights over 76 new forests the drone found 80 of 81 missing people, with 1 false alarm, and landed every time.

Everything is simulated. The drone takes off, searches 200 × 200 m of forest with 300 trees per hectare, looks at each find again, reports what it is sure of, and lands. It knows only the pictures from the camera and its own position. A person is found when a find lies at most 3 m away. If the person walks, it is 3 m from where they were when the picture was taken.

## The flights

Flown on 31 December 2026 and 1 January 2027 with one and the same version of the drone. No detector had seen the forests, and no limit was set in them. In each lay a rucksack, rubbish sacks, a folding chair and a tent. What to fly and what was to count was [written down beforehand](../decision-log.md) (numbers 159 and 162).

| Who is missing (seeds) | Flights | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms | In the air, median |
|---|---|---|---|---|---|---|---|
| lying down (3080-3109) | 30 | 30 | 30 of 30 (89-100 %) | 0.10 m | 0.21 m | 0 | 22 min |
| lying down, rucksack right beside them (3110-3115) | 6 | 6 | 6 of 6 (61-100 %) | 0.12 m | 0.14 m | 0 | 21 min |
| lying down, under trees of up to 30 m (3140-3145) | 6 | 6 | 6 of 6 (61-100 %) | 0.08 m | 0.14 m | 1 | 21 min |
| lying down, three people missing (3170-3174) | 5 | 5 | 15 of 15 (80-100 %) | 0.09 m | 0.20 m | 0 | 28 min |
| lying down, wind of 8 m/s with gusts (3150-3155) | 6 | 6 | 6 of 6 (61-100 %) | 0.11 m | 0.17 m | 0 | 22 min |
| lying down, a quarter of the light (3160-3165) | 6 | 6 | 5 of 6 (44-97 %) | 0.07 m | 0.10 m | 0 | 18 min |
| standing (3120-3125) | 6 | 6 | 6 of 6 (61-100 %) | 0.22 m | 0.30 m | 0 | 19 min |
| walking (3130-3135) | 6 | 6 | 6 of 6 (61-100 %) | 0.40 m | 0.84 m | 0 | 30 min |
| nobody is missing (3180-3184) | 5 | 5 | | |  | 0 | 35 min |

`python3 -m vision.flights.evaluate --read docs/results/flights/*-last.jsonl`, the rows "after the second look". The raw results are in [`flights/`](flights).

**What was turned down.** The search pointed at 315 places without a person. The second look turned down all but 1.

**Rucksacks.** 62 of the 70 rucksacks that lay by themselves were reported as a bag, whose owner may be near.

**Height.** For the second look the drone goes down to just above the treetops, 25-40 m up. It was at least 5.0 m above every tree in the usual forests, and at least 4.3 m over the tall ones.

## The second search

If no find is a person, the drone searches once more, midway between the first tracks ([how](../code/22-search-once-more.md)). It did so on 8 of the 76 flights: the five with nobody missing, and three where the first search had not found the person. It found two of those three, both walking (seeds 3133 and 3134), and gave no false alarm. That is what number 159 of the decision log asked for, so it stays. Without it the drone would have found 78 of 81. It took about 17 minutes more in the air (median of the 8).

The one person who was not found lay in a quarter of the light, in a green jacket (seed 3165). The drone saw them and went back, but the detector gave 0.20 on average, and the limit is 0.21.

## The flights before these

[The earlier flights](earlier-flights.md) have a page of their own: 134 flights with the same detector and limits found 143 of 150 people and gave 4 false alarms, and before them come those with earlier detectors, and with the first colour method. There are also the flights with low battery and a lost connection.

## What the numbers do not say

- The error in metres is the drone's own estimate of its position plus that of the finder, the program that looks for people. In the simulator the satellite receiver is only 2 cm wrong and is not delayed. An ordinary receiver is 1-2 m wrong.
- A folding chair can pass for a person when leaves hide most of it and what shows is cloth in the colour of a jacket. The false alarm here was a red one under a fir (seed 3144), and all 4 on [the flights before these](earlier-flights.md) were chairs too. The detector has never been trained on one.
- With few flights in a row of the table, only a breakdown can be seen. The uncertainty in each row says how much the number can be off.
- The wind pushes the drone, but the trees stand still.
- A quarter of the light is the same picture made darker. A real camera would choose a longer exposure time and give blurred pictures.

## Run it again

```
scripts/evaluate --world forest --density 300 --seeds 3080-3109 --faster 3 --detector trained --look-again --search-twice --left --out FILE
```

The other rows add `--beside`, `--tallest 30`, `--persons 3`, `--problem wind`, `--problem "dim light"`, `--who standing`, `--who walking` or `--persons 0`. A flight that was disturbed because the computer was busy is flown again. When that applies is written in `vision/flights/measure.py`.
