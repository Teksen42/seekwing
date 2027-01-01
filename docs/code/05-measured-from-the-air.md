# Measured from the air

A test of the whole chain from picture to place on the ground, with plates whose positions are known.

| Function | What it does |
|---|---|
| [`worlds.py`](../../vision/simulator/worlds.py) `markers` | the field with the four plates |
| [`recorder.py`](../../vision/drone/recorder.py) `main` | saves each picture with the simulator's time |
| [`flight_log.py`](../../vision/flights/flight_log.py) `true_poses` `own_poses` | where the drone was, and where it believed it was |
| [`poses.py`](../../vision/drone/poses.py) `camera_pose` `attitude_at` | the place of the camera, worked out from that of the drone, and the tilt between two measurements |
| [`markers.py`](../../vision/simulator/markers.py) `find_markers` | the middle of each plate in pixels |
| [`measure.py`](../../vision/flights/measure.py) `measure_markers` | the distance from the calculated place to the right one |

## The test

This tests [the calculation from a pixel to a place on the ground](01-from-pixel-to-ground.md) with pictures from a drone that is flying. The simulator puts four coloured plates of 1 × 1 m on the field, in places that are known to the centimetre. The drone flies over them at a height of 40 m. A small program finds the plates in each picture, works out where each of them lies, and compares that with the right answer.

## The picture and the position must use the same clock

The drone flies 4 m/s. If the picture was taken a tenth of a second before the drone wrote down its position, the place is 0.4 m wrong. So each picture carries the simulator's time, and the position is worked out *between* two lines in the log:

```
   log:      12.40 s             12.50 s
             north 20.0 m        north 20.4 m
                 |-------x-----------|
   picture:           12.43 s
   north = 20.0 + 0.4 · (0.03 / 0.10) = 20.12 m
```

This is called **interpolation**: drawing a straight line between two measurements and reading a value off it.

## Worked out twice

Each place is worked out first with the **true** position of the drone, which only the simulator knows, and then with the position that the drone **itself believes**. The first tests the calculation. The second tests how well it works for a drone in use, when nobody knows the true position.

| Flight with seed 1 | Median | Largest error | Must be at most |
|---|---|---|---|
| true position | 0.6-0.8 cm | 6 cm | 30 cm |
| the drone's own | 6-9 cm | 31 cm | 200 cm |

277 measurements of four plates. `bash scripts/run --world markers --seed 1`

The median (the one in the middle when all are put in order) is used instead of the mean, because one bad measurement does not move it.

## An error in the simulator's compass

The first time, the drone's own answer was up to 2.7 m wrong. Splitting the error into place, height, tilt and direction showed the cause: the place was right, but the drone was up to 9.6 degrees wrong about where north was.

The middle of the picture does not move when the compass is wrong. But 16 m out towards the edge, the point turns with it: `16 · tan(9.6°) = 2.7 m`. A small angle becomes metres when the distance is large.

The compass in Gazebo is mirrored in the version used here. The flights now use the simulated compass that comes with PX4 instead, and with that one [the error is at most 0.6 degrees](../attempts.md#2026-12-27-the-drone-did-not-know-where-north-was).

That is better than a real drone can expect, because its motors disturb the compass. What a larger compass error does is measured in [When something goes wrong](09-when-something-goes-wrong.md).
