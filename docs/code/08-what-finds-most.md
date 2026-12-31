# What finds most in the forest?

The main measurement: A, B and C in the same forests in the simulator. The methods are described in `02-three-ways-to-search.md` and the rules in `03-a-fair-comparison.md`.

| Function | What it does |
|---|---|
| [`compare_simulator.py`](../../vision/experiments/compare_simulator.py) `one_seed` | one seed at all densities: takes the pictures and gives the strongest finds for A, B and C |
| [`compare_simulator.py`](../../vision/experiments/compare_simulator.py) `what_is_there` | what lies at a find, so that the false alarms can be explained |
| [`rig.py`](../../vision/simulator/rig.py) `take_pictures` | the pictures along the line |
| [`table.py`](../../vision/experiments/table.py) `main_comparison` | the main number: the mean of 300 and 400 trees |
| [`scoring.py`](../../vision/flights/scoring.py) `difference_with_new_thresholds` | the uncertainty when the limit is uncertain too |
| [`compare`](../../scripts/compare) | runs the measurement and writes the finds. `table.py` makes the table afterwards |

## From drawing to simulator

In `03-a-fair-comparison.md` the forest is a drawing. Here Gazebo makes the pictures: trees with trunks and branches, shadows, and a camera with noise. The drone does not fly. The camera is moved along a line of 48 m and takes a picture for each metre. That takes a few seconds instead of minutes, and it is known exactly where the camera was, so the methods are measured and not the drone.

## One main number, chosen in advance

The measurement is made at six densities and compares three pairs of methods. That is 18 comparisons. A 95 % interval is wrong 1 time out of 20, so with 18 of them there is a good chance that at least one shows a difference that is not there:

```
the chance that all 18 are right, if they are independent: 0.95^18 = 40 %
```

To avoid that, one question was written down before the numbers existed: *Which method finds most on average at 300 and 400 trees per hectare?* The rest of the table is there to help understand the answer.

## The limit is uncertain too

The limit is set on 200 practice forests, so that it gives one false alarm per hectare. With 200 other forests it would have been a little different, and the method would have found a few more or a few fewer. That uncertainty belongs in the result.

Here is A at 300 trees with the limit set on two different sets of forests, counted in the same 100 new forests:

| The limit is set on | A's limit | Found | False alarms per hectare |
|---|---|---|---|
| the 200 practice forests | 65.5 | 43 % | 1.6 |
| the 100 new forests themselves | 77.9 | 40 % | 0.9 |

(The second line is only an example. To set the limit on the forests that are used for the measurement is to know the answer in advance. `python3 -m vision.experiments.table docs/results/forest-final.jsonl docs/results/forest-final.jsonl`)

To include it, the computer draws twice in each of 2,000 rounds: first 200 practice forests, which give a new limit, and then 100 forests, which are counted with that limit.

## The answer

| Mean at 300 and 400 trees | A | B | C |
|---|---|---|---|
| Found | 41 % | 34 % | 26 % |
| Difference from B in percentage points | +7 (+1 to +14) | | −8 (−13 to −3) |

100 forests at each density (seeds 1000-1099), limits from 200 (seeds 0-199). `python3 -m vision.experiments.table docs/results/forest-tuning.jsonl docs/results/forest-final.jsonl`

The rule from before the measurement says: take the one that finds most, but if the difference from B is not certain, take B. Zero is not in the interval, so **the drone uses A**.

The lead is uncertain. On the practice forests A and B were equally good, and if all 300 forests are used, the difference is 2 points and can be chance. In the new forests A also gave more false alarms than B (1.6 against 1.1 per hectare), and with equally many the lead is 5 points (−1 to +14). The rule is followed all the same, because a rule that is changed after the answer has been seen is worth nothing. C comes last every time.

## Why A?

The forests can be divided by how much of the person is seen on average:

| The person is visible | Forests | A | B | C |
|---|---|---|---|---|
| 0-25 % | 117 | 33 % | 9 % | 0 % |
| 25-50 % | 118 | 40 % | 31 % | 13 % |
| 50-75 % | 78 | 49 % | 45 % | 41 % |
| 75-100 % | 187 | 47 % | 51 % | 49 % |

(100 people at 100 to 600 trees per hectare.)

In forest 1015 there lies a person with a blue jacket. On average 8 % is visible, and in the best picture 24 %. A finds the person in the one picture where a piece of the jacket shows between the leaves. B spreads that number over 28 pictures where there is almost nothing. C mixes the colour with leaves first, and then there is nothing blue left.

If the person is in plain view all the time, the three are equally good. It can even help to combine the pictures, because noise and chance differences cancel each other out. In forests 1026, 1029 and 1082 at 300 trees, the person is completely visible and was found by B and not by A. (The table above was made afterwards to understand the answer and was not part of the rule. The drawn forest in `docs/results/drawn-forests.md` shows the same pattern.)

None of the methods finds a black, brown or green jacket in more than 5 % of the forests. The false alarms are all bushes and stones that the project's own code puts on the ground, not treetops.
