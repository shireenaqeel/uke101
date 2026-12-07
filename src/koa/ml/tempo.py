"""Personal tempo model: how accurate is this learner's strumming at a tempo?

A Bayesian logistic regression fit to Strum Arcade rounds. Each round gives
``hits`` out of ``notes`` at a ``bpm``; the model learns

    P(hit) = sigmoid(w0 + w1 * (bpm - 80) / 20)

per strumming pattern. Two things keep it sensible with very little data:

* A Gaussian prior (MAP estimate rather than plain maximum likelihood), so one
  lucky round can't produce an absurd curve, and a brand-new learner gets a
  reasonable default.
* Partial pooling: a model fit on *all* patterns becomes the prior for each
  individual pattern, so practising Island Strum also tells the app something
  about your Folk Strum.

Recent rounds are weighted more because skill changes over time.

The fitted curve is then inverted to pick a practice tempo where the learner is
predicted to land around a target accuracy (~80%): hard enough to improve,
easy enough not to practise mistakes.
"""

import numpy as np

CENTER_BPM = 80.0
SCALE_BPM = 20.0
# A typical beginner: ~75% at 80 BPM, getting noticeably harder as it speeds up.
DEFAULT_PRIOR_MEAN = np.array([1.1, -0.8])
DEFAULT_PRIOR_PRECISION = np.diag([1.0, 2.0])
RECENCY = 0.85  # each older round counts 15% less than the one after it


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def _design(bpms) -> np.ndarray:
    bpms = np.asarray(bpms, dtype=float)
    return np.column_stack([np.ones_like(bpms), (bpms - CENTER_BPM) / SCALE_BPM])


def fit(
    sessions: list[dict],
    prior_mean: np.ndarray = DEFAULT_PRIOR_MEAN,
    prior_precision: np.ndarray = DEFAULT_PRIOR_PRECISION,
    iterations: int = 25,
) -> dict:
    """MAP fit by Newton's method. ``sessions``: dicts with bpm, hits, notes (oldest first)."""
    w = np.array(prior_mean, dtype=float)
    if not sessions:
        return {"w": w, "n_sessions": 0, "cov": np.linalg.inv(prior_precision)}
    X = _design([s["bpm"] for s in sessions])
    hits = np.array([s["hits"] for s in sessions], dtype=float)
    notes = np.array([s["notes"] for s in sessions], dtype=float)
    ages = np.arange(len(sessions))[::-1]
    weight = RECENCY ** ages
    for _ in range(iterations):
        p = _sigmoid(X @ w)
        grad = X.T @ (weight * (hits - notes * p)) - prior_precision @ (w - prior_mean)
        hess = -(X.T * (weight * notes * p * (1 - p))) @ X - prior_precision
        step = np.linalg.solve(hess, grad)
        w = w - step
        if np.max(np.abs(step)) < 1e-8:
            break
    p = _sigmoid(X @ w)
    hess = -(X.T * (weight * notes * p * (1 - p))) @ X - prior_precision
    return {"w": w, "n_sessions": len(sessions), "cov": np.linalg.inv(-hess)}


def fit_pooled(sessions_by_pattern: dict[str, list[dict]]) -> dict[str, dict]:
    """Per-pattern models that borrow strength from a model of all patterns.

    The pooled fit's mean becomes each pattern's prior mean (with the default
    prior strength), a light-weight version of a hierarchical model.
    """
    everything = [s for sessions in sessions_by_pattern.values() for s in sessions]
    pooled = fit(everything)
    models = {"*": pooled}
    for pattern, sessions in sessions_by_pattern.items():
        models[pattern] = fit(sessions, prior_mean=pooled["w"])
    return models


def predict_accuracy(model: dict, bpm: float) -> float:
    return float(_sigmoid(_design([bpm]) @ model["w"])[0])


def recommend_bpm(model: dict, target: float = 0.8, low: int = 40, high: int = 140) -> int:
    """Tempo where predicted accuracy equals ``target``, clamped to the slider range."""
    w0, w1 = model["w"]
    if w1 >= -1e-3:  # accuracy isn't dropping with tempo (yet): no reason to slow down
        return high if w0 > np.log(target / (1 - target)) else low
    logit = np.log(target / (1 - target))
    bpm = CENTER_BPM + SCALE_BPM * (logit - w0) / w1
    return int(round(min(high, max(low, bpm))))
