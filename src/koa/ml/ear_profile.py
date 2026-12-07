"""Loads the learner's calibration recordings into the shared chord recogniser."""

from koa import db
from koa.ml import recognition

MIN_SAMPLES = 4  # below this, personalising isn't worth it


def calibration_data() -> tuple[list, list[str]]:
    samples = db.get_ear_samples("calibration")
    return [s["chroma"] for s in samples], [s["chord"] for s in samples]


def apply() -> recognition.Recognizer:
    """Retrain the shared recogniser on synthetic + calibration data (if enough)."""
    X, y = calibration_data()
    if len(y) >= MIN_SAMPLES:
        return recognition.retrain(X, y)
    return recognition.retrain()


def report() -> dict:
    """Cross-validated accuracy on the learner's own recordings."""
    X, y = calibration_data()
    result = recognition.evaluate_personal(X, y)
    result["chords"] = sorted(set(y))
    return result
