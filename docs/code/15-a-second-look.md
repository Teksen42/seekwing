# The second look

The drone goes back to each find before it is reported (`scripts/run ... --look-again`). From lower down and from all sides, the detector can tell most bushes, branches and things from a person. The numbers are in [the results of the second look](../results/second-look.md), and [the trained detector](../results/trained-model.md) says what each detector reports after it.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `rucksack` `tarpaulin` `heap` | things that are not people |
| [`unfamiliar.py`](../../vision/experiments/unfamiliar.py) `main` | puts them in the forest instead of the person and sees whether the detector reports them |
| [`finder.py`](../../vision/drone/finder.py) `ask_for_a_second_look` | writes the finds in `again.txt` when the search is over |
| [`route.cpp`](../../flight/route.cpp) `around` | the square around a find, from the corner that is nearest. The drone flies it twice, first high and then low |
| [`second_look.py`](../../vision/drone/second_look.py) `SecondLook` | collects the scores at each find and answers yes or no |
| [`measure.py`](../../vision/flights/measure.py) `before_and_after` | the finds before and after the second look |

## Why the search is not enough

In the search, the best picture of a place is the one that counts (method A). That is good for a person who can only be seen in one single gap between the leaves. But it also gives a bush behind a branch many chances to look like an arm and a body in one picture.

The first trained detector also took things for people. When I put a rucksack in the place where the person usually lies, it reported a person in 91 of 100 forests ([the test](../results/trained-model.md#things-that-are-not-people)). In its training pictures the person was the only smooth and coloured thing on the ground apart from bushes, stones and trunks, so it had learned to find what does not belong in the forest. [Person or thing](16-person-or-thing.md) is about how later detectors learned the difference.

## Around each find

The drone flies around the place in a square of 12 × 12 m, at 25 m or [a little above the tallest tree there](20-the-height-of-the-trees.md), and gets about 70 pictures from all sides. Now the average counts. Something that looks right by chance only does so from one angle, while a person looks right from several.

An example from forest 2039, flown with the first trained detector:

![Six finds, from the search above and from the second look below](../pictures/second-look.jpg)

| Find | The search, best picture | Average from 25 m | Answer |
|---|---|---|---|
| 1, bush between two pine tops | 0.73 | 0.01 | no |
| 2, branches and a pine top | 0.69 | 0.02 | no |
| 3, bush at a pine top | 0.69 | 0.02 | no |
| 4, the foot of a tree | 0.82 | 0.02 | no |
| 5, branch in front of a bush | 0.87 | 0.05 | no |
| 6, the person | 0.74 | 0.31 | yes |

In the search the detector was more sure of a branch than of the person, so no limit could have separated them. The average can.

The person only scored 0.31, because a tree covers them from several sides: quarter by quarter of the round, the numbers were 0.03, 0.25, 0.72 and 0.20. So the limit must not be the same as in the search. Here it was 0.2 against 0.65 in the search. It was set close to the false ones, because a missed person costs more than a false alarm. Each new detector needs [new limits](16-person-or-thing.md#a-new-detector-needs-new-limits).

On the 30 flights that tested this, the second look rejected all 100 false alarms from the search and kept all 30 people. It took about 2½ minutes more in the air ([the results](../results/second-look.md#the-result)).

## The one it is most sure of first

An earlier version flew to the nearest find and then to the next one. That gives the shortest flight, but the person could come last. Now the number from the search decides the order. It is too uncertain to say yes or no, but good enough to say where to begin. Calculated on 30 flights, the person is the first stop on 28 of them instead of 7, and the whole second look takes 55 s more ([the order of the finds](../results/second-look.md#the-order-of-the-finds)).

## When a find gets its answer

A find must be seen from all sides before it is judged, and two rules see to that.

The drone must be more than 12 m away. The first version gave its answer as soon as the find had left the picture. But the drone brakes and tilts in each corner, and then for a moment the camera points to the side of the find. On the test flight, all six answers came after one side of the square. That would have cost 2 of the 30 people, one of them the person in forest 2039.

The drone must also have been at all four corners around the find (`corners_left` in `second_look.py`), without having been more than 12 m away in the meantime. If two finds lie close together, the drone sees one of them from the side while it flies around the other, and that does not count as a round. A find that never gets a round of its own gets no answer, and is still reported.

[Problems and ideas along the way](../attempts.md#2026-12-27-the-second-look-saw-the-find-from-only-one-side) has both cases.

## The person and their rucksack

The second look only counts boxes that are at most 1.5 m from the find (`NEAR`), because otherwise a bush could be saved by what lies next to it. Two finds must be at least 2 m apart (`APART` in `finder.py`). The two numbers must fit together. When `APART` was 3 m, a person 2 m from their rucksack got no find of their own, because there was already one within 3 m, and did not count in the second look at the rucksack either. When the rucksack was rejected, the person disappeared with it.

With `APART` at 2 m the person gets their own find and their own round. `--left --beside` tries this in the air: it puts the rucksack about 2 m from its owner.

![Five finds from forest 2540. The first two are the person and the rucksack](../pictures/rucksack.jpg)

*Simulated forest 2540, with the detector `trained-varied`. From 40 m the search points at both the person (0.93) and the rucksack (0.68). From 25 m they score 0.85 and 0.15, and the limit is 0.28.*

## Every route ends with a landing

The new route is only sent when the search is over and the drone is on its way home. PX4 keeps to the old route until it has the whole of the new one. If no new one comes, the drone simply flies home.

It goes down to 25 m when the tallest tree at the find is 19 m or lower, and stays higher up when the trees are taller. It [measures them itself](20-the-height-of-the-trees.md), from 40 m, just before it goes down.
