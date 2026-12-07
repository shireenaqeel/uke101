import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from datetime import datetime, timedelta

import numpy as np

from koa.audio.synth import SAMPLE_RATE, chord_samples
from koa.data.chords import CHORDS
from koa.ml import learning_curve, memory, recognition, tempo


# --------------------------------------------------------------------------- #
# Tempo model (Bayesian logistic regression)
# --------------------------------------------------------------------------- #
def _arcade_rounds(w, bpms, notes=32, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for bpm in bpms:
        p = 1 / (1 + np.exp(-(w[0] + w[1] * (bpm - 80) / 20)))
        out.append({"bpm": bpm, "hits": int(rng.binomial(notes, p)), "notes": notes})
    return out


def test_tempo_fit_recovers_a_known_learner():
    true_w = np.array([2.0, -1.5])
    model = tempo.fit(_arcade_rounds(true_w, [50, 60, 70, 80, 90, 100, 110] * 3))
    assert np.allclose(model["w"], true_w, atol=0.35)


def test_recommended_tempo_hits_the_target_accuracy():
    model = tempo.fit(_arcade_rounds([2.0, -1.5], [60, 80, 100] * 4))
    bpm = tempo.recommend_bpm(model, target=0.8)
    assert abs(tempo.predict_accuracy(model, bpm) - 0.8) < 0.03


def test_weaker_player_gets_a_slower_tempo():
    strong = tempo.fit(_arcade_rounds([2.5, -1.0], [60, 80, 100] * 3))
    weak = tempo.fit(_arcade_rounds([0.5, -1.0], [60, 80, 100] * 3))
    assert tempo.recommend_bpm(weak) < tempo.recommend_bpm(strong)


def test_no_data_falls_back_to_the_prior():
    model = tempo.fit([])
    assert model["n_sessions"] == 0
    assert np.allclose(model["w"], tempo.DEFAULT_PRIOR_MEAN)
    assert 40 <= tempo.recommend_bpm(model) <= 140


def test_pooling_shares_skill_across_patterns():
    good = _arcade_rounds([3.0, -1.0], [70, 80, 90] * 4)
    models = tempo.fit_pooled({"island": good, "folk": []})
    # Folk has no rounds of its own but inherits the strong pooled estimate.
    assert models["folk"]["w"][0] > tempo.DEFAULT_PRIOR_MEAN[0] + 0.5


def test_one_lucky_round_cannot_produce_an_extreme_curve():
    model = tempo.fit([{"bpm": 140, "hits": 32, "notes": 32}])
    assert abs(model["w"][1]) < 3 and model["w"][0] < 4


# --------------------------------------------------------------------------- #
# Switch learning curve (power law, Bayesian linear regression)
# --------------------------------------------------------------------------- #
def test_learning_curve_tracks_improvement():
    model = learning_curve.fit([10, 13, 15, 17, 18, 19.5, 21])
    assert model["mean"][1] > 0.2  # improving
    nxt = learning_curve.predict(model, 8)
    assert 19 < nxt["rate"] < 25 and nxt["low"] < nxt["rate"] < nxt["high"]


def test_personal_target_is_just_above_prediction():
    model = learning_curve.fit([10, 13, 15, 17, 18, 19.5, 21])
    rate = learning_curve.predict(model, 8)["rate"]
    target = learning_curve.next_target(model)
    assert rate <= target <= rate * 1.15
    assert learning_curve.next_target(model, seconds=30) < target


def test_prior_prediction_for_a_new_learner():
    model = learning_curve.fit([])
    assert round(learning_curve.predict(model, 1)["rate"]) == 12


def test_sessions_to_reach_a_speed():
    model = learning_curve.fit([10, 13, 15, 17, 18, 19.5, 21])
    assert learning_curve.sessions_to_reach(model, 15) == 0
    more = learning_curve.sessions_to_reach(model, 30)
    assert more is not None and more > 0
    flat = learning_curve.fit([10, 10, 10, 10, 10, 10, 10, 10])
    assert learning_curve.sessions_to_reach(flat, 60) is None or \
        learning_curve.sessions_to_reach(flat, 60) > more


def test_pooled_curve_for_a_new_drill_borrows_from_others():
    sessions = [{"switches": s, "duration_seconds": 60} for s in [20, 24, 27, 29]]
    models = learning_curve.fit_pooled({"Am-C": sessions, "C-F": []})
    assert learning_curve.predict(models["C-F"], 1)["rate"] > 14


# --------------------------------------------------------------------------- #
# Memory model (half-life regression)
# --------------------------------------------------------------------------- #
def _log(pattern, items=("chord:C", "chord:F", "chord:G", "change:Am-C")):
    events = []
    for item in items:
        t = datetime(2026, 12, 1)
        for gap, outcome in pattern:
            t += timedelta(days=gap)
            events.append({"item": item, "outcome": outcome,
                           "created_at": t.strftime("%Y-%m-%d %H:%M:%S")})
    return events


def test_recall_decays_with_time_and_halves_at_half_life():
    x = memory.features(3, 0)
    h = memory.half_life(memory.THETA0, x)
    assert memory.recall(memory.THETA0, x, 0) == 1.0
    assert abs(memory.recall(memory.THETA0, x, h) - 0.5) < 1e-9
    assert memory.half_life(memory.THETA0, memory.features(9, 0)) > h  # practice helps
    assert memory.half_life(memory.THETA0, memory.features(3, 4)) < h  # slips hurt


def test_hlr_learns_who_forgets_faster():
    daily = [(0, 1), (1, 1), (1, 1), (1, 1), (1, 1)]
    forgetful = memory.fit(_log(daily + [(4, 0.3), (1, 1), (4, 0.25), (1, 1), (4, 0.3)]))
    retentive = memory.fit(_log(daily + [(4, 1), (1, 1), (4, 1), (1, 1), (4, 1)]))
    x = memory.features(7, 0)
    assert memory.half_life(retentive, x) > 1.5 * memory.half_life(forgetful, x)


def test_no_repeats_means_default_theta():
    assert np.allclose(memory.fit(_log([(0, 1)])), memory.THETA0)


def test_item_states_rank_weakest_first():
    events = _log([(0, 1), (1, 1), (1, 1)], items=("chord:C",)) + \
        _log([(0, 1), (5, 1)], items=("chord:F",))
    states = memory.item_states(events, memory.THETA0, "2026-12-09 00:00:00")
    assert [s["item"] for s in states] == ["chord:C", "chord:F"]  # C untouched for longer
    assert all(0 <= s["recall"] <= 1 for s in states)


# --------------------------------------------------------------------------- #
# Chord recogniser personalisation
# --------------------------------------------------------------------------- #
def _detuned_chroma(chord, cents, seed):
    """A chord as an out-of-tune instrument in a noisy room might sound."""
    x = chord_samples(chord["frets"], duration=1.4)
    idx = np.arange(0, len(x), 2 ** (cents / 1200))
    y = np.interp(idx, np.arange(len(x)), x).astype(np.float32)
    rng = np.random.default_rng(seed)
    y = y * rng.uniform(0.5, 1) + rng.normal(0, 0.02, y.shape).astype(np.float32)
    return recognition.extract_chroma(y, SAMPLE_RATE)


def test_personalisation_adapts_to_a_detuned_instrument():
    X, y = [], []
    for chord in CHORDS:
        for take in range(3):
            X.append(_detuned_chroma(chord, 45, take))
            y.append(chord["id"])
    result = recognition.evaluate_personal(X, y)
    assert result["n"] == len(y)
    assert result["baseline"] < 0.7  # the synthetic-only model struggles
    assert result["personal"] > result["baseline"] + 0.2  # judged on held-out clips


def test_evaluate_needs_at_least_two_samples():
    assert recognition.evaluate_personal([], [])["personal"] is None


def test_retrain_counts_user_samples_and_ignores_unknown_chords():
    chroma = _detuned_chroma(CHORDS[0], 0, 0)
    model = recognition.retrain([chroma, chroma], [CHORDS[0]["id"], "Zm9"])
    assert model.n_user_samples == 1
    recognition.retrain()  # restore the shared default for other tests
