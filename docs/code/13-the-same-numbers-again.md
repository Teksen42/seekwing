# The same numbers again

How to make the numbers again, and how the video is made from flights that have already been flown.

| Function | What it does |
|---|---|
| [`reproduce`](../../scripts/reproduce) | the tables in `README.md` from the raw results. `--all` also makes the forests and the flights again from the beginning, but not the training, the real photographs and the practice runs for the second look |
| [`outside.py`](../../vision/film/outside.py) `Flown` | a flight and the ways to look at it from outside |
| [`outside.py`](../../vision/film/outside.py) `seen_from_outside` | one picture for each place where the drone and the camera are |
| [`film.py`](../../vision/film/film.py) `Film` | film of one flight: the camera, the map and the finds |
| [`story.py`](../../vision/film/story.py) `main` | the scenes in `docs/pictures/film.mp4` |
| [`story.py`](../../vision/film/story.py) `Eye` | the drone's camera picture at a given time, with the boxes that the drone drew itself |
| [`story.py`](../../vision/film/story.py) `through_the_leaves` | single pictures from the second look, those where the person is most hidden first, and then more and more of them put together. The one in the middle of the row stays beside them |
| [`story.py`](../../vision/film/story.py) `Above` | the forest as a map, with the route, the places the drone pointed at, and the way to the first of them |
| [`story.py`](../../vision/film/story.py) `told` | holds the pictures back until the voice is ready for the next line |

## Two ways to repeat the numbers

A number in `README.md` is only worth something if someone else can get the same one. There are two ways to do it, and they are not equally good:

| Command | What it does | Gives |
|---|---|---|
| `scripts/reproduce` | counts the raw results again | exactly the same numbers, in seconds |
| `scripts/reproduce --all` | makes the forests, flies and measures from the beginning | almost the same numbers, after many hours |

The first one only shows that the counting is right. A mistake in the measurement itself is repeated.

The second gives only almost the same numbers, and the reason is the flying. When the camera is put in place without flying, the simulator stands still while the picture is taken, and the same seed gives the same picture, pixel for pixel (this is tested in `vision/tests/test_rig.py`). When the drone flies, PX4, the simulator and the programs of this project run side by side and do not always wait for each other. The pictures are taken a few centimetres away from where they were taken the last time.

Two of the forests were flown four times, because the computer was too busy the first three times. Forest 2024 gave 8 false alarms every time, and the person was found after 111.8-112.4 seconds, 0.35-0.48 m from the right place. Forest 2021 gave 4 or 5 false alarms and no person (`docs/results/flights/forest.jsonl`).

With RX, then, little changes from one time to the next. With the trained model the false alarms change more, because many of them lie right around the limit: forest 2064 gave 6 finds one time and 2 the other, and forest 2085 gave 6 and 4. The person was found every time. The large uncertainty is which 30 forests one happened to get: 16 of 30 fits with everything between 36 and 70 %.

## A video of a flight that is over

The drone's own camera only looks down, yet the video shows the drone from outside. That is not a new flight. `flight.jsonl` says where the drone itself believed it was, and how it was tilted, 30 times a second, and the forest can be made again from its seed. A drone without motors is put into the same forest and moved along the route, and another camera takes pictures of it. The flight was measured long before, so the video cannot change anything.

The camera has to point at the drone all the time. When the drone takes off, the camera stands 1.5 m up and 3.5 m from the starting place. When the drone is 40 m up, the angle is `atan(38.5 / 3.5) = 85°`, which is almost straight up. The camera that follows the drone uses the average of the drone's last and next few seconds. Otherwise it would shake each time the drone straightens up.

The camera in the drone takes 4 pictures a second, and the video shows 30. Between two of them the nearest picture is pushed across the ground, as far as the drone has flown. From 40 m, 1 m on the ground is 34 pixels, so at 4 m/s and three times the speed of the flight it is 14 pixels in the camera's picture from one picture in the video to the next. The orange boxes come from `seen.jsonl`, which means from what the drone itself pointed at during the flight. The video adds none of its own.

The voice is 12 small files in `docs/pictures/voice`, and `WORDS` in `story.py` has the words in them. The same words are on the screen exactly while they are said. A scene is a row of pictures, and between the pictures there can be a number. The number 3 means "line 3 begins here". If line 2 is not finished, the picture stays until it is (`told`). Line 2, for example, lasts 4.9 s, so line 3 begins at the earliest 5.4 s after line 2 began, even if the scene gets there before that.

The numbers in the words are recorded and cannot correct themselves, so `said` stops the film if they no longer match what has been counted: "It found all 30" is compared with `docs/results/flights/things-new.jsonl`.
