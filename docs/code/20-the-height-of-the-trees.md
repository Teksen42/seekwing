# Measuring the height of the trees

The drone flies down for the second look, and has to stay above the treetops in a forest that nobody has measured. So it first flies around each find at the search height of 40 m and measures the trees with its own camera. Then it flies the same way back lower down, 6 to 8 m above the tallest tree there.

| Function | What it does |
|---|---|
| [`treetops.py`](../../vision/drone/treetops.py) `follow` | finds small corners in a picture, and the same corners in a picture from 1 m further ahead |
| [`treetops.py`](../../vision/drone/treetops.py) `height_of` | works out how high up the two lines of sight meet |
| [`treetops.py`](../../vision/drone/treetops.py) `Treetops` | remembers the heights on a map and says how tall the tallest tree is |
| [`second_look.py`](../../vision/drone/second_look.py) `how_low` | chooses the height for the second look, and [`finder.py`](../../vision/drone/finder.py) writes a line in `heights.txt` for each find |
| [`route.cpp`](../../flight/route.cpp) `back_lower_down` | the same way back: straight down, around the find and straight up again |
| [`after_the_search.cpp`](../../flight/after_the_search.cpp) `look_again` | sends the drone down when the height has come, and home if it is missing |
| [`measure.py`](../../vision/flights/measure.py) `measure_second_look` | compares the drone's true track with each tree it was above, when the flight is over |

## The idea

When the drone flies forward, what is close to the camera moves further in the picture than what is far away. The treetops are closer than the ground, so they move further.

An example from 40 m: in half size, [the focal length](01-from-pixel-to-ground.md#a-pixel-is-a-direction) of the camera is 686 pixels. If the drone flies 1 m forward, the ground moves 686 × 1 / 40 = 17 pixels in the picture. A treetop at 20 m is only 20 m away and moves 686 × 1 / 20 = 34 pixels. So the height can be worked out from how far something moves.

The drone tilts and turns a little from picture to picture, so the code does not calculate with pixels. It draws the line from each picture through the corner and down towards the ground, and finds the height where the two lines are closest to each other. If they are more than 25 cm apart there, it was not the same leaf, and the point is thrown away.

![A picture from forest 2010 with a dot for each corner](../pictures/treetops.jpg)

*Forest 2010, simulated. The dots are worked out from two pictures. Dark is the ground, blue is 5 m, green is 10 m, and red is 18 m. The pines can be seen rising towards the top.*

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
2. It waits 4 seconds over the corner, goes straight down to the new height and flies the same way back. That is where the detector looks at the find again.
3. It climbs straight up to 40 m and flies on to the next one.

So it is never low above a place that it has not just seen from above.

## From points to one number

A few points are always wrong, and one of them must not decide the height. The map is divided into cells of 4 × 4 m, and a cell is as high as at least four of its points say. The highest cell within 12 m of the find is the tallest tree.

The drone looks at the finds again from 6 m above the tree that it measured as the tallest, or 8 m if that tree is more than 22 m tall, but never below 25 m, because that is where the limit between yes and no was set. In two cases it stays at the search height of 40 m: when a tree is measured to more than 30 m, because so close to the camera a top moves too much to be followed, and when it has been above a cell without being able to measure anything in it.

| The tallest tree at the find | It looks again from |
|---|---|
| 12 m | 25 m |
| 19 m | 25 m |
| 22 m | 28 m |
| 27.5 m | 35.5 m |
| more than 30 m | 40 m |
| it does not know | 40 m |

From higher up a person covers fewer pixels, and the detector is less sure. So from more than 29 m the second look has its own limits: 0.17 for a person and 0.85 for a bag, against 0.21 and 0.78 ([log 139 and 142](../decision-log.md)).

If the drone stays at 40 m, it is at the same height on the way around the next find. So the pictures of a find only count until its own round is over (`is_round` in `second_look.py`). A wider square from 40 m, which sees in under the crowns at a better angle, was tried and [gave more false reports](../attempts.md#2026-12-30-a-wider-square-over-tall-trees).

The height is measured from the place where the drone took off. That is the same height that it flies by, so for a tree on a hill the hill would be included.

## How precise it is

The trees on ten old flights, and on the test flight with trees of up to 30 m, have been measured again from the pictures. 1,930 trees of more than 16 m stood at most 3 m from the drone's path:

| | Measured too low by |
|---|---|
| half of the trees | less than 0.8 m |
| 19 out of 20 | less than 1.9 m |
| 99 out of 100 | less than 2.8 m |
| the worst | 3.4 m |

The tallest trees are the ones measured most too low: 49 of the trees are 27-30 m tall, all in practice forest 5, and they were measured 2.1 m too low (median). That is why there is 6 m of air, and 8 m over the tall ones (`ROOM` and `ROOM_TALL`).

The drone's true distance to the treetops on the flights that count (`over_the_trees_m` in `docs/results/flights`):

| | Flights | Smallest gap to a treetop |
|---|---|---|
| trees of up to 20 m, 6 m of air | 203 | 4.9 m |
| trees of up to 30 m, 6 m of air | 20 | 1.8 m |
| trees of up to 30 m, 8 m of air | 10 | 4.2 m |

The 1.8 m came from a tree of 30.0 m that was measured to 25.9 m, on flight 2949, and is the reason for the 8 m ([log 147](../decision-log.md)).

The tallest tree in each of the ten forests is 20.0 m, and it was measured to between 19.7 and 21.3 m.

`~/drone-build/venv/bin/python -m vision.experiments.tree_heights <flight folders>`, 11 flights (forests 2010-2019 and practice forest 5) with up to 2,247 pictures each.

## What the first versions got wrong

- **Measuring only during the search.** On ten old flights that looked right, because in each forest there was also a tall tree close to a track. The drawing above shows the gap between the tracks, and now there are two rounds.
- **2 m between the two pictures.** A top at 30 m then moves 137 pixels. Many were lost, tall trees were measured 5 m too low, and on the first test flight with trees of up to 30 m the drone was only 2.6 m above the tallest. With 1 m between the pictures a top moves half as far.
- **Very tall trees.** I drew pointed crowns and let the code measure them. When the top is more than 34 m up, it is again measured several metres too low. So the drone stays at 40 m when a tree is measured to more than 30 m (`TOO_TALL`).
- **The same 6 m above all trees.** The taller the tree, the lower it was measured. The likely reason is that few points are found on the narrow tip close to the camera, and four are needed.

## When something goes wrong

PX4 flies home by itself if the battery is low or the connection is lost. It first climbs to a fixed height, and that is 30 m for a drone of this kind. A tree can be taller, so `run.py` sets it to the search height, 40 m (`RTL_RETURN_ALT`).

If the finder does not send a height, or if it is below 25 or above 40 m (`height_for` in `route.cpp`), the drone flies home without going down. If it hangs still in the air for 15 seconds without a route, it is told to fly home, and told again every 15 seconds until it does.
