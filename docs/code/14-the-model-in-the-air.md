# The detector in the air

How the detector is used during a flight (`scripts/run ... --detector trained`), and how fast it is. How many people it finds is in [the flights over the forest](../results/flights-over-the-forest.md).

| Function | What it does |
|---|---|
| [`finder.py`](../../vision/drone/finder.py) `trained_eyes` | the detector instead of RX |
| [`finder.py`](../../vision/drone/finder.py) `MODEL` `TRAINED` | which detector it is, and its limit |
| [`finder.py`](../../vision/drone/finder.py) `marks` | the boxes in `seen.jsonl`, which the ground station draws |
| [`detector.py`](../../vision/drone/detector.py) `with_middles` | makes the middle of each box a tiny bit higher than the rest |
| [`model_on_flights.py`](../../vision/experiments/model_on_flights.py) `finds_in` | the detector on pictures from flights that have been flown |

## Only the first step is replaced

[The finder](06-the-drone-searches.md) has three parts: look at the picture, place what was seen on the ground, and report the spot when it has left the picture. The detector replaces only the first part. RX gives each pixel a number for how rare its colour is. The detector draws boxes around what looks like a person, and gives each box a number between 0 and 1. The box is laid down as an area filled with that number, so the rest of the program is the same for both.

A box is flat: all the pixels in it have the same number. The highest place would then be a random corner, half a metre from the person. To avoid that, the middle of the box gets 0.001 extra.

## Speed

The detector takes longer to calculate than RX. The drone takes 4 pictures a second, and the simulator runs 3 times faster than real time: 12 pictures a second. Each picture is 1280 × 960, and the detector looks at it in 6 tiles of 640 × 640 that overlap. That is 72 tiles a second.

On an RTX 3070 it manages at least 21 pictures a second when it is alone (measured by running `vision/drone/finder.py` again on two finished flights). During a flight, each find has a `late_s`: how many seconds after the picture the find was ready. On the first 30 flights with a trained detector it was 0.1 seconds (median) and at most 0.2, measured on 149 finds. So the detector keeps up, also while the simulator draws on the same graphics card.

A small computer on a real drone is slower, but it also only has to manage 4 pictures a second. That has not been tried.

## The limit comes from practice forests

The detector never says yes or no, only how sure it is, and a limit decides what counts as a find. The limit is set in practice forests and never by the flights it is used on. In the search it is now 0.58 for a person: the lowest one that, in the practice forests, sends the drone back to at most one empty place per flight on average ([how it is set](19-no-two-alike.md#setting-the-two-limits)). On whole flights it has been about three.

## What came of it

On the same 30 forests the first trained detector found everybody, where RX had missed those in dark, brown, grey and green jackets, and it gave fewer false alarms ([the table](../results/earlier-flights.md#the-same-30-forests-with-the-trained-model)). It mistook pointed treetops, and bare branches that look like arms and legs, for people. [The second look](15-a-second-look.md) was made to remove those.
