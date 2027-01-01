# The trained detector

In 100 new simulated forests, the detector in the drone reported 580 of 600 people who stay in one place. It took 7 of 500 things for a person, and reported 87 of 100 rucksacks as a bag ([the test with its present limits](#what-looks-like-a-bag-counts-against-a-person)). The page follows the detectors in the order they were made, and the first ones were also used to compare the methods A, B and C.

The detector is RF-DETR Nano, a small neural network that finds people in pictures, trained further here on simulated forests and real photographs. Everything except the photographs is simulated, and each section says when it was measured.

Some words are used on the whole page. Method **A** looks in each picture alone, **B** looks in each picture and adds up the finds at the same spot on the ground, and **C** lays the pictures on top of each other on the ground first and then looks once. **RX** is the calculation from [the first comparison](forests-in-the-simulator.md), which looks for colours that stand out. The **limit** is how sure a detector must be before a find counts. A **seed** is the number that a simulated forest is made from.

## The detectors

| Name | Trained on | Pictures | Stopped after |
|---|---|---|---|
| `ordinary` | the pretrained RF-DETR Nano: ordinary photographs (COCO, a public collection) | | |
| `trained-real` | also SARD: actors seen from a drone, everywhere except in the quarry | 1,859 | 9 rounds, best after 5 |
| `trained-simulated` | also simulated forests, seeds 300-599 with 0 to 600 trees per hectare | 2,349 | 9 rounds, best after 5 |
| `trained-both` | also both of these | 4,208 | 9 rounds, best after 5 |
| `trained-things` | also both of these and 300 new forests with things instead of a person, seeds 600-899 | 5,693 | 9 rounds, best after 5 |
| `trained-upright` | also all of that and people who stand, sit or walk, in forests 300-599 | 7,207 | 7 rounds, best after 3 |
| `trained-varied` | also all of that and people and bags where no two are alike, seen from 40 and 25 m | 12,460 | 8 rounds, best after 4 |
| `trained-bags` | the same, but a rucksack or bag has a box with its own name, and there are bags from 300 more forests | 14,525 | 7 rounds, best after 3 |
| `trained-seats` | also all of that and 300 more forests with chairs, stools and tables | 16,933 | 12 rounds, best after 8 |

`trained-bags` is the one in the drone now. Each training took 12-30 minutes on an RTX 3070, but `trained-varied` and `trained-bags` took about an hour and `trained-seats` about two. A round is one time through all the training pictures. After each round the detector is tried on pictures it has not seen, and the best one is saved. The training stops when four rounds in a row are no better.

## A, B and C with the first detectors

Measured 2026-12-27, with the same forests, pictures and rules as [with RX](forests-in-the-simulator.md). No drone flies.

- **At 300 and 400 trees per hectare the detectors trained on simulated forests find 96-98 % with A.** Green, brown and black jackets are found too.
- **C is still last.** With the two best detectors A and B are equally good, and C is 21-22 percentage points behind.
- **Each kind of training picture helps with its own kind.** The detector that has only seen real photographs of people finds 12-16 % in the simulated forests. The one that has only seen simulated people is no better on real photographs than the pretrained one, when only few false alarms are allowed.
- **Both kinds together are best in both places:** 96-98 % in the simulated forests, and 93 % of the people on real photographs with one false alarm for every ten pictures.

| Looks with | Trees per hectare | A | B | C | False alarms per hectare (A / B / C) |
|---|---|---|---|---|---|
| RX | 300 | 43 % (34-53) | 35 % (26-45) | 29 % (21-39) | 1.6 / 1.1 / 1.2 |
| RX | 400 | 39 % (30-49) | 33 % (25-43) | 23 % (16-32) | 1.5 / 1.4 / 1.5 |
| `ordinary` | 300 | 60 % (50-69) | 45 % (36-55) | 26 % (18-35) | 1.5 / 1.2 / 0.7 |
| `ordinary` | 400 | 51 % (41-61) | 33 % (25-43) | 16 % (10-24) | 1.6 / 1.2 / 0.9 |
| `trained-real` | 300 | 12 % (7-20) | 12 % (7-20) | 19 % (13-28) | 0.7 / 1.2 / 1.4 |
| `trained-real` | 400 | 16 % (10-24) | 9 % (5-16) | 10 % (6-17) | 0.4 / 1.2 / 0.3 |
| `trained-simulated` | 300 | 98 % (93-99) | 98 % (93-99) | 81 % (72-87) | 1.9 / 2.4 / 0.9 |
| `trained-simulated` | 400 | 97 % (92-99) | 96 % (90-98) | 69 % (59-77) | 1.2 / 2.6 / 0.9 |
| `trained-both` | 300 | 98 % (93-99) | 98 % (93-99) | 82 % (73-88) | 1.1 / 1.8 / 1.2 |
| `trained-both` | 400 | 96 % (90-98) | 96 % (90-98) | 70 % (60-78) | 0.9 / 1.8 / 1.1 |

100 forests in each row (seeds 1000-1099), measured once, `python3 -m vision.experiments.table docs/results/model/tuning/NAME.jsonl docs/results/model/final/NAME.jsonl`. The brackets hold the 95 % interval, which shows the uncertainty.

The mean of 300 and 400 trees, in percentage points. For the uncertainty, forests were drawn at random many times, and the limits were set again in each draw:

| Looks with | B minus A | C minus A | C minus B |
|---|---|---|---|
| RX | −7 (−14 to −1) | −15 (−23 to −7) | −8 (−13 to −3) |
| `ordinary` | −16 (−26 to −9) | −34 (−44 to −24) | −18 (−27 to −7) |
| `trained-real` | −4 (−14 to +7) | +1 (−9 to +11) | +4 (−2 to +11) |
| `trained-simulated` | −1 (−2 to 0) | −22 (−31 to −15) | −22 (−30 to −15) |
| `trained-both` | 0 (−2 to 0) | −21 (−29 to −14) | −21 (−29 to −13) |

`trained-real` finds so few that the three methods cannot be told apart. It is very sure that a bush is a person. So its limit has to be set at 0.9, and there are almost no people above that.

The limits are set on 100 practice forests (seeds 0-99) and not on 200 as for RX, because the measurement takes 6 seconds per forest. With the same 100 practice forests RX finds the same as before: 43 and 40 % for A, 35 and 33 % for B, 29 and 23 % for C.

## The clothes

Share found with A at 300 and 400 trees taken together, with the limits from 100 practice forests:

| Jacket | Forests | RX | `ordinary` | `trained-both` |
|---|---|---|---|---|
| blue | 36 | 97 % | 81 % | 100 % |
| red | 14 | 100 % | 64 % | 100 % |
| yellow | 22 | 100 % | 64 % | 100 % |
| white | 18 | 56 % | 56 % | 100 % |
| grey | 18 | 11 % | 61 % | 100 % |
| green | 40 | 0 % | 55 % | 92 % |
| brown | 24 | 0 % | 33 % | 96 % |
| black | 28 | 0 % | 29 % | 93 % |

RX looks for a rare colour. The detector also looks at the shape, and then the colour no longer decides the result. Which shapes look like a person to it is in [the section about things](#things-that-are-not-people).

## On real people

These are 263 pictures from the quarry in SARD, a collection of photographs of people seen from a drone. They show 548 people, and none of the detectors is trained on them. There is no forest here, and only one picture at a time, so A, B and C cannot be tried. The table shows how many of the people each detector finds when it may give 0.1, 0.5 or 1.0 false alarms per picture on average:

| Detector | 0.1 | 0.5 | 1.0 |
|---|---|---|---|
| `ordinary` | 82 % | 85 % | 87 % |
| `trained-real` | 90 % | 95 % | 96 % |
| `trained-simulated` | 79 % | 87 % | 90 % |
| `trained-both` | 93 % | 97 % | 98 % |

The numbers are from `vision/experiments/model_on_real.py`. Both real and simulated pictures help, but the real ones help most. `trained-both` is at least as good as `trained-real`, so the simulated pictures took nothing away from it.

## Another figure and another place

The 100 forests at 300 trees were photographed again in two new ways, with the old limits:

- **Another figure:** from 1.2 to 1.95 m, curled up on one side, with hair and other colours of clothes (`stranger` in `vision/simulator/things.py`).
- **Another place:** another forest floor with more moss, and the sun is 10 degrees lower and comes from another side (turned 103 degrees).

| Looks with | Test | A | B | C | False alarms per hectare (A / B / C) |
|---|---|---|---|---|---|
| RX | known | 43 % | 35 % | 29 % | 1.6 / 1.1 / 1.2 |
| RX | another figure | 58 % (48-67) | 48 % (38-58) | 39 % (30-49) | 1.5 / 1.2 / 1.5 |
| RX | another place | 46 % (37-56) | 41 % (32-51) | 38 % (29-48) | 5.4 / 4.7 / 3.9 |
| `ordinary` | known | 60 % | 45 % | 26 % | 1.5 / 1.2 / 0.7 |
| `ordinary` | another figure | 54 % (44-63) | 46 % (37-56) | 40 % (31-50) | 1.2 / 1.2 / 1.1 |
| `ordinary` | another place | 54 % (44-63) | 40 % (31-50) | 29 % (21-39) | 0.3 / 0.3 / 2.8 |
| `trained-both` | known | 98 % | 98 % | 82 % | 1.1 / 1.8 / 1.2 |
| `trained-both` | another figure | 98 % (93-99) | 99 % (95-100) | 85 % (77-91) | 1.1 / 1.9 / 1.1 |
| `trained-both` | another place | 98 % (93-99) | 98 % (93-99) | 85 % (77-91) | 5.3 / 7.6 / 2.7 |

`python3 -m vision.experiments.table docs/results/model/tuning/NAME.jsonl docs/results/model/unfamiliar/person-NAME.jsonl` (`place-` for the other place, and for RX the first file is `docs/results/forest-tuning.jsonl`). 100 forests in each row, measured once with `vision/experiments/unfamiliar.py`.

**It finds a figure that it has never seen just as often.** So it has not only learned this project's one figure by heart. But the detector is a little less sure: the score fell in 78 of the 100 forests (the median is 0.023 lower). The two that it misses are the same in all three tests (seeds 1065 and 1086). RX finds more than before, because the new colours of clothes stand out more, so its rows cannot be used to say whether the figure is easier to see.

**The new figure is made of the same smooth shapes in plain paint.** So the detector could have learned "something smooth of the size of a person". The next section shows that it had.

**A new place gives about five times as many false alarms:** 5.3 against 1.1 per hectare (39 against 8, and the uncertainty goes from 2.6 to 15 times). Half of them are tree trunks on the ground (19 of 39), and a third are bushes (13). The same happens for RX. So a limit that is set in one place does not hold in another. The forest floor and the sun were changed at the same time, so it is not known which of them does it. Both figures are still made of simple shapes, in the same simulator with the same trees.

## Things that are not people

`trained-both` cannot tell a person from a rucksack. In the same 100 forests there is now no person at all, but a thing in the place where the person lay. The things are made in `vision/simulator/things.py` in the colours of the jackets, so that the colour gives nothing away:

- **Rucksack:** a large one for hiking, 0.7 m long, with a sleeping mat.
- **Tarpaulin:** from 1.2 × 0.8 to 2.2 × 1.5 m with a few folds.
- **Heap:** exactly the shapes that the person is made of, thrown at random within an arm's length.

The table shows how often the thing was reported as a person, so here low is good:

| Looks with | What lies there | A | B | C |
|---|---|---|---|---|
| `trained-both` | person (from before) | 98 % | 98 % | 82 % |
| `trained-both` | heap | 97 % (92-99) | 97 % (92-99) | 78 % (69-85) |
| `trained-both` | rucksack | 91 % (84-95) | 95 % (89-98) | 57 % (47-66) |
| `trained-both` | tarpaulin | 68 % (58-76) | 86 % (78-91) | 33 % (25-43) |
| `ordinary` | person (from before) | 60 % | 45 % | 26 % |
| `ordinary` | heap | 41 % (32-51) | 35 % (26-45) | 26 % (18-35) |
| `ordinary` | rucksack | 9 % (5-16) | 12 % (7-20) | 8 % (4-15) |
| `ordinary` | tarpaulin | 0 % (0-4) | 1 % (0-5) | 0 % (0-4) |
| RX | person (from before) | 43 % | 35 % | 29 % |
| RX | heap | 41 % (32-51) | 32 % (24-42) | 28 % (20-37) |
| RX | rucksack | 34 % (25-44) | 26 % (18-35) | 25 % (18-34) |
| RX | tarpaulin | 48 % (38-58) | 42 % (33-52) | 27 % (19-36) |

`python3 -m vision.experiments.table docs/results/model/tuning/NAME.jsonl docs/results/model/unfamiliar/rucksack-NAME.jsonl` (`heap-` and `tarpaulin-` for the others, and for RX the first file is `docs/results/forest-tuning.jsonl`). 100 forests in each row, measured once with `vision/experiments/unfamiliar.py --changes heap rucksack tarpaulin` and the old limits ([log 74](../decision-log.md)). The false alarms elsewhere in the forest are about as before, and with `trained-both` and A they are exactly the same.

**The detector has mostly learned "something smooth and coloured that does not belong in the forest".** It reports a rucksack almost as often as a person, but a tarpaulin less often (it almost always passed over the green ones: 17 of 20). So its 98 % here, and its 30 of 30 people on [whole flights](earlier-flights.md#the-same-30-forests-with-the-trained-model), show that it finds what does not belong in the forest, and not that it can see whether it is a person.

**The training in this project has done it.** The pretrained detector (`ordinary`) has only seen ordinary photographs. It takes 9 % of the rucksacks and none of the tarpaulins for a person, but it also finds only 60 % of the people. The likely reason is that the simulated training pictures never had anything smooth and coloured in them other than the person, the bushes, the stones and the trunks. So there was nothing that taught the detector the difference. Which part of the training did it is not measured: only `ordinary` and `trained-both` were tried on the things.

**Reasons to be careful.** The heap is the weakest test: a body, a head, arms and legs close together look like a person who is curled up, so it is not quite wrong to report it. The rucksack and the tarpaulin are also made of smooth shapes without cloth and pattern, and real ones have not been tried. In a search for a missing person, a rucksack that was left behind is a good clue, but it must not be reported as a person.

## Learning the difference

Measured 2026-12-28. The next detector learned the difference for the most part, but not when the thing is blue. `trained-things` is trained on the same pictures as `trained-both` and on 1,485 more from 300 new forests. In those there is no person, but a rucksack, a tarpaulin or a random lump of two to six shapes in the colours of the jackets (`odd_thing` in `vision/simulator/things.py`). The pictures have no box, so they tell the detector that there is nobody.

Both detectors were tried on the same 100 new forests (seeds 1100-1199, 300 trees per hectare). The rule for when the new one was allowed to replace the old one was written before the training ([log 79](../decision-log.md)). Rubbish sacks, folding chair and tent are shapes that neither of the detectors is trained on. The table shows how often what lies there was reported as a person:

| What lies there | `trained-both` | `trained-things` | Difference |
|---|---|---|---|
| the usual person | 99 % | 99 % | 0 |
| the unfamiliar figure | 97 % | 94 % | −3 (−8 to +1) |
| rucksack, trained on | 95 % | 31 % | −64 (−73 to −55) |
| tarpaulin, trained on | 77 % | 21 % | −56 (−66 to −46) |
| rubbish sacks, not trained on | 65 % | 23 % | −42 (−53 to −32) |
| folding chair, not trained on | 95 % | 26 % | −69 (−78 to −60) |
| tent, not trained on | 85 % | 18 % | −67 (−76 to −57) |
| heap of the person's shapes | 98 % | 93 % | −5 (−10 to −1) |

`python3 -m vision.experiments.old_or_new docs/results/model/tuning/trained-both.jsonl docs/results/model/tuning/trained-things.jsonl docs/results/model/old-or-new`. Method A, 100 forests in each row, measured once with `vision/experiments/unfamiliar.py`. Other false alarms: 0.9-1.1 per hectare before and 0.5-0.8 after.

**The three things that it has not trained on are reported 67 times of 300, against 245 before.** So it has learned more than the rucksack and the tarpaulin. But the test has the same kind of forest, the same sun and the same colours as the training, and the random lumps are made of the same kind of shapes. The tent and the folding chair look least like the lumps, and therefore they tell the most. The three things were tried in the same 100 forests.

**Blue things still fool it.** Of the five things in blue it reported 69 of 110, and of the same things in all other colours 50 of 390:

| Colour | The three things not trained on | Rucksack and tarpaulin |
|---|---|---|
| blue | 42 of 66 | 27 of 44 |
| all others | 25 of 234 | 25 of 156 |

I saw this only afterwards, and why it is so has not been looked into. Before the training the detector reported 110 of the 110 blue ones. A person in a blue jacket is found in 22 of 22 forests.

**It may cost a little.** The result for the unfamiliar figure is exactly at the limit of the rule, and the uncertainty goes all the way down to 8 fewer of 100. All three that it loses have a beige jacket (9 of 13 against 12). With the next possible limit, 0.54 and not 0.52, it would have been four fewer, and then the rule would have said no.

On the real photographs from the quarry (`vision/experiments/model_on_real.py`) it is also slightly behind, but within the rule:

| False alarms | `trained-both` | `trained-things` |
|---|---|---|
| one for every ten pictures | 93 % | 91 % |
| one for every two pictures | 97 % | 95 % |

There the limit is set on the same photographs and not at the drone's 0.52. Both tests point the same way: it may be a little worse at people who look different from those in the training pictures.

**It still reports the heap,** which is made of the person's own shapes.

**The method matters more than before.** B adds up weak signs, and with the new detector a thing gives many weak signs. B reports the things 37-56 times of 100, where A reports them 18-31 times. C reports them only 0-8 times, but it also finds fewer people: 87 % of the usual person and 69 % of the unfamiliar figure. `python3 -m vision.experiments.table docs/results/model/tuning/trained-things.jsonl docs/results/model/old-or-new/NAME-trained-things.jsonl`

## When the person stands, sits or walks

Measured 2026-12-28. `trained-upright` is trained on the same as `trained-things` and on 1,514 more pictures where the person is on their feet or sits. It replaced `trained-things` in the drone, and has since been [replaced itself](#when-no-two-people-are-alike). Both were tried in 100 new forests (seeds 2300-2399, 300 trees per hectare). The table shows what the drone reports in the end: found in the search from 40 m and still approved after the second look from 25 m.

| In the forest | `trained-things` | `trained-upright` | Difference |
|---|---|---|---|
| someone who stands | 69 % | 94 % | +25 (+17 to +34) |
| someone who sits | 80 % | 97 % | +17 (+10 to +25) |
| someone who walks (only the search) | 93 % | 97 % | +4 (+1 to +8) |
| the usual person, who lies down | 99 % | 100 % | +1 (0 to +3) |
| three figures made by others | 95 % | 97 % | +2 (0 to +5) |
| the unfamiliar figure, who lies down | 80 % | 73 % | −7 (−15 to +1) |
| rucksack | 9 % | 13 % | +4 (−2 to +10) |
| tarpaulin | 0 % | 0 % | 0 |
| rubbish sacks | 2 % | 1 % | −1 (−3 to 0) |
| folding chair | 3 % | 2 % | −1 (−5 to +3) |
| tent | 1 % | 0 % | −1 (−3 to 0) |

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/third-search docs/results/model/both-steps/third-again trained-things:0.5229:0.1 trained-upright:0.6:0.16`. 100 forests in each row. The two numbers after each detector are the limit in the search and the limit in the second look.

**For the things, low is good.** The five things were reported 16 times of 500, against 15 before. So the many more people did not cost more false alarms.

**The unfamiliar figure is the price.** The search finds it 97 times of 100 with both detectors, but the second look approves it less often: 73 times against 80. In forests 2200-2299, with the same limits, it was 76 against 85. The figure has other measurements, another position and other clothes than the training pictures. Olive green and beige clothes are the most difficult (19 of 36 in those two colours here, against 54 of 64 in the others). That is why the next detector was trained on people who are all different.

**The three figures made by others tell the most** about whether it knows a person who is on their feet. They are a woman and a man who stand, and a training dummy that sits. They have faces, hair and clothes, and the detector has never trained on them. The other figures that stand, sit and walk are the same shapes as in the training.

**This was the third attempt.** The rule was written down before each measurement, and the detector failed it the first two times:

| Forests | Limits for the new one | Standing and sitting reported | Things reported, of 500 | Answer |
|---|---|---|---|---|
| 2100-2199, only the search | 0.4661 | 10 points more often, those who walk included | 189 against 92 | no, [log 104](../decision-log.md) |
| 2200-2299, both steps | 0.4661 and 0.14 | 190 against 145 of 200 | 38 against 18 | no, [log 109](../decision-log.md) |
| 2300-2399, both steps | 0.60 and 0.16 | 191 against 149 of 200 | 16 against 15 | yes, [log 111](../decision-log.md) |

The detector is the same in all three. Only the limits were moved: the first was set in forests without things, the next on 50 forests with things and the last on 150. The 100 forests in each test were new when the rule was written.

## When no two people are alike

Measured 2026-12-29. `trained-varied` was in the drone on the flights from 29 December. It is trained on the same as `trained-upright` and on 5,253 more pictures: people whose height, position and clothes are new every time, bags for which the same is true, and the known figures seen from the height of the second look ([how they are made](../code/19-no-two-alike.md)). Both were tried in 100 new forests (seeds 2400-2499, 300 trees per hectare). The table shows what the drone reports in the end: found from 40 m and still approved from 25 m.

| In the forest | `trained-upright` | `trained-varied` | Difference |
|---|---|---|---|
| the usual person, who lies down | 99 % | 99 % | 0 |
| someone who stands | 96 % | 95 % | −1 (−5 to +2) |
| someone who sits | 98 % | 99 % | +1 (0 to +3) |
| someone who walks (only the search) | 100 % | 98 % | −2 (−5 to 0) |
| the unfamiliar figure, who lies down | 82 % | **98 %** | +16 (+8 to +24) |
| a woman and a man made by others, laid down | 100 % | 100 % | 0 |
| three figures made by others, standing and sitting | 99 % | 99 % | 0 |
| rucksack | 16 % | 8 % | −8 (−14 to −2) |
| tarpaulin | 0 % | 0 % | 0 |
| rubbish sacks | 2 % | 0 % | −2 (−5 to 0) |
| folding chair | 2 % | 1 % | −1 (−5 to +2) |
| tent | 0 % | 0 % | 0 |

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/fourth-search docs/results/model/both-steps/fourth-again trained-upright:0.6:0.16 trained-varied:0.61:0.28`. 100 forests in each row, and the rule was in [log 113](../decision-log.md) before the training began. For the things, low is good.

**It finds more and makes fewer mistakes.** Of six kinds of people who do not walk, 590 of 600 are reported, against 574. Of the five kinds of things, 9 of 500 are taken for a person, against 20.

**The limit in the search is set by the flying time.** The final test was first judged with 0.41, and there too all the requirements were met: 596 of 600 people and the same 9 things. But with 0.41 the drone would have to go back to 20 places per flight, on average, where there is nothing, and on the first flight there were 38 finds. With 0.61 it is 0.7 per flight in the practice forests, and that costs 6 of the 600. The limit was moved because of the practice forests and that one flight, and not because of the numbers here ([log 119](../decision-log.md)).

**On real photographs it is as good as before.** In the quarry it finds 91.1 % of the 548 people at one false alarm for every ten pictures, against 91.6 % for `trained-upright`. At one for every picture it is 97.3 against 96.4 % (`vision/experiments/model_on_real.py`).

**The unfamiliar figure is an easier test than before.** It is not part of the training, but some of the people in the training pictures look more like it than the earlier ones did, who all had the same height and one of the same eight jackets. The figures made by others are the clean test: they have faces, hair and folded clothes, and no detector has trained on them. Both detectors find those.

## When a rucksack has a name

Measured 2026-12-30. `trained-bags` is the detector in the drone now. It can give two names to what it sees, "person" and "bag", because [a rucksack is a clue](../code/21-a-rucksack-is-a-clue.md): its owner may be near. Both detectors were tried once in 100 new forests (seeds 2600-2699, 300 trees per hectare). The table shows what the drone reports in the end: found from 40 m and still approved from 25 m.

| Reported as a person | `trained-varied` | `trained-bags` | Difference |
|---|---|---|---|
| the usual person, who lies down | 97 % | 98 % | +1 (0 to +3) |
| someone who stands | 91 % | 93 % | +2 (0 to +5) |
| someone who sits | 97 % | 97 % | 0 |
| someone who walks (only the search) | 95 % | 96 % | +1 (0 to +3) |
| the unfamiliar figure, who lies down | 98 % | 97 % | −1 (−3 to 0) |
| a woman and a man made by others, laid down | 99 % | 100 % | +1 (0 to +3) |
| three figures made by others, standing and sitting | 98 % | 98 % | 0 |
| rucksack | 9 % | 4 % | −5 (−10 to 0) |
| tarpaulin | 0 % | 0 % | 0 |
| rubbish sacks | 1 % | 1 % | 0 |
| folding chair | 1 % | 0 % | −1 (−3 to 0) |
| tent | 0 % | 0 % | 0 |

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/clue-search docs/results/model/both-steps/clue-again trained-varied:0.61:0.28 trained-bags:0.58:0.28:0.61:0.78`. 100 forests in each row, and the rule was in [log 125](../decision-log.md) before the training began.

**88 of 100 rucksacks are reported as a bag.** So are 13 of the 100 heaps of rubbish sacks, which are also something that somebody has left behind, and 4 of the 100 tents, but no person, tarpaulin or chair.

**All five requirements were met.** The six kinds of people who do not walk are reported 583 times out of 600, against 580, and the five kinds of things are taken for a person 5 times out of 500, against 11. On real photographs from the quarry it finds 91.6 % of the 548 people at one false alarm for every ten pictures, against 91.1 % (`vision/experiments/model_on_real.py`).

## What looks like a bag counts against a person

Measured 2026-12-30 in 100 forests that nothing had seen before (seeds 2800-2899, 300 trees per hectare). These are the limits in the drone now. Most of what is taken for a person by mistake also looks like a bag. So the drone takes a fifth of the confidence in a bag away from the confidence in a person, and can then report a person who is more hidden: the limit is 0.21 instead of 0.28.

| Reported after both looks | Before | Now |
|---|---|---|
| the six kinds of people who stay in one place, of 600 | 569 | 580 |
| the five kinds of things, as a person, of 500 | 6 | 7 |
| rucksacks as a bag, of 100 | 87 | 87 |

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/rule-search docs/results/model/both-steps/rule-again trained-bags:0.58:0.28:0.61:0.78 trained-bags:0.58:0.21:0.61:0.78:0.2`. The rule for keeping it was written first ([log 142](../decision-log.md)): at least as many people, and at most two more false reports. Of the 7 things, 2 were rucksacks, 2 heaps of sacks, 2 chairs and 1 a tarpaulin. All six kinds of people are reported as often as before or more often.

## More pictures of chairs

Measured 2026-12-31 in 100 more forests that nothing had seen (seeds 3200-3299), and with the folding chair in 200 more (3300-3499). `trained-seats` was made because leaves can make a folding chair look like somebody in a jacket.

| Reported after both looks | `trained-bags` | `trained-seats` |
|---|---|---|
| the six kinds of people who stay in one place, of 600 | 577 | 572 |
| rucksack, tarpaulin, sacks and tent, as a person, of 400 | 0 | 1 |
| folding chairs, as a person, of 300 | 4 | 7 |
| rucksacks as a bag, of 100 | 86 | 82 |

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/seats-search docs/results/model/both-steps/seats-again trained-bags:0.58:0.21:0.61:0.78:0.2 trained-seats:0.7:0.1:0.8:0.89:0.5`

`trained-seats` failed three of the six requirements that were written before the test, so `trained-bags` stays in the drone ([log 158, 160 and 161](../decision-log.md)). The third was the photographs from the quarry, where it finds 90.3 % of the people, against 91.6 %.

## What the numbers do not say

On 2026-12-27 a review calculated the numbers for the first detectors, up to `trained-both`, again. It also looked for a leak, which means that something from the test was also in the training. The numbers were right, and there was no leak, but it found these reasons to be careful with them:

- Every person in their training pictures, and in the first tables on this page, is the same figure: ten simple shapes in smooth colours without folds, hair or face, 1.7 m long and lying down. All 32 kinds of clothes were part of the training. The forest floor is one of five pictures, and the detector has seen those too.
- The 200 forests have only 100 people. It is the same person at 300 and at 400 trees, and the two that are missed at 300 are also among the four at 400.
- A and B are equally good because both are almost at the top. Whether one of them is better when it gets harder is not measured. 600 trees have not been tried with the detector.
- C is behind in a way that is known: none of the detectors is trained on combined pictures. The combined picture is also mirrored and has half the resolution, but that makes no difference when it is tried on single pictures (30 of them). A detector that was trained on combined pictures could do better.
- RX sees the pictures in half size and the detector in full size. Some of the lead over RX may be due to that. What the training does can be seen in the difference from `ordinary` to the others.
- There are more false alarms than the one per hectare that the limits were set for: up to 2.6. With equally many for all, the shares move at most 1 point for the two best detectors.
- The quarry is one place, filmed many times, and the actors look like those from the training. The limit is chosen on the same pictures. It shows that the detector works in one more place, not how many it finds.
- Each detector is trained once. Another seed would give slightly different numbers.

## Run it again

The training uses a Python environment of its own. [START_HERE.md](../../START_HERE.md) says how it is made. First download `SARD-fixed.zip` (4.8 GB) from https://zenodo.org/records/24034563 to `~/drone-data/model/downloaded/sard/`. Put `bash ~/drone/scripts/with-lock` in front of every line that uses the graphics card, which is all but the first, so that only one of them runs at a time.

```
export PYTHONPATH=~/drone
python3 -m vision.training.sard ~/drone-data/model/downloaded/sard/SARD-fixed.zip ~/drone-data/model/real
python3 -m vision.training.model_pictures --seeds 300-599 --out ~/drone-data/model/simulated
python3 -m vision.training.model_pictures --seeds 600-899 --who things --out ~/drone-data/model/things
python3 -m vision.training.model_pictures --seeds 300-599 --who upright --out ~/drone-data/model/upright
python3 -m vision.training.model_pictures --seeds 300-599 --who anybody --altitudes 40 25 --out ~/drone-data/model/anybody
python3 -m vision.training.model_pictures --seeds 600-899 --who bags --altitudes 40 25 --out ~/drone-data/model/bags
python3 -m vision.training.model_pictures --seeds 300-599 --who known --altitudes 25 --out ~/drone-data/model/known
python3 -m vision.training.model_pictures --seeds 300-599 --who bags --altitudes 40 25 --out ~/drone-data/model/bags-more
python3 -m vision.training.model_pictures --seeds 600-899 --who seats --altitudes 40 25 --out ~/drone-data/model/seats
cd ~/drone-data/model
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-real real
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-simulated simulated
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-both real simulated
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-things real simulated things
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-upright simulated real things upright
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-varied simulated real things upright anybody bags known
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-bags simulated real things upright anybody bags bags-more known
~/drone-build/venv-model/bin/python -m vision.training.train_model trained-seats simulated real things upright anybody bags bags-more known seats
cd ~/drone
~/drone-build/venv-model/bin/python -m vision.experiments.compare_model --models ordinary ~/drone-data/model/trained-*/checkpoint_best_total.pth --like docs/results/forest-final.jsonl --densities 300,400 --out ~/drone-data/model/measured/final
~/drone-build/venv-model/bin/python -m vision.experiments.model_on_real ~/drone-data/model/downloaded/sard/SARD-fixed.zip ordinary ~/drone-data/model/trained-*/checkpoint_best_total.pth
```

For the detectors before `trained-bags`, rucksacks and bags had no box in the pictures. `model_pictures.py` now gives them one, so those detectors do not come out the same with these commands.

The training of `trained-simulated` was closed by the system just after it had stopped, because the computer ran out of memory. That is why `checkpoint_best_ema.pth` is used instead of `checkpoint_best_total.pth`. The numbers in them are the same: the second file is a copy of the first.

SARD is made by Sasa Sambolek and Marina Ivasic-Kos, CC BY 4.0: https://zenodo.org/records/24034563
