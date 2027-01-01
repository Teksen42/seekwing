# People where no two are alike

A missing person rarely looks like those that the detector has practised on. So `trained-varied`, and the detectors after it, are trained on people and bags that a program makes up, with a new size, a new position and new colours every time. [The trained detector](../results/trained-model.md#when-no-two-people-are-alike) has the results.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `anybody` | a new person for each seed |
| [`things.py`](../../vision/simulator/things.py) `any_bag` | a new rucksack or sports bag for each seed |
| [`model_pictures.py`](../../vision/training/model_pictures.py) `around_somebody` | places in the square around a find, 25 m up, where the training pictures are taken |
| [`unfamiliar.py`](../../vision/experiments/unfamiliar.py) `laid` | a woman and a man that others have modelled, laid down. Only for the test |
| [`limits.py`](../../vision/experiments/limits.py) `best` `few_visits` | the two limits for a new detector, found in forests that have been seen before |
| [`both_looks.py`](../../vision/experiments/both_looks.py) `verdict_varied` | the rule for whether the new detector may replace the old one |

![Twelve people made for training, seen from 25 m](../pictures/training-people.jpg)

*Cut-outs of training pictures from 12 forests between seed 300 and 567, made with `python3 -m vision.training.model_pictures --who anybody --altitudes 40 25`.*

## A new person every time

Until then, all the people in the training pictures had the same height and one of the same eight jackets, and the detector only saw them from 40 m. An unfamiliar figure was found in the search in 97 of 100 new forests, but the second look from 25 m rejected 24 of them again, most often those in olive and beige clothes.

Now `anybody` draws lots for almost everything:

| | Can be |
|---|---|
| height | 1.1-1.95 m |
| position | lies down (55 %), stands (20 %), sits (15 %), squats (10 %) |
| someone who lies down | on their back, side or stomach, and everything in between |
| knees, hips, shoulders, elbows | bent at random, but only as far as joints can go |
| jacket, trousers, shoes | each its own colour, from black to white and from grey to strong |
| bag on the back | one in five |

What is always there is a head, a body and four limbs with the right lengths, put together in the right way. That is what the detector has to learn.

## Bags made the same way

If the detector learns that anything with a strong colour can be a person, it also reports every rucksack. To prevent that, there are almost as many pictures of bags. For `trained-varied` they had no box, and for the detectors after it they have [a box with the name "bag"](21-a-rucksack-is-a-clue.md). `any_bag` uses the same `cloth` for the colours as `anybody`, so the colour cannot tell them apart, and only the shape is left.

## The same height as the second look

From 25 m a person is 40 / 25 = 1.6 times as long in the picture as from 40 m, and fills 1.6² = 2.56 times as many pixels. Half of the work in the air is done from that height, so `around_somebody` takes training pictures from four of the eight places that the drone flies past. A person who is almost hidden is not used. The limit for that is also multiplied by 2.56, so that it means the same at both heights.

## Setting the two limits

`limits.py` tries all pairs of limits in forests that have been seen before, one for the search and one for the second look, and takes the pair that reports most people without reporting more things than the old detector. Then the limit in the search is raised until the drone, on average, has to go back to at most one place per flight where there is nothing (`few_visits`). Each of those costs 40-50 seconds in the air. For `trained-varied` it went like this:

| Limits | People of 250 | Things of 550 | Places with nothing per flight |
|---|---|---|---|
| old detector, 0.60 and 0.16 | 234 | 32 | 0.5 |
| new detector, 0.30 and 0.28 | 249 | 24 | 56 |
| new detector, 0.41 and 0.28 | 248 | 21 | 20 |
| new detector, 0.61 and 0.28 | 246 | 16 | 0.7 |

`python3 -m vision.experiments.limits trained-upright:0.6:0.16 trained-varied docs/results/model/both-steps/{new,third,varied-practice}`

`visits` converts from a practice forest, which is 20 × 37 m, to a flight over 200 × 200 m, which is 54 times as much. The first limit for `trained-varied`, 0.41, was set before this was done, and [the first flight with it gave 38 finds](../attempts.md#2026-12-29-38-finds-on-one-flight).

These numbers come from the forests that the limits were chosen in, so they are not a result. The final test was made in 100 forests that nobody had opened, and its rule was written down before the training began ([log 113](../decision-log.md)). The unfamiliar figure was reported in 98 of them, against 82 before, and all five requirements were met ([the results](../results/trained-model.md#when-no-two-people-are-alike)).
