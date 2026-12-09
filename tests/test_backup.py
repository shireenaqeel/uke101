import importlib
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from nicegui.testing.user_simulation import user_simulation  # noqa: E402

MAIN = str(Path(__file__).parent / "ui_app.py")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("KOA_DB_PATH", str(tmp_path / "koa.db"))
    from koa import db as db_module

    importlib.reload(db_module)
    db_module.init_db()
    return db_module


def _practise(db):
    db.mark_learned("C")
    db.mark_learned("Am")
    db.add_xp("test", 120)
    db.add_leaves("test", 30)
    db.add_item("hat_beanie")
    db.set_state("outfit", {"hat": "hat_beanie"})


def test_backup_round_trip_restores_everything(db):
    _practise(db)
    data = db.export_backup("2026-12-09 10:00")
    assert data.startswith(b"SQLite format 3")

    # Progress changes (or is lost) after the backup...
    db.unmark_learned("C")
    db.add_xp("later", 999)
    assert db.get_learned() == {"Am"}

    db.restore_backup(data, "20261209-110000")
    assert db.get_learned() == {"C", "Am"}
    assert db.get_total_xp() == 120
    assert db.get_leaves() == 30
    assert db.get_items() == {"hat_beanie"}
    assert db.get_state("outfit") == {"hat": "hat_beanie"}
    assert db.get_state("backup_made_at") is None  # the stamp lives only in the file


def test_restore_keeps_a_safety_copy_of_current_progress(db):
    data = db.export_backup("2026-12-09 10:00")  # empty progress
    _practise(db)
    safety = db.restore_backup(data, "20261209-110000")
    assert db.get_learned() == set()
    assert safety.exists()
    copy = sqlite3.connect(safety)
    assert {r[0] for r in copy.execute("SELECT chord_id FROM learned_chords")} == {"C", "Am"}
    copy.close()


def test_only_the_newest_safety_copies_are_kept(db):
    data = db.export_backup("x")
    for i in range(5):
        db.restore_backup(data, f"20261209-11000{i}")
    copies = sorted(p.name for p in db.db_path().parent.glob("koa.db.before-restore-*"))
    assert copies == [f"koa.db.before-restore-20261209-11000{i}" for i in (2, 3, 4)]


def test_inspect_summarises_without_changing_anything(db):
    _practise(db)
    data = db.export_backup("2026-12-09 10:00")
    db.add_xp("later", 5)
    summary = db.inspect_backup(data)
    assert summary["xp"] == 120 and summary["chords"] == 2 and summary["leaves"] == 30
    assert summary["made_at"] == "2026-12-09 10:00"
    assert db.get_total_xp() == 125


def test_backup_from_an_older_version_gets_new_tables(db, tmp_path):
    old = tmp_path / "old.db"
    conn = sqlite3.connect(old)
    conn.execute("CREATE TABLE learned_chords (chord_id TEXT PRIMARY KEY, learned_at TEXT)")
    conn.execute("CREATE TABLE xp_events (id INTEGER PRIMARY KEY, source TEXT, amount INTEGER, created_at TEXT)")
    conn.execute("INSERT INTO learned_chords VALUES ('G', '2026-01-01')")
    conn.commit()
    conn.close()
    db.restore_backup(old.read_bytes(), "20261209-120000")
    assert db.get_learned() == {"G"}
    assert db.get_leaves() == 0  # leaf_events was recreated
    db.add_item("hat_party")


@pytest.mark.parametrize("data, message", [
    (b"hello, not a database", "isn't a Ukoala backup"),
    (b"", "isn't a Ukoala backup"),
])
def test_rejects_files_that_are_not_backups(db, data, message):
    db.mark_learned("C")
    with pytest.raises(db.BackupError, match=message):
        db.restore_backup(data, "20261209-130000")
    assert db.get_learned() == {"C"}


def test_rejects_other_sqlite_databases(db, tmp_path):
    other = tmp_path / "other.db"
    conn = sqlite3.connect(other)
    conn.execute("CREATE TABLE notes (body TEXT)")
    conn.commit()
    conn.close()
    with pytest.raises(db.BackupError, match="isn't a Ukoala backup"):
        db.inspect_backup(other.read_bytes())


def test_rejects_damaged_backups(db):
    _practise(db)
    data = db.export_backup("x")
    page = 4096
    damaged = bytearray(data)
    damaged[page:page * 3] = b"\xff" * (page * 2)  # scribble over table pages
    for bad in (bytes(damaged), data[: len(data) // 3]):  # ...or a cut-off download
        with pytest.raises(db.BackupError):
            db.restore_backup(bad, "20261209-140000")
    assert db.get_learned() == {"C", "Am"}


def test_backup_filename():
    from koa.pages.backup import backup_filename

    assert backup_filename(datetime(2026, 12, 9, 15, 30)) == "ukoala-progress-2026-12-09.ukoala"


@pytest.mark.anyio
async def test_progress_page_backup_and_restore(db):
    async with user_simulation(main_file=MAIN) as user:
        await user.open("/dashboard")
        await user.should_see("Keep your progress safe")
        await user.should_see("No backup yet.")
        _practise(db)
        user.find(marker="backup-download").click()
        await user.should_see("Last backup:")
        assert db.get_state("last_backup")

        data = db.export_backup("2026-12-09 10:00")
        db.unmark_learned("C")
        from koa.pages import backup

        with user:
            await backup.offer_restore(data)
        await user.should_see("Restore this backup?")
        await user.should_see("120 XP · 2 chords learned")
        user.find(marker="backup-confirm").click()
        assert db.get_learned() == {"C", "Am"}
        assert len(list(db.db_path().parent.glob("koa.db.before-restore-*"))) == 1
