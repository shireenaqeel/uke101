"""Connects the personal models to the Journey.

* ``build_models`` fits the tempo model, the switch learning curves and the
  memory model from the learner's practice history.
* ``personalize_task`` rewrites a plan task's tempo / target from those models
  (the stored plan is untouched; tuning happens at display time).
* ``auto_ticks`` decides which of today's tasks were already achieved in the
  trainers, so drills tick themselves off from measured results.
* ``coach_pick`` turns the memory model's weakest item into a review task.
* ``switch_outcome`` scores a drill against the learner's own prediction, which
  is what feeds the memory model.

Everything here takes plain data so it can be tested without a database;
``load_models`` is the only function that reads the database.
"""

from datetime import datetime, timezone

from koa.data import curriculum as cur
from koa.data.drills import drill_key
from koa.ml import learning_curve, memory, tempo

MIN_TEMPO_SESSIONS = 2  # arcade rounds (this pattern, or 3+ overall) before tuning tempo
MIN_CURVE_SESSIONS = 2  # drill sessions before setting a personal switch target
TEMPO_LEEWAY = 20  # never move a lesson's tempo more than this from the plan
REVIEW_THRESHOLD = 0.75  # suggest a review once predicted recall drops below this


def now_utc() -> str:
    """Current time in SQLite's ``datetime('now')`` format, for comparisons."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def chord_item(chord: str) -> str:
    return f"chord:{chord}"


def change_item(chords: list[str]) -> str:
    return f"change:{drill_key(chords)}"


def pattern_item(pattern_id: str) -> str:
    return f"pattern:{pattern_id}"


# --------------------------------------------------------------------------- #
# Fitting
# --------------------------------------------------------------------------- #
def build_models(switch_sessions: list[dict], arcade_sessions: list[dict], events: list[dict],
                 drop_sessions: list[dict] = ()) -> dict:
    """Fit all personal models. Chord Drop rounds count as timing evidence for
    the pattern they were strummed in, alongside Strum Arcade rounds."""
    by_drill: dict[str, list[dict]] = {}
    for s in switch_sessions:
        by_drill.setdefault(s["drill_key"], []).append(s)
    by_pattern: dict[str, list[dict]] = {}
    timing = sorted(list(arcade_sessions) + list(drop_sessions), key=lambda s: s["recorded_at"])
    for s in timing:
        by_pattern.setdefault(s["pattern_id"], []).append(s)
    return {
        "tempo": tempo.fit_pooled(by_pattern),
        "curve": learning_curve.fit_pooled(by_drill),
        "theta": memory.fit(events),
        "events": events,
    }


def load_models() -> dict:
    from koa import db

    return build_models(db.get_switch_sessions(), db.get_arcade_sessions(), db.get_events(),
                        db.get_drop_sessions())


def tempo_model_for(models: dict, pattern_id: str) -> dict | None:
    """The pattern's own model if it has enough rounds, else the pooled one if that does."""
    per = models["tempo"].get(pattern_id)
    if per and per["n_sessions"] >= MIN_TEMPO_SESSIONS:
        return per
    pooled = models["tempo"]["*"]
    if pooled["n_sessions"] >= MIN_TEMPO_SESSIONS + 1:
        return models["tempo"].get(pattern_id) or pooled
    return None


def curve_for(models: dict, chords: list[str]) -> dict | None:
    model = models["curve"].get(drill_key(chords))
    return model if model and model["n"] >= MIN_CURVE_SESSIONS else None


# --------------------------------------------------------------------------- #
# Personalising tasks
# --------------------------------------------------------------------------- #
def _clamp(value: int, plan_value: int, low: int, high: int) -> int:
    value = max(plan_value - TEMPO_LEEWAY, min(plan_value + TEMPO_LEEWAY, value))
    return max(low, min(high, value))


def personalize_task(task: dict, models: dict) -> dict:
    """A copy of the task with tempo/target tuned to the learner, plus a ``tuned`` note."""
    kind = task["kind"]
    if kind == "switch" and "chords" in task:
        model = curve_for(models, task["chords"])
        if model is None:
            return task
        target = learning_curve.next_target(model)
        rate = learning_curve.predict(model, model["n"] + 1)["rate"]
        bpm = task["bpm"]
        t = dict(task)
        t["target"] = target
        t["detail"] = (f"One-minute drill at {bpm} BPM. Personal goal: {target} clean switches — "
                       "only count a switch when every string rings.")
        t["tuned"] = (f"Goal set from your learning curve on this change: about "
                      f"{rate:.0f}/min predicted for your next session, plus a small stretch.")
        return t
    if kind == "drop" and "pattern" in task:
        model = tempo_model_for(models, task["pattern"])
        if model is None:
            return task
        bpm = _clamp(tempo.recommend_bpm(model, task.get("accuracy", 75) / 100, 40, 160),
                     task["bpm"], 40, 160)
        if bpm == task["bpm"]:
            return task
        t = dict(task)
        t["bpm"] = bpm
        t["label"] = t["label"].replace(f"at {task['bpm']} BPM", f"at {bpm} BPM")
        t["link"] = cur.drop(task["song"], bpm, task.get("accuracy", 75), task["difficulty"])["link"]
        t["tuned"] = (f"Tempo set by your accuracy model: about "
                      f"{tempo.predict_accuracy(model, bpm):.0%} predicted at {bpm} BPM "
                      f"(plan said {task['bpm']}).")
        return t
    if kind in ("arcade", "strum") and "pattern" in task:
        model = tempo_model_for(models, task["pattern"])
        if model is None:
            return task
        target = task.get("accuracy", 80) / 100 if kind == "arcade" else 0.85
        high = 140 if kind == "arcade" else 160
        bpm = _clamp(tempo.recommend_bpm(model, target, 40, high), task["bpm"], 40, high)
        if bpm == task["bpm"]:
            return task
        t = dict(task)
        t["bpm"] = bpm
        if kind == "arcade":
            t["label"] = t["label"].replace(f"at {task['bpm']} BPM", f"at {bpm} BPM")
            t["link"] = cur.arcade(task["pattern"], bpm, task.get("accuracy", 80))["link"]
        else:
            t["label"] = t["label"].replace(f"at {task['bpm']} BPM", f"at {bpm} BPM")
            t["link"] = cur.strum(task["pattern"], task["chord"], bpm)["link"]
        t["tuned"] = (f"Tempo set by your accuracy model: it predicts about "
                      f"{tempo.predict_accuracy(model, bpm):.0%} accuracy at {bpm} BPM "
                      f"(plan said {task['bpm']}).")
        return t
    return task


