# Whole flights over the forest

On 100 flights over new forests the drone found 113 of 120 missing people, reported no false alarm, and landed every time. It found 28 of 30 who lay down alone, and everybody under tall trees, in wind, in dim light and when three people were missing.

Everything is simulated. The drone takes off, searches through 200 × 200 m of forest with 300 trees per hectare, reports what it finds, and lands. It knows only the pictures from the camera and its own position. A person is found when a find lies at most 3 m away. If the person walks, it is 3 m from where they were when the picture was taken.

The drone as it is now comes first: a trained model does the searching, the trees at each find are measured, and each find gets a second look from just above them. After that come the version before it, the flights with earlier models, and with the first detector, RX, a method that looks for colours that stand out.

## The drone as it is now

Measured on 2026-12-30 and 31 with the model `trained-bags`. All forests were new, and in each lay a rucksack, rubbish sacks, a folding chair and a tent. What to fly and what was to count was written down beforehand (`docs/decision-log.md` numbers 142, 143 and 146-148).

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms | Time to the find, median |
|---|---|---|---|---|---|---|---|
| the person lies down (seeds 2900-2929) | 30 | 30 | 28 of 30 (79-98 %) | 0.11 m | 0.17 m | 0 | 639 s |
| the rucksack lies right beside the person (2960-2969) | 10 | 10 | 9 of 10 (60-98 %) | 0.08 m | 0.32 m | 0 | 644 s |
| trees of up to 30 m (2950-2959) | 10 | 10 | 10 of 10 (72-100 %) | 0.10 m | 0.22 m | 0 | 628 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/{lying,beside,tall-trees}-final.jsonl`, the rows "after the second look".

For somebody standing and walking, wind, dim light and three people, the flights in the next section count for this version too. They were flown before the last changes to the second look, but counted again with the new limits and the rule for bags they give the same. Two changes cannot be counted again: at a few places the drone would now fly 2 m higher, and where it stays at 40 m, the pictures from the way around the next find no longer count (numbers 144 and 147).

**Together with the next section that is 100 flights:** 113 of 120 people, and no false alarm. The search pointed at 367 places without a person that the second look turned down. All flights landed. One more was cut off because the computer went to sleep (seed 2918). It was flown again and does not count.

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

## A hundred flights with the version before

Measured 2026-12-30 with the model `trained-bags`. The drone measures the trees at each find before the second look, and a bag is an answer of its own. What to fly and what was to count was written down beforehand (`docs/decision-log.md` number 140). All forests were new, and in each lay a rucksack, rubbish sacks, a folding chair and a tent. These are the flights as they were flown, before the last changes (numbers 142-148).

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms | Time to the find, median |
|---|---|---|---|---|---|---|---|
| the person lies down (seeds 2700-2729) | 30 | 30 | 29 of 30 (83-99 %) | 0.09 m | 0.26 m | 1 | 640 s |
| the rucksack lies right beside the person (2730-2739) | 10 | 10 | 9 of 10 (60-98 %) | 0.09 m | 0.14 m | 0 | 644 s |
| the person stands (2740-2749) | 10 | 10 | 9 of 10 (60-98 %) | 0.20 m | 0.28 m | 0 | 636 s |
| the person walks (2750-2759) | 10 | 10 | 7 of 10 (40-89 %) | 0.36 m | 0.68 m | 0 | 669 s |
| trees of up to 30 m (2571-2580) | 10 | 10 | 10 of 10 (72-100 %) | 0.11 m | 0.32 m | 0 | 623 s |
| wind, 8 m/s with gusts (2760-2769) | 10 | 10 | 10 of 10 (72-100 %) | 0.09 m | 0.16 m | 0 | 643 s |
| dim light, a quarter (2770-2779) | 10 | 10 | 10 of 10 (72-100 %) | 0.08 m | 0.29 m | 0 | 634 s |
| three people (2780-2789) | 10 | 10 | 30 of 30 (89-100 %) | 0.08 m | 0.21 m | 0 | 741 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/{lying,beside,standing,walking,tall-trees,wind,dim-light,three-persons}-bags.jsonl`, the rows "after the second look".

114 of 120 people were found. The search pointed at 359 places without a person, and the second look turned down all but one, a rucksack. All flights landed, and none was disturbed.

