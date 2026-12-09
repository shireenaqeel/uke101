from pathlib import Path

from nicegui import app, ui

from koa import db, shop
from koa.pages.arcade import build_arcade
from koa.pages.coach import build_coach
from koa.pages.composer import build_composer
from koa.pages.drop import build_drop
from koa.pages.dashboard import build_dashboard
from koa.pages.den import build_den
from koa.pages.home import build_home
from koa.pages.journey import build_journey, build_plans
from koa.pages.library import build_library
from koa.pages.listen import build_listen
from koa.pages.notation import build_notation_home, build_notation_practice
from koa.pages.songs import build_song_list, build_song_player
from koa.pages.strumming import build_strumming
from koa.pages.switching import build_switching


app.add_static_files("/static", Path(__file__).resolve().parent / "static")


@ui.page("/")
def index() -> None:
    build_home()


@ui.page("/journey")
def journey() -> None:
    build_journey()


@ui.page("/plans")
def plans() -> None:
    build_plans()


@ui.page("/library")
def library() -> None:
    build_library()


@ui.page("/switching")
def switching(
    a: str | None = None, b: str | None = None, loop: str | None = None, bpm: str | None = None
) -> None:
    build_switching(a, b, loop, bpm)


@ui.page("/coach")
def coach() -> None:
    build_coach()


@ui.page("/strumming")
def strumming(pattern: str | None = None, chord: str | None = None, bpm: str | None = None) -> None:
    build_strumming(pattern, chord, bpm)


@ui.page("/arcade")
def arcade(pattern: str | None = None, bpm: str | None = None) -> None:
    build_arcade(pattern, bpm)


@ui.page("/drop")
def chord_drop(
    song: str | None = None,
    loop: str | None = None,
    difficulty: str | None = None,
    bpm: str | None = None,
    mode: str | None = None,
) -> None:
    build_drop(song, loop, difficulty, bpm, mode)


@ui.page("/den")
def koala_den() -> None:
    build_den()


@ui.page("/songs")
def songs() -> None:
    build_song_list()


@ui.page("/song/{song_id}")
def song_player(song_id: str, bpm: str | None = None) -> None:
    build_song_player(song_id, bpm)


@ui.page("/composer")
def composer() -> None:
    build_composer()


@ui.page("/notation")
def notation() -> None:
    build_notation_home()


@ui.page("/notation/{track}")
def notation_practice(track: str) -> None:
    build_notation_practice(track)


@ui.page("/listen")
def listen() -> None:
    build_listen()


@ui.page("/dashboard")
def dashboard() -> None:
    build_dashboard()


def main() -> None:
    db.init_db()
    shop.back_pay()
    # Train the chord recogniser up front (including the learner's calibration
    # recordings, if any) so the first mic check isn't slow.
    from koa.ml import ear_profile

    ear_profile.apply()
    ui.run(title="Ukoala — Ukulele Learning", reload=False)


if __name__ in {"__main__", "__mp_main__"}:
    main()
