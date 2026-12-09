"""The game layer: leaves, shop, stars, daily quests, ranks and streak freezes."""

import importlib
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest

from koa import gamification, quests, shop, stars
from koa.data.songs import SONGS_BY_ID


# --------------------------------------------------------------------------- #
# Pure rules
# --------------------------------------------------------------------------- #
def test_rank_titles_follow_levels():
    assert gamification.rank_title(1) == "Gum-Leaf Sprout"
    assert gamification.rank_title(4) == "Bedroom Strummer"
    assert gamification.rank_title(99) == "Ukulele Legend"
    assert gamification.level_info(0)["title"] == "Gum-Leaf Sprout"
    assert gamification.next_rank(5) == (8, "Busker")
    assert gamification.next_rank(20) is None


def test_leaves_scale_with_xp():
    assert gamification.leaves_for_xp(0) == 0
    assert gamification.leaves_for_xp(5) == 1
    assert gamification.leaves_for_xp(25) == 5


def test_streak_freezes_cover_missed_days():
    adv = gamification.advance_streak
    assert adv("2026-12-06", "2026-12-08", 5, freezes=1) == (6, 1)  # one missed day, covered
    assert adv("2026-12-05", "2026-12-08", 5, freezes=1) == (1, 0)  # two missed, can't cover: keep freeze
    assert adv("2026-12-05", "2026-12-08", 5, freezes=2) == (6, 2)
    assert adv("2026-12-07", "2026-12-08", 5, freezes=2) == (6, 0)  # nothing missed
    assert adv(None, "2026-12-08", 0, freezes=2) == (1, 0)


def _ctx(**kw):
    base = {"level": 1, "badges": set(), "stars": 0, "leaves": 0, "owned": set(), "freezes": 0}
    base.update(kw)
    return base


def test_shop_unlocks_and_prices():
    crown = shop.CATALOG_BY_ID["hat_crown"]
    assert shop.can_buy(crown, _ctx(leaves=999)) == (False, "Earn the Chord Master badge")
    assert shop.can_buy(crown, _ctx(leaves=999, badges={"chord_master"}))[0]
    beanie = shop.CATALOG_BY_ID["hat_beanie"]
    assert shop.can_buy(beanie, _ctx(leaves=10)) == (False, "Need 30 more leaves")
    assert shop.can_buy(beanie, _ctx(leaves=40, owned={"hat_beanie"}))[1] == "Already yours."
    gold = shop.CATALOG_BY_ID["uke_gold"]
    assert not shop.is_unlocked(gold, _ctx(stars=49)) and shop.is_unlocked(gold, _ctx(stars=50))
    freeze = shop.CATALOG_BY_ID["streak_freeze"]
    assert not shop.can_buy(freeze, _ctx(leaves=999, freezes=shop.MAX_FREEZES))[0]


def test_every_item_is_drawable():
    from koa.pages import mascot

    for item in shop.CATALOG:
        if item["slot"] == "hat":
            assert item["id"] in mascot._HATS
        elif item["slot"] == "glasses":
            assert item["id"] in mascot._GLASSES
        elif item["slot"] == "uke":
            assert item["id"] in shop.UKE_COLOURS


def test_koala_wears_its_outfit():
    from koa.pages.mascot import koala_svg

    plain = koala_svg(100, {})
    dressed = koala_svg(100, {"hat": "hat_crown", "glasses": "glasses_round", "uke": "uke_sky"})
    assert "#F2C94C" in dressed and "#7FB2DA" in dressed and "#7FB2DA" not in plain
    assert dressed.count("<circle") > plain.count("<circle")


def _drop(song_id, acc, bpm, mode="tap"):
    return {"chart_id": f"song:{song_id}", "mode": mode, "pattern_id": "island", "bpm": bpm,
            "hits": round(acc * 100), "notes": 100}


