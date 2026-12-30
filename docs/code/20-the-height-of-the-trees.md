# How tall are the trees?

The drone flies down to look at each find again, and has to stay above the treetops, also in a forest that nobody has measured. So it first flies around each find at the search height and measures the trees below it, and then flies the same way back lower down. If the trees are too tall for that, it stays where it is and flies a wider square instead.

| Function | What it does |
|---|---|
| [`treetops.py`](../../vision/treetops.py) `follow` | finds small corners in a picture, and the same corners in a picture from 1 m further ahead |
| [`treetops.py`](../../vision/treetops.py) `height_of` | works out how high up the two lines of sight meet |
| [`treetops.py`](../../vision/treetops.py) `Treetops` | remembers the heights on a map and says how tall the tallest tree is |
| [`second_look.py`](../../vision/second_look.py) `how_low` | chooses the height for the second look, and [`finder.py`](../../vision/finder.py) writes a line in `heights.txt` for each find |
| [`route.cpp`](../../flight/route.cpp) `second_round` | the same way back: straight down, around the find and straight up again. Over tall trees a wider square at the search height |
| [`second_look.py`](../../vision/second_look.py) `aside` | how far to the side of the find the drone flies |
| [`main.cpp`](../../flight/main.cpp) `AfterTheSearch` | sends the drone on from find to find, and home if something is missing |
| [`measure.py`](../../vision/measure.py) `measure_second_look` | compares the drone's true track with each tree it was above, when the flight is over |

## The idea

From the window of a train, the trees close by rush past, and the church far away almost stands still. From a drone, the treetops are what is close by.

An example from 40 m: in half size, the focal length of the camera is 686 pixels (chapter [01](01-from-pixel-to-ground.md)). If the drone flies 1 m forward, the ground moves 686 × 1 / 40 = 17 pixels in the picture. A treetop at 20 m is only 20 m away and moves 686 × 1 / 20 = 34 pixels. So the height can be worked out from how far something moves.

The drone tilts and turns a little from picture to picture, so the code does not calculate with pixels. It draws the line from each picture through the corner and down towards the ground, and finds the height where the two lines are closest to each other. If they are more than 25 cm apart there, it was not the same leaf, and the point is thrown away.

![A picture from forest 2010 with a dot for each corner](../pictures/treetops.jpg)

*Forest 2010, simulated. The dots are worked out from two pictures. Dark is the ground, blue is 5 m, green is 10 m, and red is 18 m. The spruces can be seen rising towards the top.*

## Why two rounds

The search sees the whole forest floor, but not all the treetops. The tracks are 28 m apart, and the camera sees in the shape of a cone. From 40 m, the ground in the picture reaches 18.7 m to each side, but a top at 30 m is only in the picture up to 4.7 m to each side and 3.5 m forwards and backwards. The top of a tall tree in the middle between two tracks never gets into the picture.

    40 m      drone
              /|\
    30 m     / | \         4.7 m to each side
            /  |  \    A
           /   |   \   |   A stands 14 m from the track: only the lowest 10 m are in the picture
     0 m  /____|____\__|   18.7 m to each side

Right below the drone everything is in the picture. At each find it does this:

1. It flies there at 40 m, where nothing is in the way, and around the find. Now it has seen every treetop on the way from right above.
2. It waits 4 seconds over the corner, goes straight down to the new height and flies the same way back. That is where the model looks at the find again. Over tall trees it stays at 40 m for this round too, and flies it in a wider square.
3. It climbs straight up to 40 m and flies on to the next one.

So it is never low above a place that it has not just seen from above.

## From points to one number

A few points are always wrong, and one of them must not decide the height. The map is divided into cells of 4 × 4 m, and a cell is as high as at least four of its points say. The highest cell within 12 m of the find is the tallest tree.

The drone looks at the finds again from 6 m above the tree that it measured as the tallest, but never below 25 m, because that is where the limit between yes and no was set. If that would be more than 29 m, or if the drone has been above a cell without being able to measure anything in it, it stays at the search height of 40 m, where nothing was in the way.