def personalize_day(day: dict, models: dict) -> dict:
    d = dict(day)
    d["tasks"] = [personalize_task(t, models) for t in day["tasks"]]
    return d


# --------------------------------------------------------------------------- #
# Auto-ticking from measured results
# --------------------------------------------------------------------------- #
def auto_ticks(tasks: list[dict], switch_sessions: list[dict], arcade_sessions: list[dict],
               since: str, drop_sessions: list[dict] = ()) -> list[int]:
    """Indices of switch/arcade/Chord Drop tasks already achieved after ``since``."""
    hits = []
    for i, task in enumerate(tasks):
        if task["kind"] == "switch" and "chords" in task:
            key = drill_key(task["chords"])
            for s in switch_sessions:
                if (s["drill_key"] == key and s["recorded_at"] >= since
                        and s["duration_seconds"] >= 25
                        and s["switches"] * 60.0 / s["duration_seconds"] >= task["target"]):
                    hits.append(i)
                    break
        elif task["kind"] == "arcade" and "pattern" in task:
            for s in arcade_sessions:
                if (s["pattern_id"] == task["pattern"] and s["recorded_at"] >= since
                        and s["bpm"] >= task["bpm"] - 3
                        and s["hits"] / s["notes"] >= task.get("accuracy", 80) / 100):
                    hits.append(i)
                    break
        elif task["kind"] == "drop" and "chart" in task:
            for s in drop_sessions:
                if (s["chart_id"] == task["chart"] and s["recorded_at"] >= since
                        and s["bpm"] >= task["bpm"] - 3
                        and s["hits"] / s["notes"] >= task.get("accuracy", 75) / 100):
                    hits.append(i)
                    break
    return hits


# --------------------------------------------------------------------------- #
# Memory model → review suggestion
# --------------------------------------------------------------------------- #
def memory_states(models: dict, now: str) -> list[dict]:
    return memory.item_states(models["events"], models["theta"], now)


def coach_pick(models: dict, now: str, exclude: set[str] = frozenset()) -> dict | None:
    """A review task for the weakest remembered item, or None if nothing is fading."""
    for state in memory_states(models, now):
        if state["recall"] >= REVIEW_THRESHOLD:
            return None
        item = state["item"]
        if item in exclude:
            continue
        kind, _, value = item.partition(":")
        if kind == "chord":
            task = cur.review([value])
        elif kind == "change":
            chords = value.split("-")
            task = cur.switch(*chords, 12, 60) if len(chords) == 2 else cur.loop(chords, 10, 60)
            task = personalize_task(task, models)
        elif kind == "pattern":
            task = personalize_task(cur.arcade(value, 70), models)
        else:
            continue
        task = dict(task)
        task["why"] = (f"Memory model: about {state['recall']:.0%} likely to still be solid — "
                       f"last practised {_ago(state['days_since'])}, half-life "
                       f"~{state['half_life']:.1f} days.")
        task["item"] = item
        return task
    return None


def _ago(days: float) -> str:
    if days < 1:
        return f"{max(1, round(days * 24))} h ago"
    return f"{days:.0f} day{'s' if round(days) != 1 else ''} ago"


# --------------------------------------------------------------------------- #
# Scoring a drill for the memory model
# --------------------------------------------------------------------------- #
def switch_outcome(previous_sessions: list[dict], switches: int, duration: float) -> float:
    """How a drill went relative to what the learning curve expected (0..1).

    Measuring against the learner's own prediction (rather than a fixed bar)
    means a beginner's slow-but-normal session still counts as a good one, and
    an advanced player's off day still registers as a slip.
    """
    if duration <= 0:
        return 0.0
    rate = switches * 60.0 / duration
    model = learning_curve.fit(learning_curve._rates(previous_sessions))
    expected = learning_curve.predict(model, model["n"] + 1)["rate"]
    return max(0.0, min(1.0, rate / (0.85 * expected)))
