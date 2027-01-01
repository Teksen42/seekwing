# When something goes wrong

The whole flight over the forest, with one problem at a time. How many people were found with each problem is in [the flights over the forest](../results/flights-over-the-forest.md).

| Function | What it does |
|---|---|
| [`missions.py`](../../vision/flights/missions.py) `PROBLEMS` | the problems that can be chosen with `--problem` |
| [`run.py`](../../vision/flights/run.py) `main` `sensors_for` `settings_for_px4` | set the light, the wind and the battery |
| [`run.py`](../../vision/flights/run.py) `wait_for_finder` | keeps the drone on the ground until the finder is ready |
| [`run.py`](../../vision/flights/run.py) `fly_and_vanish` | stops the pilot program `fly` in the middle of the flight, as if the connection was lost |
| [`measure.py`](../../vision/flights/measure.py) `what_is_wrong` `was_disturbed` | whether the flight counts, or whether the computer was too busy |
| [`evaluate.py`](../../vision/flights/evaluate.py) `fly` `summary` | flies one seed, up to three times if the flight is disturbed, and adds up the results |
| [`again.py`](../../vision/experiments/again.py) `drift` `believed` | makes the wrong positions |
| [`again.py`](../../vision/experiments/again.py) `one_flight` | searches the same pictures again with them |

## One thing at a time

In [the comparison of A, B and C](08-what-finds-most.md) the camera is exactly where it is put. Here the drone itself flies over 200 × 200 m of forest with 300 trees per hectare, and one thing is made harder at a time. If two things were changed at once, nobody would know which of them made the difference.

The flights with RX and with the detector `trained-varied` used the same ten forests for every problem. If the drone finds the person in forest 2003 without wind and not with wind, the difference is the wind and not the forest.

## What is done to the drone

| Problem | How | Why it is hard |
|---|---|---|
| Wind | 8 m/s across the tracks, with gusts | the drone tilts 6.5 degrees to stay on the line (median, against 2.8 without wind), and then the camera points at an angle |
| Dim light | a quarter of the light | the colours are closer to each other, but the noise is the same |
| Two and three people | at least 10 m apart | one must not hide the other on the list |
| Low battery | empty in 10 minutes | the drone must go home before the search is finished |
| Lost connection | the pilot program `fly` is stopped after 250 seconds | the drone must decide by itself to land |

If the calculation from pixel to place did not include the tilt, the error in this wind would be `40 · tan(6.5°) = 4.6 m`, more than the 3 m that count as found.

## PX4 decides when it goes wrong

PX4 handles these problems, not the project's own program. At 30 % battery PX4 changes from the route to **fly home**: up to a fixed height if the drone is lower, in a straight line to the starting place, down, motors off. The same happens when nobody has answered for 30 seconds. (The flights run at 3 times real time, and PX4's start script itself multiplies its limit of 10 seconds by the speed.) The rules are in the drone itself, because they are needed when the connection is gone.

A flight that is cut short has not seen the whole forest. So two things are counted: whether the drone found the person, and whether it landed. Only the second one is a requirement.

## When the drone is wrong about its position

In the simulator, the drone is typically 4 cm wrong about where it is. The most at any moment was 1.16 m, on the worst of 554 flights (`own_wrong_m` in `docs/results/flights`). An ordinary satellite receiver is 1-2 m wrong, and the error drifts around slowly.

The simulator's receiver cannot be made worse without flying everything again. But the pictures are saved, so `again.py` searches through them once more with an error added to what the drone believed. The pictures are the same every time, so a difference can only come from the position.

With a GPS error of 1.7 m each way, 14 of 30 people were found with RX, against 16, and the median error went from 0.26 to 1.25 m ([the table](../results/earlier-flights.md#if-the-drone-is-more-wrong-about-its-position)). Method A uses one picture at a time and does not need them to fit together, so the person is still seen, but three people were reported more than 3 m from the right place. C needs the pictures to lie exactly on top of each other, and [loses more](../results/drawn-forests.md#when-the-drone-is-wrong).

## Battery and connection during the second look

During the second look the drone is down at 25 m and far from the corner where it lands, so a low battery and a lost connection have been tested there separately. Six simulated flights in forests 2001 and 2002:

| What happens | When | Flights | Lands this far from the corner | Lowest height on the way, more than 3 m from the corner | The person was reported |
|---|---|---|---|---|---|
| The battery is at 30 % | during the second look, after 628 s | 2 | 0.05 and 0.02 m | 24.9 m | yes, in both |
| The connection is lost | during the second look, after 620 s | 2 | 0.04 and 0.05 m | 24.8 m | yes, in both |
| The battery is at 30 % | in the middle of the search, after 418 s | 1 | 0.03 m | 38.1 m | yes |
| The connection is lost | in the middle of the search, after 250 s | 1 | under 0.01 m | 38.2 m | yes |

PX4 takes over by itself: it waits 5 seconds, climbs straight up, flies directly home and lands. On the six flights it climbed to at least 30 m. Now it climbs to the search height of 40 m, so that it is above tall trees as well (`RTL_RETURN_ALT` in `run.py`), and on a later practice flight with low battery it did (seed 6). The finds that the drone did not have time to look at again are in `finds.jsonl` without an answer, so it can be seen where someone still has to look.
