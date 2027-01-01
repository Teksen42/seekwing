# When the person stands, sits or walks

In the first measurements the missing person always lay down. The detector in the drone is also trained on people who stand, sit and walk. In 100 new forests it reported 93 of 100 who stand and 97 of 100 who sit ([results](../results/trained-model.md)). Seen from above, someone who stands is much smaller: a head and two shoulders, about 30 × 50 cm instead of 1.7 m. Someone who walks has another problem: they are gone when the drone comes back to check.

| Function | What it does |
|---|---|
| [`things.py`](../../vision/simulator/things.py) `standing` `sitting` `walking` | the same figure with the same clothes, but upright |
| [`things.py`](../../vision/simulator/things.py) `walk_around` | sets the person going in the simulator: 1.3 m/s in a circle with a radius of 15 m |
| [`things.py`](../../vision/simulator/things.py) `walking_at` | where the person is after a given number of seconds |
| [`walkers.py`](../../vision/drone/walkers.py) `walker_among` | finds someone who walks among the model's boxes from the last eight seconds |
| [`walkers.py`](../../vision/drone/walkers.py) `moved_on` `two_that_stay` | can the boxes be explained by things that lie still? |
| [`finder.py`](../../vision/drone/finder.py) `those_who_walked` | a find for each person who walks and does not have one |
| [`second_look.py`](../../vision/drone/second_look.py) `SecondLook` | asks `who_passed` before a find is rejected |
| [`try_walkers.py`](../../vision/experiments/try_walkers.py) `judge` | how often someone who walks is recognised, and how often others are taken for one |
| [`try_walkers.py`](../../vision/experiments/try_walkers.py) `again` | the model's boxes, also the weak ones, on the pictures from flights where nobody walks |
| [`measure.py`](../../vision/flights/measure.py) `judge_finds` | compares a find with where the person was when the picture was taken |

## The boxes on the ground

The drone sees a place for about seven seconds while it flies over it, and takes four pictures a second. In each picture the model draws boxes. The middle of a box is turned into a place on the ground, exactly like a find (chapter [01](01-from-pixel-to-ground.md)). If the person lies still, all the boxes land in the same place. If the person walks, they lie on a line:

| Time | The box on the ground, north and east |
|---|---|
| 0 s | 3.0 and -2.0 |
| 1 s | 3.0 and -0.7 |
| 2 s | 3.0 and 0.6 |
| 4 s | 3.0 and 3.2 |

That is 1.3 m for each second, always the same way: someone who walks east. It takes at least four boxes, over at least one and a half seconds, and the speed must be between 0.6 and 2.2 m/s. When one person has been recognised, the program searches again in the boxes that are left, so two people can walk at the same time.

The boxes are allowed to be weak. A place only becomes a find when the model is at least 0.58 sure, but for someone who walks 0.4 is enough (`WEAKER` in `finder.py`), because four weak boxes on a line say more than one does. In 30 practice forests with someone who walks, 28 are recognised in this way, against 25 with 0.61. In 30 with someone who stands, nobody is taken for walking.

## Two things that lie still

A rucksack and its owner can look like someone who walks. If they lie 3 m apart, a line can be drawn from one to the other that fits with walking speed: the first pictures show the rucksack, the last ones show the owner. The first version of the program was fooled in exactly that way.

Two questions tell them apart:

- **Was there also somebody there before they had arrived?** Someone who walks is only in one place at one moment. The rucksack is there in all the pictures. `moved_on` removes the boxes where something was also seen in the same place while the person who walks should have been more than 1 m away.
- **Is there anything halfway?** `two_that_stay` divides the boxes into the first ones and the last ones. If they fit on two fixed places with less than 25 cm on average, it is two things and not one person who walks.

## A branch can also walk

The drone assumes that everything in the picture lies on the ground, but a branch may be 10 m up. Seen from 40 m, it is placed where the line from the camera through the branch hits the ground, and that is further away. If the drone flies 4 m forward, that place moves the other way:

`4 · 10 / (40 - 10) = 1.33 m` every second.

That is exactly walking speed. So a thing 10 m up that looked like a person all the way would be reported as someone who walks straight towards the drone, and the second look cannot take that back. The program could reject all boxes that a branch can explain, but then those who really walked that way would disappear too.

Instead it has been tested. On all the search pictures from 10 flights where nobody walked, the model drew 706 boxes of at least 0.4 in other places than on the person. None of them formed such a line (forests 2010-2019, `python3 -m vision.experiments.try_walkers read docs/results/model/walking/*varied.jsonl --threshold 0.4`, which also gives the numbers from the practice forests). Nor did any on 57 older flights with the two models before this one and their own limits, 0.52 and 0.60 (`docs/decision-log.md` no. 117).

## When the drone came back

A find is normally rejected if the model is not sure enough from 25 m (chapter [15](15-a-second-look.md)). If someone who walked was at most 2 m from the place when the picture of the find was taken (`went_past`), it stays as a person instead. `answers.jsonl` then also says how fast they walked, in which direction, and where they were last seen. The ground station writes this beside the find.

If a rucksack lies there now, the find is reported as a rucksack, whatever seemed to walk. On flight 2934 a person lay 2.3 m from their rucksack, and weak boxes now on the one and now on the other looked like a walk of 0.9 m/s. Somebody who walked is gone when the drone comes back, so a place that still is clearly a bag is reported as one (`decide` in `second_look.py`). The price is that somebody who walks past a rucksack at the very moment of its find can be lost. That has not been tested: none of the 114 finds of people who walked was within 6 m of a rucksack.

There is only one find for each place. Someone who walks past a place where something was found before does not give a new find, and would be forgotten. `those_who_walked` in `finder.py` therefore gives each person who walks and has no find one from the last picture of them.

The drone does not fly after them. After five minutes at walking pace they can be 400 m away in any direction.

## The test in the air

On 20 flights the person walked around in a circle, and on 20 they stood still. All 40 were seen in the search. The 20 who stood and 18 of the 20 who walked were also reported, and on the 90 flights where nobody walked, nobody was taken for someone who walks (`docs/results/flights-over-the-forest.md`).

The two who were missed were in the picture only for a moment. In forest 2505 only one picture had a box of at least 0.61. That was before the weaker boxes counted, and that flight is the reason why they do now. In forest 2552 the person walked along the edge of the picture, and the four boxes came within one second. In that time someone who walks can only get 1.3 m, and that is too little to tell them from two things that lie still.

## What it cannot do

Someone who has only been seen in one to three pictures, or for less than one and a half seconds, is not recognised, and then the second look rejects the find. The same person is also reported several times, because after every 2 m it is a new place. The numbers count that as one person found and no false alarms.
