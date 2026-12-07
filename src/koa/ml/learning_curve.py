"""Personal learning curve for chord switching.

Motor skills tend to follow the "power law of practice": speed improves fast
at first, then more slowly. For each switch drill the model fits

    log(switches per minute) = a + b * log(session number)

with Bayesian linear regression (a Gaussian prior on ``a`` and ``b``, known
noise level), so it gives a sensible answer from the first session and a
prediction *with uncertainty* for the next one. As with the tempo model, a fit
over all drills becomes the prior for each individual drill (partial pooling):
a learner who improves quickly on C↔Am is probably quick on G↔Em too.

Used to set personal targets ("aim for 18 clean switches") and to forecast how
many more sessions a learner needs to reach a speed.
"""

import math

import numpy as np

# A beginner: ~12 switches/min in session one, improving with practice.
DEFAULT_PRIOR_MEAN = np.array([math.log(12.0), 0.25])
DEFAULT_PRIOR_PRECISION = np.diag([2.0, 8.0])
NOISE_SD = 0.25  # session-to-session wobble, in log units (~±25%)
STRETCH = 1.05  # targets sit just above the predicted score


def _rates(sessions: list[dict]) -> list[float]:
    out = []
    for s in sessions:
        duration = s["duration_seconds"]
        if duration and duration > 5:
            out.append(max(0.5, s["switches"] * 60.0 / duration))
    return out


def fit(
    rates: list[float],
    prior_mean=DEFAULT_PRIOR_MEAN,
    prior_precision=DEFAULT_PRIOR_PRECISION,
    session_numbers: list[int] | None = None,
) -> dict:
    """Conjugate Bayesian linear regression of log-rate on log(session number).

    ``session_numbers`` defaults to 1, 2, 3, ... (one drill's sessions in order).
    """
    prior_mean = np.asarray(prior_mean, dtype=float)
    if not rates:
        return {"mean": prior_mean, "cov": np.linalg.inv(prior_precision), "n": 0}
    n = np.asarray(session_numbers or range(1, len(rates) + 1), dtype=float)
    X = np.column_stack([np.ones_like(n), np.log(n)])
    y = np.log(np.asarray(rates, dtype=float))
    beta = 1.0 / NOISE_SD**2
    precision = prior_precision + beta * X.T @ X
    cov = np.linalg.inv(precision)
    mean = cov @ (prior_precision @ prior_mean + beta * X.T @ y)
    return {"mean": mean, "cov": cov, "n": len(rates)}


def fit_pooled(sessions_by_drill: dict[str, list[dict]]) -> dict[str, dict]:
    rates = {k: _rates(v) for k, v in sessions_by_drill.items()}
    # Pool by session number across drills (each drill's 1st, 2nd, ... session).
    xs = [i for series in rates.values() for i in range(1, len(series) + 1)]
    ys = [r for series in rates.values() for r in series]
    pooled = fit(ys, session_numbers=xs)
    models = {"*": pooled}
    for key, series in rates.items():
        models[key] = fit(series, prior_mean=pooled["mean"])
    return models


def predict(model: dict, session_number: int) -> dict:
    """Predicted switches/min for a session, with a ~80% interval."""
    x = np.array([1.0, math.log(max(1, session_number))])
    mu = float(x @ model["mean"])
    sd = math.sqrt(float(x @ model["cov"] @ x) + NOISE_SD**2)
    return {"rate": math.exp(mu), "low": math.exp(mu - 1.28 * sd), "high": math.exp(mu + 1.28 * sd)}


def next_target(model: dict, seconds: int = 60) -> int:
    """A personal goal for the next drill: slightly above the predicted score."""
    rate = predict(model, model["n"] + 1)["rate"]
    return max(4, int(round(rate * STRETCH * seconds / 60.0)))


def sessions_to_reach(model: dict, rate: float, cap: int = 200) -> int | None:
    """How many more sessions until the predicted rate reaches ``rate`` (None if > cap)."""
    a, b = model["mean"]
    if b <= 1e-3:
        return None if math.exp(a) < rate else 0
    needed = math.exp((math.log(rate) - a) / b)
    more = max(0, math.ceil(needed) - model["n"])
    return more if more <= cap else None
