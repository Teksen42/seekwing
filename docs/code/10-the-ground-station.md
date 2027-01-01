# The ground station

A web page, written in TypeScript and React, that shows a flight. A small Python program gives it the files from the flight.

| Function | What it does |
|---|---|
| [`serve.py`](../../vision/flights/serve.py) `lines_from` | the whole lines after a certain place in a file |
| [`serve.py`](../../vision/flights/serve.py) `picture_of_find` | the small pictures of a find, also the one [without leaves](17-seeing-through-the-leaves.md) |
| [`reader.ts`](../../ground/src/reader.ts) `Reader` | fetches only the new lines each time it is asked |
| [`flight.ts`](../../ground/src/flight.ts) `lastBefore` `phase` `inPicture` | what was true at a certain time, and where in the picture a place is |
| [`flight.ts`](../../ground/src/flight.ts) `chance` | how often a place with such a number is a person |
| [`App.tsx`](../../ground/src/App.tsx) `Flight` | one flight at one moment: everything on the page shows what was known then |
| [`Camera.tsx`](../../ground/src/Camera.tsx) `Camera` | the newest picture, with the drone's own boxes |
| [`Finds.tsx`](../../ground/src/Finds.tsx) `Finds` | the list of finds so far |
| [`Timeline.tsx`](../../ground/src/Timeline.tsx) `Timeline` | plays the flight and moves about in it |
| [`FlightMap.tsx`](../../ground/src/FlightMap.tsx) `FlightMap` | the map |
| [`FindDialog.tsx`](../../ground/src/FindDialog.tsx) `FindDialog` | a find up close |

Start it with `distrobox enter drone -- bash ~/drone/scripts/ground`, and open http://localhost:8130.

![The ground station: the route and the finds on a map, and the camera picture with a box around the person](../pictures/ground-station.jpg)

*Simulated forest 3083. The drone has gone back to its surest find and looks at it from 25 m.*

## No connection to the drone

The page does not talk to the drone. It reads the same files that the measuring program reads afterwards:

```
  the drone flies               serve.py                     the page in the browser
  flight.jsonl   +1 line   -->  "all after byte 48,210"  <-- asks every second
  frames.jsonl   +1 line        answers with the new lines   adds them
  finds.jsonl                                                and draws again
```

An old flight and one that is in the air right now are the same to the page, because the files look the same. If the page breaks, the drone does not notice.

## Only what is new

After a whole search flight (seed 1 on the field, 10 minutes) `flight.jsonl` takes up 2.3 MB (`ls -l`). If the page fetched the whole file every second for ten minutes, it would be more than half a gigabyte. Instead it remembers how many bytes it has, and asks for the rest. When the drone flies at five times real time, that is about 20 kB per second.

The server can read the file while a line is being written, and then it reads `{"time": 48.2, "nor`. So `serve.py` only sends up to and including the last line break, and the rest comes the next time. This is tested in `vision/tests/test_serve.py`.

The page has to be careful too. At first it counted the new bytes as soon as they came. If something went wrong after that, the lines had been counted but not saved, and they never came again. Now it only counts them when everything has been saved (`ground/src/reader.ts`).

## Two kinds of marks in the picture

The orange box is the drone's own. For each picture the finder writes in `seen.jsonl` where it saw something above the limit, and how sure it was. From the flight over forest 2013: `[0.3969, 0.1604, 0.0469, 0.0417, 0.93]` is a box that begins 40 % in from the left and 16 % down, is 4.7 % wide and 4.2 % high, and the detector gave it 0.93.

The white circle is the right answer. It comes from `truth.json`, which the drone never opens.

A box in the circle means that the drone is right. A box without a circle is a mistake, and a circle without a box is a person that the drone misses in that picture. A box is not yet a find: the place is only reported, and gets a dot on the map, once it is out of the picture.

## From the detector's number to a chance

The detector's number lies between 0 and 1 and looks like a percentage, but it is not one. A brown rucksack in forest 2706 scored 0.88. On 90 flights there were 54 finds between 0.7 and 0.8, and only five of them were a person. Above 0.9 it was 88 of 88. So the page converts the number (`chance` in `flight.ts`):

```
chance = 1 / (1 + e^(19.9 - 24 × number))      0.78 gives 24 %      0.94 gives 93 %
```

The two numbers in the formula were found by [`chance.py`](../../vision/flights/chance.py) `curve` from the 135 finds on the 30 flights with somebody lying down. On the other 60 the curve expected 76 people among 303 finds, and there were 80. (`python3 -m vision.flights.chance --read docs/results/second-look/finds-bags.jsonl --fit 2700-2729`.) It only fits forests like these, with one to three people and four things in them.

The percentage is shown at the finds and not on the orange box, which only has the number from one picture. A find has the highest number from about 28 pictures, and among so many even a stone scores high once in a while. So the same number is worth less at a find.

Each detector must have its own curve (`CURVES`). Flights with RX, or with a detector that has not been measured in this way (`model` in `config.json`), show no percentage. When the drone has looked again, its answer stands there instead of the percentage.

## Everything depends on the time

The page does not remember "the drone is here, and there are two finds". It only remembers the **time**, and works out the rest from that: the place of the drone is the last line before that time, the picture is the last picture before it, and the finds are those that had been found by then. This is why the timeline can be dragged backwards without any code for it.

`lastBefore` finds the last line before a certain time with binary search: it looks in the middle, and then goes on in the half where the line must be. So 6,000 lines take 13 looks.

## The pictures of a find

A click on a find opens two small pictures. One is the picture where the place is nearest to the middle. The other is all the pictures of the place laid on top of each other, which is how [method C](02-three-ways-to-search.md) sees it. Trees and everything else with height are smeared out in it, because they are not in the same place when they are seen from two angles. If the ground itself is blurred too, the drone was wrong about where it was.

## Where the person is

With "Show where the person is" ticked, a ring appears around the person on the map and in the camera picture, and each find says whether it was a person or a false alarm. The answer is in `truth.json`, which `run.py` writes before the drone takes off. The drone never reads it, so this is only for the people who look at the page.

The place of the ring in the picture is [the calculation from pixel to place](01-from-pixel-to-ground.md) the other way: from a place on the ground to a pixel. In forest 2000 with dim light the person lies 15.9 m east of the drone 5:12 into the flight. The camera sees 18.7 m to each side, so the ring is far out to the right, 93 % of the way across the picture. If the person is hidden by a tree, the ring shows where something should have been seen.
