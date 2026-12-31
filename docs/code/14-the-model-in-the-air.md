# The model in the air

The trained model as the eyes of the drone (`scripts/run ... --detector trained`). The numbers are in `docs/results/flights-over-the-forest.md`.

| Function | What it does |
|---|---|
| [`finder.py`](../../vision/drone/finder.py) `trained_eyes` | the model instead of RX |
| [`finder.py`](../../vision/drone/finder.py) `MODEL` `TRAINED` | which model it is, and its limit |
| [`finder.py`](../../vision/drone/finder.py) `marks` | the boxes in `seen.jsonl`, which the ground station draws |
| [`detector.py`](../../vision/drone/detector.py) `with_middles` | makes the middle of each box a tiny bit higher than the rest |
| [`model_on_flights.py`](../../vision/experiments/model_on_flights.py) `finds_in` | the model on pictures from flights that have been flown |

## The same program, other eyes

The drone's search program has three parts: look at the picture, place what was seen on the ground, and report the spot when it has left the picture. Only the first part has been replaced. RX gives each pixel a number for how rare its colour is. The model draws boxes around what looks like a person, and gives each box a number between 0 and 1. The box is laid down as an area filled with that number, and the rest of the program does not notice any difference.

A box is flat: all the pixels in it have the same number. The highest place would then be an accidental corner, half a metre from the person. To avoid that, the middle of the box gets 0.001 extra.

## Can it keep up?

A model takes longer to calculate than RX, so this has to be measured. The drone takes 4 pictures a second, and the simulator runs 3 times faster than real time: 12 pictures a second. Each picture is 1280 × 960, and the model looks at it in 6 tiles of 640 × 640 that overlap. That is 72 tiles a second.

On the graphics card it manages at least 21 pictures a second when it is alone (measured by running `vision/drone/finder.py` again on two finished flights). During a flight, each find gets a `late_s`: how many seconds after the picture the find was ready. On the 30 flights it was 0.1 seconds (median) and at most 0.2, measured on 149 finds. So the model keeps up, also while the simulator draws on the same graphics card.

That is on a large graphics card on the ground. A small computer on a real drone is slower, but it also only has to manage 4 pictures a second. That has not been tried.

The 30 flights were flown again with the model instead of using the saved pictures. Those cannot show whether the model keeps up, and whether the drone still lands.

## The limit is not adjusted after the flights

The model never says yes or no, only how sure it is. On the flights here the limit was 0.6543. It comes from 100 practice forests and is the lowest one that gave at most one false alarm per hectare there. A limit chosen from the 30 flights would have been fitted to exactly those forests, and the result would have been too good.

## The result

| | RX | The model |
|---|---|---|
| Found on 30 flights | 16 | 30 |
| of these, dark, brown, grey or green jacket | 0 of 14 | 14 of 14 |
| False alarms per flight | 6.5 | 4.0 |
| Error, median | 0.26 m | 0.15 m |

All 30 landed. RX cannot see a green jacket, because green is the forest's own colour. The model looks for the shape, and then the colour does not decide it. (A later test showed that it does not have to be the shape of a person. Chapter [15](15-a-second-look.md) is about that, and in chapter [16](16-person-or-thing.md) the drone gets a new model with its own limit.)

More than half of its false alarms are still bushes, but stones are almost gone. On the other hand, it mistakes pointed treetops, and bare branches that look like arms and legs, for people.

30 of 30 is not 100 %. With so few flights, the true number in forests like these can be as low as 89 %.