| The tallest tree at the find | It looks again from | To each side of the find |
|---|---|---|
| 12 m | 25 m | 6 m |
| 20.5 m | 26.5 m | 6 m |
| more than 23 m | 40 m | 9.6 m |
| it does not know | 40 m | 9.6 m |

## A wider square from 40 m

    40 m                    x drone, 9.6 m to the side
                          /
    25 m            x   /      6 m to the side
                   /  /
                  / /
     0 m   ______//______      13 degrees from straight above, in both cases

What lies under a crown can only be seen from the side. 6 m to the side is 13 degrees from 25 m, but only 9 degrees from 40 m, and then the crown hides more. 9.6 m gives the same angle again. Measured with fixed cameras in 50 practice forests with each kind of person (lying, standing and sitting), with the same limits in both rows:

| The second look | People reported, of 150 | Things reported as a person |
|---|---|---|
| from 40 m, 6 m to each side | 136 | 2 |
| from 40 m, 9.6 m to each side | 145 | 2 |

From 25 m 144 of the same 150 are reported. The first version went down to 6 m above trees of any height up to 30 m. Now the drone never goes down between tall trees.

From higher up a person covers fewer pixels, and the model is less sure. So from 40 m the second look has its own limits: 0.18 for a person and 0.86 for a bag, against 0.21 and 0.78 (`docs/decisions.md` number 143). The limits come from `vision/against.py`, and the command is at the top of the file. The finds behind the table are in `docs/results/model/both-steps/clue-practice-high` and `clue-practice-wide`.

Over tall trees the drone is at 40 m all the time, also around the next find. So the pictures of a find only count until its own round is over (`is_round`).

The height is measured from the place where the drone took off. That is the same height that it flies by, so for a tree on a hill the hill is included.

## How close does it get?

The trees on ten old flights, and on the test flight with trees of up to 30 m, have been measured again from the pictures. 1,930 trees of more than 16 m stood at most 3 m from the drone's path:

| | Measured too low by |
|---|---|
| half of the trees | less than 0.8 m |
| 19 out of 20 | less than 1.9 m |
| 99 out of 100 | less than 2.8 m |
| the worst | 3.4 m |

The tallest trees are the ones measured most too low: 49 of the trees are 27-30 m tall, all in practice forest 5, and they were measured 2.1 m too low (median). That is why there is 6 m of air. On two test flights that went down over all trees of up to 30 m, the drone was 3.2 m above the nearest tree in the forest with tall trees, and 5.6 m in the usual one. Over the tall trees it now stays at 40 m.

The tallest tree in each of the ten forests is 20.0 m, and it was measured to between 19.7 and 21.3 m.

`~/drone-build/venv/bin/python vision/treetops.py <flight folders>`, 11 flights (forests 2010-2019 and practice forest 5) with up to 2,247 pictures each.

## Three mistakes before it worked

The first version measured the trees during the search and flew only once around the finds. On ten old flights that looked right, because in each forest there was also a tall tree close to a track. Working out what the camera can see revealed the gap between the tracks.

The second mistake showed on the first test flight with trees of up to 30 m, where the drone was only 2.6 m above the tallest. There were 2 m between the two pictures, and then a top at 30 m moves 137 pixels. Many were lost, and the tall trees were measured 5 m too low. With 1 m between the pictures it moves half as far.

The third was found by drawing pointed crowns and letting the code measure them. When the top is more than 34 m up, it is again measured several metres too low. The drone stays at 40 m long before the trees are that tall.

## When something goes wrong

PX4 flies home by itself if the battery is low or the connection is lost. It first climbs to a fixed height, and that is 30 m for a drone of this kind. A tree can be taller, so `run.py` sets it to the search height, 40 m (`RTL_RETURN_ALT`).

If the height does not arrive, or if it is below 25 or above 40 m (`height_for` in `route.cpp`), the drone flies home without going down. If it hangs still in the air for 15 seconds without a route, it also flies home.
