from nicegui import ui

from koa import db
from koa.data.chords import CHORDS, get_chord
from koa.fretboard import render_fretboard
from koa.ml import ear_profile
from koa.ml.personal import chord_item
from koa.pages import fx
from koa.pages.common import page_header
from koa.pages.mic import record_chord

_CHORD_IDS = [c["id"] for c in CHORDS]
TAKES_PER_CHORD = 3


def build_listen() -> None:
    page_header("/listen")
    state = {"target": "C"}

    with ui.column().classes("w-full max-w-3xl mx-auto items-center gap-4 p-6"):
        ui.label("Ear Trainer").classes("text-3xl font-bold")
        ui.label(
            "Play a chord on your ukulele and the app listens and tells you what it heard. "
            "Pick a target, hear it, then strum and check."
        ).classes("text-gray-500 text-center max-w-2xl")
        ui.label(
            "Needs microphone access — allow it when prompted (works on localhost)."
        ).classes("text-xs text-gray-400")

        with ui.row().classes("items-center gap-8"):
            with ui.column().classes("items-center gap-2"):
                ui.label("Target chord").classes("text-sm text-gray-400")
                target_select = ui.select(_CHORD_IDS, value="C").props("dense")
                diagram = ui.html(render_fretboard(get_chord("C")))
                ref_audio = ui.audio("/audio/chord/C").props("preload=none").classes("hidden")
                ui.button("Hear it", icon="volume_up", on_click=ref_audio.play).props("flat size=sm")

            with ui.column().classes("items-center gap-2 w-64"):
                record_btn = ui.button(
                    "Record & check", icon="mic", on_click=lambda: record_and_check()
                ).props("size=lg")
                status = ui.label("").classes("text-sm text-gray-500 h-5")
                heard = ui.label("").classes("text-4xl font-bold")
                verdict = ui.label("").classes("text-lg font-semibold h-7")

        calibration_card()

    def on_target(e) -> None:
        state["target"] = e.value
        diagram.set_content(render_fretboard(get_chord(e.value)))
        ref_audio.set_source(f"/audio/chord/{e.value}")
        heard.text = ""
        verdict.text = ""

    target_select.on_value_change(on_target)

    async def record_and_check() -> None:
        record_btn.disable()
        status.text = "Listening… strum the chord now"
        heard.text = ""
        verdict.text = ""
        result = await record_chord()
        record_btn.enable()
        status.text = result.get("error", "")
        if "error" in result:
            return
        pred, conf = result["chord"], result["confidence"]
        target = state["target"]
        db.add_ear_sample(target, result["chroma"], pred, conf, "check")
        db.log_event(chord_item(target), 1.0 if pred == target else 0.0, "ear")
        heard.text = pred
        if pred == target:
            verdict.text = f"Correct! ({conf * 100:0.0f}% sure)"
            verdict.style("color: #16a34a")
            fx.award("ear_practice")
        else:
            verdict.text = f"Sounded like {pred} — aim for {target}"
            verdict.style("color: #dc2626")


def calibration_card() -> None:
    """Record a few labelled takes per chord so the recogniser learns this ukulele."""
    learned = [c for c in _CHORD_IDS if c in db.get_learned()]
    default = learned or ["C", "Am", "F", "G7"]
    state = {"queue": [], "index": 0}

    with ui.card().classes("w-full gap-3 p-5 mt-4"):
        ui.label("🧠 Teach Ukoala your ukulele").classes("text-xl font-bold")
        ui.label(
            "The recogniser was trained on synthetic chords. Play each chord a few times on your "
            "own uke and it retrains on your instrument, room and mic — then reports how accurate "
            "it is on your real recordings (tested on takes it didn't train on). Only a 12-number "
            "summary of each take is stored, never the audio."
        ).classes("text-sm text-gray-500")
        report_box = ui.column().classes("gap-1")
        chord_pick = ui.select(_CHORD_IDS, value=default, multiple=True,
                               label="Chords to record").props("use-chips dense").classes("w-full")
        with ui.row().classes("items-center gap-4"):
            start_btn = ui.button("Start calibration", icon="tune", on_click=lambda: start())
            reset_btn = ui.button("Reset", on_click=lambda: reset()).props("flat color=negative")
        session = ui.column().classes("items-center gap-2 w-full")

    def show_report() -> None:
        report_box.clear()
        rep = ear_profile.report()
        with report_box:
            if rep["n"] < ear_profile.MIN_SAMPLES:
                ui.label(f"{rep['n']} takes recorded so far — the model personalises from "
                         f"{ear_profile.MIN_SAMPLES}.").classes("text-sm")
                return
            ui.label(
                f"On your {rep['n']} recordings ({', '.join(rep['chords'])}): "
                f"synthetic-only model {rep['baseline']:.0%} → personalised {rep['personal']:.0%}"
            ).classes("text-sm font-semibold")
            ui.label("Personalised score is cross-validated: each take is judged by a model "
                     "trained without it.").classes("text-xs text-gray-400")

    def start() -> None:
        chords = chord_pick.value or default
        state["queue"] = [(c, t) for c in chords for t in range(TAKES_PER_CHORD)]
        state["index"] = 0
        render_step()

    def render_step(note: str = "") -> None:
        session.clear()
        with session:
            if state["index"] >= len(state["queue"]):
                ui.label("All takes recorded — retraining…").classes("font-semibold")
                ear_profile.apply()
                show_report()
                ui.notify("Your ear model is personalised 🎉", type="positive")
                return
            chord, take = state["queue"][state["index"]]
            ui.label(f"Play {chord} — take {take + 1} of {TAKES_PER_CHORD}  "
                     f"({state['index'] + 1}/{len(state['queue'])})").classes("text-lg font-bold")
            ui.html(render_fretboard(get_chord(chord)))
            if note:
                ui.label(note).classes("text-sm text-gray-500")
            with ui.row().classes("gap-2"):
                btn = ui.button("Record take", icon="mic")
                ui.button("Discard last", on_click=discard).props("flat").set_visibility(
                    state["index"] > 0
                )

            async def take_it() -> None:
                btn.disable()
                result = await record_chord()
                if "error" in result:
                    btn.enable()
                    render_step(result["error"])
                    return
                db.add_ear_sample(chord, result["chroma"], result["chord"], result["confidence"],
                                  "calibration")
                state["index"] += 1
                render_step(f"Saved. Current model heard {result['chord']} "
                            f"({result['confidence']:.0%}). If a string buzzed, discard and redo.")

            btn.on_click(take_it)

    def discard() -> None:
        if state["index"] > 0:
            db.delete_last_ear_sample("calibration")
            state["index"] -= 1
            render_step("Last take discarded.")

    def reset() -> None:
        db.delete_ear_samples("calibration")
        ear_profile.apply()
        session.clear()
        show_report()
        ui.notify("Calibration cleared — back to the synthetic-only model.")

    show_report()
