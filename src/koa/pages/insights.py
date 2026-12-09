"""UI for the personal models: the Coach's pick and a 'what the app has learned' panel."""

from nicegui import ui

from koa.data.drills import drill_labels
from koa.data.patterns import PATTERNS_BY_ID
from koa.ml import ear_profile, learning_curve, personal, tempo
from koa.pages import art


def coach_pick_card(models: dict) -> None:
    """An optional bonus review chosen by the memory model."""
    if not models["events"]:
        return
    pick = personal.coach_pick(models, personal.now_utc())
    with ui.card().classes("w-full gap-2 p-4 mt-3").style("border:2px dashed rgba(78,110,142,.35)"):
        with ui.row().classes("items-center gap-2"):
            art.icon("brain", 22)
            ui.label("Coach's pick · bonus review").classes("koa-eyebrow")
        if pick is None:
            ui.label("Nothing you've practised is fading yet — your memory model says it's all "
                     "still solid.").classes("text-sm text-gray-500")
            return
        with ui.row().classes("w-full items-center gap-2 no-wrap"):
            with ui.column().classes("gap-0 flex-1"):
                ui.label(pick["label"]).classes("font-semibold")
                ui.label(pick["why"]).classes("text-xs text-gray-500")
            if pick["link"]:
                ui.button("Go", icon="play_arrow",
                          on_click=lambda: ui.navigate.to(pick["link"])).props(
                    "dense unelevated color=primary size=sm"
                )


def _item_name(item: str) -> str:
    kind, _, value = item.partition(":")
    if kind == "chord":
        return f"{value} chord"
    if kind == "change":
        return drill_labels().get(value, value.replace("-", " ↔ "))
    if kind == "pattern":
        pattern = PATTERNS_BY_ID.get(value)
        return pattern["name"] if pattern else value
    return item


def insights_panel(models: dict) -> None:
    """Shows what each model currently believes, in plain language."""
    with ui.expansion("What Ukoala has learned about you", icon="psychology").classes(
        "w-full mt-3 rounded-2xl"
    ).style("background:#FDFBF6"):
        ui.label(
            "These models start from typical-beginner defaults and personalise as you practise. "
            "With only a few sessions, treat the numbers as rough guesses."
        ).classes("text-xs text-gray-400")

        # Tempo model --------------------------------------------------------
        ui.label("Timing accuracy vs tempo").classes("font-bold mt-2")
        patterns = [p for p in models["tempo"] if p != "*"]
        if not patterns:
            ui.label("Play a Strum Arcade round to start this model.").classes("text-sm text-gray-500")
        for pid in patterns:
            model = models["tempo"][pid]
            name = PATTERNS_BY_ID.get(pid, {"name": pid})["name"]
            accs = " · ".join(f"{bpm}: {tempo.predict_accuracy(model, bpm):.0%}" for bpm in (60, 80, 100))
            ui.label(
                f"{name} ({model['n_sessions']} rounds) — sweet spot ≈ "
                f"{tempo.recommend_bpm(model, 0.8)} BPM for 80%. Predicted accuracy at {accs}"
            ).classes("text-sm")

        # Learning curves -----------------------------------------------------
        ui.label("Chord-switch learning curves").classes("font-bold mt-2")
        drills = [k for k in models["curve"] if k != "*" and models["curve"][k]["n"]]
        if not drills:
            ui.label("Do a switching drill to start this model.").classes("text-sm text-gray-500")
        labels = drill_labels()
        for key in drills:
            model = models["curve"][key]
            nxt = learning_curve.predict(model, model["n"] + 1)
            reach = learning_curve.sessions_to_reach(model, 30)
            reach_txt = ("already there" if reach == 0 else
                         f"~{reach} more sessions to 30/min" if reach else "30/min is a way off yet")
            ui.label(
                f"{labels.get(key, key)} ({model['n']} sessions) — next session ≈ {nxt['rate']:.0f}/min "
                f"(likely {nxt['low']:.0f}–{nxt['high']:.0f}); {reach_txt}"
            ).classes("text-sm")

        # Memory model ---------------------------------------------------------
        ui.label("Memory (half-life regression)").classes("font-bold mt-2")
        states = personal.memory_states(models, personal.now_utc())
        if not states:
            ui.label("Practise a few days to start this model.").classes("text-sm text-gray-500")
        for st in states[:8]:
            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                ui.label(_item_name(st["item"])).classes("text-sm w-40")
                ui.linear_progress(value=st["recall"], show_value=False).props(
                    "rounded size=8px" + (" color=negative" if st["recall"] < 0.5 else "")
                ).classes("flex-1")
                ui.label(f"{st['recall']:.0%} · half-life {st['half_life']:.1f}d").classes(
                    "text-xs text-gray-500 w-36"
                )

        # Ear model ------------------------------------------------------------
        ui.label("Chord recogniser").classes("font-bold mt-2")
        rep = ear_profile.report()
        if rep["n"] < ear_profile.MIN_SAMPLES:
            with ui.row().classes("items-center gap-2"):
                ui.label("Still using the synthetic-only model.").classes("text-sm text-gray-500")
                ui.link("Teach it your ukulele →", "/listen").classes("text-sm")
        else:
            ui.label(
                f"Personalised on {rep['n']} of your recordings. Accuracy on your real takes: "
                f"{rep['baseline']:.0%} before → {rep['personal']:.0%} after (cross-validated)."
            ).classes("text-sm")
