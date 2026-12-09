"""🐨 Koala's Den — your koala, the shop, your star collection and trophies."""

from nicegui import ui

from koa import db, gamification, shop, stars
from koa.pages import fx
from koa.pages.common import page_header, refresh_hud
from koa.pages.mascot import koala_svg

_SCENE_SWATCH = {
    "scene_meadow": "linear-gradient(#E6EDF3,#F3EBDD 65%,#8FA68C)",
    "scene_beach": "linear-gradient(#F7C59F,#F4A988 60%,#5E8FB8)",
    "scene_campfire": "linear-gradient(#2B3350,#46406A 60%,#F2994A)",
    "scene_stars": "radial-gradient(circle at 75% 25%,#F4F1DE 6%,transparent 7%),linear-gradient(#141B33,#3A3F6E)",
}


def shop_ctx() -> dict:
    level = gamification.level_info(db.get_total_xp())["level"]
    return {
        "level": level,
        "badges": gamification.earned_badge_ids(gamification.build_snapshot()),
        "stars": sum(stars.current_board().values()),
        "leaves": db.get_leaves(),
        "owned": shop.owned(),
        "freezes": shop.freezes(),
    }


def build_den() -> None:
    page_header("/den")

    @ui.refreshable
    def den() -> None:
        ctx = shop_ctx()
        outfit = shop.outfit()
        level = gamification.level_info(db.get_total_xp())
        board = stars.current_board()
        with ui.column().classes("w-full max-w-6xl mx-auto gap-6 p-6"):
            with ui.row().classes("w-full items-center gap-8 flex-wrap justify-center"):
                ui.html(koala_svg(210, outfit), sanitize=False).classes("koala-bob")
                with ui.column().classes("gap-1"):
                    ui.label("Koala's Den").classes("text-4xl")
                    ui.label(f"Level {level['level']} · {level['title']}").classes("text-xl font-semibold")
                    ui.linear_progress(value=level["into_level"] / level["next_level_xp"],
                                       show_value=False).props("rounded size=10px").classes("w-72")
                    nxt = gamification.next_rank(level["level"])
                    if nxt:
                        ui.label(f"Next rank at level {nxt[0]}: {nxt[1]}").classes("text-sm text-gray-500")
                    with ui.row().classes("gap-4 mt-2 text-lg font-semibold"):
                        ui.label(f"🍃 {ctx['leaves']} leaves")
                        ui.label(f"★ {sum(board.values())} / {stars.max_stars()} stars")
                        ui.label(f"🧊 {ctx['freezes']} freeze{'s' if ctx['freezes'] != 1 else ''}")
                    ui.label("Earn 🍃 by practising, finishing daily quests, levelling up, "
                             "and collecting badges and stars.").classes("text-sm text-gray-500")

            with ui.tabs().classes("w-full") as tabs:
                t_shop = ui.tab("👕 Wardrobe & shop")
                t_stars = ui.tab("★ Stars")
                t_trophies = ui.tab("🏅 Trophies")
            with ui.tab_panels(tabs, value=state["tab"]).classes("w-full bg-transparent") as panels:
                panels.on_value_change(lambda e: state.update(tab=e.value))
                with ui.tab_panel(t_shop):
                    _shop(ctx, outfit)
                with ui.tab_panel(t_stars):
                    _stars(board)
                with ui.tab_panel(t_trophies):
                    _trophies()

    def buy(item_id: str) -> None:
        ok, msg = shop.buy(item_id, shop_ctx())
        ui.notify(msg, type="positive" if ok else "warning", position="top")
        if ok:
            fx.chime()
            den.refresh()
            refresh_hud()

    def wear(item_id: str) -> None:
        shop.equip(item_id)
        den.refresh()
        refresh_hud()

    def take_off(slot: str) -> None:
        shop.unequip(slot)
        den.refresh()
        refresh_hud()

    def _shop(ctx: dict, outfit: dict) -> None:
        for slot in shop.SLOTS + ["extra"]:
            ui.label(shop.SLOT_NAMES[slot]).classes("text-xl font-semibold mt-2")
            with ui.row().classes("gap-4 flex-wrap"):
                for item in [i for i in shop.CATALOG if i["slot"] == slot]:
                    _item_card(item, ctx, outfit)

    def _item_card(item: dict, ctx: dict, outfit: dict) -> None:
        have = item["id"] in ctx["owned"] and not item.get("consumable")
        worn = outfit.get(item["slot"]) == item["id"]
        locked = not shop.is_unlocked(item, ctx)
        with ui.card().classes("w-44 items-center gap-1 p-3 " + ("opacity-60" if locked else "")).style(
                "border:2px solid #CDA349" if worn else ""):
            if item["slot"] == "scene":
                ui.element("div").classes("w-28 h-20 rounded-lg").style(
                    f"background:{_SCENE_SWATCH[item['id']]}")
            elif item["slot"] in ("hat", "glasses", "uke"):
                preview = dict(outfit, **{item["slot"]: item["id"]})
                ui.html(koala_svg(96, preview), sanitize=False)
            else:
                ui.label(item["icon"]).classes("text-6xl")
            ui.label(item["name"]).classes("font-semibold text-center")
            if item.get("desc"):
                ui.label(item["desc"]).classes("text-xs text-gray-500 text-center")
            if worn:
                ui.label("Wearing ✓").classes("text-sm text-primary")
                if item["slot"] in ("hat", "glasses"):
                    ui.button("Take off", on_click=lambda s=item["slot"]: take_off(s)).props("flat dense")
            elif have:
                ui.button("Wear", on_click=lambda i=item["id"]: wear(i)).props("outline dense")
            else:
                ok, why = shop.can_buy(item, ctx)
                btn = ui.button(f"{item['cost']} 🍃", on_click=lambda i=item["id"]: buy(i)).props(
                    "unelevated dense" + ("" if ok else " disable"))
                if not ok:
                    ui.label(why).classes("text-xs text-gray-500 text-center")
                btn.props(f'data-item="{item["id"]}"')

    def _stars(board: dict) -> None:
        groups = [("Songs", "song:"), ("Strum patterns", "pattern:"), ("Chords", "chord:")]
        for title, prefix in groups:
            items = [(k, v) for k, v in board.items() if k.startswith(prefix)]
            got = sum(v for _, v in items)
            with ui.row().classes("w-full items-baseline justify-between mt-3"):
                ui.label(title).classes("text-xl font-semibold")
                ui.label(f"★ {got} / {3 * len(items)}").classes("text-lg koa-stars")
            with ui.row().classes("gap-3 flex-wrap"):
                for item, n in sorted(items, key=lambda kv: -kv[1]):
                    hint, link = stars.next_step(item, n)
                    with ui.card().classes("w-56 gap-0 p-3 cursor-pointer").on(
                            "click", lambda link=link: ui.navigate.to(link)):
                        ui.label(stars.label(item)).classes("font-semibold")
                        ui.label(stars.stars_text(n)).classes("text-2xl koa-stars")
                        ui.label(("Next: " if n < 3 else "") + hint).classes("text-xs text-gray-500")

    def _trophies() -> None:
        earned = gamification.earned_badge_ids(gamification.build_snapshot())
        ui.label(f"{len(earned)} of {len(gamification.BADGES)} badges · "
                 f"each one is worth {gamification.BADGE_LEAVES} 🍃").classes("text-gray-500")
        with ui.row().classes("gap-4 flex-wrap mt-2"):
            for badge in gamification.BADGES:
                has = badge["id"] in earned
                with ui.card().classes("w-40 items-center gap-0 p-3 " + ("" if has else "opacity-40 grayscale")):
                    ui.label(badge["icon"]).classes("text-4xl")
                    ui.label(badge["name"]).classes("font-semibold text-center")
                    ui.label(badge["desc"]).classes("text-xs text-gray-500 text-center")

    state = {"tab": "👕 Wardrobe & shop"}
    den()