**The six who were not found.** One standing person and three walking ones were not seen in the search. Two were seen and then turned down in the second look: seed 2711 (0.279, and the limit was 0.28) and seed 2730 (0.238). A tree crown hid them from most sides.

**With the limits in the drone now** both of these would have been reported, and it is 116 of 120. The rucksack in forest 2717 is no longer taken for a person, but another place is, in forest 2577 with tall trees: `python3 -m vision.flights.count_again docs/results/second-look/answers-bags.jsonl`. The new limits were chosen when most of these flights had been seen, so they were tested in 150 new forests afterwards (`docs/decision-log.md` numbers 142 and 146).

**Bags.** On the 90 flights where the rucksack lay by itself, 77 of 90 rucksacks were reported as a bag, and 11 other places were too. When it lay beside its owner it was reported in 5 of 10.

**Height.** The second look was from 25 to 40 m. In the usual forests the drone was at least 5.0 m above every tree, and over the tall trees at least 2.6 m. Trees of more than 30 m are not flown over that low: there it stays at 40 m.

## The model before it knew bags

Measured 2026-12-29 with the model `trained-varied`. A find counts when the model is sure enough: the limit is 0.61 in the search and 0.28 in the second look. The model is not trained on any of the forests, and no limit is set by them. A seed is the number that a forest is made from.

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms per flight | Time to the find, median |
|---|---|---|---|---|---|---|---|
| the person lies down (seeds 2510-2539) | 30 | 30 | 30 of 30 (89-100 %) | 0.09 m | 0.16 m | 0.00 | 592 s |
| the rucksack lies right beside the person (seeds 2540-2549) | 10 | 10 | 10 of 10 (72-100 %) | 0.04 m | 0.26 m | 0.00 | 600 s |
| the person stands (seeds 2561-2570) | 10 | 10 | 10 of 10 (72-100 %) | 0.15 m | 0.29 m | 0.20 | 593 s |
| the person walks (seeds 2551-2560) | 10 | 10 | 9 of 10 (60-98 %) | 0.29 m | 0.54 m | 0.10 | 607 s |
| wind, 8 m/s with gusts (seeds 2000-2009) | 10 | 10 | 10 of 10 (72-100 %) | 0.06 m | 0.19 m | 0.00 | 599 s |
| dim light, a quarter (the same ten forests) | 10 | 10 | 10 of 10 (72-100 %) | 0.08 m | 0.30 m | 0.00 | 593 s |
| three people (the same ten forests) | 10 | 10 | 30 of 30 (89-100 %) | 0.07 m | 0.14 m | 0.00 | 631 s |

