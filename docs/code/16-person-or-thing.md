# Person or thing

The first trained detector took a rucksack for a person. This page is about how it was trained again, into `trained-things`, and about the rule for whether a new detector may replace the old one. It has been trained more times since: with [people who do not lie down](18-when-the-person-walks.md), with [people who are all different](19-no-two-alike.md), and with [a name for bags](21-a-rucksack-is-a-clue.md). [The trained detector](../results/trained-model.md) has the results of them all.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `odd_thing` | a random lump of two to six shapes, only for training |
| [`things.py`](../../vision/simulator/things.py) `sacks` `chair` `tent` | things that the detector is never trained on |
| [`model_pictures.py`](../../vision/training/model_pictures.py) `one_seed` | with `--who things`: training pictures with a thing and without a box |
| [`old_or_new.py`](../../vision/experiments/old_or_new.py) `verdict` | the rule for whether the new detector may replace the old one |
| [`forest.py`](../../vision/simulator/forest.py) `forest` | with `left`: things in the same forest as the person |
| [`measure.py`](../../vision/flights/measure.py) `what_lies_there` | which things were reported as a person, and how many finds had nothing there |
| [`evaluate.py`](../../vision/flights/evaluate.py) `left_behind` | the same over many flights, before and after the second look |

## A picture without a box is also an answer

The detector learns from pictures with a box around each person. A picture without boxes says "nobody is here", and everything in it becomes an example of something that is not a person. In the first training pictures, only bushes, stones and trunks ever lay there without a box. So the detector could get away with learning "something smooth in a clothing colour".

The new training pictures show 300 other forests, where a thing lies in the place of the person and has no box. To get these pictures right, the detector has to learn whether it is a person.

Half of the things are rucksacks and tarpaulins. The rest are lumps with a random shape, size and colour, so that no two are alike. If all of them had been rucksacks, the detector could have learned the rucksack by heart and still reported everything else.

The test therefore has three things that are not in the training pictures: rubbish sacks, a folding chair and a tent. In the search they were taken for a person 67 times of 300, against 245 before, so it had learned more than the things it was shown. Most of those that were left were blue ([the results](../results/trained-model.md#learning-the-difference)).

## The rule comes before the numbers

A new detector can be better in one way and worse in another. So what it has to pass is written down in [the decision log](../decision-log.md) before the training begins, and `verdict` is the same rule as code. For `trained-things` it was this ([log 79](../decision-log.md)):

| Requirement | Result | Answer |
|---|---|---|
| at most 3 fewer of 100 of the usual person | 99 against 99 | yes |
| at most 3 fewer of 100 of a figure that it is not trained on | 94 against 97 | yes |
| rubbish sacks, folding chair and tent: at most half as many | 67 against 245 | yes |
| at most 3 points fewer on real photographs | 91 against 93 % | yes |

## A new detector needs new limits

Each detector has its own way of being sure. So both limits are set again in the practice forests each time the detector is changed:

| Limit for a person | `trained-both` | `trained-things` | `trained-upright` | `trained-varied` | `trained-bags`, in the drone now |
|---|---|---|---|---|---|
| in the search, best picture | 0.6543 | 0.5229 | 0.60 | 0.61 | 0.58 |
| in the second look, average | 0.2 | 0.1 | 0.16 | 0.28 | 0.21, after [what looks like a bag is taken off](21-a-rucksack-is-a-clue.md#two-maps) |

Practice forest 76 shows why. The person there can only be seen clearly from one of eight sides and scores 0.19 on average with `trained-things`. With the old limit of 0.2 the drone would have found the person, looked once more and answered no.

The limits for the three newest detectors were set in forests where things also lay, because in a forest without things a limit that is too low looks fine.

## The test in the air

Training pictures and fixed cameras are not a flight. So each new detector is also flown over new forests, with one person and four things in each: a rucksack, rubbish sacks, a folding chair and a tent. The search may point at a rucksack too many, because that only costs a second look. The answer is given in the second look, and there `trained-things` let 6 of 120 things through and `trained-varied`, trained on people in many kinds of clothes, none ([the flights](../results/earlier-flights.md)).

Rucksacks still got through now and then, and that is why the detector in the drone now has [a name for them](21-a-rucksack-is-a-clue.md).
