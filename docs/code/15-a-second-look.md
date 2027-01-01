# Is it a person? Look once more

The drone goes back to each find before it is reported (`scripts/run ... --look-again`). The numbers are in `docs/results/second-look.md` and `docs/results/trained-model.md`.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `rucksack` `tarpaulin` `heap` | things that are not people |
| [`unfamiliar.py`](../../vision/experiments/unfamiliar.py) `main` | puts them in the forest instead of the person and sees whether the model reports them |
| [`finder.py`](../../vision/drone/finder.py) `ask_for_a_second_look` | writes the finds in `again.txt` when the search is over |
| [`route.cpp`](../../flight/route.cpp) `around` | the route around each find, in the order that `ask_for_a_second_look` gives them: the one it is most sure of first. The drone flies around each find twice, first high and then low |
| [`second_look.py`](../../vision/drone/second_look.py) `SecondLook` | collects the scores at each find and answers yes or no |
| [`measure.py`](../../vision/flights/measure.py) `before_and_after` | the finds before and after the second look |

## What the model has learned

A model learns whatever separates pictures with a person from pictures without one. In the forests that the model was trained in, the person was the only smooth and coloured thing on the ground apart from bushes, stones and trunks. Then it can be enough to learn "something smooth in a clothing colour, of about the size of a person". That would give just as good numbers, as long as nothing else of that kind lies in the forest.

The only way to discover this is to put something else out there and see whether the model raises the alarm. This is a negative test. It asks whether the model stays silent when nobody is there.

I put a rucksack, a tarpaulin and a heap of the same shapes in the place where the person usually lies, in 100 forests. This is how often the model reported a person (method A, which looks in each picture alone):

| What lay there | The model I trained first | The model before my training |
|---|---|---|
| a person | 98 % | 60 % |
| a heap of the same shapes | 97 % | 41 % |
| a rucksack | 91 % | 9 % |
| a tarpaulin | 68 % | 0 % |

The training made the model much better at finding, but it almost stopped telling things apart. The 30 of 30 from chapter [14](14-the-model-in-the-air.md) means "it finds what does not belong in the forest". That is useful in a search for a missing person, but it is not the same as knowing a person.

## A glimpse is not enough

In the search, the best picture of a place is the one that counts (method A). That is good for a person who can only be seen in one single gap between the leaves. But it also gives a bush behind a branch many chances to look like an arm and a body in one picture.

So the drone goes back to each find. It flies around the place in a square of 12 × 12 m, at 25 m or a little above the tallest tree there (chapter [20](20-the-height-of-the-trees.md)), and gets 70-80 pictures from all sides. Now the average counts. Something that is there by chance only looks right from one angle, while a person looks right from several.

An example from forest 2039, the flight that was closest to going wrong:

![Six finds, from the search above and from the second look below](../pictures/second-look.jpg)

| Find | The search, best picture | Average from 25 m | Answer |
|---|---|---|---|
| 1, bush between two pine tops | 0.73 | 0.01 | no |
| 2, branches and a pine top | 0.69 | 0.02 | no |
| 3, bush at a pine top | 0.69 | 0.02 | no |
| 4, the foot of a tree | 0.82 | 0.02 | no |
| 5, branch in front of a bush | 0.87 | 0.05 | no |
| 6, the person | 0.74 | 0.31 | yes |

The limits on this page are those of the flights it describes. The present ones are in [chapter 16](16-person-or-thing.md).

In the search the model was more sure of a branch than of the person, so no limit could have separated them. The average can.

The person only got 0.31, because a tree covers them from several sides: quarter by quarter of the round, the numbers were 0.03, 0.25, 0.72 and 0.20. So the limit must not be the same as in the search (0.65). On the flights here it was 0.2. It was chosen in 100 practice forests, where the people got at least 0.45 and the forest's own things at most 0.11. It lies closest to the false ones, because a missed person costs more than a false alarm.

## The result

The rule was chosen in the practice forests, so it fits them. Only new forests can show whether it works, and the drone flew over 30. The search found all 30 people and raised the alarm 100 times too many. The second look rejected all 100 and kept all 30. It took about 2½ minutes more in the air.

0 mistakes does not mean that there will never be one. With 30 people, up to 11 % could be lost in reality without this test showing it. And a rucksack would still be reported, because the same model does the looking. Chapter [16](16-person-or-thing.md) describes how the model was trained again, and why the limit here then became 0.1.

## The one it is most sure of first

An earlier version flew to the nearest find and then to the next one. That gives the shortest flight, but the person could come last. Now the number from the search decides the order. It is too uncertain to say yes or no, but good enough to say where to begin.

Calculated on 30 new flights, the person is the first place on 28 instead of 7, and the answer comes after 65 s instead of 107. On the other hand, the drone flies back and forth more, and the whole second look takes 55 s more (`python3 -m vision.flights.order docs/results/second-look/finds.jsonl docs/results/second-look/finds-things.jsonl`, the table is in `docs/results/second-look.md`).

Those numbers are from before the drone measured the trees at each find. On the first two test flights that measured the trees (practice forests 5 and 7) it took 96 s on average from one find to the next, against 47 s on the 30 flights in `finds-varied.jsonl`. The first answer came after 109 s on both of them, and it was the person.

## Two mistakes in when the answer comes

The first version gave its answer as soon as the find had left the picture. That sounds right, but the drone brakes and tilts in each corner, and then for a moment the camera points to the side of the find. On the test flight, all six answers came after one side of the square. The test in the code did not discover it, because there the drone always flew level.

The numbers from the test flight showed the mistake before the 30 flights were flown. It would have cost 2 of the 30 people, one of them the person in forest 2039. Now the answer comes when the drone is more than 12 m away, and the test tilts in the corners.

The same mistake came again in another way. If two finds lie close together, the drone sees one of them from the side while it flies around the other. So it must also have been at all four corners around a find before the find gets an answer (`corners_left` in `second_look.py`), and without having been more than 12 m away in the meantime. If it first flies past on one side and later on the other, that does not count as a round. A find that never gets its own round stays.

## The person and their rucksack

The second look only counts boxes that are at most 1.5 m from the find (`NEAR`), because otherwise a bush could be saved by what lies next to it. Two finds must be at least 2 m apart (`APART` in `finder.py`). The two numbers must fit together. When `APART` was 3 m, a person 2 m from their rucksack did not belong anywhere:

| | The person's distance to the rucksack: 2 m |
|---|---|
| a find of their own? | no, there was already a find within 3 m |
| counted in the second look at the rucksack? | no, further away than 1.5 m |
| when the rucksack was rejected | the person disappeared with it |

With `APART` at 2 m the person gets their own find and their own round. This was tried in the air with `--left --beside`, which puts the rucksack about 2 m from its owner. On 10 flights over 10 new forests the person was reported every time and the rucksack not once:

![Five finds from forest 2540. The first two are the person and the rucksack](../pictures/rucksack.jpg)

*Forest 2540. From 40 m the search points at both the person (0.93) and the rucksack (0.68). From 25 m they get 0.85 and 0.15, and the limit is 0.28.*

## Always a way home

The drone must never hang in the air without knowing what to do. Each route ends with a landing, and the new route is only sent when the search is over and the drone is on its way home. PX4 keeps to the old route until it has the whole of the new one. If no new one comes, the drone simply flies home.

It goes down to 25 m when the tallest tree at the find is 19 m or lower, and stays higher up when the trees are taller. It measures them itself, from 40 m, just before it goes down (chapter [20](20-the-height-of-the-trees.md)).
