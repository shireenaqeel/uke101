"""XP, levels, ranks, streaks, badges — and the 🍃 / ⭐ / 📜 rewards around them.

Sits on top of the progress data the rest of the app already stores. The math
(levels, streak transitions, badge rules) is pure and testable; only
``record_activity`` and ``build_snapshot`` touch the database.
"""

from datetime import date, timedelta

from koa import db

# XP awarded per kind of practice action.
XP = {
    "chord_learned": 10,
    "switch_drill": 15,
    "arcade_game": 20,
    "song": 30,
    "composed_song": 25,
    "notation_session": 15,
    "ear_practice": 10,
    "lesson_task": 5,
    "lesson_day": 40,
    "plan_finished": 200,
    "drop_game": 25,
    "quest": 20,
}

# 🍃 leaves on top of XP (spent in the Koala's Den shop).
LEAVES_PER_XP = 1 / 5
LEVEL_UP_LEAVES = 25
BADGE_LEAVES = 15
STAR_LEAVES = 5

# Rank titles shown next to your level.
RANKS = [
    (1, "Gum-Leaf Sprout"),
    (3, "Bedroom Strummer"),
    (5, "Campfire Hero"),
    (8, "Busker"),
    (12, "Open-Mic Regular"),
    (16, "Festival Act"),
    (20, "Ukulele Legend"),
]


def rank_title(level: int) -> str:
    return [title for at, title in RANKS if level >= at][-1]


def next_rank(level: int) -> tuple[int, str] | None:
    return next(((at, title) for at, title in RANKS if at > level), None)


def leaves_for_xp(xp: int) -> int:
    return max(1, round(xp * LEAVES_PER_XP)) if xp > 0 else 0


def level_info(xp: int) -> dict:
    """Level, XP into the current level, and XP needed to reach the next.

    Level L costs L*100 XP to clear, so levels get progressively longer.
    """
    level = 1
    floor = 0
    while xp >= floor + level * 100:
        floor += level * 100
        level += 1
    return {
        "level": level,
        "title": rank_title(level),
        "into_level": xp - floor,
        "next_level_xp": level * 100,
        "total_xp": xp,
    }


def next_streak(last_date: str | None, today: str, current: int) -> int:
    """New streak-day count given the last active date and today (ISO strings)."""
    if last_date is None or current <= 0:
        return 1
    if last_date == today:
        return current
    if date.fromisoformat(today) - date.fromisoformat(last_date) == timedelta(days=1):
        return current + 1
    return 1  # a gap (or clock going backwards) resets the streak


def advance_streak(last_date: str | None, today: str, current: int, freezes: int) -> tuple[int, int]:
    """Like ``next_streak``, but 🧊 streak freezes can cover missed days.

    Returns (new streak, freezes used). Freezes are only spent if there are
    enough to cover *every* missed day; otherwise the streak resets and the
    freezes are kept for next time.
    """
    if last_date is not None and current > 0:
        missed = (date.fromisoformat(today) - date.fromisoformat(last_date)).days - 1
        if 1 <= missed <= freezes:
            return current + 1, missed
    return next_streak(last_date, today, current), 0


def record_activity(source: str, xp: int | None = None) -> int:
    """Award XP for a practice action and keep the daily streak up to date.

    Returns how many streak freezes were used to keep the streak alive.
    """
    from koa import shop

    amount = XP.get(source, 0) if xp is None else xp
    db.add_xp(source, amount)
    today = date.today().isoformat()
    streak = db.get_streak()
    held = shop.freezes()
    current, used = advance_streak(streak["last_date"], today, streak["current"], held)
    if used:
        shop.set_freezes(held - used)
    db.set_streak(current, today)
    return used


def award(source: str, xp: int | None = None) -> dict:
    """Record an activity and report what just happened, for celebratory UI.

    Returns the XP gained, whether the learner levelled up, their new level, and
    any badges that became newly earned. Call *after* the underlying progress
    (score, completion, etc.) has been written so badge checks see it.
    """
    from koa import quests, stars

    amount = XP.get(source, 0) if xp is None else xp
    before_level = level_info(db.get_total_xp())["level"]

    freezes_used = record_activity(source, xp)

    after_level = level_info(db.get_total_xp())["level"]
    # Badges newly earned = currently-earned minus any already celebrated. This is
    # robust to when the underlying progress was written, and never double-fires.
    new_ids = earned_badge_ids(build_snapshot()) - db.get_awarded_badges()
    if new_ids:
        db.add_awarded_badges(new_ids)
    # Same idea for stars: celebrate (and pay for) each star once.
    board = stars.current_board()
    celebrated = db.get_star_awards()
    fresh = stars.new_stars(board, celebrated)
    if fresh:
        db.set_star_awards(fresh)
    gained_stars = sum(n - celebrated.get(item, 0) for item, n in fresh.items())

    leveled = after_level > before_level
    leaves = 0 if source == "quest" else leaves_for_xp(amount)  # quests pay their own leaves
    leaves += LEVEL_UP_LEAVES * (after_level - before_level) + BADGE_LEAVES * len(new_ids)
    leaves += STAR_LEAVES * gained_stars
    if leaves:
        db.add_leaves(source, leaves)
    return {
        "xp": amount,
        "leaves": leaves,
        "leveled_up": leveled,
        "level": after_level,
        "title": rank_title(after_level),
        "new_rank": leveled and rank_title(after_level) != rank_title(before_level),
        "new_badges": [b for b in BADGES if b["id"] in new_ids],
        "new_stars": [{"item": item, "name": stars.label(item), "stars": n}
                      for item, n in sorted(fresh.items(), key=lambda kv: -kv[1])],
        "freezes_used": freezes_used,
        "quests_done": quests.newly_done(),
    }


