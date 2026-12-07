"""Spaced-repetition memory model: half-life regression (HLR).

Based on Settles & Meeder (2016), "A Trainable Spaced Repetition Model for
Language Learning". Each skill item (a chord, a chord change, a strum pattern)
has a memory half-life ``h`` in days, and the chance it is still solid after
``t`` days without practice is

    p = 2 ** (-t / h),        h = 2 ** (theta · x)

where ``x`` describes the item's practice history: a bias, sqrt(1 + times it
went well) and sqrt(1 + times it went badly). ``theta`` is learned from the
learner's own practice log by gradient descent on

    (p - p_obs)² + ALPHA * (log2 h - log2 h_obs)²  +  LAMBDA * |theta - theta0|²

Each practice event after the first is a training example: given the gap since
the previous practice and the history before it, how well did it go?

Two changes from the paper, because here outcomes are per-session scores rather
than averages over many flashcard reviews: observed recall is clipped to
5-95% before deriving ``h_obs`` (a perfect score after one day doesn't imply an
infinite half-life), and the half-life term is compared in log space so a few
long-gap examples can't swamp everything else.

The penalty pulls theta toward a sensible default (theta0) rather than zero,
so with no data the model behaves like a classic schedule (a new item fades in
about a day; one practised well ten times lasts a week or more) and only
drifts toward the learner's real forgetting pattern as evidence accumulates.
"""

import math
from datetime import datetime

import numpy as np

THETA0 = np.array([-1.0, 1.5, -0.5])  # h = 1 day for a brand-new item
ALPHA = 0.1
LAMBDA = 0.05
MIN_HALF_LIFE = 1 / 24  # one hour
MAX_HALF_LIFE = 274.0  # ~9 months, as in the paper
GOOD = 0.6  # an outcome at or above this counts as "went well"


def features(n_good: int, n_bad: int) -> np.ndarray:
    return np.array([1.0, math.sqrt(1 + n_good), math.sqrt(1 + n_bad)])


def half_life(theta: np.ndarray, x: np.ndarray) -> float:
    return float(min(MAX_HALF_LIFE, max(MIN_HALF_LIFE, 2.0 ** float(theta @ x))))


def recall(theta: np.ndarray, x: np.ndarray, days: float) -> float:
    return 2.0 ** (-max(0.0, days) / half_life(theta, x))


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace(" ", "T"))


def _days(a: str, b: str) -> float:
    return (_parse(b) - _parse(a)).total_seconds() / 86400.0


def training_examples(events: list[dict]) -> list[tuple[np.ndarray, float, float]]:
    """(features, gap in days, observed outcome) for each repeat practice of an item."""
    by_item: dict[str, list[dict]] = {}
    for e in events:
        by_item.setdefault(e["item"], []).append(e)
    examples = []
    for history in by_item.values():
        n_good = n_bad = 0
        for prev, cur in zip(history, history[1:]):
            n_good += prev["outcome"] >= GOOD
            n_bad += prev["outcome"] < GOOD
            gap = max(MIN_HALF_LIFE, _days(prev["created_at"], cur["created_at"]))
            examples.append((features(n_good, n_bad), gap, float(cur["outcome"])))
    return examples


def fit(events: list[dict], iterations: int = 600, lr: float = 0.1) -> np.ndarray:
    """Learn theta from a practice log (oldest first). Returns THETA0 with no repeats."""
    examples = training_examples(events)
    theta = THETA0.copy()
    if not examples:
        return theta
    X = np.array([e[0] for e in examples])
    gaps = np.array([e[1] for e in examples])
    p_obs = np.clip(np.array([e[2] for e in examples]), 0.05, 0.95)
    z_obs = np.log2(np.clip(-gaps / np.log2(p_obs), MIN_HALF_LIFE, MAX_HALF_LIFE))
    z_low, z_high = math.log2(MIN_HALF_LIFE), math.log2(MAX_HALF_LIFE)
    m = len(examples)
    ln2 = math.log(2)
    for _ in range(iterations):
        z = np.clip(X @ theta, z_low, z_high)  # z = log2(half-life)
        h = 2.0 ** z
        p = 2.0 ** (-gaps / h)
        dp_dz = p * ln2 * ln2 * gaps / h
        dz = 2 * (p - p_obs) * dp_dz + 2 * ALPHA * (z - z_obs)
        grad = (dz[:, None] * X).sum(0) / m + 2 * LAMBDA * (theta - THETA0)
        theta -= lr * grad
    return theta


def item_states(events: list[dict], theta: np.ndarray, now: str) -> list[dict]:
    """Current predicted recall for every practised item, weakest first."""
    by_item: dict[str, list[dict]] = {}
    for e in events:
        by_item.setdefault(e["item"], []).append(e)
    states = []
    for item, history in by_item.items():
        n_good = sum(e["outcome"] >= GOOD for e in history)
        n_bad = len(history) - n_good
        x = features(n_good, n_bad)
        last = history[-1]["created_at"]
        days = max(0.0, _days(last, now))
        states.append({
            "item": item,
            "recall": recall(theta, x, days),
            "half_life": half_life(theta, x),
            "days_since": days,
            "practised": len(history),
        })
    states.sort(key=lambda s: s["recall"])
    return states
