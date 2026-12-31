# See through the leaves

When the drone has flown around a find, the program makes one picture of the place without the leaves above it. It is for whoever has to check whether it is a person.

| Function | What it does |
|---|---|
| [`see_through.py`](../../vision/flights/see_through.py) `of_a_find` | finds the pictures from the second look that show the place |
| [`see_through.py`](../../vision/flights/see_through.py) `laid_out` | lays each picture on the ground, 4 × 4 m with north at the top |
| [`see_through.py`](../../vision/flights/see_through.py) `votes` | for each point in each picture: how many of the others show the same there |
| [`see_through.py`](../../vision/flights/see_through.py) `blend` | the colour that most of them agree on |
| [`serve.py`](../../vision/flights/serve.py) `picture_of_find` | gives the picture to the ground station when someone clicks on a find |

## The ground stays, the leaves move

The drone is 25 m up and flies around the place in a square of 12 × 12 m. A branch 10 m up covers a new place on the ground each time the drone has moved. If the drone moves 3 m, the branch moves `3 · 10 / (25 - 10) = 2 m` across the ground. A person who lies still stays where they are.

When the pictures are laid on top of each other so that the ground fits, the ground stands still while the leaves run across it:

![Three of the 132 pictures, the average of them all, and what most of them agree on](../pictures/without-leaves.jpg)

*Simulated forest, seed 2063. All five are made equally much lighter. `python3 -m vision.flights.see_through <flight folder> --beside docs/pictures/without-leaves.jpg`*

Method C takes the average of the pictures, and the leaves become a green fog that still lies there. Here the pictures vote instead. One point on the jacket looks like this on that flight (red, green and blue from 0 to 255):

| Who | Colour |
|---|---|
| 60 pictures see the jacket | about 7, 7, 7, every time |
| 72 pictures see leaves | 32, 31, 3 and 21, 25, 2 and 30, 43, 0 ... |
| the average of all 132 | 19, 21, 7: green |
| what most of them agree on | 7, 7, 7: the jacket |

The jacket wins although fewer than half saw it, because the 60 agree and the 72 disagree with each other. One leaf can happen to look like another, so two pictures have to agree on a whole small patch, 9 × 9 points in half size, and not only on one point.

## When it does not work

If the same tree covers the place from all sides, there is no ground to agree on, and the picture shows branches. A person who walks must disappear together with the leaves, because they are not in the same place twice either. This has only been tried on the pictures from the second look and not on those from the search.

## Is it also better for the model?

No. The drone still decides from the single pictures (chapter [15](15-a-second-look.md)), and [`clearer.py`](../../vision/experiments/clearer.py) has tried whether it should look at the picture without leaves instead. The test is the 60 flights over forests 2030-2089: the person from each flight, and the find that looked most like a person without being one. The numbers are how sure the model is, from 0 to 1.

| The model looks at | The person it is least sure of | The person in the middle (median) | The highest of the others | People above all the others |
|---|---|---|---|---|
| each picture, and then the average of the answers | 0.15 | 0.51 | 0.15 | 60 of 60 |
| the average of the pictures | 0.01 | 0.59 | 0.04 | 56 of 60 |
| the picture without leaves | 0.00 | 0.60 | 0.01 | 59 of 60 |

`python3 -m vision.experiments.clearer read docs/results/second-look/without-leaves.jsonl`

The picture without leaves is the best at saying no to a bush, but it loses one person completely (forest 2034), whom the model saw clearly in some of the single pictures. A short glimpse between the leaves counts for more to the model than to the eye. The model is also trained on single pictures, and never on one that is made of several put together.
