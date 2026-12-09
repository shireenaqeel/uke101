from nicegui import ui

from koa import db, gamification, quests, shop, stars
from koa.pages.theme import apply_theme

_NAV = [
    ("Home", "/"),
    ("Journey", "/journey"),
    ("Chords", "/library"),
    ("Coach", "/coach"),
    ("Switching", "/switching"),
    ("Strumming", "/strumming"),
    ("Arcade", "/arcade"),
    ("Drop", "/drop"),
    ("Songs", "/songs"),
    ("Ear", "/listen"),
    ("Compose", "/composer"),
    ("Notation", "/notation"),
    ("Dashboard", "/dashboard"),
    ("Den", "/den"),
]


def clamp_bpm(value, low: int, high: int, default: int) -> int:
    """Tempo from a URL parameter, falling back to ``default`` and kept in range."""
    try:
        bpm = int(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, bpm))


def page_header(active_path: str) -> None:
    apply_theme()

    level = gamification.level_info(db.get_total_xp())
    streak = db.get_streak()["current"]

    with ui.row().classes(
        "koa-nav w-full items-center gap-2 px-4 py-2 flex-wrap justify-between"
    ):
        with ui.row().classes("items-center gap-3 flex-wrap"):
            ui.label("🐨 Ukoala").classes("koa-brand text-xl")
            with ui.row().classes("items-center gap-1 flex-wrap"):
                for label, path in _NAV:
                    cls = "koa-navlink" + (" koa-navlink-active" if path == active_path else "")
                    ui.link(label, path).classes(cls)
        @ui.refreshable
        def hud() -> None:
            with ui.row().classes("items-center gap-2"):
                for text, colour, tip, link in hud_items():
                    with ui.link(target=link).classes("koa-hud-link"):
                        ui.label(text).classes("koa-hud").style(f"background:{colour}").tooltip(tip)

        hud()
        ui.context.client.koa_refresh_hud = hud.refresh


def refresh_hud() -> None:
    """Redraw this page's header chips (after XP, leaves or quests change)."""
    refresh = getattr(ui.context.client, "koa_refresh_hud", None)
    if refresh:
        refresh()


def hud_items() -> list[tuple[str, str, str, str]]:
    """(text, colour, tooltip, link) for each chip in the header."""
    level = gamification.level_info(db.get_total_xp())
    streak = db.get_streak()["current"]
    freezes = shop.freezes()
    board = stars.current_board()
    try:
        q = quests.status()
        quest_text = f"📜 {q['claimed']}/{len(q['quests'])}"
    except Exception:  # never let the quest board break a page header
        quest_text = "📜"
    return [
        (f"⭐ Lv {level['level']}", "#4E6E8E", f"{level['title']} · {level['total_xp']} XP", "/den"),
        (f"🔥 {streak}" + (f" 🧊{freezes}" if freezes else ""), "#C79A5B",
         "Day streak" + (f" · {freezes} streak freeze(s) ready" if freezes else ""), "/den"),
        (quest_text, "#6E9488", "Today's quests", "/"),
        (f"🍃 {db.get_leaves()}", "#7E9A72", "Leaves — spend them in the Koala's Den", "/den"),
        (f"★ {sum(board.values())}", "#B08A3E", f"Stars collected (of {stars.max_stars()})", "/den"),
    ]
