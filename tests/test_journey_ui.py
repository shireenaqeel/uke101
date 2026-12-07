"""End-to-end checks of the Journey pages with a simulated user (no browser)."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest
from nicegui import ui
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


@pytest.mark.anyio
async def test_choose_plans_from_empty_state(db):
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/journey")
        await user.should_see("Your ukulele journey starts here")

        await user.open("/plans")
        user.find("Start song quest").click()
        await user.should_see("Today's quest")
        song_plan = db.get_active_plan()
        assert song_plan["kind"] == "song"
        assert song_plan["days"][-1]["title"].startswith("Performance day")

        await user.open("/plans")
        user.find("Start 45-day plan").click()
        await user.should_see("Hello, ukulele")
        plans = db.get_plans()
        assert [(p["title"], p["active"]) for p in plans] == [
            ("45-Day Ukulele Journey", True),
            (song_plan["title"], False),
        ]


@pytest.mark.anyio
async def test_ticking_every_task_clears_the_level(db):
    from koa import lessons
    from koa.data import curriculum

    pid = db.create_plan("course", "30-Day Ukulele Journey", "2026-12-07",
                         curriculum.WORLDS, lessons.build_course(30))
    tasks_today = len(db.get_plan(pid)["days"][0]["tasks"])

    async with user_simulation(main_file=MAIN) as user:
        await user.open("/journey")
        await user.should_see("Hello, ukulele")
        for _ in range(tasks_today):
            box = next(b for b in user.find(ui.checkbox).elements if not b.value)
            box.value = True

        assert db.get_done_tasks(pid) == {(0, t) for t in range(tasks_today)}
        await user.should_see("A minor")  # quest moved on to day 2
        assert db.get_total_xp() == 40 + 5 * tasks_today
        assert "first_lesson" in db.get_awarded_badges()

        await user.open("/")
        await user.should_see("Day 2 of 30")