def test_song_stars():
    song = SONGS_BY_ID["riptide"]  # tempo 102
    assert stars.song_stars(song, False, []) == 0
    assert stars.song_stars(song, True, []) == 1
    assert stars.song_stars(song, False, [_drop("riptide", 0.86, 80)]) == 2
    assert stars.song_stars(song, False, [_drop("riptide", 0.95, 80)]) == 2  # too slow for 3
    assert stars.song_stars(song, False, [_drop("riptide", 0.92, 102)]) == 3
    assert stars.song_stars(song, False, [_drop("riptide", 0.86, 70, "mic")]) == 3
    assert stars.song_stars(song, False, [_drop("twinkle", 1.0, 200)]) == 0  # other song


def test_pattern_and_chord_stars():
    arcade = [{"pattern_id": "island", "hits": 81, "notes": 100}, {"pattern_id": "folk", "hits": None, "notes": None}]
    assert stars.pattern_stars("island", arcade, []) == 2
    assert stars.pattern_stars("folk", arcade, []) == 0
    events = [{"item": "chord:C", "outcome": 1.0, "source": "ear"},
              {"item": "chord:F", "outcome": 1.0, "source": "library"}]  # not a mic check
    switches = [{"drill_key": "Am-C", "switches": 20, "duration_seconds": 30}]  # 40/min
    assert stars.chord_stars("C", {"C", "F"}, events, switches) == 3
    assert stars.chord_stars("F", {"C", "F"}, events, switches) == 1
    assert stars.chord_stars("G", {"C"}, events, switches) == 0
    board = stars.star_board(set(), set(), [], [], [], [])
    assert len(board) * 3 == stars.max_stars() and sum(board.values()) == 0


def test_new_stars_only_reports_increases():
    assert stars.new_stars({"a": 2, "b": 1, "c": 0}, {"a": 1, "b": 1}) == {"a": 2}


def test_quests_are_deterministic_and_varied():
    a = quests.generate("2026-12-08", 3, None, 5, 12, None)
    assert a == quests.generate("2026-12-08", 3, None, 5, 12, None)
    assert [q["id"] for q in a] == ["focus", "play", "stretch"]
    assert a[0]["title"] == "Learn a new chord"
    assert a[2]["check"] == {"type": "xp_total", "amount": 80}
    plays = {quests.generate(f"2026-12-{d:02d}", 3, None, 5, 12, None)[1]["title"] for d in range(1, 29)}
    assert len(plays) >= 4  # the play quest rotates through the app


def test_focus_quest_comes_from_the_memory_model():
    coach = {"item": "change:C-G", "why": "fading", "link": "/switching?chords=C,G"}
    focus, _, stretch = quests.generate("2026-12-08", 1, coach, 5, 12, journey_day=4)
    assert focus["title"] == "Drill C ↔ G" and focus["check"] == {"type": "event", "item": "change:C-G"}
    assert stretch["title"] == "Finish Day 4 of your Journey"


def test_quest_checks():
    empty = {"xp": [], "events": [], "drop": [], "arcade": [], "switch": []}
    q = {"check": {"type": "xp_total", "amount": 100}}
    act = dict(empty, xp=[{"source": "song", "amount": 60}, {"source": "quest", "amount": 20}])
    assert quests.check(q, act) == (False, 0.6, "60/100 XP")  # quest XP doesn't count
    drop = {"check": {"type": "drop", "accuracy": 0.75}}
    assert quests.check(drop, dict(empty, drop=[{"hits": 70, "notes": 100}]))[:2] == (False, 0.7 / 0.75)
    assert quests.check(drop, dict(empty, drop=[{"hits": 80, "notes": 100}]))[0]
    ev = {"check": {"type": "event", "item": "chord:F"}}
    assert quests.check(ev, dict(empty, events=[{"item": "chord:F"}]))[0]


def test_since_utc_is_local_midnight():
    from datetime import datetime, timezone

    stamp = quests.since_utc("2026-12-08")
    back = datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone()
    assert back.date().isoformat() == "2026-12-08" and back.hour == 0 and back.minute == 0


# --------------------------------------------------------------------------- #
# With a database
# --------------------------------------------------------------------------- #
@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("KOA_DB_PATH", str(tmp_path / "test.db"))
    from koa import db as db_module

    importlib.reload(db_module)
    db_module.init_db()
    return db_module


