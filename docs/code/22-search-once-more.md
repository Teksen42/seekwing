# The second search

With `--search-twice`, the drone does not fly home when it has checked everything it found and none of it is a person. It searches the area once more, in tracks midway between the first ones, and checks what is new. What it found that way is in [the flights over the forest](../results/flights-over-the-forest.md).

| Function | What it does |
|---|---|
| [`run.py`](../../vision/flights/run.py) `words_for_the_pilot` | tells `fly` which files to read, and only with `--search-twice` the two that a second search needs |
| [`tracks.py`](../../vision/flights/tracks.py) `tracks_between` and [`route.cpp`](../../flight/route.cpp) `between` | the second set of tracks. The drone begins at the end that is nearest |
| [`after_the_search.cpp`](../../flight/after_the_search.cpp) `search_again` | chooses the new tracks if every find has an answer and none is a person, at most once in a flight |
| [`finder.py`](../../vision/drone/finder.py) `is_searched` | whether a picture is from one of the two searches or from a second look |
| [`finder.py`](../../vision/drone/finder.py) `begin_a_second_look` | writes the new finds in `again.txt` after the first search and in `again-2.txt` after the second |
| [`tracks.py`](../../vision/flights/tracks.py) `people_who_walk` | works out how many people who walk are never in a picture |

## Why the same area again

A person who lies still is in about 28 pictures when the drone flies over. A person who walks can be in none. The tracks are 28 m apart and each takes 50 s. The drone passes the same line across the forest again after 50 s on average. In that time someone who walks at 1.3 m/s has gone 65 m. They can go from a strip that has not been searched into one that has, and the drone never meets them.

`python3 -m vision.flights.tracks` lets 4000 people start at random places and walk in a circle inside the area, and counts the pictures they are in. It leaves out the trees. In the simulator the circle has a radius of 15 m.

| Radius of the circle | In no picture after one search | In no picture after two |
|---|---|---|
| 15 m | 7.5 % | 0.0 % |
| 30 m | 5.5 % | 0.9 % |
| 60 m | 19.3 % | 6.8 % |

A better detector cannot help with a person who is in no picture. A second search can, because it is unlikely to miss the same person twice. Those who walk far are still missed more often than those who stay in one place.

It also helps with those who lie or stand still under a tree. The camera looks straight down, so a person right under the track is seen from above and a person 14 m to the side is seen at an angle of 19°. On the second search the two have changed places, and a branch that was in the way from one side may not be from the other.

On the last 76 flights the first search missed three people, and the second one found two of them. Both walked ([the numbers](../results/flights-over-the-forest.md#the-second-search)).

## Only when nobody is found

The tracks of the second search take almost eight minutes, the drone flies back to what it finds there too, and that takes battery. On most flights the drone has found the person by then. So it only searches again when there is no person among the finds it has checked. A rucksack does not count as one, so a flight that has only found a rucksack goes on searching for its owner. The owner may lie right beside it. Two finds less than 2 m apart normally count as the same thing. A bag is the exception: a person found right beside it is a find of its own (`Search.persons`).

## How the two programs share it

The drone is flown by `fly` (C++), and the pictures are judged by `finder.py` (Python). They run at the same time and share only files:

1. `finder.py` writes `2 0` in `answered.txt` when it has answered two finds and none is a person.
2. `fly` has flown to its last find. It waits up to five seconds until the first number is as large as the number of finds. Then it reads the second number. It is 0, so it sends the new tracks and writes `searching again` in the flight log.
3. `finder.py` reads that line and knows that the pictures from now on belong to a search.
4. At the end of the tracks `fly` writes `searched again`. `finder.py` finishes the search and writes the new places in `again-2.txt`, and `fly` flies there.

If an answer is missing after the five seconds, or `finder.py` never wrote what it found, the drone flies home (`nobody_among` in `route.cpp`). Without the finder, a second search would find nothing.

A place that was found in the first search stays on the list, also if it was turned down. The second search only sends the drone to new places. Otherwise it would spend its time on the same stones and branches.
