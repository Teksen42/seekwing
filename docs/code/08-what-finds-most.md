# Comparing A, B and C in the simulator

The main measurement: [A, B and C](02-three-ways-to-search.md) on the same pictures of the same forests in the simulator, by [the rules for a fair comparison](03-a-fair-comparison.md). Here all three look with RX. With RX, A found the most people and C the fewest, and the drone uses A. [A, B and C in the simulator](../results/forests-in-the-simulator.md) has the tables, and [the trained detector](../results/trained-model.md) has the same comparison with the detector in the place of RX.

| Function | What it does |
|---|---|
| [`compare_simulator.py`](../../vision/experiments/compare_simulator.py) `one_seed` | one seed at all densities: takes the pictures and gives the strongest finds for A, B and C |
| [`compare_simulator.py`](../../vision/experiments/compare_simulator.py) `what_is_there` | what lies at a find, so that the false alarms can be explained |
| [`rig.py`](../../vision/simulator/rig.py) `take_pictures` | the pictures along the line |
| [`table.py`](../../vision/experiments/table.py) `main_comparison` | the main number: the mean of 300 and 400 trees |
| [`scoring.py`](../../vision/flights/scoring.py) `difference_with_new_thresholds` | the uncertainty when the limit is uncertain too |
| [`compare`](../../scripts/compare) | runs the measurement and writes the finds. `table.py` makes the table afterwards |

## A camera without a drone

The first comparison was made in [a drawn forest](../results/drawn-forests.md). Here Gazebo makes the pictures: trees with trunks and branches, shadows, and a camera with noise. The drone does not fly. The camera is moved along a line of 48 m and takes a picture for each metre. That takes a few seconds instead of minutes, and it is known exactly where the camera was, so the methods are measured and not the drone.

## One main number, chosen in advance

The measurement is made at six densities and compares three pairs of methods. That is 18 comparisons. A 95 % interval is wrong 1 time out of 20, so with 18 of them there is a good chance that at least one shows a difference that is not there:

```
the chance that all 18 are right, if they are independent: 0.95^18 = 40 %
```

To avoid that, the rule was written down before the numbers existed: the drone uses the method that finds most on average at 300 and 400 trees per hectare, and if its difference from B is not certain, it uses B ([log 55](../decision-log.md)). The rest of the tables are there to help understand the answer.

## The limit is uncertain too

The limit is set on 200 practice forests, so that it gives one false alarm per hectare. With 200 other forests it would have been a little different, and the method would have found a few more or a few fewer. That uncertainty belongs in the result.

Here is A at 300 trees with the limit set on two different sets of forests, counted in the same 100 new forests:

| The limit is set on | A's limit | Found | False alarms per hectare |
|---|---|---|---|
| the 200 practice forests | 65.5 | 43 % | 1.6 |
| the 100 new forests themselves | 77.9 | 40 % | 0.9 |

The second line is only an example, because a limit for the measurement must not be set on the forests that are measured: `python3 -m vision.experiments.table docs/results/forest-final.jsonl docs/results/forest-final.jsonl`.

To include this uncertainty, the computer draws twice in each of 2,000 rounds: first 200 practice forests, which give a new limit, and then 100 forests, which are counted with that limit.

## One person, three methods

In forest 1015 there lies a person with a blue jacket. On average 8 % is visible, and in the best picture 24 %. A finds the person in the one picture where a piece of the jacket shows between the leaves. B spreads that number over 28 pictures where there is almost nothing. C mixes the colour with leaves first, and then there is nothing blue left.

If the person is in plain view all the time, the three are equally good. It can even help to combine the pictures, because noise and chance differences cancel each other out. In forests 1026, 1029 and 1082 at 300 trees, the person is completely visible and was found by B and not by A.
