"""Chord Drop: charts and scoring for the falling-chords game.

A *chart* is everything the browser needs to run one round: every strum as a
falling note (time, down/up lane, chord) plus the chord segments shown as
coloured bands, so the learner can see the next chord change coming.

The browser only reports *when* the player tapped (or, in mic mode, when a
strum was heard). Scoring replays those times through the same tested
``ArcadeEngine`` the Strum Arcade uses, so the browser never decides the score.
"""

import hashlib

from koa.arcade import ArcadeEngine, GOOD_WINDOW, PERFECT_WINDOW
from koa.data.patterns import get_pattern
from koa.metronome import interval_seconds

DIFFICULTIES = {
    # name: (fraction of song tempo, use the song's own pattern?)
    "easy": (0.7, False),
    "normal": (0.85, True),
    "hard": (1.0, True),
}
COUNT_IN_BARS = 2
MAX_NOTES = 600
MIN_BPM, MAX_BPM = 40, 160
MIN_SONG_BEATS = 40


def beats_per_bar(pattern: dict) -> int:
    return len(pattern["slots"]) // 2


def easy_pattern(pattern: dict) -> dict:
    """Downstrums on every beat, in the pattern's time signature."""
    return {"id": f"{pattern['id']}_easy", "name": "Down strums",
            "slots": ["D", "rest"] * beats_per_bar(pattern)}


# --------------------------------------------------------------------------- #
# Sources: what chord is played for how many beats
# --------------------------------------------------------------------------- #
def song_sections(song: dict, beats_in_bar: int, loops: int = 4) -> list[tuple[str, int]]:
    """``(chord, beats)`` runs for a song.

    Chord-chart songs repeat their progression one bar per chord. Lyric songs
    place each chord change proportionally to its word position in the line,
    rounded to a whole beat.
    """
    if song.get("progression"):
        return [(c, beats_in_bar) for _ in range(loops) for c in song["progression"]]
    runs: list[tuple[str, int]] = []
    current = None
    for line in song["lines"]:
        words = max(1, len(line["text"].split()))
        beats = int(line.get("beats", 8))
        changes = sorted(line.get("chords", []), key=lambda c: c["word"])
        marks = []
        for change in changes:
            beat = min(beats - 1, round(change["word"] / words * beats))
            if marks and beat <= marks[-1][0]:
                beat = marks[-1][0] + 1
            if beat < beats:
                marks.append((beat, change["chord"]))
        if not marks or marks[0][0] > 0:
            marks.insert(0, (0, current or (marks[0][1] if marks else "C")))
        for (start, chord), nxt in zip(marks, marks[1:] + [(beats, None)]):
            runs.append((chord, nxt[0] - start))
        current = marks[-1][1]
    return _merge(runs)


def loop_sections(chords: list[str], beats_each: int, loops: int) -> list[tuple[str, int]]:
    return [(c, beats_each) for _ in range(loops) for c in chords]


