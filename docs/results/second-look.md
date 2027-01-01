# A second look before a find is reported

On 30 flights over new forests, the second look removed all 100 false alarms from the search and kept all 30 people. It took about 2½ minutes per flight. When the drone starts with the find it is most sure of, the person is looked at about 40 seconds sooner, and the whole flight gets 40-55 seconds longer.

After the search, the drone flies back to each find, goes down from 40 to 25 m and looks at it again from all sides. Only then is the find reported as a person or rejected. Everything is simulated. The numbers were measured on 2026-12-27 and 28 with the detector `trained-both`, except in the section about the order. The drone now uses [`trained-bags`](trained-model.md) with the limits in [log 142 and 146](../decision-log.md), and its flights are in [the flights over the forest](flights-over-the-forest.md). [The second look](../code/15-a-second-look.md) explains how it works.

![The six finds from the flight over forest 2039, first from the search and then from the second look](../pictures/second-look.jpg)

*Forest 2039, the flight that came closest to going wrong. Above: the best picture from the search, from 40 m up, and how sure the detector was in it. Below: the clearest picture from 25 m, and how sure the detector was on average all the way round. The person is on the far right and almost hidden from 40 m. `python3 -m vision.experiments.closer --show ~/drone-data/runs/2026-12-27_234030-forest-search-2039 docs/pictures/second-look.jpg`*

## The result

30 new forests with 300 trees per hectare, one flight in each. They were made from seeds 2030-2059: a seed is the number that a forest is made from. Both columns come from the same flights. The first has the finds when the route had been flown, the second those that were left after the second look.

| | The finds from the search | After the second look |
|---|---|---|
| Found | 30 of 30 (89-100 %) | 30 of 30 (89-100 %) |
| False alarms, in total | 100 | 0 |
| False alarms per flight | 3.33 | 0 |
| Error, median | 0.12 m | 0.09 m |
| Error, largest | 0.35 m | 0.32 m |
| Time until the person is reported, median | 316 s | 613 s |

`python3 -m vision.flights.evaluate --read docs/results/flights/second-look.jsonl`

All 30 flights landed, none was disturbed or flown again, and all 130 finds were looked at again. The lowest height was 24.8 m. The flights lasted 764 s in the air (median, 665-899), about 2½ minutes more than the 612 s of the 30 earlier flights without a second look, over other forests. Each find adds roughly half a minute.

**How close it was.** The limit is 0.2: a find stays if the detector is at least that sure on average. The person it was least sure of scored 0.31 (forest 2039, a white jacket in shadow with leaves over it from several sides), and the next one 0.41. The highest of the 100 other finds scored 0.11. In the practice forests the lowest person scored 0.45, so the margin was smaller on the flights. I have looked at the pictures of the eight least certain people and the eight strongest of the other finds. The first eight were people, and the others were orange bushes behind leaves and branches.

**The whole round was necessary.** The first rule decided about a find after a little more than one side of the square ([log 77](../decision-log.md)). Calculated again from the saved pictures, it would have rejected 2 of the 30 people: the one in forest 2031 (0.09 from the one side, 0.41 all the way round) and the one in forest 2039 (0.02 against 0.31). With the rule that was used, the same calculation gave the same answer as in the air for all 130 finds.

`python3 -m vision.experiments.sides --limit 0.2 --read docs/results/second-look/sides.jsonl`

**What 0 means.** After 100 false alarms and 30 people without a mistake, the true share in forests like these can still be up to 4 % of the false alarms getting through and up to 11 % of the people being rejected (95 % limits).

The 11 % is for people like these. The search was more than 0.85 sure of all of them except the one in forest 2039, so the flights say little about people who can hardly be seen. The 4 % assumes that the false alarms have nothing to do with each other. But they come from 30 flights, and many of them are the same kind of orange bush.

**The first column is not quite the same as a flight without a second look.** Such a flight keeps looking on the way home, and gets about 0.3 more false alarms from that (9 of 119 on the 30 old flights).

## How the rule was chosen

In 100 practice forests (seeds 0-99), the places that the detector pointed at were photographed again from nine places around them, from 25 m up:

| Finds in the practice forests | Number | How sure the detector was on average |
|---|---|---|
| people, above the limit of the search | 97 | at least 0.45 |
| false alarms, above the limit of the search | 7 | at most 0.07 |
| weaker finds at a person | 3 | 0.48, 0.02 and 0.01 |
| all places without a person, weaker finds included | 65 | at most 0.11 |

The limit was therefore set to 0.2, before the 30 flights were flown. The two weak finds with 0.02 and 0.01 lay 2.7 m from the person, and there the detector has probably seen something else. So a find that is placed that wrongly on the ground would be rejected. On the 30 flights the largest error was 0.35 m.

`python3 -m vision.experiments.closer --threshold 0.6543 --read docs/results/second-look/practice-forests.jsonl`

7 false alarms are few to build on. That all 7 were rejected would also fit with up to 35 % of such false alarms getting through.

