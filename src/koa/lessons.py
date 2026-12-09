"""Lesson-plan builder and plan progress logic.

Pure functions only: plans are generated as plain lists of day dicts and
progress is computed from a set of finished ``(day, task)`` pairs, so the whole
module is testable without a database or UI. The generated days are stored
with the plan when it starts, so later content edits never shift the lessons
under someone who is halfway through.
"""

from datetime import date, timedelta

from koa.data import curriculum as cur
from koa.data.chords import CHORDS

CORE_DAYS = len(cur.LESSONS)
MIN_COURSE_DAYS = CORE_DAYS
MAX_COURSE_DAYS = 60
MAX_SONG_DAYS = 30

_CHORD_ORDER = {c["id"]: i for i, c in enumerate(CHORDS)}
_PRACTICE_KINDS = ("switch", "strum", "arcade", "song", "drop")


# --------------------------------------------------------------------------- #
# Course plans (30 / 45 day)
# --------------------------------------------------------------------------- #
def _lesson_day(lesson: dict) -> dict:
    return {
        "kind": "lesson",
        "title": lesson["title"],
        "tip": lesson["tip"],
        "world": lesson["world"],
        "tasks": [dict(t) for t in lesson["tasks"]],
    }


def practice_day(recent: list[dict]) -> dict:
    """A consolidation day that revisits the hands-on tasks of recent lessons.

    Learning a chord and playing it smoothly are different skills — the second
    one needs repetition on a different day, which is what these days are for.
    """
    chords: list[str] = []
    for lesson in recent:
        for task in lesson["tasks"]:
            if task["kind"] == "learn":
                chords.append(task["chord"])
    tasks = [cur.tune()]
    if chords:
        tasks.append(cur.review(chords))
    practice = [t for lesson in recent for t in lesson["tasks"] if t["kind"] in _PRACTICE_KINDS]
    for task in practice[:4]:
        t = dict(task)
        t["detail"] = t["detail"] + " Felt easy last time? Nudge the tempo up by 10."
        tasks.append(t)
    return {
        "kind": "practice",
        "title": "Practice day: " + " + ".join(lesson["title"] for lesson in recent),
        "tip": "Repetition on a new day is how a chord moves from 'thinking' to 'muscle "
               "memory'. Go a little faster only if yesterday felt clean.",
        "world": recent[-1]["world"],
        "tasks": tasks,
    }


def build_course(total_days: int = 30) -> list[dict]:
    """The core lesson path stretched to ``total_days`` with practice days.

    The extra days are spread evenly over the gaps between lessons (so the
    finale stays the last day): a 45-day plan gets a practice day after roughly
    every second lesson. Each one revisits the two most recent lessons.
    """
    if not MIN_COURSE_DAYS <= total_days <= MAX_COURSE_DAYS:
        raise ValueError(f"course length must be {MIN_COURSE_DAYS}-{MAX_COURSE_DAYS} days")
    extras = total_days - CORE_DAYS
    gaps = CORE_DAYS - 1
    days: list[dict] = []
    inserted = 0
    for i, lesson in enumerate(cur.LESSONS):
        days.append(_lesson_day(lesson))
        if i == gaps:
            break
        due = (i + 1) * extras // gaps
        while inserted < due:
            days.append(practice_day(cur.LESSONS[max(0, i - 1): i + 1]))
            inserted += 1
    return days


# --------------------------------------------------------------------------- #
# Song-goal plans ("learn this song in N days")
# --------------------------------------------------------------------------- #
def chord_sequence(song: dict) -> list[str]:
    """The order chords are played in, with immediate repeats collapsed."""
    if song.get("progression"):
        seq = list(song["progression"])
    else:
        seq = [c["chord"] for line in song.get("lines", []) for c in line.get("chords", [])]
    out: list[str] = []
    for chord in seq:
        if not out or out[-1] != chord:
            out.append(chord)
    return out or list(song["chords_used"])


