"""📜 Daily quests: three small goals a day, plus a treasure chest for all three.

1. **Focus** — picked by the memory model: whatever you're most likely to be
   forgetting (a chord, a chord change or a strum). New learners get "learn a
   chord" instead.
2. **Play** — one game or exercise, rotated day by day so every part of the
   app gets visited.
3. **Stretch** — finish today's Journey day if you have a plan, otherwise
   earn a level-scaled amount of XP.

Quests are generated once per day and stored, so they don't shift while you
practise (finishing the focus item would otherwise swap it for a new one). Completion is checked from what you actually did today; you then
claim each quest for 🍃 and XP. Generation and checking are pure functions.
"""

import random
from datetime import date, datetime, time, timezone

from koa import db
from koa.data.patterns import PATTERNS_BY_ID

QUEST_LEAVES = 10
QUEST_XP = 20
CHEST_LEAVES = (20, 40)
CHEST_FREEZE_CHANCE = 0.15
# XP that comes *from* quests doesn't count towards the "earn XP" quest.
_NOT_PRACTICE = {"quest", "chest"}

PLAY_POOL = [
    {"id": "play_drop", "icon": "🍃", "title": "Catch the leaves",
     "desc": "Score 75%+ on any round of Chord Drop.", "link": "/drop",
     "check": {"type": "drop", "accuracy": 0.75}},
    {"id": "play_arcade", "icon": "🕹️", "title": "Arcade groove",
     "desc": "Hit 80%+ of the notes in a Strum Arcade round.", "link": "/arcade",
     "check": {"type": "arcade", "accuracy": 0.8}},
    {"id": "play_switch", "icon": "🔀", "title": "Quick hands",
     "desc": "Do one chord-switching drill.", "link": "/switching",
     "check": {"type": "switch"}},
    {"id": "play_ear", "icon": "👂", "title": "Ear check",
     "desc": "Play a chord to the Ear Trainer and let it listen.", "link": "/listen",
     "check": {"type": "xp_source", "source": "ear_practice"}},
    {"id": "play_song", "icon": "🎶", "title": "Sing-along",
     "desc": "Play a song all the way through in Song mode.", "link": "/songs",
     "check": {"type": "xp_source", "source": "song"}},
    {"id": "play_notation", "icon": "🎼", "title": "Read the dots",
     "desc": "Finish a notation-reading session.", "link": "/notation",
     "check": {"type": "xp_source", "source": "notation_session"}},
]


# --------------------------------------------------------------------------- #
# Pure: generating and checking
# --------------------------------------------------------------------------- #
def focus_quest(coach: dict | None, learned: int, total_chords: int) -> dict:
    """The memory-model quest, from ``personal.coach_pick`` (or a fallback)."""
    if coach and coach.get("item"):
        item = coach["item"]
        kind, _, value = item.partition(":")
        if kind == "chord":
            title = f"Refresh your {value} chord"
        elif kind == "change":
            title = "Drill " + " ↔ ".join(value.split("-"))
        else:
            title = f"Groove on the {PATTERNS_BY_ID.get(value, {}).get('name', value)} strum"
        return {"id": "focus", "icon": "🧠", "title": title,
                "desc": coach.get("why", "Your memory model says this is fading."),
                "link": coach.get("link", "/coach"), "check": {"type": "event", "item": item}}
    if learned < total_chords:
        return {"id": "focus", "icon": "🎸", "title": "Learn a new chord",
                "desc": "Mark one more chord as learned in the Chord Library.", "link": "/library",
                "check": {"type": "xp_source", "source": "chord_learned"}}
    return dict(PLAY_POOL[4], id="focus")


def generate(day: str, level: int, coach: dict | None, learned: int, total_chords: int,
             journey_day: int | None) -> list[dict]:
    """Today's three quests. Same inputs → same quests (seeded by the date)."""
    rng = random.Random("quests:" + day)
    focus = focus_quest(coach, learned, total_chords)
    pool = [q for q in PLAY_POOL if q["check"] != focus["check"]]
    if learned < 2:  # games need a couple of chords first
        pool = [q for q in pool if q["id"] in ("play_ear", "play_switch")] or pool
    play = dict(rng.choice(pool), id="play")
    if journey_day is not None:
        stretch = {"id": "stretch", "icon": "🗺️", "title": f"Finish Day {journey_day} of your Journey",
                   "desc": "Tick off every task in today's lesson.", "link": "/journey",
                   "check": {"type": "xp_source", "source": "lesson_day"}}
    else:
        target = min(200, 50 + 10 * level)
        stretch = {"id": "stretch", "icon": "⚡", "title": f"Earn {target} XP today",
                   "desc": "Any practice counts (quest rewards don't).", "link": "/",
                   "check": {"type": "xp_total", "amount": target}}
    return [focus, play, stretch]


