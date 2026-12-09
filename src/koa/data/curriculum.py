"""Lesson-plan content: the 30-lesson beginner path and the task builders.

Every lesson is a short daily session (roughly 15-25 minutes) made of tasks.
Each task deep-links into an existing trainer with the right chords, pattern
and tempo already selected, so a plan is a guided route through the app rather
than a separate mini-app.

The order follows a common beginner progression: one-finger chords first
(C, Am, F, G7), steady down-strums before down-ups, the first song at the end
of week one, then G/Em/D/A as finger strength builds. Tempos start slow on
purpose — clean and slow beats fast and buzzy.
"""

from urllib.parse import urlencode

from koa.data.patterns import PATTERNS_BY_ID
from koa.data.songs import SONGS_BY_ID

# Themed "worlds" on the journey map. A plan's days are grouped by world index.
WORLDS = [
    {"name": "Coconut Beach", "subtitle": "First chords", "emoji": "🏝️",
     "deco": ["🌴", "🐚", "🦀", "🌊"], "bg": "linear-gradient(180deg,#F3E6C8,#EAD7B0)"},
    {"name": "Eucalyptus Forest", "subtitle": "Find the rhythm", "emoji": "🌳",
     "deco": ["🌿", "🍄", "🐦", "🌲"], "bg": "linear-gradient(180deg,#DDE8D2,#C9DABD)"},
    {"name": "Rolling Hills", "subtitle": "More chords", "emoji": "⛰️",
     "deco": ["🌼", "🐑", "🌾", "☁️"], "bg": "linear-gradient(180deg,#E4E9EF,#CFD9E3)"},
    {"name": "Starlight Stage", "subtitle": "Real songs", "emoji": "🎤",
     "deco": ["⭐", "✨", "🎶", "🌙"], "bg": "linear-gradient(180deg,#D9D6E8,#C4C0DA)"},
]


# --------------------------------------------------------------------------- #
# Task builders — one place that knows how to link into each trainer.
# --------------------------------------------------------------------------- #
def _url(path: str, **params) -> str:
    params = {k: v for k, v in params.items() if v is not None}
    return f"{path}?{urlencode(params)}" if params else path


def tune() -> dict:
    return {
        "kind": "setup",
        "label": "Tune up (G-C-E-A)",
        "detail": "Use a clip-on or phone tuner. Strings top to bottom while holding "
                  "the uke: G, C, E, A. New strings stretch — expect to retune often.",
        "minutes": 3,
        "link": None,
    }


def learn(chord: str) -> dict:
    return {
        "kind": "learn",
        "chord": chord,
        "label": f"Learn the {chord} chord",
        "detail": "Copy the diagram, press just behind the fret, then pluck each string "
                  "one by one. Fix any buzzing string before moving on. Mark it learned.",
        "minutes": 5,
        "link": "/library",
    }


def switch(a: str, b: str, target: int, bpm: int = 60) -> dict:
    return {
        "kind": "switch",
        "chords": [a, b],
        "target": target,
        "bpm": bpm,
        "label": f"Switch {a} ↔ {b}",
        "detail": f"One-minute drill at {bpm} BPM. Aim for {target} clean switches — "
                  "only count a switch when every string rings.",
        "minutes": 3,
        "link": _url("/switching", a=a, b=b, bpm=bpm),
    }


def loop(chords: list[str], target: int, bpm: int = 60) -> dict:
    name = " – ".join(chords)
    return {
        "kind": "switch",
        "chords": list(chords),
        "target": target,
        "bpm": bpm,
        "label": f"Chord loop {name}",
        "detail": f"Cycle through the loop at {bpm} BPM. Aim for {target} clean changes.",
        "minutes": 3,
        "link": _url("/switching", loop="-".join(chords), bpm=bpm),
    }


