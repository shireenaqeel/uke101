import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from urllib.parse import parse_qs, urlparse

import pytest

from koa import lessons
from koa.data import curriculum
from koa.data.chords import CHORDS_BY_ID
from koa.data.patterns import PATTERNS_BY_ID
from koa.data.songs import SONGS, SONGS_BY_ID

# Slider ranges on each trainer page, so a plan never asks for an impossible tempo.
_BPM_RANGE = {"/switching": (40, 160), "/strumming": (40, 160), "/arcade": (40, 140)}


def _check_link(link: str) -> None:
    url = urlparse(link)
    q = {k: v[0] for k, v in parse_qs(url.query).items()}
    if url.path == "/switching":
        chords = q["loop"].split("-") if "loop" in q else [q["a"], q["b"]]
        assert all(c in CHORDS_BY_ID for c in chords), link
    if url.path == "/strumming":
        assert q["pattern"] in PATTERNS_BY_ID and q["chord"] in CHORDS_BY_ID, link
    if url.path == "/arcade":
        assert q["pattern"] in PATTERNS_BY_ID, link
    if url.path == "/drop":
        assert q["song"] in SONGS_BY_ID and q["difficulty"] in ("easy", "normal", "hard"), link
        assert 40 <= int(q["bpm"]) <= 160, link
    if url.path.startswith("/song/"):
        assert url.path.removeprefix("/song/") in SONGS_BY_ID, link
        assert 50 <= int(q["bpm"]) <= 160, link
    if url.path in _BPM_RANGE:
        low, high = _BPM_RANGE[url.path]
        assert low <= int(q["bpm"]) <= high, link


def _all_tasks(days):
    return [t for d in days for t in d["tasks"]]


# --------------------------------------------------------------------------- #
# Curriculum content
# --------------------------------------------------------------------------- #
def test_core_path_is_thirty_lessons_across_all_worlds():
    assert len(curriculum.LESSONS) == 30
    worlds = [lesson["world"] for lesson in curriculum.LESSONS]
    assert worlds == sorted(worlds)  # worlds advance in order, never jump back
    assert set(worlds) == set(range(len(curriculum.WORLDS)))


def test_every_lesson_link_points_at_real_content():
    for task in _all_tasks(lessons.build_course(45)):
        if task["link"]:
            _check_link(task["link"])


def test_chords_are_learned_before_they_are_drilled():
    learned: set[str] = set()
    for lesson in curriculum.LESSONS:
        for task in lesson["tasks"]:
            if task["kind"] == "learn":
                learned.add(task["chord"])
            elif task["kind"] == "switch":
                q = parse_qs(urlparse(task["link"]).query)
                chords = q["loop"][0].split("-") if "loop" in q else [q["a"][0], q["b"][0]]
                assert set(chords) <= learned, (lesson["title"], chords)


def test_songs_are_only_assigned_once_their_chords_are_learned():
    learned: set[str] = set()
    for lesson in curriculum.LESSONS:
        for task in lesson["tasks"]:
            if task["kind"] == "learn":
                learned.add(task["chord"])
            elif task["kind"] in ("song", "drop"):
                song_id = task["song"]
                missing = set(SONGS_BY_ID[song_id]["chords_used"]) - learned
                assert not missing, (lesson["title"], missing)


# --------------------------------------------------------------------------- #
# Course plans
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("total", [30, 45, 60])
def test_course_length_matches_request(total):
    days = lessons.build_course(total)
    assert len(days) == total
    assert sum(d["kind"] == "lesson" for d in days) == 30
    assert days[-1]["kind"] == "lesson"  # the finale is the last day, not a practice day


def test_45_day_plan_puts_a_practice_day_after_every_two_lessons():
    kinds = [d["kind"] for d in lessons.build_course(45)]
    assert kinds[:6] == ["lesson", "lesson", "practice"] * 2
    assert kinds.count("practice") == 15


def test_practice_day_reviews_recent_chords_and_reuses_their_drills():
    first_two = curriculum.LESSONS[:2]
    day = lessons.practice_day(first_two)
    labels = [t["label"] for t in day["tasks"]]
    assert "Warm-up: C, Am" in labels
    assert any(t["kind"] == "switch" for t in day["tasks"])
    assert not any(t["kind"] == "learn" for t in day["tasks"])


def test_course_length_out_of_range_rejected():
    with pytest.raises(ValueError):
        lessons.build_course(29)
    with pytest.raises(ValueError):
        lessons.build_course(61)


