import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from koa.data import curriculum as cur
from koa.ml import personal


def _switch(key, switches, at="2026-12-07 10:00:00", duration=60):
    return {"drill_key": key, "switches": switches, "duration_seconds": duration,
            "bpm": 60, "recorded_at": at}


def _arcade(pattern, bpm, hits, notes=32, at="2026-12-07 10:00:00"):
    return {"pattern_id": pattern, "bpm": bpm, "hits": hits, "notes": notes, "recorded_at": at}


def _models(switch=(), arcade=(), events=()):
    return personal.build_models(list(switch), list(arcade), list(events))


def test_untrained_models_leave_tasks_alone():
    models = _models()
    for task in [cur.switch("C", "Am", 10, 50), cur.arcade("island", 70), cur.strum("folk", "C", 65)]:
        assert personal.personalize_task(task, models) == task


def test_switch_target_follows_the_learning_curve():
    models = _models(switch=[_switch("Am-C", 18), _switch("Am-C", 22), _switch("Am-C", 25)])
    task = personal.personalize_task(cur.switch("C", "Am", 10, 50), models)
    assert task["target"] > 20  # well above the plan's beginner default of 10
    assert "learning curve" in task["tuned"]
    assert f"{task['target']} clean switches" in task["detail"]


def test_arcade_tempo_is_tuned_but_stays_near_the_plan():
    weak = [_arcade("island", 70, 14), _arcade("island", 60, 18), _arcade("island", 80, 10)]
    task = personal.personalize_task(cur.arcade("island", 90), _models(arcade=weak))
    assert 70 <= task["bpm"] < 90  # slowed down, within the leeway
    assert "bpm=%d" % task["bpm"] in task["link"]
    assert f"at {task['bpm']} BPM" in task["label"]

    strong = [_arcade("island", 100, 31), _arcade("island", 110, 30), _arcade("island", 90, 32)]
    task = personal.personalize_task(cur.arcade("island", 60), _models(arcade=strong))
    assert task["bpm"] == 80  # sped up, capped at +20


def test_strum_tasks_use_the_pattern_tempo_model():
    rounds = [_arcade("folk", 70, 14), _arcade("folk", 60, 18), _arcade("folk", 80, 10)]
    task = personal.personalize_task(cur.strum("folk", "C", 90), _models(arcade=rounds))
    assert task["bpm"] < 90 and "pattern=folk" in task["link"] and "chord=C" in task["link"]


def test_auto_ticks_match_results_after_the_day_started():
    tasks = [cur.tune(), cur.switch("C", "Am", 12, 50), cur.arcade("island", 70, 80),
             cur.loop(["C", "Am", "F"], 10, 55)]
    switches = [_switch("Am-C", 14, at="2026-12-07 09:00:00"),
                _switch("C-Am-F", 30, at="2026-12-06 09:00:00")]  # before the day started
    arcade = [_arcade("island", 70, 27, at="2026-12-07 09:05:00")]
    assert personal.auto_ticks(tasks, switches, arcade, since="2026-12-07 00:00:00") == [1, 2]


def test_auto_ticks_require_the_target():
    tasks = [cur.switch("C", "Am", 20, 50), cur.arcade("island", 70, 80)]
    switches = [_switch("Am-C", 15)]
    arcade = [_arcade("island", 70, 20), _arcade("island", 50, 32)]  # too inaccurate / too slow
    assert personal.auto_ticks(tasks, switches, arcade, since="2026-12-07 00:00:00") == []


def test_drop_rounds_feed_the_tempo_model_and_tick_boss_tasks():
    drops = [{"chart_id": "song:riptide", "mode": "tap", "pattern_id": "island", "bpm": b,
              "hits": h, "notes": 72, "recorded_at": "2026-12-08 10:00:00"}
             for b, h in [(70, 30), (80, 25), (60, 40)]]
    models = personal.build_models([], [], [], drops)
    assert models["tempo"]["island"]["n_sessions"] == 3
    task = personal.personalize_task(cur.drop("riptide", 90, 75), models)
    assert task["bpm"] < 90 and "/drop?song=riptide" in task["link"] and "tuned" in task

    boss = [cur.tune(), cur.drop("riptide", 70, 75)]
    good = dict(drops[0], bpm=70, hits=60)
    assert personal.auto_ticks(boss, [], [], "2026-12-08 00:00:00", drop_sessions=[good]) == [1]
    assert personal.auto_ticks(boss, [], [], "2026-12-08 00:00:00", drop_sessions=drops) == []


def test_coach_pick_targets_the_most_faded_item():
    events = [
        {"item": "chord:C", "outcome": 1.0, "created_at": "2026-12-01 10:00:00"},
        {"item": "change:Am-C", "outcome": 1.0, "created_at": "2026-12-06 10:00:00"},
    ]
    models = _models(events=events)
    pick = personal.coach_pick(models, "2026-12-07 10:00:00")
    assert pick["item"] == "chord:C" and pick["kind"] == "review"
    assert "Memory model" in pick["why"]
    nxt = personal.coach_pick(models, "2026-12-07 10:00:00", exclude={"chord:C"})
    assert nxt is None or nxt["item"] == "change:Am-C"


def test_coach_pick_is_quiet_when_everything_is_fresh():
    events = [{"item": "chord:C", "outcome": 1.0, "created_at": "2026-12-07 09:00:00"}]
    assert personal.coach_pick(_models(events=events), "2026-12-07 10:00:00") is None


def test_switch_outcome_is_relative_to_expectation():
    history = [_switch("Am-C", n) for n in (20, 24, 27, 29)]
    assert personal.switch_outcome(history, 31, 60) == 1.0  # on track
    assert personal.switch_outcome(history, 12, 60) < 0.6  # a real slip
    assert personal.switch_outcome([], 11, 60) > 0.9  # a normal first session counts as good
    assert personal.switch_outcome([], 0, 0) == 0.0