def chord_changes(song: dict) -> list[tuple[str, str]]:
    """Distinct chord changes in the song (A→B and B→A count once), most common first."""
    seq = chord_sequence(song)
    if len(seq) > 1 and song.get("progression"):
        seq = seq + [seq[0]]  # a progression loops back to its start
    counts: dict[tuple[str, str], int] = {}
    for a, b in zip(seq, seq[1:]):
        if a == b:
            continue
        key = tuple(sorted((a, b)))
        counts[key] = counts.get(key, 0) + 1
    return sorted(counts, key=lambda k: -counts[k])


def ramp_tempos(target: int, steps: int) -> list[int]:
    """``steps`` practice tempos rising from ~60% of target, below the target.

    The final full-speed run is a separate day, so the ramp stops short of it.
    """
    if steps <= 0:
        return []
    start = max(50, round(target * 0.6))
    if start >= target:
        return [target] * steps
    return [round(start + (target - start) * k / steps) for k in range(steps)]


def _song_prep_units(song: dict, learned: set[str]) -> list[list[dict]]:
    chords = list(song["chords_used"])
    missing = sorted((c for c in chords if c not in learned), key=lambda c: _CHORD_ORDER.get(c, 99))
    changes = chord_changes(song)
    units: list[list[dict]] = []

    for idx, chord in enumerate(missing):
        unit = [cur.learn(chord)]
        # Pair the new chord with one the learner already has where possible.
        known = learned | set(missing[:idx])
        partners = [a if b == chord else b for a, b in changes if chord in (a, b)]
        partner = next((p for p in partners if p in known), partners[0] if partners else None)
        if partner:
            unit.append(cur.switch(chord, partner, 8, 50))
        units.append(unit)

    switch_unit = [cur.switch(a, b, 14, 60) for a, b in changes[:3]]
    if len(chords) >= 3:
        switch_unit.append(cur.loop(chord_sequence(song)[:4], 10, 60))
    if switch_unit:
        units.append(switch_unit)

    pattern = song.get("strumming_pattern_id") or "basic_down"
    slow = max(50, round(song["tempo"] * 0.6))
    units.append([cur.strum(pattern, chords[0], slow), cur.arcade(pattern, min(slow, 140), 75)])
    return units


def recommended_song_days(song: dict, learned=()) -> int:
    """A comfortable plan length: one day per prep unit, three ramp days, a finale."""
    return min(MAX_SONG_DAYS, len(_song_prep_units(song, set(learned))) + 4)


