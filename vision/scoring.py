"""Turning finds into numbers. The rules are in docs/research/04-measurement.md.

A forest is one measurement. Its finds are a list of (score, metres from the person), and maybe more
about each find that is not used here.
"""

import numpy as np

FOUND_WITHIN = 3.0  # metres


def wilson(k, n, z=1.96):
    """95 % interval for the share k of n."""
    p = k / n
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, middle - half), min(1.0, middle + half)


def count(forests, threshold, within=FOUND_WITHIN):
    """For each forest: was the person found, and how many false alarms were there?"""
    found, false_alarms = [], []
    for finds in forests:
        hits = [metres <= within for score, metres, *_ in finds if score > threshold]
        found.append(any(hits))
        false_alarms.append(len(hits) - sum(hits))
    return np.array(found), np.array(false_alarms)


def threshold_for(forests, allowed, within=FOUND_WITHIN):
    """The lowest threshold that leaves no more than this many false alarms in all forests."""
    wrong = sorted((score for finds in forests for score, metres, *_ in finds if metres > within), reverse=True)
    return wrong[allowed] if allowed < len(wrong) else -np.inf


def difference(first, second, draws=10_000):
    """Share found by the first minus the second on the same forests, with a 95 % interval.

    Whole forests are drawn again with replacement (bootstrap), so a pair is never split.
    """
    each = first.astype(float) - second.astype(float)
    rng = np.random.default_rng(0)
    drawn = each[rng.integers(len(each), size=(draws, len(each)))].mean(axis=1)
    low, high = np.percentile(drawn, [2.5, 97.5])
    return each.mean(), low, high


def difference_with_new_thresholds(tuning, final, allowed, draws=2000, within=FOUND_WITHIN):
    """The same difference, but where the threshold is also set again in each draw, on new tuning forests.

    With other tuning forests the threshold would have been a little different, and that uncertainty is
    part of the answer. tuning and final are [first method, second method], and each of those is one
    list of forests for each density. The answer is the mean over the densities, and the same seeds are
    drawn at all of them, because one seed is the same person on the same ground.
    """

    def best(forests, right):
        """The strongest finds of each forest, either of the person or of anything else. -inf where there are none."""
        rows = [
            sorted((score for score, metres, *_ in finds if (metres <= within) == right), reverse=True)
            for finds in forests
        ]
        longest = max(max(map(len, rows)), 1)
        return np.array([row + [-np.inf] * (longest - len(row)) for row in rows])

    wrong = [[best(forests, right=False) for forests in method] for method in tuning]
    person = [[best(forests, right=True)[:, 0] for forests in method] for method in final]

    def one(tuned, tried):
        def found(alarms, persons):
            alarms = np.sort(alarms[tuned], axis=None)[::-1]
            threshold = alarms[allowed] if allowed < len(alarms) else -np.inf
            return (persons[tried] > threshold).mean()

        first, second = (np.mean([found(*pair) for pair in zip(*method)]) for method in zip(wrong, person))
        return float(first - second)

    rng, sizes = np.random.default_rng(0), (len(tuning[0][0]), len(final[0][0]))
    drawn = [one(*(rng.integers(size, size=size) for size in sizes)) for _ in range(draws)]
    low, high = np.percentile(drawn, [2.5, 97.5])
    return one(*map(np.arange, sizes)), float(low), float(high)