def check(quest: dict, activity: dict) -> tuple[bool, float, str]:
    """(done, progress 0..1, short progress text) for one quest."""
    c = quest["check"]
    kind = c["type"]
    if kind == "event":
        done = any(e["item"] == c["item"] for e in activity["events"])
    elif kind == "xp_source":
        done = any(x["source"] == c["source"] for x in activity["xp"])
    elif kind in ("drop", "arcade"):
        rows = activity[kind]
        best = max((r["hits"] / r["notes"] for r in rows if r.get("notes") and r.get("hits") is not None),
                   default=0.0)
        done = best >= c["accuracy"]
        if rows and not done:
            return False, best / c["accuracy"], f"best today {best:.0%}"
    elif kind == "switch":
        done = bool(activity["switch"])
    elif kind == "xp_total":
        got = sum(x["amount"] for x in activity["xp"] if x["source"] not in _NOT_PRACTICE)
        return got >= c["amount"], min(1.0, got / c["amount"]), f"{min(got, c['amount'])}/{c['amount']} XP"
    else:
        done = False
    return done, 1.0 if done else 0.0, ""


def chest_reward(day: str, freezes: int, max_freezes: int) -> dict:
    rng = random.Random("chest:" + day)
    return {"leaves": rng.randint(*CHEST_LEAVES),
            "freeze": freezes < max_freezes and rng.random() < CHEST_FREEZE_CHANCE}


# --------------------------------------------------------------------------- #
# Database-backed
# --------------------------------------------------------------------------- #
def today() -> str:
    return date.today().isoformat()


def since_utc(day: str) -> str:
    """Local midnight of ``day`` as the UTC timestamp format SQLite stores."""
    local_midnight = datetime.combine(date.fromisoformat(day), time()).astimezone()
    return local_midnight.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def activity(day: str) -> dict:
    since = since_utc(day)
    return {
        "xp": db.get_xp_events_since(since),
        "events": [e for e in db.get_events() if e["created_at"] >= since],
        "drop": [d for d in db.get_drop_sessions() if d["recorded_at"] >= since],
        "arcade": [a for a in db.get_arcade_sessions() if a["recorded_at"] >= since],
        "switch": [s for s in db.get_switch_sessions() if s["recorded_at"] >= since],
    }


def _journey_day() -> int | None:
    from koa import lessons

    plan = db.get_active_plan()
    if plan is None:
        return None
    progress = lessons.plan_progress(plan["days"], db.get_done_tasks(plan["id"]))
    return None if progress["finished"] else progress["current"] + 1


def todays_quests(day: str | None = None) -> list[dict]:
    day = day or today()
    saved = db.get_daily_quests(day)
    if saved is not None:
        return saved
    from koa import gamification
    from koa.data.chords import CHORDS
    from koa.ml import personal

    try:
        coach = personal.coach_pick(personal.load_models(), personal.now_utc())
    except Exception:  # a model hiccup must never block the quest board
        coach = None
    quests = generate(day, gamification.level_info(db.get_total_xp())["level"], coach,
                      len(db.get_learned()), len(CHORDS), _journey_day())
    db.save_daily_quests(day, quests)
    return db.get_daily_quests(day)  # whoever saved first wins


def status(day: str | None = None) -> dict:
    day = day or today()
    quests = todays_quests(day)
    act = activity(day)
    claims = db.get_quest_claims(day)
    rows = []
    for q in quests:
        done, frac, text = check(q, act)
        rows.append(dict(q, done=done, progress=frac, progress_text=text, claimed=q["id"] in claims))
    all_claimed = all(r["claimed"] for r in rows)
    return {"day": day, "quests": rows, "done": sum(r["done"] for r in rows),
            "claimed": sum(r["claimed"] for r in rows),
            "chest_ready": all_claimed and "chest" not in claims, "chest_opened": "chest" in claims}


def claim(quest_id: str, day: str | None = None) -> dict | None:
    """Pay out a finished quest once. Returns the award result, or None."""
    from koa import gamification

    day = day or today()
    row = next((q for q in status(day)["quests"] if q["id"] == quest_id), None)
    if row is None or not row["done"] or not db.claim_quest(day, quest_id):
        return None
    db.add_leaves("quest", QUEST_LEAVES)
    result = gamification.award("quest", QUEST_XP)
    result["leaves"] = result.get("leaves", 0) + QUEST_LEAVES
    return result


def open_chest(day: str | None = None) -> dict | None:
    from koa import shop

    day = day or today()
    if not status(day)["chest_ready"] or not db.claim_quest(day, "chest"):
        return None
    reward = chest_reward(day, shop.freezes(), shop.MAX_FREEZES)
    db.add_leaves("chest", reward["leaves"])
    if reward["freeze"]:
        shop.set_freezes(shop.freezes() + 1)
    return reward


def newly_done(day: str | None = None) -> list[dict]:
    """Finished-but-unclaimed quests we haven't announced yet (marks them announced)."""
    day = day or today()
    if db.get_daily_quests(day) is None:
        return []
    key = "quest_told:" + day
    told = set(db.get_state(key, []))
    fresh = [q for q in status(day)["quests"] if q["done"] and not q["claimed"] and q["id"] not in told]
    if fresh:
        db.set_state(key, sorted(told | {q["id"] for q in fresh}))
    return fresh
