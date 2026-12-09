"""Koala's Den shop: 🍃 leaves (the currency), the wardrobe and streak freezes.

Leaves are earned by practising (see ``gamification.award``) and spent here on
things for your koala: hats, glasses, ukulele colours and Chord Drop scenes.
Some items also need an achievement before they can be bought, so the shop
doubles as a list of long-term goals. All rules are plain functions over a
small ``ctx`` dict, so they can be tested without a database.
"""

from koa import db

SLOTS = ["hat", "glasses", "uke", "scene"]
SLOT_NAMES = {"hat": "Hats", "glasses": "Glasses", "uke": "Ukulele colour", "scene": "Chord Drop scene",
              "extra": "Extras"}

# Things everyone starts with (equipped by default).
DEFAULTS = {"uke": "uke_honey", "scene": "scene_meadow"}

MAX_FREEZES = 2

# unlock: None, or (kind, value, text) where kind is level | badge | stars.
CATALOG = [
    {"id": "hat_beanie", "slot": "hat", "name": "Cosy beanie", "icon": "🧶", "cost": 40},
    {"id": "hat_party", "slot": "hat", "name": "Party hat", "icon": "🥳", "cost": 50},
    {"id": "hat_flowers", "slot": "hat", "name": "Flower crown", "icon": "🌸", "cost": 60},
    {"id": "hat_straw", "slot": "hat", "name": "Beach straw hat", "icon": "👒", "cost": 80},
    {"id": "hat_headphones", "slot": "hat", "name": "Studio headphones", "icon": "🎧", "cost": 100,
     "unlock": ("level", 4, "Reach level 4")},
    {"id": "hat_crown", "slot": "hat", "name": "Chord-master crown", "icon": "👑", "cost": 250,
     "unlock": ("badge", "chord_master", "Earn the Chord Master badge")},
    {"id": "glasses_round", "slot": "glasses", "name": "Round specs", "icon": "👓", "cost": 40},
    {"id": "glasses_shades", "slot": "glasses", "name": "Cool shades", "icon": "🕶️", "cost": 70},
    {"id": "glasses_hearts", "slot": "glasses", "name": "Heart glasses", "icon": "💖", "cost": 90,
     "unlock": ("level", 5, "Reach level 5")},
    {"id": "uke_honey", "slot": "uke", "name": "Honey (classic)", "icon": "🟧", "cost": 0},
    {"id": "uke_sky", "slot": "uke", "name": "Sky blue", "icon": "🟦", "cost": 50},
    {"id": "uke_coral", "slot": "uke", "name": "Coral", "icon": "🟥", "cost": 50},
    {"id": "uke_mint", "slot": "uke", "name": "Mint", "icon": "🟩", "cost": 50},
    {"id": "uke_midnight", "slot": "uke", "name": "Midnight", "icon": "🟪", "cost": 120,
     "unlock": ("level", 8, "Reach level 8")},
    {"id": "uke_gold", "slot": "uke", "name": "Golden ukulele", "icon": "🏆", "cost": 300,
     "unlock": ("stars", 50, "Collect 50 stars")},
    {"id": "scene_meadow", "slot": "scene", "name": "Gum-tree meadow", "icon": "🌿", "cost": 0},
    {"id": "scene_beach", "slot": "scene", "name": "Sunset beach", "icon": "🌅", "cost": 120},
    {"id": "scene_campfire", "slot": "scene", "name": "Campfire night", "icon": "🔥", "cost": 150,
     "unlock": ("badge", "on_a_roll", "Practise 3 days in a row")},
    {"id": "scene_stars", "slot": "scene", "name": "Starry sky", "icon": "🌌", "cost": 200,
     "unlock": ("badge", "week_warrior", "Practise 7 days in a row")},
    {"id": "streak_freeze", "slot": "extra", "name": "Streak freeze", "icon": "🧊", "cost": 40,
     "consumable": True,
     "desc": f"Covers one missed day so your streak survives. Hold up to {MAX_FREEZES}."},
]
CATALOG_BY_ID = {item["id"]: item for item in CATALOG}

