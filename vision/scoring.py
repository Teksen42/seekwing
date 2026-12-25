"""Turning finds into numbers. The rules are in docs/research/04-maaling.md.

A forest is one measurement. Its finds are a list of (score, metres from the person).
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
        hits = [metres <= within for score, metres in finds if score > threshold]
        found.append(any(hits))
        false_alarms.append(len(hits) - sum(hits))
    return np.array(found), np.array(false_alarms)


def threshold_for(forests, allowed, within=FOUND_WITHIN):
    """The lowest threshold that leaves no more than this many false alarms in all forests."""
    wrong = sorted((score for finds in forests for score, metres in finds if metres > within),
                   reverse=True)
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