Twenty flights were flown just before the rule for those who walk was changed (`docs/decision-log.md` number 120), in ten other forests:

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms per flight | Time to the find, median |
|---|---|---|---|---|---|---|---|
| the person stands (seeds 2501-2509 and 2550) | 10 | 10 | 10 of 10 (72-100 %) | 0.11 m | 0.17 m | 0.10 | 590 s |
| the person walks (the same ten forests) | 10 | 10 | 9 of 10 (60-98 %) | 0.21 m | 0.71 m | 0.10 | 601 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/{things-new,beside,standing-new,walking-new,wind-model,dim-light-model,three-persons-model,standing,walking}.jsonl`, the rows "after the second look". Which forests to fly over, and what was to count, was written down beforehand (`docs/decision-log.md` numbers 116, 117 and 119-121). All 110 flights were flown before the drone began to measure the trees at each find (number 129), so the second look was from 25 m every time.

In forests 2501-2570 there is also a rucksack, two to four rubbish sacks, a folding chair and a tent. Those forests were completely new. Forests 2000-2009 had been flown over before with the first detector (further down), so there it is possible to see what has become better.

### 30 forests where somebody has left something behind

| | The finds from the search | After the second look |
|---|---|---|
| People found | 30 of 30 | 30 of 30 |
| Things taken for a person, of 120 | 40 | 0 |
| of these rucksack, sacks, folding chair, tent (30 of each) | 18, 6, 9, 7 | 0, 0, 0, 0 |
| Other false alarms (bushes, branches, stones) | 55 | 0 |
| Error, median and largest | 0.10 and 0.30 m | 0.09 and 0.16 m |
| Time until the person is reported, median | 234 s | 592 s |

The person was the only thing that the drone reported, on all 30 flights. All of them landed at the first attempt, and none was disturbed. The flights lasted 797 s in the air (median, 667-939).

**The person was the first place it flew to, on all 30 flights.** The answer came 63 s after the search had ended (mean, 37-83 s). `python3 -m vision.flights.order docs/results/second-look/finds.jsonl docs/results/second-look/finds-varied.jsonl`

**There is room on both sides of the limit of 0.28.** The least sure person got 0.42 in the second look, and the most sure thing got 0.26. The search had pointed at 11 blue things, the kind that fooled the model before, and all of them were rejected.

![Three finds from forest 2520, above from the search and below from the second look](../pictures/look-again.jpg)

*Forest 2520, all three finds. Above is the best picture from 40 m, below is the clearest one from 25 m, all made equally much lighter. From 40 m the person is a few red spots between the leaves. The one in the middle is a rucksack. `python3 -m vision.experiments.closer --show <flight folder> docs/pictures/look-again.jpg`*

### The person beside their rucksack

The rucksack lay 1.6-2.4 m from the person. The search also pointed at the rucksack in 6 of the 10 forests. After the second look the person was the only thing that the drone reported, on all 10 flights, and the position was 4 cm wrong (median).

![Five finds from forest 2540, above from the search and below from the second look](../pictures/rucksack.jpg)

*Forest 2540, all five finds, shown in the same way. The first two are the person and the rucksack beside them. `python3 -m vision.experiments.closer --show <flight folder> docs/pictures/rucksack.jpg`*

The least sure person got 0.42 in the second look, and the most sure thing got 0.22, so here too the limit of 0.28 has room on both sides.

### Wind, dim light and three missing people

All 50 people were found, and the drone reported nothing else. The first detector found 24 of the same 50: 5 of 10 in wind, 5 of 10 in dim light, and 14 of 30 when there were three.

The search also pointed at 77 places where there was nobody, and the second look rejected them all. The least sure person got 0.34 and the most sure of the 77 got 0.09. On all 30 flights the drone flew to the people first. All of them landed at the first attempt, after 661-900 s in the air.

### When the person stands or walks

**The person who stands** was found on all 20 flights. From above they are only a head and two shoulders.

**The person who walks** is gone when the drone comes back, so they have to be recognised in another way: the boxes that the model draws around them in the search move at walking speed (`docs/code/18-when-the-person-walks.md`). The report says where they were last, which way they went, and how fast.

The search found all 20, and 18 of them were also recognised as walking and reported. The first report of each came when the drone was back at the place, 121-558 s after they had been seen there. The medians in the two groups of ten flights were 320 and 384 s. The same person was reported 4.1 and 5.2 times on average, because every 2 m is a new place.

The other two were in the picture only for a moment. In both forests the search made a find at the person, but when the drone came back, the place was empty:

- In forest 2505, one picture had a sure box around the person, and there must be four in a line. After that flight the rule was changed, so that someone who walks can also be recognised from weaker boxes (`docs/decision-log.md` number 120), and the ten new forests were flown with it.
- In forest 2552 the person walked along the edge of the picture. There were four boxes, but they were within one second, and it must be at least one and a half. With a shorter time, two things that lie still can look like someone who walks.

**Nobody was taken for someone who walks when they did not,** on any of the 90 flights where the person lay or stood. 80 of those flights are with the rule as it is now.

### False alarms and flights that do not count

**The five false alarms on the 110 flights were all a rucksack:**

| Forest | Rucksack | How sure the model was in the second look |
|---|---|---|
| 2504, on both flights | white | 0.35 and 0.47 |
| 2552 | brown | 0.60 |
| 2564 | blue | 0.38 |
| 2565 | red | 0.31 |

The second look rejected 351 others, and there were no false alarms from bushes, branches or stones. The next model is meant to tell a rucksack from a person (`docs/decision-log.md` number 125).

**The search points at more empty places than the practice forests promised:** 231 on the 110 flights. That is 2.1 per flight, against the 0.7 that the limit was chosen by (`docs/decision-log.md` number 119). It costs flying time and not false alarms, because the second look rejected them all.

**Eight flights do not count,** because the computer was too slow while they were flown (forests 2501 and 2567 twice each, 2502, 2540, 2552 and 2562). They are in the raw results and were flown again. In forests 2540, 2552, 2562 and 2567 the outcome was the same every time.

Two more flights were stopped on the way. One over forest 2540 was stopped to change to the rule in number 120. The first flight over forest 2500 had the limit 0.41 and got 38 finds, so the limit was raised to 0.61, and forest 2550 took its place (number 119).

## The flights with earlier models

These two rows were flown with two earlier models, `trained-both` and `trained-things`. The forests were new to them too.

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms per flight | Time to the find, median |
|---|---|---|---|---|---|---|---|
| one person (seeds 2030-2059) | 30 | 30 | 30 of 30 (89-100 %) | 0.09 m | 0.32 m | 0.00 | 613 s |
| one person and four things that somebody left behind (seeds 2060-2089) | 30 | 30 | 30 of 30 (89-100 %) | 0.09 m | 0.45 m | 0.20 | 620 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/second-look.jsonl docs/results/flights/things.jsonl`, the rows "after the second look". What the second look does at each find is in `second-look.md`, and how the models are trained is in `trained-model.md`.

