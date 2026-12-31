# Person or thing

The model from chapter [12](12-a-trained-model.md) took a rucksack for a person. This page is about how it was trained again, into `trained-things`, and about the rule for whether the new one may be used. Since then it has been trained twice more: with people who do not lie down (chapter [18](18-when-the-person-walks.md)), and with people who are all different (chapter [19](19-no-two-alike.md)). The numbers are in `docs/results/trained-model.md` and `docs/results/flights-over-the-forest.md`.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `odd_thing` | a random lump of two to six shapes, only for training |
| [`things.py`](../../vision/simulator/things.py) `sacks` `chair` `tent` | things that the model is never trained on |
| [`model_pictures.py`](../../vision/training/model_pictures.py) `one_seed` | with `--who things`: training pictures with a thing and without a box |
| [`old_or_new.py`](../../vision/experiments/old_or_new.py) `verdict` | the rule: may the new model replace the old one? |
| [`forest.py`](../../vision/simulator/forest.py) `forest` | with `left`: things in the same forest as the person |
| [`measure.py`](../../vision/flights/measure.py) `what_lies_there` | which things were reported as a person, and how many finds had nothing there |
| [`evaluate.py`](../../vision/flights/evaluate.py) `left_behind` | the same over many flights, before and after the second look |

## A picture without a box is also an answer

The model learns from pictures with a box around each person. A picture without boxes says "nobody is here", and everything in it becomes an example of something that is not a person. In the first training pictures, only bushes, stones and trunks ever lay there without a box. So the model could get away with learning "something smooth in a clothing colour".

The new training pictures show 300 other forests, where a thing lies in the place of the person and has no box. To get these pictures right, the model has to learn whether it is a person.

Half of the things are rucksacks and tarpaulins. The rest are lumps with a random shape, size and colour, so that no two are alike. If all of them had been rucksacks, the model could have learned the rucksack by heart and still reported everything else.

## Try with something it has not seen

Has it learned the difference, or only the things it was shown? The rucksack cannot answer that. Three things that are not in the training pictures can:

| In 100 new forests, method A (each picture alone) | Old model | New model |
|---|---|---|
| the usual person | 99 | 99 |
| a figure that it is not trained on | 97 | 94 |
| rucksack, trained on | 95 | 31 |
| rubbish sacks, not trained on | 65 | 23 |
| folding chair, not trained on | 95 | 26 |
| tent, not trained on | 85 | 18 |

The three at the bottom have fallen as much as the rucksack, but it is still about one in four. Most of them are blue: 42 of 66 blue ones were reported, against 25 of 234 in all other colours. A possible reason, which has not been tested, is in `docs/results/flights-over-the-forest.md`.

## The rule came before the numbers

A model can always look better in one way and worse in another. With the numbers in hand, it is easy to choose the rule that gives the answer one hoped for. To avoid that, the rule was written in `docs/decision-log.md` no. 79 before the training began, and `verdict` is the same rule as code:

| Requirement | Result | Answer |
|---|---|---|
| at most 3 fewer of 100 of the usual person | 99 against 99 | yes |
| at most 3 fewer of 100 of the unfamiliar figure | 94 against 97 | yes, only just |
| rubbish sacks, folding chair and tent: at most half as many | 67 against 245 | yes |
| at most 3 points fewer on real photographs | 91 against 93 % | yes |

The unfamiliar figure passed with the smallest possible margin. The new model may be a little worse at people who look different.

## A new model needs new limits

Each model has its own way of being sure. Both limits are set again in the practice forests each time the model is changed:

| Limit for a person | `trained-both` | `trained-things` | `trained-upright` | `trained-varied` | `trained-bags`, in the drone now |
|---|---|---|---|---|---|
| in the search, best picture | 0.6543 | 0.5229 | 0.60 | 0.61 | 0.58 |
| in the second look, average | 0.2 | 0.1 | 0.16 | 0.28 | 0.21, after what looks like a bag is taken off ([21](21-a-rucksack-is-a-clue.md)) |

The one in the second look was close to being forgotten the first time. The person in practice forest 76 can only be seen clearly from one of eight sides and gets 0.19 on average. With the old limit of 0.2 the drone would have found the person, looked once more and answered no. The limits for the three newest models were set in forests where things also lay, because in a forest without things a limit that is too low looks fine.

## The test in the air

Training pictures and fixed cameras are not a flight. The drone flew over 30 new forests with one person and four things in each, first with `trained-things` and later with `trained-varied` over 30 others:

| After the search, and after the second look | `trained-things` | `trained-varied` |
|---|---|---|
| people found, of 30 | 30, 30 | 30, 30 |
| things taken for a person, of 120 | 19, 6 | 40, 0 |
| other false alarms | 110, 0 | 55, 0 |

The two steps help in different ways. The search is allowed to point at a rucksack too many, because that only costs a second look. The answer is given in the second look, and there the distance between people and things has become larger: the person it was least sure of got 0.42, and the thing it was most sure of got 0.26. With `trained-things` it was 0.20 and 0.19, and 5 of the 6 things that got through were blue. The new model has seen people in many kinds of clothes (chapter [19](19-no-two-alike.md)), and on the 30 flights it rejected all blue things.

A rucksack could still get through. On the 50 other flights with things in the forest a rucksack got more than the limit of 0.28 five times (0.31, 0.35, 0.38, 0.47 and 0.60). That is why the model in the drone now has a name for it (chapter [21](21-a-rucksack-is-a-clue.md)).

The things that lay closest to the person were 12 m away. What happens when the rucksack lies right beside its owner is described in chapter [15](15-a-second-look.md).
