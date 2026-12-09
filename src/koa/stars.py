"""⭐ Mastery stars: up to three per song, strum pattern and chord.

Stars turn "I've done this" into "how well have I done this", so there is
always a next step for everything you've already played:

* **Songs** — ★ finish it in Song mode or 70% in Chord Drop · ★★ 85% in Chord
  Drop · ★★★ 90% at the song's full tempo, or 85% playing your real ukulele.
* **Strum patterns** — best accuracy in the Strum Arcade or Chord Drop:
  ★ 60% · ★★ 80% · ★★★ 95%.
* **Chords** — ★ learned · +★ the app heard you play it right on the mic ·
  +★ 30+ clean switches a minute in a drill that uses it.

``star_board`` is pure (it takes the progress data as arguments) so it can be
tested without a database; ``current_board`` reads that data from SQLite.
"""

from koa import db
from koa.data.chords import CHORDS
from koa.data.patterns import STRUMMING_PATTERNS
from koa.data.songs import SONGS, SONGS_BY_ID

MIC_SOURCES = {"ear", "journey-mic", "drop-mic"}
FAST_SWITCHES_PER_MIN = 30


def _acc(row: dict) -> float:
    return row["hits"] / row["notes"] if row.get("notes") and row.get("hits") is not None else 0.0


def _tiers(value: float, cuts: tuple[float, float, float]) -> int:
    return sum(value >= c for c in cuts)


def song_stars(song: dict, completed: bool, drops: list[dict]) -> int:
    rounds = [d for d in drops if d["chart_id"] == "song:" + song["id"]]
    best = max((_acc(d) for d in rounds), default=0.0)
    full_speed = max((_acc(d) for d in rounds if d["bpm"] >= song["tempo"]), default=0.0)
    mic = max((_acc(d) for d in rounds if d["mode"] == "mic"), default=0.0)
    if full_speed >= 0.9 or mic >= 0.85:
        return 3
    if best >= 0.85:
        return 2
    return 1 if completed or best >= 0.7 else 0


def pattern_stars(pattern_id: str, arcade: list[dict], drops: list[dict]) -> int:
    rows = [r for r in list(arcade) + list(drops) if r["pattern_id"] == pattern_id]
    return _tiers(max((_acc(r) for r in rows), default=0.0), (0.6, 0.8, 0.95))


def chord_stars(chord: str, learned: set[str], events: list[dict], switches: list[dict]) -> int:
    if chord not in learned:
        return 0
    heard = any(e["item"] == "chord:" + chord and e["outcome"] >= 0.99 and e["source"] in MIC_SOURCES
                for e in events)
    fast = any(chord in s["drill_key"].split("-") and s["duration_seconds"] > 0
               and s["switches"] * 60 / s["duration_seconds"] >= FAST_SWITCHES_PER_MIN
               for s in switches)
    return 1 + heard + fast


def star_board(learned: set[str], completed: set[str], drops: list[dict], arcade: list[dict],
               switches: list[dict], events: list[dict]) -> dict[str, int]:
    """Stars for every song, pattern and chord, keyed ``song:id`` / ``pattern:id`` / ``chord:id``."""
    board = {}
    for song in SONGS:
        board["song:" + song["id"]] = song_stars(song, song["id"] in completed, drops)
    for pattern in STRUMMING_PATTERNS:
        board["pattern:" + pattern["id"]] = pattern_stars(pattern["id"], arcade, drops)
    for chord in CHORDS:
        board["chord:" + chord["id"]] = chord_stars(chord["id"], learned, events, switches)
    return board


def max_stars() -> int:
    return 3 * (len(SONGS) + len(STRUMMING_PATTERNS) + len(CHORDS))


def current_board() -> dict[str, int]:
    return star_board(db.get_learned(), db.get_completed_songs(), db.get_drop_sessions(),
                      db.get_arcade_sessions(), db.get_switch_sessions(), db.get_events())


def label(item: str) -> str:
    kind, _, value = item.partition(":")
    if kind == "song":
        return SONGS_BY_ID[value]["title"] if value in SONGS_BY_ID else value
    if kind == "pattern":
        return next((p["name"] for p in STRUMMING_PATTERNS if p["id"] == value), value) + " strum"
    return f"{value} chord"


def new_stars(board: dict[str, int], celebrated: dict[str, int]) -> dict[str, int]:
    """Items whose star count went up since we last celebrated them."""
    return {item: n for item, n in board.items() if n > celebrated.get(item, 0)}


def stars_text(n: int) -> str:
    return "★" * n + "☆" * (3 - n)


def next_step(item: str, n: int) -> tuple[str, str]:
    """(how to earn the next star, link) for an item that has ``n`` stars."""
    kind, _, value = item.partition(":")
    if kind == "song":
        hint = ["Finish it in Song mode, or 70% in Chord Drop",
                "85% in Chord Drop",
                "90% at full tempo (Hard), or 85% playing your real uke 🎤"]
        return (hint[n] if n < 3 else "Mastered!"), f"/drop?song={value}"
    if kind == "pattern":
        hint = ["60% in the Strum Arcade or Chord Drop", "80% accuracy", "95% accuracy"]
        return (hint[n] if n < 3 else "Mastered!"), "/arcade"
    hint = ["Learn it in the Chord Library",
            "Play it to the mic so the app hears it, and drill it at 30+ switches a minute",
            "One more: mic check or 30+ switches a minute"]
    return (hint[n] if n < 3 else "Mastered!"), "/library" if n == 0 else "/listen"