def _merge(runs: list[tuple[str, int]]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for chord, beats in runs:
        if beats <= 0:
            continue
        if out and out[-1][0] == chord:
            out[-1] = (chord, out[-1][1] + beats)
        else:
            out.append((chord, beats))
    return out


# --------------------------------------------------------------------------- #
# Chart
# --------------------------------------------------------------------------- #
def build_chart(sections: list[tuple[str, int]], pattern: dict, bpm: float, title: str = "",
                chart_id: str = "") -> dict:
    """Notes, chord segments and beat grid for one round.

    Times are seconds from the start of the round; the first ``COUNT_IN_BARS``
    bars are an empty count-in. The strum pattern is laid over the whole
    timeline aligned to bar starts, so a chord change mid-bar keeps the groove.
    """
    bpm = max(MIN_BPM, min(MAX_BPM, float(bpm)))
    beat = interval_seconds(bpm)
    eighth = beat / 2
    per_bar = beats_per_bar(pattern)
    lead_beats = COUNT_IN_BARS * per_bar
    lead = lead_beats * beat

    segments = []
    t_beats = 0
    for chord, beats in sections:
        segments.append({"chord": chord, "start": lead + t_beats * beat,
                         "end": lead + (t_beats + beats) * beat})
        t_beats += beats
    total_beats = t_beats

    notes = []
    slots = pattern["slots"]
    seg_i = 0
    for k in range(total_beats * 2):
        slot = slots[k % len(slots)]
        if slot not in ("D", "U"):
            continue
        t = lead + k * eighth
        while seg_i + 1 < len(segments) and segments[seg_i + 1]["start"] <= t + 1e-9:
            seg_i += 1
        notes.append({"t": round(t, 4), "dir": slot, "chord": segments[seg_i]["chord"]})
        if len(notes) >= MAX_NOTES:
            break
    for i, n in enumerate(notes):
        n["i"] = i
        n["change"] = i == 0 or n["chord"] != notes[i - 1]["chord"]

    return {
        "id": chart_id,
        "title": title,
        "bpm": bpm,
        "beat": beat,
        "beats_per_bar": per_bar,
        "count_in": lead,
        "duration": lead + total_beats * beat,
        "pattern_id": pattern["id"],
        "segments": segments,
        "notes": notes,
        "chords": list(dict.fromkeys(s["chord"] for s in segments)),
        "windows": {"perfect": PERFECT_WINDOW, "good": GOOD_WINDOW},
    }


def song_chart(song: dict, difficulty: str = "normal", bpm: float | None = None) -> dict:
    fraction, own_pattern = DIFFICULTIES[difficulty]
    base = get_pattern(song.get("strumming_pattern_id") or "basic_down") or get_pattern("basic_down")
    pattern = base if own_pattern else easy_pattern(base)
    tempo = bpm if bpm else round(song["tempo"] * fraction)
    sections = song_sections(song, beats_per_bar(base))
    while sum(b for _, b in sections) < MIN_SONG_BEATS:  # short songs play through twice
        sections = sections + sections
    chart = build_chart(sections, pattern, tempo, song["title"], f"song:{song['id']}")
    chart["pattern_id"] = base["id"]  # the tempo model tracks the underlying groove
    return chart


def loop_chart(chords: list[str], pattern_id: str = "basic_down", bpm: float = 70,
               beats_each: int = 4, loops: int = 4) -> dict:
    pattern = get_pattern(pattern_id) or get_pattern("basic_down")
    title = " – ".join(chords)
    return build_chart(loop_sections(chords, beats_each, loops), pattern, bpm, title,
                       f"loop:{'-'.join(chords)}")


def chart_key(chart: dict) -> str:
    """Stable id of the exact note layout, for per-chart best scores."""
    body = f"{chart['id']}|{chart['bpm']}|{len(chart['notes'])}|{chart['pattern_id']}"
    return hashlib.sha1(body.encode()).hexdigest()[:12]


# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #
def score_run(chart: dict, taps: list[dict], mode: str = "tap") -> dict:
    """Replay a round's taps through the arcade engine.

    ``taps``: ``[{"t": seconds, "lane": "D"|"U"|None}]`` with any latency offset
    already applied. Tap mode is lane-specific and penalises stray taps; mic
    mode can't tell down from up and ignores strays (string ring, room noise).
    """
    notes = chart["notes"]
    engine = ArcadeEngine([n["t"] for n in notes], [n["dir"] for n in notes])
    mic = mode == "mic"
    for tap in sorted(taps, key=lambda x: x["t"])[: MAX_NOTES * 4]:
        t = float(tap["t"])
        engine.expire(t)  # notes that passed unplayed are misses *before* this tap (breaks combo)
        engine.tap(t, None if mic else tap.get("lane"), ignore_strays=mic)
    engine.expire(float("inf"))

    changes = [i for i, n in enumerate(notes) if n["change"]]
    changes_hit = sum(engine.notes[i]["grade"] in ("perfect", "good") for i in changes)
    hits = engine.counts["perfect"] + engine.counts["good"]
    return {
        "score": engine.score,
        "max_combo": engine.max_combo,
        "counts": dict(engine.counts),
        "hits": hits,
        "notes": len(notes),
        "accuracy": engine.accuracy(),
        "changes": len(changes),
        "changes_hit": changes_hit,
        "grades": [n["grade"] for n in engine.notes],
    }


def change_pairs(chart: dict, grades: list[str]) -> dict[tuple[str, str], list[bool]]:
    """For each chord change in the chart, whether its first strum landed."""
    out: dict[tuple[str, str], list[bool]] = {}
    notes = chart["notes"]
    for i, n in enumerate(notes):
        if i and n["change"]:
            pair = (notes[i - 1]["chord"], n["chord"])
            out.setdefault(pair, []).append(grades[i] in ("perfect", "good"))
    return out
