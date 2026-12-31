# Search and geometry

How much the camera sees, how the search tracks are laid out, and how a pixel becomes a place on the ground. Written 2026-12-25. The numbers are for the project's camera: 1280 × 960 pixels, with an angle of view of 50 degrees across the wide side. The worked examples are also tests in the code (`vision/tests/test_geometry.py` and `vision/tests/test_tracks.py`).

## How much does the camera see?

At a height of *h*, the width of the picture on the ground is `2 · h · tan(25°)`.

| Height | Width × length on the ground | One pixel is | Person lying down (1.7 m) |
|---|---|---|---|
| 30 m | 28.0 × 21.0 m | 2.2 cm | 78 pixels |
| 40 m | 37.3 × 28.0 m | 2.9 cm | 58 pixels |
| 50 m | 46.6 × 35.0 m | 3.6 cm | 47 pixels |

The drone flies at 40 m. The tallest trees are 20 m, so there is room above them, and a person is large enough in the picture. The wide side of the picture lies across the direction of flight.

## Search patterns

Rescue services use three patterns [1, 2]:

- **Parallel tracks:** back and forth in straight lines. Used when the person can be anywhere in the area.
- **Expanding square:** outwards from the place where the person was last seen. The straight parts are S, S, 2S, 2S, 3S, 3S, where S is the distance between the tracks.
- **Sector search:** straight lines through one point, in several directions. Used when the place is known quite precisely.

The project uses parallel tracks. The expanding square has not been built.

## Worked example: 200 × 200 m

- Distance between the tracks: 28 m. The picture is 37.3 m wide, so two tracks overlap by 25 %.
- Number of tracks: 200 / 28 = 7.1, so 8. They are centred on the field, so the first is 2 m from one edge and the last is 2 m from the other.
- Length of the route: 8 tracks of 200 m and 7 stretches of 28 m between them, 8 · 200 + 7 · 28 = 1,796 m.
- Time at 4 m/s: 449 seconds, plus time to brake and turn.

## How good is a search?

Search theory sums it up in two numbers [1]. **Sweep width** *W* is how wide a strip the search in practice finds things in. It is measured, and is not the same as the width of the picture. **Coverage** is `C = W · L / A`, where *L* is the length and *A* the area. If the drone flies around at random, the chance of finding the person is `1 − e^(−C)`. Regular tracks do better than that.

Example: if 90 % of the people are found across the whole width of the picture, then W = 0.9 · 37.3 = 33.6 m, C = 33.6 · 1600 / 40,000 = 1.34, and the lower limit for the chance is 74 %. Here *L* is 1600 m and not 1,796 m, because only the 8 tracks count: 8 · 200 = 1600. The stretches between them run along the edge of the field, over ground that the tracks have already covered.

In the forest *W* falls, because the trees hide things. If it is measured, it is possible to calculate how close together the tracks must lie to give the same chance in a denser forest.

## From pixel to place on the ground

A pixel is a direction. The camera is a point, and each pixel is a ray going out from it. The task is to find where the ray hits the ground.

**1. Pixel to direction.** The focal length (how strongly the lens enlarges) in pixels is `f = 640 / tan(25°) = 1372.5`. Pixel (u, v) gives

```
x = (u − 640) / f        to the right in the picture
y = (v − 480) / f        downwards in the picture
```

**2. Camera to drone.** The camera looks straight down, and the top of the picture points towards the drone's nose. Seen from the drone, the direction is (forward, right, down) = (−y, x, 1).

**3. Drone to world.** Turn the direction by the drone's tilt and compass heading, which are in the log as a quaternion (four numbers that describe how something is turned). The result is (north, east, down).

**4. Hit the ground.** Multiply by the height and divide by the third number (down).

Examples at 40 m height:

| Pixel | The drone | Place, seen from the drone |
|---|---|---|
| (640, 480) | level, nose to the north | 0 m, 0 m |
| (900, 300) | level, nose to the north | 5.25 m north, 7.58 m east |
| (900, 300) | level, nose to the east | 7.58 m south, 5.25 m east |
| (640, 480) | nose 5 degrees down, facing north | 3.50 m south |

The last one is easy to forget. A drone that flies forward dips its nose, and then the camera looks backwards.

**The axes:** Gazebo (the simulator) uses east-north-up, and PX4 (the autopilot) uses north-east-down. The conversion should be in one place in the code and in no other.

## Where does the error come from?

At 40 m height, at the edge of the picture, 18.7 m from the middle:

| Error | Error on the ground |
|---|---|
| tilt wrong by 1 degree | 0.70 m forward or back, 0.86 m to the side |
| compass wrong by 2 degrees | 0.65 m |
| height wrong by 1 m | 0.47 m |
| picture and position 0.1 s apart at 4 m/s | 0.40 m |
| the ground 5 m higher than assumed | 2.3 m |
| wrong GPS | as much as the GPS is wrong |

The ground in the project is flat. The table shows why hills and slopes would be a task of their own.

## Sources

1. The Theory of Search, U.S. Coast Guard, 1996: https://navcen.uscg.gov/sites/default/files/pdf/Theory_of_Search.pdf (coverage and the formula are in chapter 5)
2. https://en.wikipedia.org/wiki/Water_surface_searches (the patterns). The international handbook, IAMSAR volume II, is not free and has not been read.