# --------------------------------------------------------------------------- #
# Badges
# --------------------------------------------------------------------------- #
BADGES = [
    {"id": "first_chord", "name": "First Steps", "icon": "🎸",
     "desc": "Learn your first chord", "predicate": lambda s: s["learned"] >= 1},
    {"id": "chord_collector", "name": "Chord Collector", "icon": "📚",
     "desc": "Learn 8 chords", "predicate": lambda s: s["learned"] >= 8},
    {"id": "chord_master", "name": "Chord Master", "icon": "👑",
     "desc": "Learn every chord", "predicate": lambda s: s["learned"] >= 12},
    {"id": "quick_switch", "name": "Quick Switch", "icon": "⚡",
     "desc": "20 clean switches in a drill", "predicate": lambda s: s["switch_best"] >= 20},
    {"id": "lightning_hands", "name": "Lightning Hands", "icon": "🔥",
     "desc": "40 clean switches in a drill", "predicate": lambda s: s["switch_best"] >= 40},
    {"id": "arcade_star", "name": "Arcade Star", "icon": "🌟",
     "desc": "Score 1000 in the Strum Arcade", "predicate": lambda s: s["arcade_best"] >= 1000},
    {"id": "first_song", "name": "First Song", "icon": "🎵",
     "desc": "Finish a song end to end", "predicate": lambda s: s["songs"] >= 1},
    {"id": "performer", "name": "Performer", "icon": "🎤",
     "desc": "Finish 5 songs", "predicate": lambda s: s["songs"] >= 5},
    {"id": "songwriter", "name": "Songwriter", "icon": "✍️",
     "desc": "Compose your own song", "predicate": lambda s: s["composed"] >= 1},
    {"id": "note_reader", "name": "Note Reader", "icon": "🎼",
     "desc": "Reach level 1 in a notation track", "predicate": lambda s: s["notation"] >= 1},
    {"id": "on_a_roll", "name": "On a Roll", "icon": "📅",
     "desc": "Practice 3 days in a row", "predicate": lambda s: s["streak"] >= 3},
    {"id": "week_warrior", "name": "Week Warrior", "icon": "🏆",
     "desc": "Practice 7 days in a row", "predicate": lambda s: s["streak"] >= 7},
    {"id": "leaf_catcher", "name": "Leaf Catcher", "icon": "🍃",
     "desc": "90%+ on a song in Chord Drop", "predicate": lambda s: s.get("drop_best", 0) >= 0.9},
    {"id": "real_strummer", "name": "Real Strummer", "icon": "🎤",
     "desc": "80%+ in Chord Drop playing your real ukulele",
     "predicate": lambda s: s.get("drop_mic_best", 0) >= 0.8},
    {"id": "first_lesson", "name": "Day One", "icon": "🗺️",
     "desc": "Finish your first lesson-plan day", "predicate": lambda s: s.get("plan_days", 0) >= 1},
    {"id": "journey_week", "name": "Trailblazer", "icon": "🥾",
     "desc": "Finish 7 lesson-plan days", "predicate": lambda s: s.get("plan_days", 0) >= 7},
    {"id": "graduate", "name": "Graduate", "icon": "🎓",
     "desc": "Finish a whole plan", "predicate": lambda s: s.get("plans_finished", 0) >= 1},
]


def build_snapshot() -> dict:
    """Collect the progress figures the badge rules test against."""
    return {
        "learned": len(db.get_learned()),
        "switch_best": max(db.get_switch_bests().values(), default=0),
        "arcade_best": max(db.get_arcade_bests().values(), default=0),
        "songs": len(db.get_completed_songs()),
        "composed": len(db.get_composed_songs()),
        "notation": max(db.get_notation_progress().values(), default=0),
        "streak": db.get_streak()["current"],
        **_plan_stats(),
        **_drop_stats(),
    }


def _drop_stats() -> dict:
    songs = [s for s in db.get_drop_sessions() if s["chart_id"].startswith("song:")]
    acc = [(s["hits"] / s["notes"], s["mode"]) for s in songs]
    return {
        "drop_best": max((a for a, _ in acc), default=0),
        "drop_mic_best": max((a for a, m in acc if m == "mic"), default=0),
    }


def _plan_stats() -> dict:
    from koa.lessons import plan_progress

    days = finished = 0
    for plan in db.get_plans():
        progress = plan_progress(plan["days"], db.get_done_tasks(plan["id"]))
        days += progress["completed"]
        finished += progress["finished"]
    return {"plan_days": days, "plans_finished": finished}


def earned_badge_ids(snapshot: dict) -> set[str]:
    return {b["id"] for b in BADGES if b["predicate"](snapshot)}
