"""Scores the finds. The rules are in docs/research/04-measurement.md.

Each forest is one measurement. Its finds are a list of (score, metres from the person). A find may have more fields,
which are not used here.
"""

from collections.abc import Sequence

import numpy as np

FOUND_WITHIN = 3.0  # metres

Finds = Sequence[Sequence[float]]  # in one forest, each as the score, the metres from the person, and the place


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The 95 % confidence interval (Wilson) for the share k of n."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, middle - half), min(1.0, middle + half)


def count(forests: Sequence[Finds], threshold: float, within: float = FOUND_WITHIN) -> tuple[np.ndarray, np.ndarray]:
    """For each forest: was the person found, and how many false alarms were there?"""
    found, false_alarms = [], []
    for finds in forests:
        hits = [metres <= within for score, metres, *_ in finds if score > threshold]
        found.append(any(hits))
        false_alarms.append(len(hits) - sum(hits))
    return np.array(found), np.array(false_alarms)


def threshold_for(forests: Sequence[Finds], allowed: int, within: float = FOUND_WITHIN) -> float:
    """The lowest threshold that gives at most this many false alarms in all the forests together."""
    wrong = sorted((score for finds in forests for score, metres, *_ in finds if metres > within), reverse=True)
    return wrong[allowed] if allowed < len(wrong) else -np.inf


def difference(first: np.ndarray, second: np.ndarray, draws: int = 10_000) -> tuple[float, float, float]:
    """The share found by the first method minus the second on the same forests, with a 95 % interval.

    Whole forests are resampled with replacement (bootstrap), so the two results of a forest always stay together.
    """
    each = first.astype(float) - second.astype(float)
    rng = np.random.default_rng(0)
    drawn = each[rng.integers(len(each), size=(draws, len(each)))].mean(axis=1)
    low, high = np.percentile(drawn, [2.5, 97.5])
    return each.mean(), low, high


def difference_with_new_thresholds(
    tuning: Sequence[Sequence[Sequence[Finds]]],
    final: Sequence[Sequence[Sequence[Finds]]],
    allowed: int,
    draws: int = 2000,
    within: float = FOUND_WITHIN,
) -> tuple[float, float, float]:
    """The same difference, but the tuning forests are resampled too, and the threshold is set again in each draw.

    Other tuning forests would have given a slightly different threshold, and that uncertainty is part of the answer.
    tuning and final are [first method, second method], each with one list of forests per density. The answer is the
    mean over the densities. The same seeds are drawn at all of them, because one seed is the same person on the same
    ground.
    """

    def best(forests: Sequence[Finds], right: bool) -> np.ndarray:
        """The highest score in each forest, either at the person or anywhere else. -inf if there is none."""
        rows = [
            sorted((score for score, metres, *_ in finds if (metres <= within) == right), reverse=True)
            for finds in forests
        ]
        longest = max(max(map(len, rows)), 1)
        return np.array([row + [-np.inf] * (longest - len(row)) for row in rows])

    wrong = [[best(forests, right=False) for forests in method] for method in tuning]
    person = [[best(forests, right=True)[:, 0] for forests in method] for method in final]

    def one(tuned: np.ndarray, tried: np.ndarray) -> float:
        def found(alarms: np.ndarray, persons: np.ndarray) -> float:
            alarms = np.sort(alarms[tuned], axis=None)[::-1]
            threshold = alarms[allowed] if allowed < len(alarms) else -np.inf
            return (persons[tried] > threshold).mean()

        first, second = (np.mean([found(*pair) for pair in zip(*method)]) for method in zip(wrong, person))
        return float(first - second)

    rng, sizes = np.random.default_rng(0), (len(tuning[0][0]), len(final[0][0]))
    drawn = [one(*(rng.integers(size, size=size) for size in sizes)) for _ in range(draws)]
    low, high = np.percentile(drawn, [2.5, 97.5])
    return one(*map(np.arange, sizes)), float(low), float(high)
