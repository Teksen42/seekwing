# Whole flights over the forest

On 100 flights over new forests the drone found 113 of 120 missing people, reported no false alarm, and landed every time. It found 28 of 30 who lay down alone, and everybody under tall trees, in wind, in dim light and when three people were missing.

Everything is simulated. The drone takes off, searches through 200 × 200 m of forest with 300 trees per hectare, reports what it finds, and lands. It knows only the pictures from the camera and its own position. A person is found when a find lies at most 3 m away. If the person walks, it is 3 m from where they were when the picture was taken.

A trained model does the searching, the trees at each find are measured, and each find gets a second look from just above them. The flights with earlier versions have [a page of their own](earlier-flights.md).

## The drone as it is now

Measured on 2026-12-30 and 31 with the model `trained-bags`. All forests were new, and in each lay a rucksack, rubbish sacks, a folding chair and a tent. What to fly and what was to count was written down beforehand (`docs/decision-log.md` numbers 142, 143 and 146-148).

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms | Time to the find, median |
|---|---|---|---|---|---|---|---|
| the person lies down (seeds 2900-2929) | 30 | 30 | 28 of 30 (79-98 %) | 0.11 m | 0.17 m | 0 | 639 s |
| the rucksack lies right beside the person (2960-2969) | 10 | 10 | 9 of 10 (60-98 %) | 0.08 m | 0.32 m | 0 | 644 s |
| trees of up to 30 m (2950-2959) | 10 | 10 | 10 of 10 (72-100 %) | 0.10 m | 0.22 m | 0 | 628 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/{lying,beside,tall-trees}-final.jsonl`, the rows "after the second look".

For somebody standing and walking, wind, dim light and three people, [the flights before these](earlier-flights.md) count for this version too. They were flown before the last changes to the second look, but counted again with the new limits and the rule for bags they give the same. Two changes cannot be counted again: at a few places the drone would now fly 2 m higher, and where it stays at 40 m, the pictures from the way around the next find no longer count (numbers 144 and 147).

**Together that is 100 flights:** 113 of 120 people, and no false alarm. The search pointed at 367 places without a person that the second look turned down. All flights landed. One more was cut off because the computer went to sleep (seed 2918). It was flown again and does not count.

**A flight without eyes.** On flight 2967 the program that looks at the pictures never got started. The drone flew the whole search without it and landed 0.01 m from where it began, but it reported nothing. By the rule from before the flights (number 69) such a flight counts, and the person counts as not found. It has no result file, so `evaluate.py` counts it as not landed. It has not happened again in 100 starts that were made to find out why (`docs/attempts.md`). Now the drone stays on the ground until the program is running (number 149).

**The two who lay down and were not found.** In forest 2909 the search did not see the person. In forest 2925 it did, but in the second look a tree trunk and a crown hid most of them. They got 0.207 as a person and 0.151 as a bag, which gives 0.177, and the limit is 0.21.

**Twenty flights that led to the last two changes.** Ten with the rucksack beside its owner (seeds 2930-2939) gave 9 of 10 people and one false alarm, a rucksack. Ten over trees of up to 30 m (2940-2949) gave 10 of 10 and no false alarm, but one passed only 1.8 m over a treetop. Both were corrected, and the ten and ten flights in the table are flown with the corrections. `python3 -m vision.flights.evaluate --read docs/results/flights/{beside-2930,tall-trees-2940}.jsonl`

**A folding chair can pass for a person.** That happened on none of the 100 flights, but on 4 of 34 later ones (2026-12-31, below), and with 2 of 100 chairs seen from fixed cameras in forests 2800-2899 (`scripts/reproduce`, the table for the rule about bags). Each time leaves hid most of the chair, and what showed was cloth in the colour of a jacket. The detector had never been trained on a chair.

| Later flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms |
|---|---|---|---|---|---|---|
| the person walks (seeds 3060-3069 and 3010-3019) | 20 | 20 | 20 of 20 (84-100 %) | 0.33 m | 0.65 m | 2 |
| the person stands (3050-3059) | 10 | 10 | 10 of 10 (72-100 %) | 0.20 m | 0.26 m | 1 |
| nobody is missing (3070-3073) | 4 | 4 | | | | 1 |

They were flown with the same detector and limits, and one addition that is not in the drone yet: if nobody is found, it searches once more, between the first tracks. That happened on 3 of the 30 flights with a person, and all three were then found. 70 flights were planned. They were stopped after 34, because the rule from before the flights allowed at most one false alarm, and more flights could not change that. `python3 -m vision.flights.evaluate --read docs/results/flights/{walking,standing,nobody}-again.jsonl`

**Height.** The drone was at least 4.9 m above every tree in the usual forests, and at least 4.2 m over the tall ones.

**When something goes wrong.** On two practice flights (seeds 6 and 7) the battery ran low and the connection was lost while the drone was down among the finds. Both times it flew home at 40 m and landed at most 0.05 m from where it started. With low battery it climbed there from 25 m by itself. With the lost connection it was already on its way up to the next find when PX4 took over.

## What the numbers do not say

- The error in metres is the drone's own estimate of its position plus that of the finder, the program that looks for people. In the simulator the satellite receiver is only 2 cm wrong and is not delayed. An ordinary receiver is 1-2 m wrong.
- With RX, half of the error is the way I measure: the right answer is the middle of the body, and the jacket lies 0.28 m from there. Measured to the jacket the median is 0.12 m.
- The time to the find covers only those who were found, and depends mostly on where on the route the person lies. The time that the computer spends calculating is not included.
- With ten flights in a row of the table, only a breakdown can be seen. Against 16 of 30, a row of ten has to end at 0, 1 or 10 found before the difference is certain.
- The wind pushes the drone, but the trees stand still.
- Dim light is the same picture with a quarter of the light. A real camera would choose a longer exposure time and give blurred pictures.
- The flights with RX end when the route is flown. Nobody looks at the finds again.

## Run it again

```
scripts/evaluate --world forest --density 300 --seeds 2060-2089 --faster 3 --detector trained --look-again --left --out FILE
scripts/evaluate --world forest --density 300 --seeds 2000-2029 --faster 3 --out FILE
scripts/evaluate --world forest --density 300 --seeds 2000-2029 --faster 3 --detector trained --out FILE
scripts/evaluate --world forest --density 300 --seeds 2000-2009 --faster 3 --problem wind --out FILE
```

The other rows are `--problem "dim light"`, `--persons 2`, `--persons 3`, and with `--seeds 2000-2004` it is `--problem "low battery"` and `--problem "lost connection"`. A flight that was disturbed because the computer was busy is flown again. When that applies is written in `vision/flights/measure.py`.
