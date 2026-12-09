"""Whimsical feedback effects: floating XP, level-ups, badge unlocks, confetti."""

import json

from nicegui import ui

from koa import gamification
from koa.pages import art

_CONFETTI_JS = """
(() => {
  const colors = ['#E07856','#F2B705','#6FB3A0','#F27B9D','#7C9EE0','#EC9A6A'];
  for (let i = 0; i < 70; i++) {
    const d = document.createElement('div');
    const size = 6 + Math.random() * 8;
    d.style.cssText = `position:fixed;top:-12px;left:${Math.random()*100}vw;width:${size}px;`
      + `height:${size}px;background:${colors[i % colors.length]};border-radius:2px;`
      + `z-index:9999;pointer-events:none;`;
    document.body.appendChild(d);
    const dur = 2200 + Math.random() * 1600;
    d.animate(
      [{transform: `translateY(0) rotate(0deg)`, opacity: 1},
       {transform: `translateY(105vh) rotate(${Math.random()*900-450}deg)`, opacity: .9}],
      {duration: dur, easing: 'cubic-bezier(.2,.6,.4,1)'}
    );
    setTimeout(() => d.remove(), dur);
  }
})();
"""


# A short rising arpeggio for rewards. Built on the fly with Web Audio, so there
# are no sound files to ship; silently does nothing if audio isn't allowed yet.
_CHIME_JS = """
(() => { try {
  const ac = window.__koaChime || (window.__koaChime = new (window.AudioContext || window.webkitAudioContext)());
  const notes = %s;
  notes.forEach((f, i) => {
    const t = ac.currentTime + i * 0.09, o = ac.createOscillator(), g = ac.createGain();
    o.type = 'triangle'; o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.18, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.45);
    o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 0.5);
  });
} catch (e) {} })();
"""
_SMALL = [659.3, 880.0]                    # E5 A5
_BIG = [523.3, 659.3, 784.0, 1046.5]       # C major arpeggio


def confetti() -> None:
    ui.run_javascript(_CONFETTI_JS)


def chime(big: bool = False) -> None:
    ui.run_javascript(_CHIME_JS % (_BIG if big else _SMALL))


_TOAST_JS = """
(() => {
  let host = document.getElementById('koa-toasts');
  if (!host) { host = document.createElement('div'); host.id = 'koa-toasts'; document.body.appendChild(host); }
  const t = document.createElement('div');
  t.className = 'koa-toast';
  t.style.setProperty('--tone', %(tone)s);
  t.innerHTML = %(art)s + '<div><div class="koa-toast-title"></div><div class="koa-toast-sub"></div></div>';
  t.querySelector('.koa-toast-title').textContent = %(title)s;
  t.querySelector('.koa-toast-sub').textContent = %(sub)s;
  setTimeout(() => host.appendChild(t), %(delay)d);
  setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 400); }, %(delay)d + %(ms)d);
})();
"""
TONES = {"honey": "#E2A93B", "euc": "#6E9488", "slate": "#4E6E8E", "coral": "#E07856", "plum": "#8E7CA8",
         "ice": "#7FC0DD"}


def toast(art_name: str, title: str, sub: str = "", tone: str = "honey", ms: int = 3200, delay: int = 0) -> None:
    """An illustrated reward card that slides in at the top right."""
    ui.run_javascript(_TOAST_JS % {
        "tone": json.dumps(TONES.get(tone, tone)), "art": json.dumps(art.svg(art_name, 44)),
        "title": json.dumps(title), "sub": json.dumps(sub), "ms": ms, "delay": delay})


def celebrate(result: dict | None) -> None:
    """Show playful feedback for the outcome of ``gamification.award``."""
    if not result:
        return
    queue = []  # (art, title, sub, tone, ms)
    gains = []
    if result.get("xp"):
        gains.append(f"+{result['xp']} XP")
    if result.get("leaves"):
        gains.append(f"+{result['leaves']} leaves")
    if gains:
        queue.append(("leaf" if result.get("leaves") else "sparkle", "  ·  ".join(gains), "Nice practice!", "euc", 2200))
    big = False
    if result.get("leveled_up"):
        sub = f"New rank: {result['title']}" if result.get("new_rank") else result.get("title", "")
        queue.append(("level", f"Level {result['level']}!", sub, "slate", 4200))
        big = True
    for badge in result.get("new_badges", []):
        queue.append((art.BADGE_ART.get(badge["id"], "medal"), f"Badge: {badge['name']}", badge["desc"], "honey", 4200))
        big = True
    new_stars = result.get("new_stars", [])
    for star in new_stars[:3]:
        queue.append(("star", f"{star['stars']} star{'s' if star['stars'] != 1 else ''}: {star['name']}",
                      "Mastery is growing", "honey", 3200))
    if len(new_stars) > 3:
        queue.append(("star", f"+{len(new_stars) - 3} more stars", "See them all in the Koala's Den", "honey", 3200))
    if result.get("freezes_used"):
        n = result["freezes_used"]
        queue.append(("ice", "Streak saved!", f"{n} streak freeze{'s' if n > 1 else ''} covered the gap", "ice", 4200))
    for quest in result.get("quests_done", []):
        queue.append((art.quest_art(quest), "Quest complete", f"{art.plain(quest['title'])}: claim it on Home",
                      "euc", 4200))
    for k, (a, title, sub, tone, ms) in enumerate(queue):
        toast(a, title, sub, tone, ms, delay=k * 350)
    if big:
        confetti()
    if big or new_stars or result.get("quests_done"):
        chime(big)
    _refresh_hud()


def _refresh_hud() -> None:
    from koa.pages.common import refresh_hud

    refresh_hud()


def award(source: str) -> None:
    """Convenience: award XP for an action and celebrate it in one call."""
    celebrate(gamification.award(source))


def chest_dialog(reward: dict) -> None:
    """The daily treasure chest bursting open."""
    with ui.dialog() as dialog, ui.card().classes("items-center gap-1 px-10 py-8"):
        with ui.element("div").classes("chest-pop"):
            art.icon("chest_open", 140)
        ui.label("Daily chest!").classes("text-3xl mt-2")
        with ui.row().classes("items-center gap-2 text-xl font-bold"):
            art.icon("leaf", 30)
            ui.label(f"+{reward['leaves']} leaves")
        if reward.get("freeze"):
            with ui.row().classes("items-center gap-2 text-lg text-primary font-semibold"):
                art.icon("ice", 28)
                ui.label("and a free streak freeze!")
        ui.button("Lovely!", on_click=dialog.close).props("unelevated size=lg").classes("mt-3 px-8")
    dialog.open()
    confetti()
    chime(True)
    _refresh_hud()