def strum(pattern_id: str, chord: str, bpm: int, minutes: int = 3) -> dict:
    name = PATTERNS_BY_ID[pattern_id]["name"]
    return {
        "kind": "strum",
        "pattern": pattern_id,
        "chord": chord,
        "bpm": bpm,
        "label": f"{name} on {chord} at {bpm} BPM",
        "detail": "Keep your strumming hand moving down-up like a pendulum even on "
                  "rests — just miss the strings on the silent strokes.",
        "minutes": minutes,
        "link": _url("/strumming", pattern=pattern_id, chord=chord, bpm=bpm),
    }


def arcade(pattern_id: str, bpm: int, accuracy: int = 80) -> dict:
    name = PATTERNS_BY_ID[pattern_id]["name"]
    return {
        "kind": "arcade",
        "pattern": pattern_id,
        "bpm": bpm,
        "accuracy": accuracy,
        "label": f"Arcade: {name} at {bpm} BPM",
        "detail": f"Play a round and aim for {accuracy}%+ accuracy. Missed it? Lower "
                  "the tempo by 10 and try again.",
        "minutes": 4,
        "link": _url("/arcade", pattern=pattern_id, bpm=bpm),
    }


def song(song_id: str, bpm: int, times: int = 2) -> dict:
    s = SONGS_BY_ID[song_id]
    full = bpm >= s["tempo"]
    return {
        "kind": "song",
        "song": song_id,
        "bpm": bpm,
        "label": f"Play {s['title']} at {bpm} BPM" + (" (full speed)" if full else ""),
        "detail": f"Play along {times}× with the scrolling chords. Keep strumming through "
                  "a fumbled change — the beat matters more than the perfect chord.",
        "minutes": 6,
        "link": _url(f"/song/{song_id}", bpm=bpm),
    }


def drop(song_id: str, bpm: int, accuracy: int = 75, difficulty: str = "normal") -> dict:
    s = SONGS_BY_ID[song_id]
    return {
        "kind": "drop",
        "song": song_id,
        "chart": f"song:{song_id}",
        "pattern": s.get("strumming_pattern_id") or "basic_down",
        "difficulty": difficulty,
        "bpm": bpm,
        "accuracy": accuracy,
        "label": f"Chord Drop: {s['title']} at {bpm} BPM",
        "detail": f"Boss level! Catch the falling leaves — aim for {accuracy}%+. Try "
                  "🎤 mode to play it on your real ukulele.",
        "minutes": 5,
        "link": _url("/drop", song=song_id, bpm=bpm, difficulty=difficulty),
    }


def ear() -> dict:
    return {
        "kind": "ear",
        "label": "Ear trainer: let the app hear your chords",
        "detail": "Play each chord you know and check the app recognises it. A wrong "
                  "guess usually means a muted or buzzing string.",
        "minutes": 4,
        "link": "/listen",
    }


def calibrate() -> dict:
    return {
        "kind": "ear",
        "label": "Teach the app your ukulele",
        "detail": "In the Ear Trainer, run the calibration: three takes of each chord you know. "
                  "The recogniser retrains on your instrument and shows its real accuracy.",
        "minutes": 5,
        "link": "/listen",
    }


def notation(track: str) -> dict:
    return {
        "kind": "notation",
        "label": f"Notation: {track} drill",
        "detail": "One short reading drill. Optional skill, but it pays off later.",
        "minutes": 5,
        "link": f"/notation/{track}",
    }


def compose() -> dict:
    return {
        "kind": "compose",
        "label": "Write your own 4-chord song",
        "detail": "Pick four chords you know, choose a strum, and save it. Then play it.",
        "minutes": 10,
        "link": "/composer",
    }


def review(chords: list[str]) -> dict:
    return {
        "kind": "review",
        "chords": list(chords),
        "label": f"Warm-up: {', '.join(chords)}",
        "detail": "Form each chord from memory, strum it 4 times, then check the "
                  "diagram. Lift and re-place your fingers each time.",
        "minutes": 3,
        "link": "/library",
    }