def build_song_plan(song: dict, total_days: int, learned=()) -> list[dict]:
    """Day-by-day plan ending with the song played at full speed on the last day.

    Prep work (new chords, then the song's own chord changes, then its strum) is
    spread over the early days. Once that's covered, each day adds a play-along
    at a tempo that climbs towards the real one. Short plans pack several prep
    units into one day; long plans get more ramp days.
    """
    if not 1 <= total_days <= MAX_SONG_DAYS:
        raise ValueError(f"song plan length must be 1-{MAX_SONG_DAYS} days")
    learned = set(learned)
    target = song["tempo"]
    units = _song_prep_units(song, learned)
    title = song["title"]
    chords = list(song["chords_used"])

    finale = {
        "kind": "song",
        "title": f"Performance day: {title} 🎤",
        "tip": "Play it three times start to finish. Don't stop for mistakes — that's "
               "the difference between practising and performing.",
        "world": 0,
        "tasks": [cur.tune(), cur.review(chords), cur.drop(song["id"], target, 80, "hard"),
                  cur.song(song["id"], target, times=3)],
    }
    if total_days == 1:
        tasks = [cur.tune()] + [t for unit in units for t in unit]
        tasks.append(cur.song(song["id"], target, times=3))
        finale["tasks"] = _dedupe(tasks)
        return [finale]

    prep_days = total_days - 1
    # Spread the prep units across the available days (several per day if short).
    buckets: list[list[list[dict]]] = [[] for _ in range(min(prep_days, len(units)))]
    for i, unit in enumerate(units):
        buckets[i * len(buckets) // len(units)].append(unit)

    ramp_count = prep_days - len(buckets) + 1  # play-along starts on the last prep day
    tempos = ramp_tempos(target, ramp_count)
    changes = chord_changes(song)

    days: list[dict] = []
    for d in range(prep_days):
        tasks = [cur.tune()]
        if d < len(buckets):
            for unit in buckets[d]:
                tasks.extend(unit)
            focus = "Prep: " + ", ".join(_unit_name(unit) for unit in buckets[d])
        else:
            if changes:
                a, b = changes[(d - len(buckets)) % len(changes)]
                tasks.append(cur.switch(a, b, 16, 70))
            focus = "Build speed"
        ramp_index = d - (len(buckets) - 1)
        if ramp_index >= 0:
            tasks.append(cur.song(song["id"], tempos[ramp_index]))
        days.append({
            "kind": "song",
            "title": f"{title} · {focus}",
            "tip": _song_tip(d, len(buckets)),
            "world": 0,
            "tasks": _dedupe(tasks),
        })
    days.append(finale)
    return days


def _dedupe(tasks: list[dict]) -> list[dict]:
    """Drop repeated tasks in one day (e.g. the same pair from two prep units)."""
    seen: set[str] = set()
    out = []
    for task in tasks:
        if task["label"] not in seen:
            seen.add(task["label"])
            out.append(task)
    return out


def _unit_name(unit: list[dict]) -> str:
    first = unit[0]
    if first["kind"] == "learn":
        return first["chord"]
    if first["kind"] == "switch":
        return "chord changes"
    return "the strum"


def _song_tip(day: int, prep_days: int) -> str:
    if day < prep_days:
        return ("Short daily sessions beat one long one. Stop while it still feels good "
                "and come back tomorrow.")
    return ("Only raise the tempo when the last run felt clean. If a change keeps "
            "breaking, drill just that pair for a minute.")


def song_world(song: dict) -> dict:
    return {
        "name": song["title"],
        "subtitle": f"Song quest · {song['artist']}",
        "emoji": "🎵",
        "deco": ["🎵", "🎶", "⭐", "🌙"],
        "bg": "linear-gradient(180deg,#E8E2D6,#D8CFBF)",
    }


# --------------------------------------------------------------------------- #
# Progress
# --------------------------------------------------------------------------- #
def is_day_done(days: list[dict], done: set[tuple[int, int]], day: int) -> bool:
    return all((day, t) in done for t in range(len(days[day]["tasks"])))


def plan_progress(days: list[dict], done: set[tuple[int, int]]) -> dict:
    """How far through a plan the learner is.

    Days unlock in order: the current day is the first one not finished. This
    keeps the path linear like a game map while letting someone who misses a
    day simply carry on where they left off.
    """
    completed = [i for i in range(len(days)) if is_day_done(days, done, i)]
    current = next((i for i in range(len(days)) if i not in set(completed)), None)
    return {
        "completed": len(completed),
        "total": len(days),
        "current": current,
        "finished": current is None,
        "fraction": len(completed) / len(days) if days else 1.0,
    }


def scheduled_date(start: str, day: int) -> date:
    return date.fromisoformat(start) + timedelta(days=day)


def schedule_offset(start: str, current: int | None, today: str) -> int:
    """Days behind schedule (positive) or ahead of it (negative)."""
    if current is None:
        return 0
    expected = (date.fromisoformat(today) - date.fromisoformat(start)).days
    return expected - current


def restart_date(current: int, today: str) -> str:
    """A start date that puts the current day on ``today`` (to get back on schedule)."""
    return (date.fromisoformat(today) - timedelta(days=current)).isoformat()
