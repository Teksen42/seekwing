# The drone searches

`finder.py` is the drone's search program. It runs while the drone flies, and writes down each find.

| Function | What it does |
|---|---|
| [`finder.py`](../../vision/drone/finder.py) `main` | reads new lines from the drone and the camera and hands them to `Finder` |
| [`finder.py`](../../vision/drone/finder.py) `Finder` | judges each picture in the search or in the second look, and writes `finds.jsonl` and `seen.jsonl` |
| [`finder.py`](../../vision/drone/finder.py) `look_for_people` | RX on one picture |
| [`finder.py`](../../vision/drone/finder.py) `Search` | candidates and finds. `decide` settles them when the place is out of the picture |
| [`spots.py`](../../vision/drone/spots.py) `person_like` | removes spots that do not have the length and the colours of a person |
| [`ground_map.py`](../../vision/drone/ground_map.py) `GroundMap` | the map of the field with the sum and the count for each cell |
| [`coverage.py`](../../vision/flights/coverage.py) `seen_share` | how large a part of the field the camera has seen |
| [`evaluate.py`](../../vision/flights/evaluate.py) `main` | flies many seeds and counts. With `--read` it makes the table from flights that have already been flown |

## Back and forth, so that everything is seen

At a height of 40 m a picture is 37 m wide. The tracks are 28 m apart, so two neighbouring pictures overlap by 9 m:

```
      track 1       track 2       track 3
         |<-- 28 m -->|<-- 28 m -->|
|<---- 37 m ---->|
              |<---- 37 m ---->|
                            |<---- 37 m ---->|

the field is 200 x 200 m = 8 tracks = 1,796 m, and at 4 m/s that is 449 seconds
```

The overlap is a reserve. If the drone tilts 5 degrees to the side, the picture moves `40 · tan(5°) = 3.5 m`.

The field is divided into cells of 1 × 1 m. For each cell the pictures that show it are counted, using the *true* position of the drone. On the flight with seed 1 all 40,000 cells were seen, the worst one in 13 pictures, and the search took 500 seconds (`scripts/run --world field --mission search --seed 1`). The extra seconds go to braking and turning: there are 14 turns between the 8 tracks.

## Searching while it flies

For each new picture, `finder.py` does this:

1. RX gives each pixel a number for how much its colour stands out (`02-three-ways-to-search.md`).
2. On the open field, spots that cannot be a whole person are set to 0. In the forest a whole person can seldom be seen, so there this step is skipped.
3. The numbers are put on a map of the field, at the place where the pixel hits the ground. The cells are 10 × 10 cm, and each cell remembers the sum, the highest number and the number of pictures. The field uses the mean (method B) and the forest the highest number (method A).
4. A cell that has been in at least 10 pictures and is above the limit is a **candidate**. It is settled when the drone has flown past and the cell is out of the picture. If it is still above the limit then, it is a **find** and is written down with north and east. The search program waits because a bush can look like a person from one side and not from another, and the last pictures must count too.

The method and the limit are in `SETTINGS` and `TRAINED` in `finder.py`:

| Searches over | With | Method | Limit |
|---|---|---|---|
| field | RX | B | 35 |
| forest | RX | A | 65.5 |
| both | the trained model | A | 0.58 for a person, 0.61 for a bag |

The program only gets what a real drone has: the pictures, and the position that the drone itself believes in. The right answers are in a file that it never opens. `measure.py` reads that file after the landing.

## Why RX was not enough

RX finds everything that is different. On a field that includes stones, tree trunks, bushes and benches. But the height is known, and with it the size of what the camera sees: one pixel is `40 m / 686 = 5.8 cm`. The things are built like this (`vision/simulator/things.py`):

| Thing | Length | Colours |
|---|---|---|
| stone | 0.3-1.2 m | one |
| tree trunk | 2-5 m | one |
| bush | five tufts, together 1-2.4 m | one, in several shades |
| bench | 1.7 m | one, but with deep shadow under it |
| person who lies down | 1.7 m | jacket, trousers and skin |

In the picture everything becomes 10-30 cm longer, because the shadow and the half pixels at the edge are included: a person measures 1.8-2.05 m. The rule became: 1.45 to 2.25 m long, and more than one colour. The length removes stones and trunks. The colours remove most bushes and benches, but not all.

The rule only fits someone who lies down. A person who sits is about 1 m long seen from above and will probably be rejected. That has not been tested.

The rule was chosen on fields 120-128, and the limit on fields 100-139. The numbers below are from fields 0-19, which the search program has not been adjusted to.

## The result

| Fields 0-19 | Found | Error, median | Error, largest | False alarms per flight | Time to the find, median |
|---|---|---|---|---|---|
| 20 simulated flights | 19 (76-99 %) | 0.30 m | 0.46 m | 0.25 | 266 s |

`bash scripts/evaluate --world field --seeds 0-19 --at-once 1 --faster 4 --out FILE`. The numbers for each flight are in `docs/results/flights/open-field.jsonl`. All 20 flights landed, and the whole field was seen in all of them. Field 18 is on film in `docs/pictures/field-18.mp4`.

**The one person who was not found** lay on field 6 with a green jacket and black trousers. Anyone who looks at the picture sees the person at once, but RX only knows colours that stand out, and green on grass does not. On the practice fields, too, brown, green and black jackets were the first to be missed when the limit was raised.

**The five false alarms** are all benches. They have the right length, and the shadow under the seat looks like a pair of dark trousers.

**Two fields were flown more than once.** When the computer is busy with something else, the simulator can fall behind, or the drone is not allowed to take off. That says nothing about the drone, so the flight is flown again. The rule for this only looks at the speed of the simulator and at the log, never at what was found. Field 2 was flown three times and field 3 twice.

**It is easier than reality.** The field is flat, and the person lies still at least 5 m from the edge and 3 m from other things. The simulator's GPS is only a few centimetres wrong, and the drone was at most 0.4 m wrong about where it was. A real GPS can be several metres wrong. That is tested in `09-when-something-goes-wrong.md`.
