from nicegui import ui

from koa import db, gamification, lessons, quests, stars
from koa.ml import adaptive
from koa.pages import fx
from koa.pages.common import page_header, refresh_hud
from koa.pages.mascot import koala_svg

# (title, subtitle, emoji, path, gradient) — muted, cozy beige/blue tones
_TILES = [
    ("Journey", "Daily lesson plans", "🗺️", "/journey", "linear-gradient(135deg,#3E5C78,#4E6E8E)"),
    ("Chord Library", "Learn every chord", "🎸", "/library", "linear-gradient(135deg,#4E6E8E,#6E8CA8)"),
    ("Coach", "What to practise next", "🧭", "/coach", "linear-gradient(135deg,#6E9488,#8FA68C)"),
    ("Switching", "Change chords smoothly", "🔀", "/switching", "linear-gradient(135deg,#5E7C9E,#7E8FB0)"),
    ("Strumming", "Find your rhythm", "🪕", "/strumming", "linear-gradient(135deg,#C79A5B,#D9B36A)"),
    ("Strum Arcade", "Score, combo, win", "🕹️", "/arcade", "linear-gradient(135deg,#B07C7C,#C89A8C)"),
    ("Chord Drop", "Catch the falling chords", "🍃", "/drop", "linear-gradient(135deg,#6E9488,#5E7C9E)"),
    ("Songs", "Play real songs", "🎶", "/songs", "linear-gradient(135deg,#7E9A72,#9AAE84)"),
    ("Ear Trainer", "The app listens", "👂", "/listen", "linear-gradient(135deg,#7C7EA6,#9490B0)"),
    ("Compose", "Write your own", "✍️", "/composer", "linear-gradient(135deg,#C08C6A,#D2A57C)"),
    ("Notation", "Read the dots", "🎼", "/notation", "linear-gradient(135deg,#8E8272,#A2937E)"),
    ("Dashboard", "Your progress", "🏆", "/dashboard", "linear-gradient(135deg,#C9A349,#D9B36A)"),
    ("Koala's Den", "Shop, stars, trophies", "🐨", "/den", "linear-gradient(135deg,#8E7CA8,#A893B8)"),
]


def _greeting(streak: int) -> str:
    if streak >= 7:
        return "You're on fire this week 🔥 Welcome back, superstar!"
    if streak >= 1:
        return f"Lovely to see you again — {streak} day streak and counting ☕"
    return "Grab your uke and get cosy — let's play something today ☕"


def _tile(title: str, subtitle: str, emoji: str, path: str, gradient: str) -> None:
    with ui.element("div").classes("koa-tile w-52").style(f"background:{gradient}").on(
        "click", lambda: ui.navigate.to(path)
    ):
        ui.label(emoji).classes("koa-emoji")
        ui.label(title).classes("text-lg font-bold mt-2")
        ui.label(subtitle).classes("text-sm opacity-90")


