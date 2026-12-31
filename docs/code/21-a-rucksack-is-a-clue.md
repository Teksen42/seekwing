# A rucksack is a clue

A rucksack in the forest is not a person, but it is not nothing either. Whoever carried it can be nearby. That is why the drone can give three answers about a find: a person, a bag or nothing.

| Function | What it does |
|---|---|
| [`model_pictures.py`](../../vision/training/model_pictures.py) `BAGS` | which things get the name "bag" in the training pictures |
| [`detector.py`](../../vision/drone/detector.py) `KINDS` `Detector.found` | the two names that a box can have, and the boxes in a picture divided by name |
| [`finder.py`](../../vision/drone/finder.py) `BAG` `bags_alone` | searches for bags on a map of their own and keeps those that do not lie at a possible person |
| [`finder.py`](../../vision/drone/finder.py) `ask_for_a_second_look` | sends the drone back to all the possible people first and then to the bags |
| [`second_look.py`](../../vision/drone/second_look.py) `decide` `clearest` | answers person, bag or nothing |
| [`measure.py`](../../vision/flights/measure.py) `measure_bags` | counts afterwards how many rucksacks were reported |
| [`limits.py`](../../vision/experiments/limits.py) `best_for_bags` | sets the two limits for a bag |

## A name instead of nothing

On 110 flights with the model before this one, `trained-varied`, there were five false alarms, and all five were rucksacks. In the final test before that, 8 of the 9 mistakes were rucksacks too.

Until then, the answer in the training pictures was that a rucksack is nothing. So the model saw hundreds of rucksacks without a box and had to work out for itself that they were not people. Now each rucksack has a box that says "bag". Then the model has a right answer to give, and it is easier to tell two things apart when both of them have a name.

Tarpaulins, rubbish sacks, chairs and tents still have no box. They do not say as much about where their owner is.

## Two maps

Each point on the ground has two numbers: how sure the model has been, at most, of a person there, and how sure it has been, at most, of a bag. They are on separate maps, and each map has its own limit. If they were on the same one, a rucksack could push a person away.

When the search is over, the bags are sorted:

1. If the bag lies less than 2 m from a possible person, it is not a find of its own. It is probably someone who has it on.
2. The possible people are looked at again first, the one it is most sure of before the others. A person must never wait for a bag.
3. Then come the bags.

In the second look both numbers are worked out for each find, no matter what the search believed. A fifth of the number for a bag is first taken from the number for a person, because most of what is taken for a person by mistake also looks like a bag. In 100 new forests that gave 580 of 600 people instead of 569 (`docs/results/trained-model.md`). If enough is left, it is a person. Only otherwise can it be a bag. So a bag from the search can well end as a person.

## The clearest pictures count

A person is so large that they can be seen from most sides, so there the answer is the average of all the pictures. A rucksack is 70 cm long, and a few branches hide it completely. That is why only the clearest quarter of the pictures counts for a bag.

![The same rucksack seen from eight places](../pictures/rucksack-from-eight-sides.jpg)

*Practice forest 2200, simulated. The pictures were taken 25 m up from eight places around the rucksack, and all are made equally much lighter. The number is how sure the model is of a bag.*

From four of the places it is almost or completely hidden. The average is 0.38, and that is far below the limit of 0.78. The two clearest are 0.94 and 0.85. They give 0.90, and then it is a bag. In 150 practice forests, 126 rucksacks were reported in this way, against 121 with the average, and 16 other things and places against 20 (`vision/experiments/limits.py`).

## How good are the answers?

Tried once in 100 new forests (seeds 2600-2699, simulated, 300 trees per hectare), with the rule written down before the training (`docs/decision-log.md` number 125). The table shows what the drone reports in the end, after the second look:

| In the forest | `trained-varied` | `trained-bags`, in the drone now |
|---|---|---|
| people who stay in one place, six kinds, of 600 | 580 | 583 |
| rucksack taken for a person, of 100 | 9 | 4 |
| tarpaulin, rubbish sacks, chair or tent taken for a person, of 400 | 2 | 1 |
| rucksack reported as a bag, of 100 | | 88 |
| tarpaulin, rubbish sacks, chair or tent reported as a bag, of 400 | | 17 |
| a person reported as a bag, of 600 | | 0 |

Of the 17, 13 are rubbish sacks and 4 are tents. The first are also something that somebody has left behind.

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/clue-search docs/results/model/both-steps/clue-again trained-varied:0.61:0.28 trained-bags:0.58:0.28:0.61:0.78`

The rest of the results, also on real photographs, are in `docs/results/trained-model.md`.