# Colours the koala drawings use for each ukulele (body, edge).
UKE_COLOURS = {
    "uke_honey": ("#D8A24A", "#C68E3F"),
    "uke_sky": ("#7FB2DA", "#5E8FB8"),
    "uke_coral": ("#E58A73", "#C96A55"),
    "uke_mint": ("#8CCBA8", "#68A887"),
    "uke_midnight": ("#4B4F8A", "#33366A"),
    "uke_gold": ("#F2C94C", "#C99A1E"),
}


# --------------------------------------------------------------------------- #
# Pure rules
# --------------------------------------------------------------------------- #
def is_unlocked(item: dict, ctx: dict) -> bool:
    """``ctx`` has level, badges (set) and stars."""
    rule = item.get("unlock")
    if rule is None:
        return True
    kind, value, _ = rule
    if kind == "level":
        return ctx["level"] >= value
    if kind == "badge":
        return value in ctx["badges"]
    if kind == "stars":
        return ctx["stars"] >= value
    return False


def can_buy(item: dict, ctx: dict) -> tuple[bool, str]:
    """Whether ``item`` can be bought now; ``ctx`` adds leaves, owned and freezes."""
    if item.get("consumable"):
        if ctx["freezes"] >= MAX_FREEZES:
            return False, f"You already hold {MAX_FREEZES} — that's the most you can carry."
    elif item["id"] in ctx["owned"]:
        return False, "Already yours."
    if not is_unlocked(item, ctx):
        return False, "🔒 " + item["unlock"][2]
    if ctx["leaves"] < item["cost"]:
        return False, f"Need {item['cost'] - ctx['leaves']} more 🍃"
    return True, ""


# --------------------------------------------------------------------------- #
# Database-backed actions
# --------------------------------------------------------------------------- #
def owned() -> set[str]:
    return db.get_items() | {item["id"] for item in CATALOG if item["cost"] == 0}


def freezes() -> int:
    return int(db.get_state("freezes", 0))


def set_freezes(count: int) -> None:
    db.set_state("freezes", max(0, min(MAX_FREEZES, int(count))))


def outfit() -> dict:
    """Equipped item per slot (hat/glasses may be absent)."""
    saved = db.get_state("outfit", {}) or {}
    have = owned()
    out = dict(DEFAULTS)
    out.update({slot: item for slot, item in saved.items() if item in have})
    return out


def buy(item_id: str, ctx: dict) -> tuple[bool, str]:
    """Spend leaves on an item. Clothing is equipped straight away."""
    item = CATALOG_BY_ID.get(item_id)
    if item is None:
        return False, "No such item."
    ok, why = can_buy(item, ctx)
    if not ok:
        return False, why
    db.add_leaves("shop:" + item_id, -item["cost"])
    if item.get("consumable"):
        set_freezes(freezes() + 1)
        return True, f"{item['icon']} Streak freeze ready — you now hold {freezes()}."
    db.add_item(item_id)
    equip(item_id)
    return True, f"{item['icon']} {item['name']} is yours!"


def equip(item_id: str) -> None:
    item = CATALOG_BY_ID[item_id]
    if item["slot"] not in SLOTS or item_id not in owned():
        return
    saved = db.get_state("outfit", {}) or {}
    saved[item["slot"]] = item_id
    db.set_state("outfit", saved)


def unequip(slot: str) -> None:
    saved = db.get_state("outfit", {}) or {}
    saved.pop(slot, None)
    db.set_state("outfit", saved)


def back_pay() -> int:
    """One-time 🍃 for XP earned before leaves existed (players who started earlier).

    Pays the same rate as new XP. Stars already earned are paid by the next
    ``gamification.award`` (none have been celebrated yet). Safe to call every start.
    """
    from koa.gamification import leaves_for_xp

    if db.get_state("back_paid", False):
        return 0
    db.set_state("back_paid", True)
    old_xp = db.get_total_xp()
    if old_xp <= 0 or db.get_leaves() > 0:
        return 0
    amount = leaves_for_xp(old_xp)
    db.add_leaves("back_pay", amount)
    return amount
