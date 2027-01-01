# How the measuring is done

The rules for how the methods are compared. Written 2026-12-25, before there were any results. Changes to them are in [the decision log](../decision-log.md) with a reason.

## What is measured

| Measure | Meaning |
|---|---|
| Share found | how many of the people were reported at most 3 m from where they are |
| False alarms per hectare | reported places further away, divided by the area that was seen |
| Error in metres | distance between the reported and the true place, only for those who were found. The median and the worst tenth |
| Time to find | from the start to the first correct report. Flights without a find are counted as "not found" and are not left out |
| Visible share | how much of the person can be seen in the best picture |

The right answers come from the simulator. Only the program that gives the score may read the true place of the person. The code that searches must not be able to see it.

## Fair comparison

A method can always find more by raising the alarm more often. Each method therefore gets its own limit for how sure it must be before it reports, set so that it gives at most one false alarm per hectare on seeds 0-199 (a seed is the number that a simulated forest is made from). The limit is then locked, and the measurement is made on seeds 1000 and up.

A, B and C are three ways of searching: in each picture alone, by adding up the finds from many pictures, and by laying the pictures on top of each other first. They get the same pictures of the same forests. The difference can then be looked at forest by forest, which needs fewer forests than comparing two averages.

With A the drone has many pictures to find the person in. The person counts as found if just one picture goes over the limit. In return, the false alarms from all the pictures count too, after repeats at the same place have been merged.

## Uncertainty

One forest is one measurement. 28 pictures of the same forest are not 28 measurements.

The uncertainty of a share is given as Wilson's interval. For *k* found out of *n*, with p = k/n and z = 1.96:

```
centre = (p + z²/2n) / (1 + z²/n)
half   = z · √(p(1−p)/n + z²/4n²) / (1 + z²/n)
```

| Found | Share | Interval (95 %) |
|---|---|---|
| 24 of 30 | 80 % | 63-90 % |
| 80 of 100 | 80 % | 71-87 % |

For the difference between two methods, the bootstrap is used: forests are drawn at random 10,000 times, where the same forest can be drawn more than once, and the difference is calculated each time.

100 forests can only just show a difference of 10 percentage points. If C finds 15 that A does not find, and A finds 5 that C does not find, the difference is 10 percentage points with an uncertainty of about 9. Smaller differences must not be reported as differences.

## What the comparison is against

A is the baseline that the others are compared with. There is also one control: the same method on forests without a person. It should give false alarms at the same level. If not, something in the picture gives the answer away, for example a shadow that is only there when the person is.

## Problems on whole flights

Wind, dim light, low battery and lost connection are tried on [whole flights](../code/09-when-something-goes-wrong.md), one at a time. How strong each of them is was settled before the first flight, for example one wind of 8 m/s in the place of the 5 and 10 m/s that were planned at first ([log 59](../decision-log.md)).

The clothes are important. RX, the method that looks for colours that stand out, must be expected to miss a green jacket. The result must be shown for each kind of clothing and not only as an average.