def test_award_pays_leaves_for_xp_badges_and_stars(db):
    db.mark_learned("C")  # first_chord badge + 1 star on C
    result = gamification.award("chord_learned")  # 10 XP
    assert result["leaves"] == 2 + gamification.BADGE_LEAVES + gamification.STAR_LEAVES
    assert [s["item"] for s in result["new_stars"]] == ["chord:C"]
    assert db.get_leaves() == result["leaves"]
    again = gamification.award("chord_learned")
    assert again["new_stars"] == [] and again["leaves"] == 2  # stars pay once


def test_level_up_pays_a_bonus(db):
    result = gamification.award("plan_finished")  # 200 XP: level 1 → 2
    assert result["leveled_up"] and result["leaves"] == 40 + gamification.LEVEL_UP_LEAVES


def test_a_streak_freeze_is_used_automatically(db):
    db.set_streak(9, (date.today() - timedelta(days=2)).isoformat())
    shop.set_freezes(1)
    result = gamification.award("song")
    assert result["freezes_used"] == 1 and db.get_streak()["current"] == 10 and shop.freezes() == 0


def test_buying_wearing_and_freezes(db):
    ctx = lambda: {"level": 1, "badges": set(), "stars": 0, "leaves": db.get_leaves(),  # noqa: E731
                   "owned": shop.owned(), "freezes": shop.freezes()}
    assert shop.outfit() == shop.DEFAULTS
    assert shop.buy("hat_beanie", ctx())[0] is False
    db.add_leaves("test", 200)
    ok, _ = shop.buy("hat_beanie", ctx())
    assert ok and db.get_leaves() == 160 and shop.outfit()["hat"] == "hat_beanie"
    assert shop.buy("hat_beanie", ctx())[0] is False
    shop.unequip("hat")
    assert "hat" not in shop.outfit()
    shop.equip("hat_crown")  # not owned → ignored
    assert "hat" not in shop.outfit()
    assert shop.buy("streak_freeze", ctx())[0] and shop.buy("streak_freeze", ctx())[0]
    assert not shop.buy("streak_freeze", ctx())[0] and shop.freezes() == 2


def _save_quests(day):
    qs = [dict(quests.PLAY_POOL[2], id="focus"),                       # any switch drill
          dict(quests.PLAY_POOL[4], id="play"),                        # a song
          {"id": "stretch", "icon": "⚡", "title": "Earn 50 XP", "desc": "", "link": "/",
           "check": {"type": "xp_total", "amount": 50}}]
    db_module = sys.modules["koa.db"]
    db_module.save_daily_quests(day, qs)
    return qs


def test_quests_claim_and_chest(db):
    day = quests.today()
    _save_quests(day)
    assert quests.status()["done"] == 0
    assert quests.claim("focus") is None  # not done yet

    db.record_switch_score("Am-C", 20, 60)
    first = gamification.award("switch_drill")
    assert [q["id"] for q in first["quests_done"]] == ["focus"]
    assert gamification.award("song")["quests_done"][0]["id"] == "play"  # 45 XP so far
    gamification.award("chord_learned")  # 55 XP → stretch done
    st = quests.status()
    assert st["done"] == 3 and not st["chest_ready"]

    before = db.get_leaves()
    reward = quests.claim("focus")
    assert reward["xp"] == quests.QUEST_XP and db.get_leaves() == before + reward["leaves"]
    assert quests.claim("focus") is None  # pays once
    quests.claim("play")
    quests.claim("stretch")
    assert quests.status()["chest_ready"]
    chest = quests.open_chest()
    assert quests.CHEST_LEAVES[0] <= chest["leaves"] <= quests.CHEST_LEAVES[1]
    assert quests.open_chest() is None and quests.status()["chest_opened"]


def test_quests_are_frozen_for_the_day(db):
    first = quests.todays_quests()
    db.mark_learned("C")
    db.log_event("chord:C", 0.0, "ear")
    assert quests.todays_quests() == first


def test_back_pay_once_for_existing_players(db):
    db.add_xp("song", 500)
    assert shop.back_pay() == 100 and db.get_leaves() == 100
    assert shop.back_pay() == 0 and db.get_leaves() == 100


def test_no_back_pay_for_new_players(db):
    assert shop.back_pay() == 0
    db.add_xp("song", 500)
    assert shop.back_pay() == 0  # already checked on the first start