### The first 30 forests where somebody had left something behind

Measured 2026-12-28, seeds 2060-2089. In each forest there is one person and four things: a rucksack, three rubbish sacks, a folding chair and a tent, spread at random and in the colours of the jackets. The drone flew with `trained-things` (limit 0.5229) and with the second look (limit 0.1). The model, the limits and the forests were settled before the first flight (`docs/decision-log.md` number 81).

| | The finds from the search | After the second look |
|---|---|---|
| People found | 30 of 30 (89-100 %) | 30 of 30 (89-100 %) |
| Things taken for a person, of 120 | 19 | 6 |
| of these rucksack, sacks, folding chair, tent (30 of each) | 8, 6, 4, 1 | 1, 3, 2, 0 |
| of these blue, of 12 | 8 | 5 |
| of these all other colours, of 108 | 11 | 1 |
| Other false alarms (bushes, branches, stones) | 110 | 0 |
| Error, median and largest | 0.18 and 0.80 m | 0.09 and 0.45 m |
| Time until the person is reported, median | 309 s | 620 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/things.jsonl`. What lay at each find is in `docs/results/second-look/finds-things.jsonl` (`thing`). How many there were of each colour is counted in the `truth.json` of the flights.

All 30 flights landed at the first attempt, and none was disturbed. They lasted 802 s in the air (median, 678-897). On 25 of them the person was the only thing that the drone reported in the end.

**Blue fooled this model.** 5 of the 6 things that the drone kept were blue, and the last one was a brown rucksack. It is the same as in the test without a drone (`trained-model.md`). In the pictures the six are only small blue spots between leaves, also the rucksack, because it had a blue sleeping mat. One possible reason is the clothes of the figure: one in four wears dark blue trousers, and no bush, stone or tree is blue (`TROUSERS` in `vision/simulator/simple_forest.py`). The person in forest 2089 is also seen only as a blue spot, because the trousers stick out from under a tree. This is a guess after looking at the pictures, and it has not been tested.

**It was close.** The 6 could just as well have been 3 or 8. Three of them got 0.12, and two things that were rejected got 0.09 and 0.10. In practice forest 11 the same rucksack was kept on one flight (0.105) and rejected on the next (0.06).

The least sure person got 0.20 in the second look (forest 2089, white jacket), and the most sure thing got 0.19. A limit of 0.2 would have separated them completely on exactly these flights, but I know that only now. The limit was set in the practice forests, where one person got only 0.19, and it was not changed afterwards.

**One find got its answer too early.** Find 5 in forest 2085 was decided on 30 pictures from one side, while the drone flew around the find next to it (`docs/attempts.md`). It was not a person. Judged again with all the pictures, the answer is the same, 0.01.

**The things lay at least 12 m from the person.** The flights with the rucksack right beside the person are at the top.

## The first detector, RX, and the model without the second look

Measured 2026-12-27. The drone looks in each picture alone (method A), and RX gives the scores. The limit is 65.5, from the practice forests in `forests-in-the-simulator.md` (`docs/decision-log.md` number 62). In the row with the trained model, the model takes the place of RX, with the limit 0.6543, also from practice forests. Nothing was adjusted for these flights.

| Flights | Number | Landed | Found (95 % uncertainty) | Error, median | Error, largest | False alarms per flight | Time to the find, median |
|---|---|---|---|---|---|---|---|
| no problems (30 forests) | 30 | 30 | 16 of 30 (36-70 %) | 0.26 m | 0.54 m | 6.53 | 147 s |
| the same 30 forests, the trained model | 30 | 30 | 30 of 30 (89-100 %) | 0.15 m | 0.63 m | 3.97 | 236 s |
| wind | 10 | 10 | 5 of 10 (24-76 %) | 0.44 m | 0.54 m | 7.10 | 239 s |
| dim light | 10 | 10 | 5 of 10 (24-76 %) | 0.23 m | 0.34 m | 3.70 | 315 s |
| two people | 10 | 10 | 9 of 20 (26-66 %) | 0.26 m | 0.36 m | 5.60 | 262 s |
| three people | 10 | 10 | 14 of 30 (30-64 %) | 0.28 m | 0.37 m | 6.00 | 288 s |
| low battery | 5 | 5 | 2 of 5 (12-77 %) | 0.32 m | 0.37 m | 4.40 | 220 s |
| lost connection | 5 | 5 | 1 of 5 (4-62 %) | 0.25 m | 0.25 m | 3.40 | 124 s |

110 flights in all, and all of them landed. Below, forest by forest, is how many of the people in the forest were found with RX (with the model it is 1/1 in all 30):

| Seed | First jacket | none | wind | dim light | two people | three people | low battery | lost connection |
|---|---|---|---|---|---|---|---|---|
| 2000 | yellow | 1/1 | 1/1 | 1/1 | 2/2 | 2/3 | 1/1 | 0/1 |
| 2001 | white | 1/1 | 1/1 | 1/1 | 2/2 | 2/3 | 1/1 | 1/1 |
| 2002 | green | 0/1 | 0/1 | 0/1 | 0/2 | 1/3 | 0/1 | 0/1 |
| 2003 | black | 0/1 | 0/1 | 0/1 | 0/2 | 1/3 | 0/1 | 0/1 |
| 2004 | brown | 0/1 | 0/1 | 0/1 | 1/2 | 1/3 | 0/1 | 0/1 |
| 2005 | green | 0/1 | 0/1 | 0/1 | 0/2 | 1/3 |  |  |
| 2006 | red | 1/1 | 1/1 | 1/1 | 1/2 | 2/3 |  |  |
| 2007 | blue | 1/1 | 1/1 | 1/1 | 2/2 | 2/3 |  |  |
| 2008 | white | 1/1 | 1/1 | 1/1 | 1/2 | 2/3 |  |  |
| 2009 | brown | 0/1 | 0/1 | 0/1 | 0/2 | 0/3 |  |  |

Forests 2000-2009 were flown with every problem, except that low battery and lost connection have only 2000-2004. So the columns can be compared forest by forest.

`python3 -m vision.flights.evaluate --read docs/results/flights/{forest,forest-model,wind,dim-light,two-persons,three-persons,low-battery,lost-connection}.jsonl`

**Twelve flights with RX do not count.** 92 flights were flown to get the 80, and a 93rd was only half finished when the computer crashed. All twelve were flown again, and they are in the files, marked as disturbed. Nine of them were not marked until a review found them (`docs/attempts.md`).

| What went wrong | Flights |
|---|---|
| the simulator fell more than 20 % behind | 10 |
| the simulator stood completely still for 4.8 seconds | 1 |
| the graphics card dropped out in the middle of the flight (forest 2002 in wind) | 1 |

Three of them did not land: the one where the graphics card dropped out, and two with low battery, where the program lost the connection. Every time a disturbed flight had managed to report something, the same person was found or missed as on the new flight.

The first 28 of the 30 flights without problems were flown at 4 times real time, the rest at 3 (`docs/decision-log.md` number 63).

### Does it agree with the measurement without a drone?

Yes. With a camera that was moved along a line, without a drone, A found 43 % at 300 trees (34-53 %, 100 forests). On the 30 whole flights it is 16 of 30, which is 53 % (36-70 %). The two ranges of uncertainty overlap, and both gave 1.6 false alarms per hectare. One flight covers 4 hectares, and that is why there are so many alarms per flight (196 on the 30).

### One problem at a time

**Wind.** 8 m/s across the tracks, with gusts. The same person is found in the same five forests, but the error rises from 0.23 to 0.44 m (the median of the five finds). The drone tilts 6.5 degrees to stay on the line (median, at most 24.8, against 2.8 and 20.1 without wind). From 40 m, one degree too little or too much becomes 0.7 m on the ground. I have not looked into how precisely the tilt is measured in the gusts.

**Dim light.** The same five again. The false alarms fall from 6.0 to 3.7 per flight, but that is two things at once: in the same ten forests the bushes go from 48 to 9 and the stones from 12 to 28.

For the bushes, the noise of the camera (small random errors in the colours) can be the reason. RX compares the colours in a picture with each other, so a picture that is only darker gives almost the same answer. But the noise is just as large in dim light, and then it takes up more of the picture. When 24 pictures of false bushes were made darker, their median score fell only from 67 to 64, just under the limit of 65.5. With the noise added again it fell to 41.

The same calculation also gives a fall for stones (66 to 54, measured on 12), and there were more of those on the flights. So the noise is at most a part of the explanation (`python3 -m vision.experiments.light dim`; a quarter of the light makes a pixel 0.41 times as light on average, measured on the flights over forest 2006). The dark jackets do not become easier to find.

**Two and three people.** The first person is the same as in the other rows, and the second and third are added. They do not disturb each other: the first one is found in the same five forests in all three rows. Where two or three have jackets in clear colours and can be seen, each gets a find of their own. The numbers follow the clothes, 9 of 20 and 14 of 30.

These flights have the only two missed people with a jacket in a clear colour: the third person in forests 2000 and 2001, both in white. They lie in the shade under the trees, and then a white jacket is grey. The lightest parts measure 127 and 114 out of 255, against 189 for two white jackets that were found in sunlight (`python3 -m vision.experiments.light jackets`). The jacket in forest 2000 can be seen almost completely and is still not found. The one in forest 2001 is also half covered by leaves. They reach at most 48 and 43, and the limit is 65.5.

**Low battery.** The battery is empty after 10 minutes, and at 30 % the drone flies home by itself. It reached 13 of 17 places on the route and landed on all five flights that count. It found the same two of five as on a whole flight, because they lay in the part that it reached.

**Lost connection.** The project's own program stops answering after 250 seconds. 30 seconds later the drone flies home. It reached 9 of 17 places, landed all five times and found one of five. The person in yellow in forest 2000 lay further along the route.

### The same 30 forests with the trained model

The model is RF-DETR Nano, trained on real photographs and on 300 other simulated forests (`trained-model.md`). The route, the rules for a find and the forests are the same as in the row without problems.

| | RX | The trained model |
|---|---|---|
| Found | 16 of 30 | 30 of 30 |
| of these red, yellow, white or blue jacket | 16 of 16 | 16 of 16 |
| of these green, brown, black or grey jacket | 0 of 14 | 14 of 14 |
| False alarms per flight | 6.53 | 3.97 |
| Error, median | 0.26 m | 0.15 m |

**This is not a new test of the model.** I had already tried it on the pictures from the RX flights over exactly these 30 forests: 30 of 30, 0.14 m and 3.83 false alarms per flight (`docs/results/model/flights.jsonl`). Nothing was changed after that, but I knew what to expect. The flights show something else: that the model can keep up in the air while the simulator uses the same graphics card, and that the whole flight from take-off to landing works with it.

**30 of 30 does not mean that it knows what a person is.** If a rucksack is put where the person lay, it also reports a person in 91 of 100 forests (`trained-model.md`). In these 30 forests there were no rucksacks. The model has been trained again since then, and the flights with things in the forest are at the top.

**It keeps up.** The simulator runs at 3 times real time, so 12 pictures arrive every second. A find was ready 0.1 second after the picture that decided it (median of 149 finds, at most 0.2). I wrote this down only for the finds and not for every picture.

**The error is smaller.** That fits with the model pointing at the middle of what it sees of the body, while RX points at the jacket. It has not been looked into more closely. The largest error, 0.63 m, is forest 2027, where the person lay right at the edge of the picture and only the upper body was in it. The drone saw the whole person twice later on the route, but a find is locked the first time the place has left the picture, and it is not corrected.

**More than half of the false alarms are still bushes:**

| False alarms on the 30 flights | RX | The trained model |
|---|---|---|
| bushes | 154 | 63 |
| stones | 41 | 4 |
| tree trunks on the ground | 1 | 7 |
| where nothing stands on the ground | 0 | 45 |
| in all | 196 | 119 |

The 45 are a new kind. In the pictures most of them are pointed treetops, and bare trunks and branches that stick out like arms and legs. The false alarms with RX were all cut out and looked at: they are the same yellow-brown bushes and grey stones as in `forests-in-the-simulator.md`.

**One flight does not count.** The disk ran full in the middle of forest 2020 (`docs/attempts.md`). The flight was marked by hand, because the rule does not look at the disk, and the forest was flown over again (`docs/decision-log.md` number 72). If the rule is followed as it is written, the interrupted flight counts as a failure, and then it is 29 of 30. All the others got through at the first attempt. The rule was made stricter between flight 20 and 21. Measured with the new one, none of the 30 is disturbed.

**This holds only for this kind of forest.** The model is trained with the same figure and the same trees. On a figure that it has never seen, it found 98 of 100, but that figure is made of the same smooth shapes. On another forest floor with a lower sun it gave about five times as many false alarms. How well it manages in a real forest is not measured.

`python3 -m vision.flights.evaluate --read docs/results/flights/forest.jsonl docs/results/flights/forest-model.jsonl`

### If the drone is more wrong about its position

The simulator's satellite receiver is only 2 cm wrong. So the 30 flights with RX were searched through again with the same pictures and a worse belief about where the drone was:

| The drone believes | Found | Error, median | False alarms per flight |
|---|---|---|---|
| the right place | 16 of 30 | 0.27 m | 6.30 |
| what it believed on the flight | 16 of 30 | 0.26 m | 6.53 |
| GPS error, 1.7 m each way, drifts slowly | 14 of 30 | 1.25 m | 7.43 |
| the compass 5 degrees wrong | 16 of 30 | 1.46 m | 7.33 |
| both | 14 of 30 | 1.31 m | 8.23 |

`python3 -m vision.experiments.again --out FILE <the folders from the 30 flights>`, and the lines are in `docs/results/forest-worse-position.jsonl`. Row two gives exactly the same as the flights themselves. That is the check that the search afterwards is the same as the one in the air.

With GPS error the same 16 people are seen, but three of them are reported 3.6, 3.7 and 4.1 m wrong and count as missed. That agrees with the calculation: if the error is 1.7 m each way, it is over 3 m in 21 % of the cases. The real finds are then 13. The fourteenth is luck: in forest 2025 a false alarm was moved to where the person was. The 1.7 m is from the data sheet of an ordinary receiver. How fast the error drifts is my own guess.

### The clothes decide it with RX

| Jacket | Found on the 30 flights | And the second and third person in forests 2000-2009 |
|---|---|---|
| red, yellow, white or blue | 16 of 16 | 9 of 11 |
| green, brown, black or grey | 0 of 14 | 0 of 9 |

The difference is large and not a question of a little more or less at the limit. On the 30 flights RX gives at most 54 within 1 m of a person in a dark or green jacket and at least 126 in a light one, and the limit is 65.5. So "53 % found" mostly says how many got a jacket in a clear colour: in the list it is four of eight.

The missed people that I have looked at often lie completely in the open: one in grey (forest 2020) and two in green (2002 and 2025) are easy for a human to see. The method does not ask whether something looks like a person. It asks whether a colour is rare in the picture, and green is the most common colour in a forest. **So these flights show that the whole chain works, but not that RX finds people who are hidden.** That is measured in `forests-in-the-simulator.md`, where it is known how much of the person can be seen.

On the 30 flights the person is always the find with the highest score. All 16 would also have been found with a limit of 120, and then there were only 4 false alarms on the 30 flights. I know that only afterwards, and that is why the limit was not changed. It was set on the practice forests to at most one false alarm per hectare, and here it became 1.6.

In the other rows it is not as clear. Of the 28 finds in dim light and with two and three people, 5 are below 120 (the lowest at 81), and three of them are lower than a false alarm on the same flight.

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
