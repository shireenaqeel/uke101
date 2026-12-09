import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import importlib
import shutil
import subprocess

import pytest

from koa import drop
from koa.arcade import ArcadeEngine
from koa.data.patterns import get_pattern
from koa.data.songs import SONGS, SONGS_BY_ID


def _perfect_taps(chart, every=1):
    return [{"t": n["t"], "lane": n["dir"]} for i, n in enumerate(chart["notes"]) if every <= 1 or (i + 1) % every]


# --------------------------------------------------------------------------- #
# Arcade engine extensions used by Chord Drop
# --------------------------------------------------------------------------- #
def test_engine_lanes_only_match_their_own_notes():
    engine = ArcadeEngine([1.0, 1.05], ["D", "U"])
    assert engine.tap(1.04, "D") == "perfect"
    assert engine.notes[0]["grade"] == "perfect" and not engine.notes[1]["hit"]


def test_engine_can_ignore_strays():
    engine = ArcadeEngine([1.0])
    assert engine.tap(5.0, ignore_strays=True) == "stray"
    assert engine.counts["miss"] == 0
    assert engine.tap(5.0) == "miss"


def test_engine_marks_expired_notes_with_a_grade():
    engine = ArcadeEngine([1.0, 2.0])
    engine.expire(10)
    assert [n["grade"] for n in engine.notes] == ["miss", "miss"]


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
def test_progression_song_is_one_bar_per_chord():
    sections = drop.song_sections(SONGS_BY_ID["riptide"], 4, loops=2)
    assert sections == [("Am", 4), ("G", 4), ("C", 4)] * 2


def test_lyric_song_places_changes_inside_lines():
    sections = drop.song_sections(SONGS_BY_ID["twinkle"], 4)
    assert sections[0] == ("C", 4)  # "Twinkle twinkle" on C, change at "little"
    assert sum(b for _, b in sections) == sum(line["beats"] for line in SONGS_BY_ID["twinkle"]["lines"])
    assert all(a[0] != b[0] for a, b in zip(sections, sections[1:]))  # runs are merged


def test_chart_lays_the_pattern_over_the_timeline():
    chart = drop.loop_chart(["C", "Am"], "island", 60, beats_each=4, loops=1)
    island = get_pattern("island")
    strokes_per_bar = sum(s in ("D", "U") for s in island["slots"])
    assert len(chart["notes"]) == 2 * strokes_per_bar
    assert chart["count_in"] == pytest.approx(8.0)  # 2 bars of 4 at 60 BPM
    first_bar = chart["notes"][:strokes_per_bar]
    assert [n["dir"] for n in first_bar] == [s for s in island["slots"] if s != "rest"]
    assert all(n["chord"] == "C" for n in first_bar)
    assert chart["notes"][strokes_per_bar]["chord"] == "Am"
    assert [n["change"] for n in chart["notes"]].count(True) == 2


def test_chart_times_increase_and_stay_inside_the_round():
    chart = drop.song_chart(SONGS_BY_ID["perfect"], "hard")
    times = [n["t"] for n in chart["notes"]]
    assert times == sorted(times)
    assert times[0] >= chart["count_in"] - 1e-3 and times[-1] < chart["duration"]  # times are rounded to 0.1 ms


def test_difficulty_changes_tempo_and_strum():
    song = SONGS_BY_ID["riptide"]
    easy, hard = drop.song_chart(song, "easy"), drop.song_chart(song, "hard")
    assert easy["bpm"] < hard["bpm"] == song["tempo"]
    assert {n["dir"] for n in easy["notes"]} == {"D"}
    assert len(easy["notes"]) < len(hard["notes"])
    assert easy["pattern_id"] == hard["pattern_id"] == "island"  # tempo model key


def test_bpm_is_clamped_and_short_songs_repeat():
    assert drop.loop_chart(["C"], bpm=500)["bpm"] == drop.MAX_BPM
    chart = drop.song_chart(SONGS_BY_ID["amazing_grace"])
    beats = (chart["duration"] - chart["count_in"]) / chart["beat"]
    assert beats >= drop.MIN_SONG_BEATS


@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_every_song_charts(difficulty):
    for song in SONGS:
        chart = drop.song_chart(song, difficulty)
        assert chart["notes"], song["id"]
        assert set(chart["chords"]) <= set(song["chords_used"])
        assert len(chart["notes"]) <= drop.MAX_NOTES


def test_chart_key_is_stable_and_specific():
    a = drop.loop_chart(["C", "Am"], bpm=70)
    assert drop.chart_key(a) == drop.chart_key(drop.loop_chart(["C", "Am"], bpm=70))
    assert drop.chart_key(a) != drop.chart_key(drop.loop_chart(["C", "Am"], bpm=80))


# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #
def test_perfect_round():
    chart = drop.loop_chart(["C", "Am", "F", "G"], "island", 80)
    result = drop.score_run(chart, _perfect_taps(chart))
    assert result["accuracy"] == 1.0 and result["counts"]["perfect"] == result["notes"]
    assert result["changes_hit"] == result["changes"]


def test_a_skipped_note_breaks_the_combo():
    # Regression: misses used to be resolved only at the end, so combos never broke.
    chart = drop.loop_chart(["C", "Am"], "island", 80)
    result = drop.score_run(chart, _perfect_taps(chart, every=10))
    assert result["max_combo"] == 9
    assert result["score"] == result["hits"] * 100  # never reached the x2 multiplier


def test_tap_mode_needs_the_right_lane():
    chart = drop.loop_chart(["C"], "down_up", 80, loops=1)
    wrong = [{"t": n["t"], "lane": "U" if n["dir"] == "D" else "D"} for n in chart["notes"]]
    result = drop.score_run(chart, wrong)
    assert result["hits"] < result["notes"]


def test_mic_mode_ignores_lanes_and_stray_sounds():
    chart = drop.loop_chart(["C"], "down_up", 80, loops=1)
    taps = [{"t": n["t"] + 0.02, "lane": None} for n in chart["notes"]]
    taps += [{"t": chart["count_in"] - 1.0, "lane": None}]  # a stray knock before the music
    result = drop.score_run(chart, taps, mode="mic")
    assert result["accuracy"] == 1.0 and result["max_combo"] == result["notes"]


def test_change_pairs_report_each_chord_change():
    chart = drop.loop_chart(["C", "Am"], "basic_down", 80, loops=2)
    grades = drop.score_run(chart, _perfect_taps(chart))["grades"]
    pairs = drop.change_pairs(chart, grades)
    assert pairs[("C", "Am")] == [True, True] and pairs[("Am", "C")] == [True]


# --------------------------------------------------------------------------- #
# Recording a round
# --------------------------------------------------------------------------- #
@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("KOA_DB_PATH", str(tmp_path / "test.db"))
    from koa import db as db_module

    importlib.reload(db_module)
    db_module.init_db()
    return db_module


def test_record_round_saves_and_feeds_the_models(db):
    from koa.pages.drop import record_round

    chart = drop.song_chart(SONGS_BY_ID["riptide"], "normal")
    out = record_round(chart, _perfect_taps(chart, every=4), "tap", {})
    assert out["award"]["xp"] == 25
    sessions = db.get_drop_sessions()
    assert len(sessions) == 1 and sessions[0]["pattern_id"] == "island"
    best = db.get_drop_best(drop.chart_key(chart), "tap")
    assert best["score"] == out["result"]["score"]
    items = {e["item"] for e in db.get_events()}
    assert items == {"pattern:island"}  # tap mode says nothing about real chord changes


def test_mic_round_logs_chord_changes_and_checks(db):
    from koa.pages.drop import record_round

    chart = drop.loop_chart(["C", "Am"], "basic_down", 80)
    checks = {0: {"chord": "C", "heard": "C", "ok": True}, 1: {"chord": "Am", "heard": "F", "ok": False}}
    record_round(chart, [{"t": n["t"]} for n in chart["notes"]], "mic", checks)
    events = db.get_events()
    assert any(e["item"] == "change:Am-C" for e in events)
    assert {(e["item"], e["outcome"]) for e in events if e["source"] == "drop-mic"} == {
        ("chord:C", 1.0), ("chord:Am", 0.0)}


def test_record_round_drops_malformed_taps(db):
    from koa.pages.drop import record_round

    chart = drop.loop_chart(["C"], bpm=80)
    out = record_round(chart, [{"t": "x"}, None, {"lane": "D"}, {"t": chart["notes"][0]["t"], "lane": "Z"}],
                       "tap", {})
    assert out["result"]["hits"] == 1


def test_drop_badges(db):
    from koa import gamification

    importlib.reload(gamification)
    chart = drop.song_chart(SONGS_BY_ID["riptide"])
    result = drop.score_run(chart, _perfect_taps(chart))
    db.record_drop_score(chart["id"], drop.chart_key(chart), "mic", "island", 87, result)
    earned = gamification.earned_badge_ids(gamification.build_snapshot())
    assert {"leaf_catcher", "real_strummer"} <= earned


# --------------------------------------------------------------------------- #
# Browser-side helpers (run with Node if it's installed)
# --------------------------------------------------------------------------- #
@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_javascript_helpers():
    root = Path(__file__).parent.parent
    proc = subprocess.run(["node", "--test", "tests/js"], cwd=root, capture_output=True, text=True,
                          timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
