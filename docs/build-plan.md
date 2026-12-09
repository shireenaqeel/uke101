# Build Plan

Each phase is a shippable checkpoint. We confirm a phase works before starting the next one (this project has a history of scope creep — phases are the guardrail).

## Phases

| Phase | Deliverable | Status |
|---|---|---|
| 0 | Repo scaffold: venv, structure, runnable NiceGUI landing page, tests | ✅ done |
| 1 | Chord Library: chord data set, data-driven fretboard renderer, audio pluck synth, browse + "mark learned" | ✅ done |
| 2 | Chord Switching Trainer: metronome engine, 2-chord drills, switch-speed tracking per pair | ✅ done |
| 3 | Strumming Pattern Trainer + Progress Dashboard | ✅ done |
| 4 | Strum Arcade (scored rhythm game) | ✅ done |
| 5 | Song Mode (scrolling lyrics + synced chords) | ✅ done |
| 6 | Song Composer | ✅ done |
| 7 | Notation Reading Track | ✅ done |
| 8 | Gamification (XP, levels, streaks, badges) | ✅ done |
| 9 | Adaptive Difficulty (ML, no audio) | ✅ done |
| 10 | Mic-Based Chord Recognition (ML, audio pipeline) | ✅ done |
| 11 | Journey: 30/45-day lesson plans, song quests, 2D world map | ✅ done |
| 12 | Smart Journey: personal tempo / learning-curve / memory models, personalised ear model, auto-checked tasks | ✅ done |
| 13 | Chord Drop: falling-chords game (tap or real-ukulele mic input), Journey boss levels | ✅ done |
| 14 | Game layer: 🍃 leaves, ★ mastery stars, 📜 daily quests + chest, Koala's Den shop/wardrobe, rank titles, streak freezes | ✅ done |

**MVP = Phases 1–3** (Definition of Done in the project spec, Section 8) — ✅ **complete**. Phases 4–10 make it "the full thing." Phase 11 turns the toolbox into a guided daily course.

## Phase 11 notes — lesson plans

- The curriculum (`src/koa/data/curriculum.py`) is 30 lessons in four worlds. Order: one-finger chords (C, Am, F, G7) and down-strums first, first song at the end of week one, then G/Em/D/A as finger strength builds. Every song is only assigned once its chords have been taught (enforced by a test).
- Longer courses don't add new material; they add practice days that revisit the two latest lessons, spread over the gaps between lessons so the finale stays last.
- Song quests are generated per song: missing chords (easiest first, each paired with a chord you know), the song's own chord changes, its strum, then play-alongs from ~60% tempo up to full speed on the final day. Short quests pack several prep blocks into one day.
- A plan's generated days are stored with it as JSON, so editing the curriculum never shifts lessons under someone mid-plan.
- Days unlock in order (like a game map). A cleared day is sealed, so XP for it is awarded exactly once.

## Phase 13 notes — Chord Drop

- The game runs in the browser (`src/koa/static/chord_drop.js`, plain canvas, no build step) because a falling-notes game needs frame-accurate timing that a server round-trip can't give. Only tap times go back to the server, and `drop.score_run` replays them through the existing `ArcadeEngine`, so scores come from tested Python, not browser code.
- Misses are resolved in time order during the replay (a skipped note breaks the combo). An earlier version resolved them only at the end, and a browser test caught the mismatch with the on-screen score.
- Mic mode detects strums with an attack detector: a ~6 ms block louder than 1.4× the previous ~30 ms. It was tuned on synthetic strums with added noise and found 45–48 of 48 strums with at most one false trigger, except when playing very quietly in a noisy room. Down vs up can't be told apart by ear, so mic mode ignores lanes and doesn't penalise stray sounds.
- After each chord change, ~0.8 s of audio is sent to the server and classified by the personalised recogniser, giving a ✓/✗ per chord.
- Calibration takes the median timing error over 8 clicks and stores it per input mode in the browser.
- Verified end to end in headless Chrome: a scripted tap round, and a mic round fed a synthetic strum recording through Chrome's fake microphone (48/48 strums, 8/8 chords). Not yet tried with a real ukulele and microphone.

## Phase 14 notes — game layer

- **One reward funnel.** Everything still goes through `gamification.award`, which now also works out leaves, newly earned stars, freezes used and newly finished quests. Every page that already awarded XP gets the whole game layer with no extra code.
- **Stars and badges are derived, not stored.** `stars.star_board` computes stars from progress that's already saved. A small `star_awards` table only records what has been celebrated, so each star pays out once.
- **Quests are saved for the day.** They're generated once (seeded by the date) and stored, because finishing the memory-model focus item would otherwise swap it for a new one mid-day. Completion is checked against today's activity (local midnight, converted to the UTC timestamps SQLite stores). XP from quests themselves doesn't count towards the XP quest.
- **The economy.** 1 🍃 per 5 XP, plus 25 for a level-up, 15 per badge, 5 per star, 10 per quest and 20–40 for the chest. A full day of practice earns about 60–90 🍃, so the catalogue (about 1,800 🍃) lasts a few weeks of a plan. Players who started before leaves existed get a one-time back-payment for their XP.
- **Streak freezes** are spent only if they cover *every* missed day; otherwise the streak resets and the freezes are kept.
- **Outfits** are drawn in the mascot SVG, so every koala in the app wears them. The Chord Drop canvas draws the scene and ukulele colour, with the hat as an emoji because the canvas koala is tiny. Dark scenes switch the canvas text colours.
- Verified in headless Chrome: the quest board, claiming a quest, buying and wearing items, the Stars tab, and Chord Drop in the campfire scene. The header chips update live.

## Reuse contracts (decided up front to avoid duplication)

- One `render_fretboard(chord)` function — used by Chord Library, Switching Trainer, and Song Mode.
- One `pluck(frequency)` / chord-synthesis function — used everywhere audio plays.
- Content (chords / patterns / songs) lives in `src/koa/data/` as plain data, never hardcoded inside UI components.
- ML lives in `src/koa/ml/` as plain functions from day one, wired into the UI only when its phase arrives.

## Working agreement

- Build incrementally; after each phase, stop and summarize what was built + tested + what's left.
- Tests written alongside features (core logic, edge cases, one integration check per major feature).
- Ask before scope-expanding beyond the current phase.
- Commits: conventional, one meaningful change each, no AI attribution anywhere.