# --------------------------------------------------------------------------- #
# The 30-lesson core path. world = index into WORLDS.
# --------------------------------------------------------------------------- #
def _lesson(world: int, title: str, tip: str, tasks: list[dict]) -> dict:
    return {"world": world, "title": title, "tip": tip, "tasks": tasks}


LESSONS = [
    # --- World 0: Coconut Beach — first chords --------------------------------
    _lesson(0, "Hello, ukulele",
            "Hold the uke against your chest with your strumming forearm, not your "
            "fretting hand. Your fretting thumb sits behind the neck, relaxed.",
            [tune(), learn("C"), strum("basic_down", "C", 60)]),
    _lesson(0, "A minor",
            "Use fingertips, not finger pads, so you don't mute the string below.",
            [tune(), review(["C"]), learn("Am"), switch("C", "Am", 10, 50),
             strum("basic_down", "Am", 60)]),
    _lesson(0, "F major",
            "F is just Am plus one finger. Put the middle finger down first, then the index.",
            [tune(), review(["C", "Am"]), learn("F"), switch("Am", "F", 12, 50),
             switch("C", "F", 10, 50)]),
    _lesson(0, "Down and up",
            "Upstrums come from the wrist, and only hit the bottom two or three strings. "
            "That's normal and sounds good.",
            [tune(), strum("down_up", "C", 60), arcade("basic_down", 60),
             switch("C", "Am", 14, 55)]),
    _lesson(0, "Three-chord loop",
            "Look for shared fingers: Am → F keeps your middle finger on the G string.",
            [tune(), review(["C", "Am", "F"]), loop(["C", "Am", "F"], 12, 55),
             strum("down_up", "F", 65)]),
    _lesson(0, "G7",
            "G7 makes a small triangle. Practise placing all three fingers at once "
            "rather than one at a time.",
            [tune(), learn("G7"), switch("C", "G7", 10, 50), switch("F", "G7", 10, 50)]),
    _lesson(0, "Your first song 🎉",
            "Slow and steady wins. If a change is late, keep strumming and catch the next one.",
            [tune(), review(["C", "F", "G7"]), song("twinkle", 65),
             drop("twinkle", 60, 70, "easy")]),

    # --- World 1: Eucalyptus Forest — rhythm ----------------------------------
    _lesson(1, "The island strum",
            "Say it out loud: down, down-up, up-down-up. The gap is the groove.",
            [tune(), strum("island", "C", 60, minutes=5), switch("C", "Am", 18, 60)]),
    _lesson(1, "Three-four time",
            "A waltz counts ONE-two-three. Strum the 'one' a little harder.",
            [tune(), strum("waltz", "C", 70), song("amazing_grace", 65)]),
    _lesson(1, "G major",
            "G is the first three-finger chord. It feels awkward for a few days — "
            "that is your fingers learning, not you failing.",
            [tune(), learn("G"), switch("C", "G", 10, 50), strum("basic_down", "G", 60)]),
    _lesson(1, "The four-chord loop",
            "C – G – Am – F (in some order) is behind hundreds of pop songs. This loop "
            "unlocks most of the songbook.",
            [tune(), review(["C", "G", "Am", "F"]), loop(["C", "Am", "F", "G"], 10, 55),
             strum("island", "G", 65)]),
    _lesson(1, "Listen to yourself",
            "Record a short strum on your phone and listen back. Buzzing is easier to "
            "hear from the outside.",
            [tune(), calibrate(), ear(), switch("G", "C", 14, 60), strum("island", "Am", 70)]),
    _lesson(1, "When the Saints",
            "Keep your eyes one chord ahead on the chart, like reading a road sign early.",
            [tune(), song("saints", 75), arcade("island", 60)]),
    _lesson(1, "Forest boss: I'm Yours groove",
            "Island strum + four chords = the classic ukulele sound.",
            [tune(), loop(["C", "Am", "F", "G"], 14, 60), song("im_yours", 60),
             drop("im_yours", 60, 75)]),

    # --- World 2: Rolling Hills — more chords ---------------------------------
    _lesson(2, "Sevenths: A7 and C7",
            "Both are one-finger chords. Use them to give songs a bluesy pull.",
            [tune(), learn("A7"), learn("C7"), switch("C", "C7", 16, 60),
             switch("A7", "C", 12, 55)]),
    _lesson(2, "E minor",
            "Em is a stretch. Angle your wrist so all three fingertips land square "
            "on their strings. Accept a slower switch for now.",
            [tune(), learn("Em"), switch("G", "Em", 8, 50), strum("down_up", "Em", 60)]),
    _lesson(2, "Folk strum",
            "Two upstrums in a row on the folk strum — keep the arm moving through.",
            [tune(), strum("folk", "C", 65), loop(["G", "Em", "C"], 10, 55)]),
    _lesson(2, "Riptide",
            "Riptide is Am – G – C over and over. Nail those two changes and it's yours.",
            [tune(), switch("Am", "G", 12, 60), switch("G", "C", 16, 65),
             song("riptide", 70)]),
    _lesson(2, "D major",
            "D squeezes three fingers onto fret 2. Try index, middle and ring in a row, "
            "or two fingers barring if your fingers are big.",
            [tune(), learn("D"), switch("G", "D", 8, 50), strum("island", "D", 60)]),
    _lesson(2, "Songs on the hill",
            "Oh! Susanna is faster. Practise it at a slow tempo first and only speed "
            "up when it's clean.",
            [tune(), song("this_little_light", 80), song("oh_susanna", 80)]),
    _lesson(2, "Hills boss: Let It Be",
            "Ballad tempo leaves room for clean changes — let each chord ring.",
            [tune(), review(["C", "G", "Am", "F"]), song("let_it_be", 72, times=3),
             drop("let_it_be", 65, 75)]),

    # --- World 3: Starlight Stage — real songs --------------------------------
    _lesson(3, "Perfect",
            "G – Em – C – D: today's toughest change is Em → C. Drill it on its own first.",
            [tune(), switch("Em", "C", 10, 55), loop(["G", "Em", "C"], 12, 60),
             song("perfect", 70)]),
    _lesson(3, "A major",
            "A pairs nicely with D — the middle finger stays near the same spot.",
            [tune(), learn("A"), switch("A", "D", 10, 55), strum("folk", "A", 65)]),
    _lesson(3, "Off-beat reggae",
            "Only upstrums on the 'and'. Mute the strings with your fretting hand "
            "between strums for that chop.",
            [tune(), strum("reggae", "C", 70), arcade("reggae", 65, accuracy=70)]),
    _lesson(3, "Bollywood night",
            "Same four chords as the pop loop — you already know these songs' bones.",
            [tune(), song("pehla_nasha", 75), song("tum_hi_ho", 75)]),
    _lesson(3, "D7 and Kal Ho Naa Ho",
            "D7 is a useful bridge chord. Then Kal Ho Naa Ho brings Em back into a C song.",
            [tune(), learn("D7"), switch("G", "D7", 12, 60), song("kal_ho_naa_ho", 70)]),
    _lesson(3, "Read the rhythm",
            "Knowing what a quarter, eighth and half note look like makes every "
            "songbook easier.",
            [tune(), notation("rhythm"), arcade("down_up", 80)]),
    _lesson(3, "Ilahi",
            "G – D – Em – C. Speed comes from relaxed hands, not from squeezing harder.",
            [tune(), switch("G", "D", 14, 65), song("ilahi", 85)]),
    _lesson(3, "Write your own song",
            "Every song you know uses the same chords you now have. Make one that's yours.",
            [tune(), compose(), loop(["C", "Am", "F", "G"], 18, 70)]),
    _lesson(3, "Grand finale concert 🎤",
            "Play three songs back to back without stopping. Mistakes are part of a "
            "live show — keep going!",
            [tune(), song("im_yours", 76), song("riptide", 90), song("let_it_be", 72),
             drop("riptide", 90, 80, "hard")]),
]