def build_home() -> None:
    page_header("/")

    level = gamification.level_info(db.get_total_xp())
    streak = db.get_streak()["current"]
    snapshot = gamification.build_snapshot()
    earned = gamification.earned_badge_ids(snapshot)
    learned = db.get_learned()

    with ui.column().classes("w-full max-w-6xl mx-auto items-center gap-6 p-6"):
        ui.html(koala_svg(170)).classes("koala-bob")
        ui.label("Ukoala").classes("koa-brand text-6xl -mt-2")
        ui.label(_greeting(streak)).classes("text-gray-500 text-lg -mt-1 text-center")

        # HUD -----------------------------------------------------------------
        with ui.card().classes("w-full max-w-3xl gap-3 p-5"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                with ui.column().classes("gap-0"):
                    ui.label(f"Level {level['level']}").classes("text-3xl font-bold")
                    ui.label(f"{level['title']} · {level['total_xp']} XP").classes("text-sm text-gray-500")
                ui.label(f"🔥 {streak}-day streak").classes("text-xl font-semibold")
                ui.label(f"🍃 {db.get_leaves()}").classes("text-xl font-semibold")
                ui.label(f"★ {sum(stars.current_board().values())}").classes("text-xl font-semibold koa-stars")
                ui.label(f"🏅 {len(earned)}/{len(gamification.BADGES)} badges").classes(
                    "text-xl font-semibold"
                )
            ui.linear_progress(
                value=level["into_level"] / level["next_level_xp"], show_value=False
            ).props("rounded size=12px")
            ui.label(
                f"{level['into_level']} / {level['next_level_xp']} XP to level {level['level'] + 1}"
            ).classes("text-xs text-gray-400")

        # Daily quests -------------------------------------------------------
        quest_board()

        # Today's lesson ------------------------------------------------------
        _todays_lesson()

        # Jump back in --------------------------------------------------------
        recs = adaptive.recommend_chords(learned)
        if recs:
            top = recs[0]
            with ui.card().classes("w-full max-w-3xl items-center gap-2 p-4"):
                ui.label("👉 Suggested next").classes("text-sm text-gray-400")
                msg = (
                    f"Learn {top['chord']} — unlocks {top['unlocks']} new song"
                    + ("s" if top["unlocks"] != 1 else "")
                    if top["unlocks"] > 0
                    else f"Learn {top['chord']} next"
                )
                ui.label(msg).classes("text-lg font-semibold")
                with ui.row().classes("gap-2"):
                    ui.button("Learn it", on_click=lambda: ui.navigate.to("/library")).props(
                        "color=primary"
                    )
                    ui.button("Coach", on_click=lambda: ui.navigate.to("/coach")).props("outline")

        # Mode tiles ----------------------------------------------------------
        with ui.row().classes("w-full justify-center gap-4 flex-wrap"):
            for tile in _TILES:
                _tile(*tile)


def _todays_lesson() -> None:
    plan = db.get_active_plan()
    with ui.card().classes("w-full max-w-3xl gap-2 p-5").style(
        "border:2px solid rgba(78,110,142,.35)"
    ):
        if plan is None:
            ui.label("🗺️ Start a lesson plan").classes("text-xl font-bold")
            ui.label(
                "30-day or 45-day beginner journeys, or learn one song in a set number of days."
            ).classes("text-gray-500")
            ui.button("Choose a plan", on_click=lambda: ui.navigate.to("/plans")).props("unelevated")
            return
        done = db.get_done_tasks(plan["id"])
        progress = lessons.plan_progress(plan["days"], done)
        if progress["finished"]:
            ui.label(f"🎓 {plan['title']} — complete!").classes("text-xl font-bold")
            ui.button("Pick a new plan", on_click=lambda: ui.navigate.to("/plans"))
            return
        i = progress["current"]
        day = plan["days"][i]
        ticked = sum(1 for t in range(len(day["tasks"])) if (i, t) in done)
        ui.label(f"🎯 Today's quest · Day {i + 1} of {progress['total']}").classes(
            "text-sm font-bold text-primary uppercase"
        )
        ui.label(day["title"]).classes("text-xl font-bold")
        ui.label(f"{plan['title']} · {ticked}/{len(day['tasks'])} tasks done").classes(
            "text-sm text-gray-500"
        )
        ui.linear_progress(value=progress["fraction"], show_value=False).props(
            "rounded size=10px color=accent"
        )
        ui.button(
            "Continue ▶" if ticked else "Start today's lesson ▶",
            on_click=lambda: ui.navigate.to("/journey"),
        ).props("unelevated size=lg")


@ui.refreshable
def quest_board() -> None:
    """📜 Today's three quests with claim buttons, and the daily chest."""
    status = quests.status()
    with ui.card().classes("w-full max-w-3xl gap-3 p-5"):
        with ui.row().classes("w-full items-baseline justify-between"):
            ui.label("📜 Daily quests").classes("text-xl font-bold")
            ui.label(f"{status['claimed']}/{len(status['quests'])} claimed · new quests every day").classes(
                "text-sm text-gray-500")
        for q in status["quests"]:
            with ui.card().classes("w-full p-3 gap-1 " + ("quest-done" if q["done"] else "")).props("flat bordered"):
                with ui.row().classes("w-full items-center no-wrap gap-3"):
                    ui.label(q["icon"]).classes("text-3xl")
                    with ui.column().classes("gap-0 grow"):
                        ui.label(q["title"]).classes("font-semibold text-lg")
                        ui.label(q["desc"]).classes("text-sm text-gray-500")
                        if not q["done"] and q["progress"] > 0:
                            ui.linear_progress(value=q["progress"], show_value=False).props(
                                "rounded size=6px color=accent").classes("mt-1")
                            ui.label(q["progress_text"]).classes("text-xs text-gray-400")
                    if q["claimed"]:
                        ui.label("✓ Claimed").classes("text-positive font-semibold")
                    elif q["done"]:
                        ui.button(f"Claim +{quests.QUEST_LEAVES} 🍃", on_click=lambda i=q["id"]: _claim(i)).props(
                            "unelevated color=positive")
                    else:
                        ui.button("Go ▶", on_click=lambda link=q["link"]: ui.navigate.to(link)).props("outline")
        if status["chest_ready"]:
            ui.button("🎁 Open today's chest", on_click=_open_chest).props("unelevated size=lg color=accent").classes(
                "self-center chest-pop")
        elif status["chest_opened"]:
            ui.label("🎁 Chest opened — see you tomorrow for new quests!").classes("self-center text-gray-500")
        else:
            ui.label("Claim all three to open a 🎁 treasure chest.").classes("self-center text-sm text-gray-400")


def _claim(quest_id: str) -> None:
    fx.celebrate(quests.claim(quest_id))
    quest_board.refresh()
    refresh_hud()


def _open_chest() -> None:
    reward = quests.open_chest()
    if reward:
        fx.chest_dialog(reward)
    quest_board.refresh()
