from nicegui import ui

from koa import db, gamification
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
        with ui.row().classes("items-center gap-2"):
            ui.label(f"⭐ Lv {level['level']}").classes("koa-hud").style(
                "background:#4E6E8E"
            )
            ui.label(f"🔥 {streak}").classes("koa-hud").style(
                "background:#C79A5B"
            )
