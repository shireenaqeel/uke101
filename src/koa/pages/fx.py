"""Whimsical feedback effects: floating XP, level-ups, badge unlocks, confetti."""

from nicegui import ui

from koa import gamification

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


def celebrate(result: dict | None) -> None:
    """Show playful feedback for the outcome of ``gamification.award``."""
    if not result:
        return
    gains = []
    if result.get("xp"):
        gains.append(f"+{result['xp']} XP ✨")
    if result.get("leaves"):
        gains.append(f"+{result['leaves']} 🍃")
    if gains:
        ui.notify("  ".join(gains), position="top", color="amber-8", timeout=1600)
    big = False
    if result.get("leveled_up"):
        msg = f"Level up! You're level {result['level']} 🎉"
        if result.get("new_rank"):
            msg += f" — new rank: {result['title']}"
        ui.notify(msg, position="top", type="positive", timeout=4000)
        big = True
    for badge in result.get("new_badges", []):
        ui.notify(f"Badge unlocked — {badge['icon']} {badge['name']}!",
                  position="top", color="deep-orange-6", timeout=3500)
        big = True
    new_stars = result.get("new_stars", [])
    for star in new_stars[:3]:
        ui.notify(f"{'⭐' * star['stars']} {star['name']}", position="top", color="indigo-5", timeout=3000)
    if len(new_stars) > 3:
        ui.notify(f"…and {len(new_stars) - 3} more ⭐ — see them in the Koala's Den",
                  position="top", color="indigo-5", timeout=3000)
    if result.get("freezes_used"):
        n = result["freezes_used"]
        ui.notify(f"🧊 {n} streak freeze{'s' if n > 1 else ''} saved your streak!",
                  position="top", color="light-blue-7", timeout=4000)
    for quest in result.get("quests_done", []):
        ui.notify(f"📜 Quest complete: {quest['title']} — claim it on Home",
                  position="top", color="teal-7", timeout=4000)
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
    """A little treasure-chest reveal for finishing all three daily quests."""
    with ui.dialog() as dialog, ui.card().classes("items-center gap-2 p-8"):
        ui.label("🎁").classes("text-7xl chest-pop")
        ui.label("Daily chest!").classes("text-2xl font-bold")
        ui.label(f"+{reward['leaves']} 🍃").classes("text-xl")
        if reward.get("freeze"):
            ui.label("…and a free 🧊 streak freeze!").classes("text-lg text-primary")
        ui.button("Lovely!", on_click=dialog.close).props("unelevated")
    dialog.open()
    confetti()
    chime(True)
    _refresh_hud()