def test_course_days_are_independent_copies():
    days = lessons.build_course(30)
    days[0]["tasks"][0]["label"] = "changed"
    assert curriculum.LESSONS[0]["tasks"][0]["label"] != "changed"


# --------------------------------------------------------------------------- #
# Song plans
# --------------------------------------------------------------------------- #
def test_chord_changes_loop_progressions_and_merge_directions():
    song = {"progression": ["Am", "G", "C"], "chords_used": ["Am", "G", "C"]}
    assert set(lessons.chord_changes(song)) == {("Am", "G"), ("C", "G"), ("Am", "C")}


def test_chord_sequence_from_lyric_lines_collapses_repeats():
    song = SONGS_BY_ID["twinkle"]
    seq = lessons.chord_sequence(song)
    assert seq[:4] == ["C", "F", "C", "F"]
    assert all(a != b for a, b in zip(seq, seq[1:]))


def test_ramp_tempos_climb_and_stay_below_target():
    tempos = lessons.ramp_tempos(100, 5)
    assert tempos == sorted(tempos)
    assert tempos[0] == 60 and tempos[-1] < 100
    assert lessons.ramp_tempos(100, 0) == []
    assert lessons.ramp_tempos(70, 3)[0] == 50  # never below the song player's minimum


@pytest.mark.parametrize("total", [1, 2, 3, 7, 14, 30])
def test_song_plan_ends_with_full_speed_performance(total):
    song = SONGS_BY_ID["perfect"]
    days = lessons.build_song_plan(song, total)
    assert len(days) == total
    last = days[-1]["tasks"][-1]
    assert last["kind"] == "song" and f"bpm={song['tempo']}" in last["link"]
    for task in _all_tasks(days):
        if task["link"]:
            _check_link(task["link"])


def test_song_plan_teaches_only_missing_chords():
    song = SONGS_BY_ID["perfect"]  # G, Em, C, D
    days = lessons.build_song_plan(song, 10, learned={"G", "C"})
    taught = [t["chord"] for t in _all_tasks(days) if t["kind"] == "learn"]
    assert taught == ["D", "Em"]  # easier chord first


def test_song_plan_play_along_tempo_rises_day_by_day():
    song = SONGS_BY_ID["riptide"]
    days = lessons.build_song_plan(song, 10)
    bpms = [int(t["link"].split("bpm=")[1]) for t in _all_tasks(days) if t["kind"] == "song"]
    assert bpms == sorted(bpms)
    assert bpms[-1] == song["tempo"]


def test_short_song_plan_packs_prep_without_duplicate_tasks():
    days = lessons.build_song_plan(SONGS_BY_ID["perfect"], 2)
    for day in days:
        labels = [t["label"] for t in day["tasks"]]
        assert len(labels) == len(set(labels))


def test_song_plan_length_out_of_range_rejected():
    with pytest.raises(ValueError):
        lessons.build_song_plan(SONGS_BY_ID["riptide"], 0)


def test_every_song_can_be_planned():
    for song in SONGS:
        rec = lessons.recommended_song_days(song)
        assert 3 <= rec <= lessons.MAX_SONG_DAYS
        assert len(lessons.build_song_plan(song, rec)) == rec


# --------------------------------------------------------------------------- #
# Progress & schedule
# --------------------------------------------------------------------------- #
DAYS = [{"tasks": [{}, {}]}, {"tasks": [{}]}, {"tasks": [{}]}]


def test_progress_unlocks_days_in_order():
    p = lessons.plan_progress(DAYS, set())
    assert p["current"] == 0 and p["completed"] == 0
    p = lessons.plan_progress(DAYS, {(0, 0)})
    assert p["current"] == 0  # half a day isn't a cleared level
    p = lessons.plan_progress(DAYS, {(0, 0), (0, 1)})
    assert p["current"] == 1 and p["completed"] == 1


def test_progress_finished():
    p = lessons.plan_progress(DAYS, {(0, 0), (0, 1), (1, 0), (2, 0)})
    assert p["finished"] and p["current"] is None and p["fraction"] == 1.0


def test_schedule_offset_and_restart():
    assert lessons.schedule_offset("2026-12-01", 3, "2026-12-07") == 3  # behind
    assert lessons.schedule_offset("2026-12-07", 2, "2026-12-07") == -2  # ahead
    assert lessons.schedule_offset("2026-12-01", None, "2026-12-07") == 0
    start = lessons.restart_date(4, "2026-12-07")
    assert lessons.schedule_offset(start, 4, "2026-12-07") == 0
    assert str(lessons.scheduled_date("2026-12-07", 1)) == "2026-12-08"
