# Steering the drone from a program

What was looked up about controlling PX4 from a program, before the flight program in `flight/` was written. Written 2026-12-25.

## Who does what

PX4 is the autopilot. It keeps the drone in the air, reads the GPS and the compass and flies from point to point. The project's program tells it where to go and keeps track of how the flight is going. The two speak a language called MAVLink, and MAVSDK is a library that speaks it for the program.

## MAVSDK 4.7.0

Released 22 December 2026, BSD-3 licence [1]. The library often gets new releases, so the version is kept fixed. From version 4 the file names end in `.hpp`. Many examples on the web are for version 3 with `.h` and do not fit. Use the examples in `cpp/examples/fly_mission` at the tag v4.7.0.

The connection to the simulator is `udpin://0.0.0.0:14540`. Register the program as `ComponentType::GroundStation`. PX4 expects a ground station (a program on the ground that keeps watch over the drone) to be connected, and will not take off otherwise.

## The route is uploaded in advance

There are two ways. **Mission:** the whole route is sent up, and PX4 flies it by itself. **Offboard:** the program sends a new order several times a second, and if it stops, PX4 goes into its emergency procedure. The project uses Mission, because the search route is known before the drone takes off.

The second look came later, and with it the drone changes its plan after the search. This is also done with Mission: the program sends PX4 new routes for each find (`flight/main.cpp`).

The speed is set to 4 m/s at each point. With 4 pictures per second there is one picture per metre.

## When something goes wrong

PX4 has rules of its own [2], and this is how they can be tried in the simulator:

| Event | Setting | How to try it |
|---|---|---|
| Lost connection | `NAV_DLL_ACT` | stop the project's program in the middle of the flight |
| Low battery | `COM_LOW_BAT_ACT`, `BAT_LOW_THR`, `BAT_CRIT_THR` | set `SIM_BAT_DRAIN` (seconds until empty) and `SIM_BAT_MIN_PCT` |
| Lost GPS | | `failure gps off`, when `SYS_FAILURE_EN` is switched on |

By default the simulated battery stops at 50 %, so a low battery never happens by itself. The plan was that the drone flies home and lands with a low battery, and finishes the flight and lands with a lost connection. In the finished project it flies home in both cases. How that went is in [`09-when-something-goes-wrong.md`](../code/09-when-something-goes-wrong.md).

## The log

PX4 saves a `.ulg` file (its flight log) for every flight. In the simulator the log holds both what the drone believes about its position and tilt (`vehicle_local_position`, `vehicle_attitude`) and what is true (`vehicle_local_position_groundtruth`, `vehicle_attitude_groundtruth`) [3]. This makes it possible to measure how much the drone's own error matters. The log is read in Python with `pyulog`.

The two positions do not need to have the same zero point. The true one is counted from the middle of the world, and the drone's own from where it got GPS. Subtract the difference at the start, or convert both to latitude and longitude.

## Sources

1. https://github.com/mavlink/MAVSDK/releases/tag/v4.7.0 and https://mavsdk.mavlink.io/main/en/cpp/
2. https://docs.px4.io/v1.18/en/config/safety and https://docs.px4.io/v1.18/en/debug/failure_injection
3. https://github.com/PX4/PX4-Autopilot/blob/v1.18.0/src/modules/logger/logged_topics.cpp
