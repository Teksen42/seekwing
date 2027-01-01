# From pixel to place on the ground

How a pixel in a picture is turned into a place on the ground, and how the search tracks are laid out. Every program that needs a place uses these functions.

| Function | What it does |
|---|---|
| [`geometry.py`](../../vision/drone/geometry.py) `Camera` `Pose` | the size and angle of the camera, and where it is and how it tilts |
| [`geometry.py`](../../vision/drone/geometry.py) `pixel_to_place` | from a pixel to north and east in metres |
| [`geometry.py`](../../vision/drone/geometry.py) `place_to_pixel` | the other way: which pixel sees the place |
| [`geometry.py`](../../vision/drone/geometry.py) `footprint` | how many metres of ground there are in a picture |
| [`tracks.py`](../../vision/flights/tracks.py) `parallel_tracks` | the search tracks as a list of turning points |
| [`tracks.py`](../../vision/flights/tracks.py) `pictures_of_each_place` | how many pictures each place is in |
| [`route.cpp`](../../flight/route.cpp) `search` | the same tracks in C++. The tests compare the two |

## The problem

The drone sees a person in pixel (900, 300). Where that is on the ground depends on where the drone is, how high it is, and how it tilts.

## A pixel is a direction

The camera is treated as a point. Each pixel is a ray going out from it, and the place is where that ray hits the ground.

```
        the drone, 40 m up
            *
           /|\
          / | \      the ray through pixel (900, 300)
         /  |  \
        /   |   \
   ----+----+----+----  the ground
            |    |
    straight below   here
```

The picture is 1280 pixels wide and covers 50 degrees. That gives the **focal length**, which is the distance from the point to the picture, measured in pixels: `640 / tan(25°) = 1372.5`.

The middle of the picture is (640, 480). Pixel (900, 300) lies 260 to the right of the middle and 180 above it:

```
to the right: 260 / 1372.5 = 0.189
forward:      180 / 1372.5 = 0.131
```

For each metre down, the ray goes 0.189 m to the right and 0.131 m forward. From 40 m that becomes **7.58 m to the right and 5.25 m forward**. If the nose points north, the place is 5.25 m north and 7.58 m east of the drone. This is `test_level_nose_north` in `vision/tests/test_geometry.py`.

## When the drone tilts

If the drone tilts, all the rays turn with it. There are three angles: roll (to the side), pitch (nose up or down) and compass direction. Each angle becomes a small table of 3 × 3 numbers, a matrix, that the direction is multiplied by. The three can be combined into one, which turns the ray from the drone's "forward, right, down" to the world's "north, east, down".

With the nose 5 degrees down, the middle of the picture looks at a place **3.50 m behind** the drone: `40 · tan(5°) = 3.50`. A drone that flies forward has its nose a little down. This one points its nose north all the way, so on every second track it flies backwards with the nose a little up. An error of only 1 degree in the angle moves the place 0.70 m in the middle of the picture, so each picture must be stored with its own tilt.

## The other way

The maps of the ground are made in the opposite direction, from a place on the ground to the pixel that sees it. The steps are the same, taken backwards. The test sends nine pixels down to the ground from a tilted drone and back again, and requires that they land where they came from.

## The search tracks

The drone flies back and forth in parallel tracks. From 40 m the picture is 37.3 m wide. With 28 m between the tracks, two pictures overlap by 9.3 m:

```
      track 1       track 2       track 3
         |<-- 28 m -->|<-- 28 m -->|
|<---- 37 m ---->|
              |<---- 37 m ---->|
                            |<---- 37 m ---->|
```

A field of 200 × 200 m takes 8 tracks. They are centred on the field, so the first is 2 m from one edge and the last is 2 m from the other. The route is 8 · 200 + 7 · 28 = 1,796 m, which is 449 seconds at 4 m/s, plus the time to brake and turn.

The overlap makes up for the tilt: if the drone tilts 5 degrees to the side, the picture moves `40 · tan(5°) = 3.5 m`. With tracks further apart there would be gaps. `python3 -m vision.flights.tracks` works out the worst case, where the drone tilts one way on one track and the opposite way on the next:

| Between the tracks | Seen, level | Seen, 5 degrees of roll | Seen, 10 degrees of roll |
|---|---|---|---|
| 28 m | 100 % | 100 % | 88 % |
| 34 m | 100 % | 94 % | 82 % |
