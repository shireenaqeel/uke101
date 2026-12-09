"""Simulated-user checks that the personal models show up in the Journey."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest
from nicegui.testing.user_simulation import user_simulation

MAIN = Path(__file__).parent / "ui_app.py"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("KOA_DB_PATH", str(tmp_path / "test.db"))
    from koa import db as db_module

    importlib.reload(db_module)
    db_module.init_db()
    return db_module


def _plan_on_day(db, day_index):
    from koa import lessons
    from koa.data import curriculum

    pid = db.create_plan("course", "30-Day Ukulele Journey", "2026-12-07",
                         curriculum.WORLDS, lessons.build_course(30))
    days = db.get_plan(pid)["days"]
    for d in range(day_index):
        for t in range(len(days[d]["tasks"])):
            db.set_task_done(pid, d, t)
    return pid, days


@pytest.mark.anyio
async def test_drill_results_tick_tasks_automatically(db):
    pid, days = _plan_on_day(db, 3)  # day 4: down-up strum, arcade, C↔Am switch
    tasks = days[3]["tasks"]
    switch_i = next(i for i, t in enumerate(tasks) if t["kind"] == "switch")
    arcade_i = next(i for i, t in enumerate(tasks) if t["kind"] == "arcade")
    db.record_switch_score("Am-C", tasks[switch_i]["target"] + 2, 60.0, bpm=55)
    db.record_arcade_score("basic_down", 3000, 30, bpm=60, hits=30, notes=32)

    async with user_simulation(main_file=MAIN) as user:
        await user.open("/journey")
        await user.should_see("Auto-checked from your results")
    done = db.get_done_tasks(pid)
    assert (3, switch_i) in done and (3, arcade_i) in done


@pytest.mark.anyio
async def test_arcade_history_tunes_todays_tempo(db):
    _plan_on_day(db, 3)
    for bpm, hits in [(60, 14), (70, 12), (50, 18)]:  # struggling with timing
        db.record_arcade_score("basic_down", 500, 4, bpm=bpm, hits=hits, notes=32)
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/journey")
        await user.should_see("Tempo set by your accuracy model")
        await user.should_see("What Ukoala has learned about you")


@pytest.mark.anyio
async def test_coach_pick_appears_for_fading_items(db):
    _plan_on_day(db, 1)
    with db._connect() as conn:
        conn.execute("INSERT INTO practice_events (item, outcome, source, created_at) "
                     "VALUES ('chord:C', 1.0, 'library', '2026-11-20 10:00:00')")
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/journey")
        await user.should_see("Coach's pick")
        await user.should_see("Warm-up: C")


@pytest.mark.anyio
async def test_ear_trainer_shows_calibration(db):
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/listen")
        await user.should_see("Teach Ukoala your ukulele")
        await user.should_see("Start calibration")


@pytest.mark.anyio
async def test_chord_drop_page_renders_with_song_from_link(db):
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/drop?song=riptide&difficulty=easy&bpm=72")
        await user.should_see("Chord Drop")
        await user.should_see("No score on this chart yet")
        await user.open("/song/riptide")
        await user.should_see("Play in Chord Drop")


@pytest.mark.anyio
async def test_koala_den_shop_and_home_quests(db):
    db.add_leaves("test", 100)
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/den")
        await user.should_see("Koala's Den")
        await user.should_see("🍃 100 leaves")
        await user.should_see("🔒 Earn the Chord Master badge")
        user.find(content="40 🍃").click()  # the 40-leaf items (beanie, specs, freeze)
        await user.should_see("is yours!")
        await user.open("/")
        await user.should_see("📜 Daily quests")
        await user.should_see("Claim all three to open a 🎁 treasure chest.")
