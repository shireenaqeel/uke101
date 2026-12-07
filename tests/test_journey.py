import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import importlib

import pytest

from koa import lessons
from koa.data import curriculum


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("KOA_DB_PATH", str(tmp_path / "test.db"))
    from koa import db as db_module

    importlib.reload(db_module)
    db_module.init_db()
    return db_module


def test_create_plan_round_trips_and_is_active(db):
    days = lessons.build_course(30)
    plan_id = db.create_plan("course", "30-Day", "2026-12-07", curriculum.WORLDS, days)
    plan = db.get_active_plan()
    assert plan["id"] == plan_id
    assert plan["days"] == days
    assert plan["worlds"][0]["name"] == curriculum.WORLDS[0]["name"]


def test_only_one_plan_active(db):
    first = db.create_plan("course", "A", "2026-12-07", [], [])
    second = db.create_plan("course", "B", "2026-12-07", [], [])
    assert db.get_active_plan()["id"] == second
    db.set_active_plan(first)
    assert db.get_active_plan()["id"] == first
    assert [p["active"] for p in db.get_plans()] == [False, True]  # newest first


def test_task_ticks_persist_and_untick(db):
    pid = db.create_plan("course", "A", "2026-12-07", [], [])
    db.set_task_done(pid, 0, 1)
    db.set_task_done(pid, 0, 1)  # idempotent
    db.set_task_done(pid, 2, 0)
    assert db.get_done_tasks(pid) == {(0, 1), (2, 0)}
    db.set_task_done(pid, 0, 1, done=False)
    assert db.get_done_tasks(pid) == {(2, 0)}


def test_delete_plan_removes_progress(db):
    pid = db.create_plan("course", "A", "2026-12-07", [], [])
    db.set_task_done(pid, 0, 0)
    db.delete_plan(pid)
    assert db.get_plan(pid) is None
    assert db.get_done_tasks(pid) == set()
    assert db.get_active_plan() is None


def test_reschedule_updates_start(db):
    pid = db.create_plan("course", "A", "2026-12-01", [], [])
    db.set_plan_start(pid, "2026-12-07")
    assert db.get_plan(pid)["start_date"] == "2026-12-07"


def test_plan_badges_follow_cleared_days(db, monkeypatch):
    from koa import gamification

    importlib.reload(gamification)
    days = [{"tasks": [{}]}, {"tasks": [{}]}]
    pid = db.create_plan("song", "Song", "2026-12-07", [], days)
    db.set_task_done(pid, 0, 0)
    snap = gamification.build_snapshot()
    assert snap["plan_days"] == 1 and snap["plans_finished"] == 0
    assert "first_lesson" in gamification.earned_badge_ids(snap)
    db.set_task_done(pid, 1, 0)
    assert "graduate" in gamification.earned_badge_ids(gamification.build_snapshot())


def test_map_layout_places_every_day_with_a_banner_per_world():
    from koa.pages.journey import MAP_WIDTH, map_layout

    days = lessons.build_course(45)
    layout = map_layout(days)
    assert len(layout["nodes"]) == 45
    assert len(layout["bands"]) == len(curriculum.WORLDS)
    ys = [n["y"] for n in layout["nodes"]]
    assert ys == sorted(ys) and len(set(ys)) == len(ys)
    assert all(30 <= n["x"] <= MAP_WIDTH - 30 for n in layout["nodes"])
    assert layout["height"] > ys[-1]
    # bands stack without gaps
    for a, b in zip(layout["bands"], layout["bands"][1:]):
        assert a["bottom"] >= b["top"]


def test_course_summary_counts():
    from koa.pages.journey import course_summary

    summary = course_summary(lessons.build_course(30))
    assert summary["chords"] == 11
    assert summary["songs"] >= 10
    assert 10 <= summary["avg_minutes"] <= 30


def test_clamp_bpm():
    from koa.pages.common import clamp_bpm

    assert clamp_bpm("72", 40, 160, 80) == 72
    assert clamp_bpm(None, 40, 160, 80) == 80
    assert clamp_bpm("abc", 40, 160, 80) == 80
    assert clamp_bpm("300", 40, 160, 80) == 160
    assert clamp_bpm("5", 50, 160, 80) == 50
