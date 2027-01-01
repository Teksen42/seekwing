# The drone flies

A flight is started with `scripts/run`, which calls `run.py`.

| Function | What it does |
|---|---|
| [`run.py`](../../vision/flights/run.py) `main` `fly` | makes the folder for the flight, starts the simulator, PX4 and the pilot, and stops them again |
| [`run.py`](../../vision/flights/run.py) `running` | starts a program in a group of its own, so that everything it has started itself stops too |
| [`missions.py`](../../vision/flights/missions.py) `MISSIONS` `PROBLEMS` | the routes, and what can go wrong on a flight |
| [`main.cpp`](../../flight/main.cpp) | the pilot: sends the route to PX4 and writes in `flight.jsonl` where the drone believes it is |
| [`after_the_search.cpp`](../../flight/after_the_search.cpp) `next` | chooses where the drone goes when the search is over. It neither reads files nor talks to the drone, so every choice is tested without a flight |
| [`route.cpp`](../../flight/route.cpp) `square` `to_global` | the square, and from metres to degrees of latitude and longitude |
| [`measure.py`](../../vision/flights/measure.py) `measure_flight` `what_is_wrong` | how well the route was followed, and whether the flight counts |
| [`route.py`](../../vision/flights/route.py) `distance_to_route` `visits` | the distance to the route, and when each corner was reached |

## Four programs that make the drone fly

```
  Gazebo              PX4                 fly                 run.py
  the world    <-->   the autopilot <-->  the pilot program   starts and stops
  gravity, air        keeps the balance   "fly this route,    the other three, and
  camera, GPS         flies to points      and land"          measures afterwards
```

`recorder.py` and `finder.py` run at the same time, and are described in [The drone searches](06-the-drone-searches.md).

**Gazebo** works out what would happen in the real world: the propellers lift, gravity pulls, and the camera takes a picture. **PX4** is the flight software used in real drones. It does not know that it is in a simulator. It receives numbers from a GPS and a gyroscope (which measures how fast the drone turns), and answers with how fast each propeller must spin, 250 times a second or more. **fly** is the project's own program in C++. It says where the drone must go, and leaves the propellers to PX4.

## The route is sent to the drone in advance

`fly` sends the whole route to PX4 before take-off: up to 10 m, four corners, land. PX4 calls this a **mission**, and from then on `fly` only watches. If `fly` stops working in the middle of the flight, the drone does not fall down, because it already has the route. But PX4 notices that nobody answers. After 15 seconds (10 without an answer and 5 where it waits) it gives up the route, flies home and lands. This is a **failsafe**, and PX4's settings for the simulated drone switch it on (`NAV_DLL_ACT = 2`). When the simulator runs faster than real time, PX4 waits correspondingly longer: at five times real time it is 50 seconds without an answer.

This is how the flight with seed 1 went (in the simulator's seconds):

| Time | What happened |
|---|---|
| 6.6 | the route has been received, and the motors start |
| 8.6 | in the air |
| 18.9 | 10 m up, on the way to the first corner |
| 32.7 / 45.8 / 58.6 | corners 1, 2 and 3 |
| 85.8 | landed, and the motors stop by themselves |

## From metres to latitude and longitude

The route is written in metres, such as "40 m north", but PX4 wants degrees of latitude and longitude. Where the simulated world is placed, one degree north is about 111,179 m. One degree east is only 75,489 m, because the lines of longitude come together towards the pole. So 40 m north is `40 / 111,179 = 0.000360` degrees, and 40 m east is `40 / 75,489 = 0.000530` degrees.

The Earth is slightly flattened. If it is treated as a perfect ball, the result is 75,268 m per degree east. The two look almost the same, but over 200 m the error is 0.6 m, and a person is 1.7 m long.

## Checking that it flew the route

The measurement uses the true position from the simulator and not the drone's own, because a drone that is wrong about its place still believes that it is on the line. For each moment the program finds the distance to the nearest of the four lines. The largest was **0.85 m**, about 5 m after the third corner and on the inside of the square. The drone turned just before it reached the corner, moved further inside while it picked up speed, and then came back towards the line. Outside the square it was at most 0.34 m away, just after it had set off for the first corner.

That number alone is not enough. A drone that only goes straight up and down is 0 m from the place where the lines begin, the whole time. So the drone must also have been close to each corner (here at most 0.39 m).

The command is `bash scripts/run --mission square --seed 1`. Add `--window` to watch the flight.
