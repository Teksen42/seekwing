# The ground station

A web page, written in TypeScript and React, that shows a flight. A small Python program gives it the files from the flight.

| Function | What it does |
|---|---|
| [`serve.py`](../../vision/serve.py) `lines_from` | the whole lines after a certain place in a file |
| [`serve.py`](../../vision/serve.py) `picture_of_find` | the small pictures of a find, also the one [without leaves](17-seeing-through-the-leaves.md) |
| [`reader.ts`](../../ground/src/reader.ts) `Reader` | fetches only the new lines each time it is asked |
| [`flight.ts`](../../ground/src/flight.ts) `lastBefore` `phase` `inPicture` | what was true at a certain time, and where in the picture a place is |
| [`flight.ts`](../../ground/src/flight.ts) `chance` | how often a place with such a number is a person |
| [`App.tsx`](../../ground/src/App.tsx) `Flight` | the timeline, the camera picture and the list of finds |
| [`Map.tsx`](../../ground/src/Map.tsx) `Map` | the map |
| [`FindDialog.tsx`](../../ground/src/FindDialog.tsx) `FindDialog` | a find up close |

Start it with `distrobox enter drone -- bash ~/drone/scripts/ground`, and open http://localhost:8130.

## No connection to the drone

The page does not talk to the drone. It reads the same files that the measuring program reads afterwards:

```
  the drone flies               serve.py                     the page in the browser
  flight.jsonl   +1 line   -->  "all after byte 48,210"  <-- asks every second
  frames.jsonl   +1 line        answers with the new lines   adds them
  finds.jsonl                                                and draws again
```

An old flight and one that is in the air right now are the same to the page, because the files look the same. And if the page breaks, the drone does not notice anything.

## Only what is new

After a whole search flight (seed 1 on the field, 10 minutes) `flight.jsonl` takes up 2.3 MB (`ls -l`). If the page fetched the whole file every second for ten minutes, it would be more than half a gigabyte. Instead it remembers how many bytes it has, and asks for the rest. When the drone flies at five times real time, that is about 20 kB per second.

The server can read the file while a line is being written, and then it gets `{"time": 48.2, "nor`. So `serve.py` only sends up to and including the last line break, and the rest comes the next time. This is tested in `vision/test_serve.py`.

The page has to be careful too. At first it counted the new bytes as soon as they came. If something went wrong after that, the lines had been counted but not saved, and they never came again. Now it only counts them when everything has been saved (`ground/src/reader.ts`).

## Two kinds of marks in the picture

The orange box is the drone's own. For each picture the search program writes in `seen.jsonl` where it saw something above the limit, and how sure it was. From the flight over forest 2013: `[0.3969, 0.1604, 0.0469, 0.0417, 0.93]` is a box that begins 40 % in from the left and 16 % down, is 4.7 % wide and 4.2 % high, and the model gave it 0.93.

The white circle is the right answer. It comes from `truth.json`, which the drone never opens.

A box in the circle means that the drone is right. A box without a circle is a mistake, and a circle without a box is a person that the drone misses in that picture. A box is not yet a find: the place is only reported, and gets a dot on the map, once it is out of the picture.

## From the model's number to a chance

The model's number lies between 0 and 1 and looks like a percentage, but it is not one. A white rucksack in forest 2534 got 0.78. On 30 flights there were 35 finds between 0.7 and 0.8, and only one of them was a person. Above 0.9 it was 28 of 28. So the page converts the number (`chance` in `flight.ts`):

```
chance = 1 / (1 + e^(21.5 - 25.5 × number))      0.78 gives 17 %      0.94 gives 92 %
```

The two numbers in the formula were found by [`chance.py`](../../vision/chance.py) `curve` from the 64 finds on the first 15 of the flights. On the other 15 the curve expected 16 people among 61 finds, and there were 15. (`python3 vision/chance.py --read docs/results/second-look/finds-varied.jsonl --fit 2510-2524`.) There are few people in both halves, so the percentage is approximate, and it only fits forests like these, with one person and four things in them.

The percentage is shown at the finds and not on the orange box, which only has the number from one picture. A find has the highest number from about 28, and with so many tries even a stone gets a high number once in a while. The same number is worth less there.

Each model must have its own curve (`CURVES`). Flights with RX, or with a model that has not been measured in this way (`model` in `config.json`), show no percentage. When the drone has looked again, its answer stands there instead of the percentage, because then it knows more.

## Everything depends on the time

The page does not remember "the drone is here, and there are two finds". It only remembers the **time**, and works out the rest from that: the place of the drone is the last line before that time, the picture is the last picture before it, and the finds are those that had been found by then. This is why the timeline can be dragged backwards without a single line of code for it.

`lastBefore` finds the last line before a certain time with binary search: it looks in the middle, and then goes on in the half where the line must be. So 6,000 lines take 13 looks.

## The pictures of a find

A click on a find opens two small pictures. One is the picture where the place is nearest to the middle. The other is all the pictures of the place laid on top of each other, which is how method C sees it (`02-three-ways-to-search.md`). Trees and everything else with height are smeared out in it, because they are not in the same place when they are seen from two angles. If the ground itself is blurred too, the drone was wrong about where it was.

## Where the person is

With "Show where the person is" ticked, a ring appears around the person on the map and in the camera picture, and each find says whether it was a person or a false alarm. The answer is in `truth.json`, which `run.py` writes before the drone takes off. The drone never reads it, so this is only for the people who look at the page.

The place of the ring in the picture is the calculation from `01-from-pixel-to-ground.md` the other way: from a place on the ground to a pixel. In forest 2000 with dim light the person lies 15.9 m east of the drone 5:12 into the flight. The camera sees 18.7 m to each side, so the ring is far out to the right, 93 % of the way across the picture. If the person is hidden by a tree, the ring shows where something should have been seen.
