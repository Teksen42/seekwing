# People where no two are alike

The missing person rarely looks like those that the model has practised on. So `trained-varied` is trained on people and bags that a program makes up, with a new size, a new position and new colours every time. The numbers are in `docs/results/trained-model.md`.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `anybody` | a new person for each seed |
| [`things.py`](../../vision/simulator/things.py) `any_bag` | a new rucksack or sports bag for each seed |
| [`model_pictures.py`](../../vision/training/model_pictures.py) `around_somebody` | places in the square around a find, 25 m up, where the training pictures are taken |
| [`unfamiliar.py`](../../vision/experiments/unfamiliar.py) `laid` | a woman and a man that others have modelled, laid down. Only for the test |
| [`limits.py`](../../vision/experiments/limits.py) `best` `few_visits` | the two limits for a new model, found in forests that have been seen before |
| [`both_looks.py`](../../vision/experiments/both_looks.py) `verdict_varied` | the rule: may the new model replace the old one? |

![Twelve people made for training, seen from 25 m](../pictures/training-people.jpg)

*Cut-outs of training pictures from 12 forests between seed 300 and 567, made with `python3 -m vision.training.model_pictures --who anybody --altitudes 40 25`.*

## What is the same gets learned by heart

Until then, all the people in the training pictures had the same height and one of the same eight jackets, and the model only saw them from 40 m. It could get away with learning exactly that figure. In 100 new forests the search found the unfamiliar figure 97 times, but the second look from 25 m rejected 24 of them again. Of the unfamiliar figures in olive and beige clothes, 19 of 36 were reported, and of the rest 54 of 64.

Instead, `anybody` draws lots for almost everything:

| | Can be |
|---|---|
| height | 1.1-1.95 m |
| position | lies down (55 %), stands (20 %), sits (15 %), squats (10 %) |
| someone who lies down | on their back, side or stomach, and everything in between |
| knees, hips, shoulders, elbows | bent at random, but only as far as joints can go |
| jacket, trousers, shoes | each its own colour, from black to white and from grey to strong |
| bag on the back | one in five |

The only thing that is always there is what makes it a person: a head, a body and four limbs with the right lengths, put together in the right way. That is what the model has to learn.

## Bags made the same way

If the model learns that anything with a strong colour can be a person, it also reports every rucksack. To prevent that, there are almost as many pictures of bags, and they have no box (chapter [16](16-person-or-thing.md)). `any_bag` uses the same `cloth` for the colours as `anybody`, so the colour cannot tell them apart, and only the shape is left.

## The same height as the second look

From 25 m a person is 40 / 25 = 1.6 times as long in the picture as from 40 m, and fills 1.6² = 2.56 times as many pixels. Half of the work in the air is done from that height, so `around_somebody` takes training pictures from four of the eight places that the drone flies past. A person who is almost hidden is not used. The limit for that is also multiplied by 2.56, so that it means the same at both heights.

## Setting the two limits

`limits.py` tries all pairs of limits in forests that have been seen before, and takes the pair that reports most people without reporting more things than the old model. Then the limit in the search is raised until the drone, on average, has to go back to at most one place per flight where there is nothing (`few_visits`). Each of those costs 40-50 seconds in the air:

| Limits | People of 250 | Things of 550 | Places with nothing per flight |
|---|---|---|---|
| old model, 0.60 and 0.16 | 234 | 32 | 0.5 |
| new model, 0.30 and 0.28 | 249 | 24 | 56 |
| new model, 0.41 and 0.28 | 248 | 21 | 20 |
| new model, 0.61 and 0.28 | 246 | 16 | 0.7 |

`python3 -m vision.experiments.limits trained-upright:0.6:0.16 trained-varied docs/results/model/both-steps/{new,third,varied-practice}`

## The final test

The limits were chosen because they look good in exactly those forests, so the numbers above do not count as a result. The final test was made in 100 other forests that nobody had opened, and the rule for it was in `docs/decision-log.md` no. 113 before the training began. With 0.61 and 0.28:

| Requirement | Old | New | Answer |
|---|---|---|---|
| the unfamiliar figure is reported more often, and not by chance | 82 | 98 of 100 | yes |
| five other kinds of people: at most 8 fewer | 492 | 492 of 500 | yes |
| five kinds of things: at most 10 more | 20 | 9 of 500 | yes |
| someone who walks: at most 3 fewer in the search | 100 | 98 of 100 | yes |
| real photographs: at most 3 percentage points fewer | 91.6 | 91.1 % | yes |

`python3 -m vision.experiments.both_looks docs/results/model/both-steps/fourth-search docs/results/model/both-steps/fourth-again trained-upright:0.6:0.16 trained-varied:0.61:0.28`

The model was first judged in these forests with 0.41 in the search, and met all the requirements with that limit too. But the first flight with 0.41 gave 38 finds, and the drone has to go back to each of them. The practice forests had given 295 finds with nothing there in 800 forests. That did not sound like much, but a practice forest is 20 × 37 m, and a flight covers 200 × 200 m, 54 times as much. `visits` now converts the number to a whole flight, so that this mistake can be seen beforehand. The limit was raised for that reason, and not because of the numbers in the final test (`docs/decision-log.md` no. 119).