- **25 m**, because the tallest trees in the simulated forest are 20 m, and the drone could not measure them itself when these flights were flown. From 32 and 40 m, people and other things are harder to tell apart: the lowest person scored 0.28 and 0.19 (the first 49 forests).
- **The whole round:** a find is decided when the drone is more than 12 m away, and only if it has been seen in at least 30 pictures. After the 60 flights in the next section, one more condition was added: the drone must have been at all four corners ([log 89](../decision-log.md)).
- **A find that does not get its round stays.** Only a clear no takes it away, and it is not deleted: the ground station shows it in a pale colour.

## The order of the finds

On the flights above, the drone always flew to the nearest find. Now it starts with the one that the search was most sure of, and then takes the next ([log 86](../decision-log.md)). It still looks at them all.

A flight can only try one order, so both are calculated from where the finds lay. One more find took 21.1 s on the old flights, and 0.267 s for each metre to it. The choice was made on the 30 old flights, and the 30 new ones (seeds 2060-2089, with things in the forest) are the test of it:

| | Nearest first | Most sure first |
|---|---|---|
| Old flights: the person is the first place | 8 of 30 | 29 of 30 |
| Old flights: time until the answer at the person, mean and longest | 100 and 244 s | 59 and 106 s |
| Old flights: the whole second look, mean and longest | 221 and 345 s | 260 and 438 s |
| New flights: the person is the first place | 7 of 30 | 28 of 30 |
| New flights: time until the answer at the person, mean and longest | 107 and 229 s | 65 and 211 s |
| New flights: the whole second look, mean and longest | 244 and 345 s | 299 and 464 s |

`python3 -m vision.flights.order docs/results/second-look/finds.jsonl docs/results/second-look/finds-things.jsonl`. On all 60 flights the drone flew the order that the program calculates for "nearest first", and the answer at the person came 4 s later than calculated, on average.

So the person is looked at about 40 s sooner, and the flight gets about 40-55 s longer. That is worth it when somebody is waiting for help. On two of the new flights the person was not the first place, and there the answer comes later than before: after 211 s instead of 43 in forest 2072, where the person is number 4 of 6, and after 81 instead of 59 in forest 2088. That is why the drone looks at all the finds and does not stop at the first yes.

**On 30 later flights, with the detector `trained-varied`** (seeds 2510-2539), the person was the first place every time. The answer came after 63 s on average and at most 83. With the nearest first it would have been 99 s on average and at most 246 (calculated). `python3 -m vision.flights.order docs/results/second-look/finds.jsonl docs/results/second-look/finds-varied.jsonl`

**Before that, the new order had been flown five times:** over practice forests 11 and 12 and forest 2064, and after a correction ([log 89](../decision-log.md)) over forests 11 and 2085. All five flights landed, the person was looked at first every time, and the answer came after 36-71 s. This shows that it works in the air, but not how much is gained. The flights cannot be compared with the old ones over the same forests, because the search does not find the same places every time: forest 2064 gave 6 finds one time and 2 the other.

`python3 -m vision.flights.evaluate --read docs/results/second-look/surest-first.jsonl`

**Since then the drone measures the trees at each find first,** and that takes longer. On the first two test flights that did (practice forests 5 and 7) it took 96 s on average from one find to the next, against 47 s on the 30 flights in `finds-varied.jsonl`. The first answer came after 109 s on both of them, and it was the person.

## What it cannot do

**With this detector it cannot tell a person from a rucksack.** In 10 practice forests the detector still took 9 of 9 heaps of shapes, 9 of 9 rucksacks and 6 of 7 tarpaulins for a person, also from 25 m. The second look removes the forest's own things: bushes, branches and treetops that look like a person in a single picture. [Later detectors](trained-model.md) do better: with `trained-things`, 6 of 120 things got through on 30 flights, most of them blue, and with `trained-varied` none of 120 ([those flights](earlier-flights.md)).

`python3 -m vision.experiments.closer --threshold 0.6543 --read docs/results/second-look/practice-forests-rucksack.jsonl`, and `-heap` and `-tarpaulin` for the others. The program calls the thing "person".

**It is the same detector both times.** If it is wrong about something from all sides, it is also wrong in the second look. The forests are new, but the figure, the clothes, the trees and the sun are the same as those it was trained on, and there was exactly one person in each forest.

**A no does not mean that nobody is there.** At some of the rejected finds, the leaves cover almost the whole place from 25 m. A person who lies completely hidden there would also get a no.

**Two finds close to each other disturb each other's average.** Pictures of a place that are taken on the way round its neighbour count too, and they are all from the same side. I have seen up to about 65 of them on top of the 80. A person just above the limit could come below it in that way. This has not been seen on the flights.

**The height of 25 m was only safe in this forest.** On the flights on this page the drone was always 25 m up, because the tallest trees are 20 m. It now [measures the trees at each find itself](../code/20-the-height-of-the-trees.md) before it goes down.

**Two emergency measures have not been tried in the air:** that the drone skips the second look if it is already on its way down, and that it is sent home if the new route does not begin. A battery that runs out and a connection that is lost during the second look were tried on four flights, and the drone [came home on all of them](../code/09-when-something-goes-wrong.md#battery-and-connection-during-the-second-look).
