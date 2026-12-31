# A fair comparison

How finds become the percentages in `docs/results/`. The rules are in `docs/research/04-measurement.md` and were written before there were any results.

| Function | What it does |
|---|---|
| [`compare.py`](../../vision/experiments/compare.py) `one_forest` | flies over one drawn forest and gives the strongest finds for A, B and C |
| [`scoring.py`](../../vision/flights/scoring.py) `count` | found or not, and the number of false alarms, at one limit |
| [`scoring.py`](../../vision/flights/scoring.py) `threshold_for` | the lowest limit that keeps within the false alarms that are allowed |
| [`scoring.py`](../../vision/flights/scoring.py) `wilson` | the uncertainty of a share |
| [`scoring.py`](../../vision/flights/scoring.py) `difference` | the difference between two methods on the same forests, with uncertainty |
| [`table.py`](../../vision/experiments/table.py) `main` | reads practice forests and new forests and writes the table |

## Why it is not enough to count finds

A method that points at the whole forest finds everyone and is useless. Methods can only be compared when they give equally many false alarms.

Each method gives each place a number, and the places above a **limit** are reported. A reported place at most 3 m from the person is a find. The rest are false alarms.

A small example with four forests. Each place has its number and its distance to the person:

| Forest | Best place | Next place |
|---|---|---|
| 1 | 55 (0.4 m, right) | 40 (9 m, wrong) |
| 2 | 35 (0.8 m, right) | 31 (12 m, wrong) |
| 3 | 25 (0.5 m, right) | 18 (7 m, wrong) |
| 4 | 22 (8 m, wrong) | 12 (0.3 m, right) |

If one false alarm in all is allowed, the limit is set at the second highest wrong place, 31, and everything above it is reported. That gives 55, 35 and the one false alarm at 40, so two of four people are found. If none is allowed, the limit becomes 40, and only the first person is found.

The rule in this project is at most one false alarm per hectare. Each method gets its own limit, because the numbers of one method do not mean the same as those of another.

## Practising and measuring are two things

A limit set on the same forests that it is then measured on fits them a little too well, and the result looks better than it is. So the limits are found with seeds 0–199, and the measurement uses seeds 1000–1099. Those were run once, at the very end. If a method is changed afterwards, it must be measured on new seeds.

## How certain is the number?

8 found out of 10 is 80 %, and so is 80 out of 100. The first is much more uncertain:

| Found | 95 % limits (Wilson's formula) |
|---|---|
| 8 of 10 | 49–94 % |
| 80 of 100 | 71–87 % |

A forest is one measurement. The 14 pictures of the same person are not 14 measurements, because they are alike.

## Two methods on the same forests

In the 100 drawn forests with 300 trees per hectare, A found 48 and C 35. The 95 % limits are 38–58 % and 26–45 %. They overlap, so the difference could look like chance.

But both searched the same forests, which can therefore be compared one by one:

| | C found | C did not find |
|---|---|---|
| **A found** | 34 | 14 |
| **A did not find** | 1 | 51 |

The 85 forests where they agree say nothing about which is best. Of the 15 others, A won 14. The computer now draws 100 forests at random, where the same one may come up several times, and works out the difference. It does this 10,000 times, a method called the **bootstrap**. 95 % of the answers lie between 6 and 20 percentage points in favour of A. Zero is not among them, so there probably is a difference.

## A trap

In the same forests B found 39, which is 9 fewer than A. But the limits were set on the practice forests, and in the new forests A gave 14 false alarms and B only 8. Method A simply reported a little more. With limits that give equally many here too, A finds 41 and B 39. The difference of 9 has become 2, which can be chance.

C is still last after that check. What this shows is that C does not beat B, not that A is best. Another test shows why that matters: when 2 % of the leaves were made pale, A fell from 48 to 19, while B found 44. All the numbers are in `docs/results/drawn-forests.md`.
