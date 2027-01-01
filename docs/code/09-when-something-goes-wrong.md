# When something goes wrong

The whole flight over the forest, with one problem at a time.

| Function | What it does |
|---|---|
| [`missions.py`](../../vision/flights/missions.py) `PROBLEMS` | the problems that can be chosen with `--problem` |
| [`run.py`](../../vision/flights/run.py) `main` `sensors_for` `settings_for_px4` | set the light, the wind and the battery |
| [`run.py`](../../vision/flights/run.py) `wait_for_finder` | keeps the drone on the ground until the program that looks at the pictures is ready |
| [`run.py`](../../vision/flights/run.py) `fly_and_vanish` | stops the project's own flight program in the middle of the flight, as if the connection was lost |
| [`measure.py`](../../vision/flights/measure.py) `what_is_wrong` `was_disturbed` | whether the flight counts, or whether the computer was too busy |
| [`evaluate.py`](../../vision/flights/evaluate.py) `fly` `summary` | flies one seed, up to three times if the flight is disturbed, and adds up the results |
| [`again.py`](../../vision/experiments/again.py) `drift` `believed` | makes the wrong positions |
| [`again.py`](../../vision/experiments/again.py) `one_flight` | searches the same pictures again with them |

## One thing at a time

In `08-what-finds-most.md` the camera is exactly where it is put. Here the drone itself flies over 200 × 200 m of forest with 300 trees per hectare, and one thing is made harder at a time. If two things were changed at once, nobody would know which of them made the difference.

Most of the rows use the same ten forests. If the drone finds the person in forest 2003 without wind and not with wind, the difference is the wind and not the forest. This is the same idea as in `03-a-fair-comparison.md`.

## What is done to the drone

| Problem | How | Why it is hard |
|---|---|---|
| Wind | 8 m/s across the tracks, with gusts | the drone has to tilt to stay on the line, and then the camera points at an angle |
| Dim light | a quarter of the light | the colours are closer to each other, but the noise is the same |
| Two and three people | at least 10 m apart | one must not hide the other on the list |
| Low battery | empty in 10 minutes | the drone must go home before the search is finished |
| Lost connection | the project's own flight program is stopped after 250 seconds | the drone must decide by itself to land |

## Who decides when it goes wrong?

PX4 decides, not the project's own program. At 30 % battery PX4 changes from the route to **fly home**: up to a fixed height if the drone is lower, in a straight line to the starting place, down, motors off. The same happens when nobody has answered for 30 seconds. (The flights run at 3 times real time, and PX4's start script itself multiplies its limit of 10 seconds by the speed.) The rules are in the drone itself, because they are needed exactly when the connection is gone.

A flight that is cut short has not seen the whole forest. So two things are counted: did the drone find the person, and did it land. Only the second one is a requirement.

## What the drone believes, and what is true

In the simulator, the drone is at most 0.3 m wrong about where it is. This is far too good: an ordinary satellite receiver is 1-2 m wrong, and the error drifts around slowly.

The simulator's receiver cannot be made worse without flying everything again. But the pictures are saved, so the search can go through them again with an error added to what the drone believed. The pictures are the same every time, so a difference can only come from the position:

| The drone believes | Found of 30 | Error, median | False alarms per flight |
|---|---|---|---|
| the right place | 16 | 0.27 m | 6.3 |
| what it believed on the flight | 16 | 0.26 m | 6.5 |
| GPS error of 1.7 m each way | 14 | 1.25 m | 7.4 |
| the compass 5 degrees wrong | 16 | 1.46 m | 7.3 |

`python3 -m vision.experiments.again --out FILE <the folders of the 30 flights>`

Method A copes well with this, because it uses one picture at a time and does not need them to fit together. The person is still seen, but is reported a little more than a metre away, and a couple of times it is more than the 3 m that count as found. With C it would have been different, because there the pictures must lie exactly on top of each other (`docs/results/drawn-forests.md`).

## The result with a trained model and the second look

These flights were flown with the model `trained-varied`. The newest flights are in [the results](../results/flights-over-the-forest.md). The ten forests are the same as below, so the rows can be compared with each other:

| | Flights | Found | False alarms per flight | Error, median and largest |
|---|---|---|---|---|
| wind | 10 | 10 of 10 | 0 | 0.06 and 0.19 m |
| dim light | 10 | 10 of 10 | 0 | 0.08 and 0.30 m |
| three people | 10 | 30 of 30 | 0 | 0.07 and 0.14 m |

`python3 -m vision.flights.evaluate --read docs/results/flights/{wind,dim-light,three-persons}-model.jsonl`, the rows "after the second look"

All 30 flights landed at the first attempt. The search also pointed at 77 places where there was nobody, and the second look rejected them all. The person that the model was least sure of got 0.34, the one it was most sure of among the 77 got 0.09, and the limit is 0.28.

## Battery and connection during the second look

During the second look the drone is down at 25 m and far from the corner where it lands. That is the worst place to lose power or connection, so both have been tested there separately. Six simulated flights in forests 2001 and 2002:

| What happens | When | Flights | Lands this far from the corner | Lowest height on the way, more than 3 m from the corner | The person was reported |
|---|---|---|---|---|---|
| The battery is at 30 % | during the second look, after 628 s | 2 | 0.05 and 0.02 m | 24.9 m | yes, in both |
| The connection is lost | during the second look, after 620 s | 2 | 0.04 and 0.05 m | 24.8 m | yes, in both |
| The battery is at 30 % | in the middle of the search, after 418 s | 1 | 0.03 m | 38.1 m | yes |
| The connection is lost | in the middle of the search, after 250 s | 1 | under 0.01 m | 38.2 m | yes |

PX4 takes over by itself: it waits 5 seconds, climbs straight up, flies directly home and lands. On the six flights it climbed to at least 30 m. Now it climbs to the search height of 40 m, so that it is above tall trees as well (`RTL_RETURN_ALT` in `run.py`), and on a later practice flight with low battery it did (seed 6). The finds that the drone did not have time to look at again are in `finds.jsonl` without an answer, so whoever reads them can see where someone still has to look.

## The result with the first detector, RX

80 flights count, and all of them landed. Twelve others were disturbed, because the computer was too busy or the graphics card dropped out, and were flown again (`docs/results/flights-over-the-forest.md`):

| | Flights | Found | False alarms per flight |
|---|---|---|---|
| no problems | 30 | 16 of 30 | 6.5 |
| wind | 10 | 5 of 10 | 7.1 |
| dim light | 10 | 5 of 10 | 3.7 |
| two people | 10 | 9 of 20 | 5.6 |
| three people | 10 | 14 of 30 | 6.0 |
| low battery | 5 | 2 of 5 | 4.4 |
| lost connection | 5 | 1 of 5 | 3.4 |

In wind the drone tilts 6.5 degrees (median, against 2.8 without wind). If the calculation did not include the tilt, the error would be `40 · tan(6.5°) = 4.6 m`, more than the 3 m that count as found.

Wind and dim light did not cost any people: the same five were found. But ten flights are few. 5 of 10 fits with anything between 24 and 76 %, so only a very large drop could have been seen.

The jacket decided whether the person was found. On the 30 flights all 16 with a red, yellow, white or blue jacket were found, and none of the 14 with a green, brown, black or grey one.

Dim light gave fewer false alarms from bushes (48 became 9 in the same ten forests), but more from stones (12 became 28). The noise of the camera is just as large in the dark and can drown the colour of the bushes. Why there are more false alarms from stones is not known.
