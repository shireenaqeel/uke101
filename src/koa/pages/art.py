"""Ukoala's illustration set: flat, two-tone SVG objects drawn in one style.

Every icon is drawn on a 48×48 grid from the same small palette, with rounded
shapes, a lighter highlight and a darker shade, and no outlines. That keeps them
reading as one family next to the koala mascot instead of a mix of emoji fonts.
Use ``svg(name, size)`` for markup, or ``icon(name, size)`` to drop one into the
page.
"""

import math
import re

from nicegui import ui

# Palette (shared with theme.py)
INK = "#33414E"
SLATE, SLATE_L, SLATE_D = "#4E6E8E", "#8FB0CC", "#3A5571"
EUC, EUC_L, EUC_D = "#6E9488", "#A9C7B8", "#4F7568"
HONEY, HONEY_L, HONEY_D = "#E2A93B", "#F4CF7A", "#C68E3F"
CORAL, CORAL_L, CORAL_D = "#E07856", "#F2A58C", "#C25B4C"
PLUM, PLUM_L, PLUM_D = "#8E7CA8", "#BBAED0", "#6E5E8A"
SAND, PAPER = "#F1E7D3", "#FBF7EF"
BARK, BARK_D = "#A07A50", "#7A5A3A"
FUR, FUR_D, FUR_IN = "#9BA6AC", "#7E8990", "#E7C3B7"
ICE, ICE_M, ICE_D = "#E3F4FA", "#A9D8EC", "#7FC0DD"
PINK = "#F27B9D"


def _star_points(cx: float, cy: float, outer: float, inner: float, n: int = 5, rot: float = -90) -> str:
    pts = []
    for k in range(n * 2):
        r = outer if k % 2 == 0 else inner
        a = math.radians(rot + k * 180 / n)
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def _star(cx=24, cy=25, r=19, fill=HONEY, shade=HONEY_D, hi=HONEY_L) -> str:
    return (f'<polygon points="{_star_points(cx, cy + 1.6, r, r * .48)}" fill="{shade}"/>'
            f'<polygon points="{_star_points(cx, cy, r, r * .48)}" fill="{fill}"/>'
            f'<polygon points="{_star_points(cx - r * .12, cy - r * .1, r * .45, r * .22)}" fill="{hi}" opacity=".7"/>')


def _leaf(fill=EUC, light=EUC_L, rib=EUC_D) -> str:
    return (f'<path d="M9 39 C8 21 21 8 40 8 C41 27 28 40 9 39Z" fill="{fill}"/>'
            f'<path d="M9 39 C8 21 21 8 40 8 Z" fill="{light}" opacity=".55"/>'
            f'<path d="M11 37 L36 12" stroke="{rib}" stroke-width="2.2" stroke-linecap="round"/>')


ICONS: dict[str, str] = {
    # ---- currencies & rewards --------------------------------------------
    "leaf": _leaf(),
    "star": _star(),
    "star_empty": _star(fill="#E4DCCB", shade="#D3C9B4", hi="#F3EEE4"),
    "sparkle": (f'<path d="M24 4 C26 17 31 22 44 24 C31 26 26 31 24 44 C22 31 17 26 4 24 C17 22 22 17 24 4Z" fill="{HONEY}"/>'
                f'<path d="M24 4 C26 17 31 22 44 24 L24 24Z" fill="{HONEY_L}"/>'
                f'<circle cx="40" cy="9" r="3" fill="{HONEY_L}"/><circle cx="9" cy="39" r="2.2" fill="{HONEY_L}"/>'),
    "flame": (f'<path d="M24 3 C31 12 39 18 39 29 C39 38 32 45 24 45 C16 45 9 38 9 29 C9 21 14 17 16 11 '
              f'C19 16 21 19 23 19 C22 13 22 8 24 3Z" fill="{CORAL}"/>'
              f'<path d="M24 3 C31 12 39 18 39 29 C39 38 32 45 24 45 Z" fill="{CORAL_D}" opacity=".35"/>'
              f'<path d="M24 22 C28 27 32 30 32 35 C32 40 28 43 24 43 C20 43 16 40 16 35 C16 30 21 27 24 22Z" fill="{HONEY}"/>'
              f'<path d="M24 31 C26 33 27 35 27 37 C27 39 26 40 24 40 C22 40 21 39 21 37 C21 35 22 33 24 31Z" fill="{HONEY_L}"/>'),
    "bolt": (f'<path d="M28 3 L10 27 H22 L18 45 L38 19 H26 Z" fill="{HONEY}"/>'
             f'<path d="M28 3 L10 27 H22 Z" fill="{HONEY_L}"/>'),
    "scroll": (f'<rect x="11" y="9" width="26" height="31" rx="2" fill="{SAND}"/>'
               f'<rect x="11" y="9" width="8" height="31" fill="#FFFFFF" opacity=".45"/>'
               f'<rect x="7" y="6" width="34" height="8" rx="4" fill="{HONEY_L}"/>'
               f'<rect x="7" y="35" width="34" height="8" rx="4" fill="{HONEY_L}"/>'
               f'<circle cx="7.5" cy="10" r="3.5" fill="{HONEY_D}"/><circle cx="40.5" cy="10" r="3.5" fill="{HONEY_D}"/>'
               f'<circle cx="7.5" cy="39" r="3.5" fill="{HONEY_D}"/><circle cx="40.5" cy="39" r="3.5" fill="{HONEY_D}"/>'
               f'<path d="M16 20 H32 M16 25 H32 M16 30 H26" stroke="{BARK}" stroke-width="2" stroke-linecap="round" opacity=".55"/>'
               f'<circle cx="32" cy="30" r="4.5" fill="{CORAL}"/><circle cx="31" cy="29" r="1.6" fill="{CORAL_L}"/>'),
    "chest": (f'<rect x="6" y="22" width="36" height="20" rx="3" fill="{BARK}"/>'
              f'<rect x="6" y="22" width="36" height="5" fill="{BARK_D}" opacity=".5"/>'
              f'<path d="M6 23 V18 C6 10 13 6 24 6 C35 6 42 10 42 18 V23 Z" fill="#B58A5C"/>'
              f'<path d="M10 18 C10 12 15 9 24 9 C20 11 17 14 16 20 Z" fill="#FFFFFF" opacity=".18"/>'
              f'<rect x="12" y="7.5" width="4.5" height="34.5" fill="{HONEY_D}"/><rect x="31.5" y="7.5" width="4.5" height="34.5" fill="{HONEY_D}"/>'
              f'<rect x="19" y="18" width="10" height="12" rx="2.5" fill="{HONEY_L}"/>'
              f'<circle cx="24" cy="23" r="1.8" fill="{INK}"/><rect x="23.2" y="23" width="1.6" height="4" fill="{INK}"/>'),
    "chest_open": (f'<path d="M6 16 L10 4 H38 L42 16 Z" fill="#B58A5C"/>'
                   f'<rect x="6" y="22" width="36" height="20" rx="3" fill="{BARK}"/>'
                   f'<ellipse cx="24" cy="22" rx="17" ry="5" fill="{HONEY_L}"/>'
                   f'<circle cx="17" cy="20" r="3.4" fill="{HONEY}"/><circle cx="26" cy="18" r="3.4" fill="{HONEY}"/>'
                   f'<circle cx="32" cy="21" r="3" fill="{HONEY}"/>'
                   f'<path d="M23 13 L24 9 L25 13 L29 14 L25 15 L24 19 L23 15 L19 14Z" fill="#FFF7DA"/>'
                   f'<rect x="12" y="22" width="4.5" height="20" fill="{HONEY_D}"/><rect x="31.5" y="22" width="4.5" height="20" fill="{HONEY_D}"/>'),
    "ice": (f'<polygon points="24,7 41,16 24,25 7,16" fill="{ICE}"/>'
            f'<polygon points="7,16 24,25 24,43 7,34" fill="{ICE_M}"/>'
            f'<polygon points="41,16 24,25 24,43 41,34" fill="{ICE_D}"/>'
            f'<path d="M12 20 L12 30" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" opacity=".8"/>'
            f'<path d="M18 13 L28 13" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity=".9"/>'),
    "trophy": (f'<path d="M14 6 H34 V18 C34 26 29 30 24 30 C19 30 14 26 14 18 Z" fill="{HONEY}"/>'
               f'<path d="M14 6 H22 V29 C17 28 14 24 14 18 Z" fill="{HONEY_L}" opacity=".7"/>'
               f'<path d="M14 10 H8 C8 18 11 21 15 21" fill="none" stroke="{HONEY_D}" stroke-width="3" stroke-linecap="round"/>'
               f'<path d="M34 10 H40 C40 18 37 21 33 21" fill="none" stroke="{HONEY_D}" stroke-width="3" stroke-linecap="round"/>'
               f'<rect x="21" y="29" width="6" height="7" fill="{HONEY_D}"/>'
               f'<rect x="14" y="36" width="20" height="7" rx="2" fill="{BARK}"/>'),
    "crown": (f'<path d="M6 36 L8 12 L17 22 L24 8 L31 22 L40 12 L42 36 Z" fill="{HONEY}"/>'
              f'<path d="M6 36 L8 12 L17 22 L24 8 L24 36 Z" fill="{HONEY_L}" opacity=".55"/>'
              f'<rect x="6" y="34" width="36" height="7" rx="2" fill="{HONEY_D}"/>'
              f'<circle cx="24" cy="26" r="3.2" fill="{CORAL}"/><circle cx="14" cy="29" r="2.3" fill="{EUC}"/>'
              f'<circle cx="34" cy="29" r="2.3" fill="{EUC}"/>'),
    "cap": (f'<polygon points="24,8 45,18 24,28 3,18" fill="{SLATE_D}"/>'
            f'<polygon points="24,8 45,18 24,18" fill="{SLATE}"/>'
            f'<path d="M12 22 V32 C12 36 18 39 24 39 C30 39 36 36 36 32 V22 L24 28 Z" fill="{SLATE}"/>'
            f'<path d="M40 20 V31" stroke="{HONEY}" stroke-width="2.4"/><circle cx="40" cy="33" r="3" fill="{HONEY}"/>'),
    "lock": (f'<path d="M15 22 V15 C15 9 19 6 24 6 C29 6 33 9 33 15 V22" fill="none" stroke="{FUR_D}" stroke-width="4.5"/>'
             f'<rect x="10" y="20" width="28" height="22" rx="5" fill="{HONEY}"/>'
             f'<rect x="10" y="20" width="10" height="22" rx="5" fill="{HONEY_L}" opacity=".6"/>'
             f'<circle cx="24" cy="29" r="3" fill="{BARK_D}"/><rect x="22.6" y="29" width="2.8" height="7" rx="1.2" fill="{BARK_D}"/>'),
    "check": (f'<circle cx="24" cy="24" r="20" fill="{EUC}"/><path d="M24 4 A20 20 0 0 0 4 24 L24 24Z" fill="{EUC_L}" opacity=".35"/>'
              f'<path d="M14 25 L21 32 L35 17" fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'),
    "medal": (f'<path d="M15 4 H23 L28 20 H20 Z" fill="{CORAL}"/><path d="M33 4 H25 L20 20 H28 Z" fill="{SLATE}"/>'
              f'<circle cx="24" cy="31" r="13" fill="{HONEY_D}"/><circle cx="24" cy="30" r="13" fill="{HONEY}"/>'
              f'<circle cx="24" cy="30" r="9" fill="{HONEY_L}"/>'
              f'<polygon points="{_star_points(24, 30.5, 6, 2.8)}" fill="{HONEY_D}"/>'),
    "level": (f'<path d="M24 3 L42 13 V35 L24 45 L6 35 V13 Z" fill="{SLATE}"/>'
              f'<path d="M24 3 L42 13 V35 L24 45 Z" fill="{SLATE_D}" opacity=".45"/>'
              f'<polygon points="{_star_points(24, 25, 11, 5)}" fill="{HONEY_L}"/>'),
    # ---- navigation / modes -----------------------------------------------
    "home": (f'<path d="M6 22 L24 7 L42 22" fill="none" stroke="{CORAL_D}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<path d="M11 21 L24 10 L37 21 V40 H11 Z" fill="{SAND}"/>'
             f'<path d="M24 10 L37 21 V40 H24 Z" fill="#E6D8BC"/>'
             f'<rect x="20" y="28" width="8" height="12" rx="2" fill="{CORAL}"/>'
             f'<rect x="14" y="24" width="6" height="6" rx="1" fill="{SLATE_L}"/>'),
    "map": (f'<polygon points="5,11 17,6 31,11 43,6 43,37 31,42 17,37 5,42" fill="{SAND}"/>'
            f'<polygon points="17,6 31,11 31,42 17,37" fill="#E6D8BC"/>'
            f'<path d="M10 33 C15 26 19 31 23 24 C26 19 30 21 34 16" fill="none" stroke="{CORAL}" stroke-width="2.4" '
            f'stroke-dasharray="1 4.5" stroke-linecap="round"/>'
            f'<path d="M33 12 L39 18 M39 12 L33 18" stroke="{CORAL_D}" stroke-width="3" stroke-linecap="round"/>'
            f'<circle cx="10" cy="34" r="3" fill="{EUC}"/>'),
    "pin": (f'<path d="M24 44 C24 44 9 29 9 18 C9 9 16 4 24 4 C32 4 39 9 39 18 C39 29 24 44 24 44Z" fill="{CORAL}"/>'
            f'<path d="M24 44 C24 44 9 29 9 18 C9 9 16 4 24 4 Z" fill="{CORAL_L}" opacity=".45"/>'
            f'<circle cx="24" cy="18" r="6" fill="{PAPER}"/>'),
    "chords": (f'<rect x="8" y="4" width="32" height="40" rx="5" fill="{PAPER}"/>'
               f'<rect x="8" y="4" width="32" height="40" rx="5" fill="none" stroke="#E2D7C2" stroke-width="2"/>'
               f'<rect x="13" y="10" width="22" height="3" rx="1" fill="{INK}"/>'
               f'<path d="M14.5 13 V39 M21.5 13 V39 M28.5 13 V39 M35.5 13 V39 M13 20 H36 M13 28 H36 M13 36 H36" '
               f'stroke="#B9AE98" stroke-width="1.4"/>'
               f'<circle cx="35.5" cy="32" r="3.6" fill="{SLATE}"/><circle cx="21.5" cy="24" r="3.6" fill="{CORAL}"/>'),
    "uke": (f'<g transform="rotate(35 24 24)">'
            f'<rect x="21.5" y="1" width="5" height="22" rx="1.5" fill="{BARK_D}"/>'
            f'<rect x="20" y="0" width="8" height="6" rx="2" fill="{BARK}"/>'
            f'<circle cx="24" cy="25" r="8" fill="{HONEY}"/><circle cx="24" cy="36" r="10.5" fill="{HONEY}"/>'
            f'<path d="M24 17 A8 8 0 0 0 16 25 A10.5 10.5 0 0 0 13.5 36 A10.5 10.5 0 0 0 24 46.5 Z" fill="{HONEY_L}" opacity=".6"/>'
            f'<circle cx="24" cy="30" r="3.4" fill="{BARK_D}"/>'
            f'<rect x="19.5" y="38.5" width="9" height="2.6" rx="1" fill="{BARK_D}"/>'
            f'<path d="M22.6 5 V39 M25.4 5 V39" stroke="#FFF7E6" stroke-width=".8"/></g>'),
    "pick": (f'<path d="M24 44 C14 34 8 24 8 15 C8 8 15 5 24 5 C33 5 40 8 40 15 C40 24 34 34 24 44Z" fill="{CORAL}"/>'
             f'<path d="M24 44 C14 34 8 24 8 15 C8 8 15 5 24 5 Z" fill="{CORAL_L}" opacity=".5"/>'
             f'<path d="M18 14 C21 12 27 12 30 14" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" opacity=".7"/>'),
    "strum": (f'<path d="M24 44 C16 36 11 28 11 21 C11 15 17 12 24 12 C31 12 37 15 37 21 C37 28 32 36 24 44Z" fill="{CORAL}"/>'
              f'<path d="M24 44 C16 36 11 28 11 21 C11 15 17 12 24 12 Z" fill="{CORAL_L}" opacity=".5"/>'
              f'<path d="M6 10 C14 3 34 3 42 10" fill="none" stroke="{HONEY}" stroke-width="3" stroke-linecap="round"/>'
              f'<path d="M38 5 L42.5 10 L36 11.5" fill="none" stroke="{HONEY}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'),
    "compass": (f'<circle cx="24" cy="24" r="20" fill="{SLATE}"/><circle cx="24" cy="24" r="15.5" fill="{PAPER}"/>'
                f'<path d="M24 11 V14 M24 34 V37 M11 24 H14 M34 24 H37" stroke="#C9BFAE" stroke-width="2.2" stroke-linecap="round"/>'
                f'<polygon points="24,12 28.5,24 19.5,24" fill="{CORAL}"/><polygon points="24,36 28.5,24 19.5,24" fill="{SLATE_L}"/>'
                f'<circle cx="24" cy="24" r="2.6" fill="{INK}"/>'),
    "switch": (f'<path d="M10 21 A14.5 14.5 0 0 1 36 15" fill="none" stroke="{EUC}" stroke-width="5" stroke-linecap="round"/>'
               f'<polygon points="39,7 41,21 28,17" fill="{EUC}"/>'
               f'<path d="M38 27 A14.5 14.5 0 0 1 12 33" fill="none" stroke="{HONEY}" stroke-width="5" stroke-linecap="round"/>'
               f'<polygon points="9,41 7,27 20,31" fill="{HONEY}"/>'),
    "review": (f'<path d="M38 26 A14 14 0 1 1 33 13" fill="none" stroke="{SLATE}" stroke-width="5" stroke-linecap="round"/>'
               f'<polygon points="39,5 40,20 26,15" fill="{SLATE}"/>'
               f'<circle cx="24" cy="26" r="4" fill="{HONEY}"/>'),
    "arcade": (f'<rect x="5" y="26" width="38" height="16" rx="6" fill="{SLATE}"/>'
               f'<rect x="5" y="26" width="38" height="5" rx="2.5" fill="{SLATE_L}" opacity=".5"/>'
               f'<rect x="21.5" y="12" width="5" height="17" rx="2" fill="{INK}"/>'
               f'<circle cx="24" cy="11" r="7" fill="{CORAL}"/><circle cx="21.8" cy="8.8" r="2.2" fill="{CORAL_L}"/>'
               f'<circle cx="34" cy="34" r="3" fill="{HONEY}"/><circle cx="13" cy="34" r="3" fill="{EUC_L}"/>'),
    "drop": (f'<g transform="translate(3 6) scale(.82)">{_leaf()}</g>'
             f'<path d="M6 6 V14 M12 3 V9 M42 30 V40" stroke="{EUC_L}" stroke-width="2.6" stroke-linecap="round"/>'),
    "notes": (f'<path d="M17 36 V10 L39 5 V31" fill="none" stroke="{PLUM_D}" stroke-width="3.4" stroke-linejoin="round"/>'
              f'<path d="M17 10 L39 5 V12 L17 17 Z" fill="{PLUM_D}"/>'
              f'<ellipse cx="12" cy="37" rx="6.5" ry="5" fill="{PLUM}"/><ellipse cx="34" cy="32" rx="6.5" ry="5" fill="{PLUM}"/>'
              f'<ellipse cx="10.5" cy="35.5" rx="2.4" ry="1.6" fill="{PLUM_L}"/>'),
    "ear": (f'<path d="M14 18 C14 9 20 4 27 4 C35 4 40 10 40 18 C40 26 33 28 31 34 C29 41 25 44 20 44 '
            f'C15 44 12 40 12 36" fill="#E7B3A6"/>'
            f'<path d="M20 18 C20 13 23 10 27 10 C31 10 34 13 34 18 C34 22 30 23 28 27" fill="none" stroke="#C98E80" '
            f'stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M6 14 C3 19 3 25 6 30" fill="none" stroke="{SLATE_L}" stroke-width="2.6" stroke-linecap="round"/>'),
    "quill": (f'<path d="M40 5 C26 8 15 18 12 34 L16 36 C22 24 30 15 40 5Z" fill="{PLUM}"/>'
              f'<path d="M40 5 C34 16 26 27 16 36 L19 37 C30 30 38 19 40 5Z" fill="{PLUM_L}"/>'
              f'<path d="M14 35 L9 44" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
              f'<path d="M30 14 L17 33" stroke="{PLUM_D}" stroke-width="1.6" stroke-linecap="round"/>'),
    "notation": (f'<rect x="4" y="8" width="40" height="32" rx="4" fill="{PAPER}"/>'
                 f'<path d="M9 15 H39 M9 20 H39 M9 25 H39 M9 30 H39 M9 35 H39" stroke="#C9BFAE" stroke-width="1.4"/>'
                 f'<ellipse cx="19" cy="30" rx="4.2" ry="3.2" transform="rotate(-20 19 30)" fill="{SLATE}"/>'
                 f'<path d="M22.6 29 V13" stroke="{SLATE}" stroke-width="2.2"/>'
                 f'<ellipse cx="31" cy="22.5" rx="4.2" ry="3.2" transform="rotate(-20 31 22.5)" fill="{CORAL}"/>'
                 f'<path d="M34.6 21.5 V8" stroke="{CORAL}" stroke-width="2.2"/>'),
    "chart": (f'<rect x="5" y="40" width="38" height="3.5" rx="1.5" fill="#C9BFAE"/>'
              f'<rect x="8" y="25" width="8" height="15" rx="2" fill="{EUC}"/>'
              f'<rect x="20" y="15" width="8" height="25" rx="2" fill="{HONEY}"/>'
              f'<rect x="32" y="7" width="8" height="33" rx="2" fill="{CORAL}"/>'
              f'<rect x="8" y="25" width="3" height="15" fill="#FFFFFF" opacity=".3"/>'
              f'<rect x="20" y="15" width="3" height="25" fill="#FFFFFF" opacity=".3"/>'
              f'<rect x="32" y="7" width="3" height="33" fill="#FFFFFF" opacity=".3"/>'),
    "koala": (f'<circle cx="11" cy="15" r="9" fill="{FUR}"/><circle cx="37" cy="15" r="9" fill="{FUR}"/>'
              f'<circle cx="11" cy="15.5" r="4.8" fill="{FUR_IN}"/><circle cx="37" cy="15.5" r="4.8" fill="{FUR_IN}"/>'
              f'<ellipse cx="24" cy="27" rx="15.5" ry="14.5" fill="{FUR}"/>'
              f'<circle cx="18" cy="25" r="2" fill="{INK}"/><circle cx="30" cy="25" r="2" fill="{INK}"/>'
              f'<ellipse cx="24" cy="31" rx="5" ry="4" fill="#565A5D"/>'
              f'<circle cx="14.5" cy="31" r="2.6" fill="#E39A93" opacity=".55"/><circle cx="33.5" cy="31" r="2.6" fill="#E39A93" opacity=".55"/>'),
    "mic": (f'<rect x="16" y="4" width="16" height="25" rx="8" fill="{SLATE}"/>'
            f'<rect x="16" y="4" width="7" height="25" rx="3.5" fill="{SLATE_L}" opacity=".5"/>'
            f'<path d="M16 12 H32 M16 17 H32" stroke="{SLATE_D}" stroke-width="1.6"/>'
            f'<path d="M11 21 C11 30 17 34 24 34 C31 34 37 30 37 21" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M24 34 V42 M16 43 H32" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'),
    "metronome": (f'<path d="M16 6 H32 L40 42 H8 Z" fill="{BARK}"/>'
                  f'<path d="M16 6 H24 V42 H8 Z" fill="#B58A5C"/>'
                  f'<rect x="12" y="32" width="24" height="5" rx="1" fill="{BARK_D}"/>'
                  f'<path d="M24 34 L32 12" stroke="{PAPER}" stroke-width="2.6" stroke-linecap="round"/>'
                  f'<rect x="27.5" y="18" width="6" height="4" rx="1" transform="rotate(20 30 20)" fill="{HONEY}"/>'),
    "tuning": (f'<path d="M16 4 V20 C16 25 19 28 24 28 C29 28 32 25 32 20 V4" fill="none" stroke="{SLATE_L}" stroke-width="5" stroke-linecap="round"/>'
               f'<rect x="21.5" y="27" width="5" height="17" rx="2.5" fill="{SLATE}"/>'
               f'<path d="M37 8 C40 11 40 16 37 19 M41 5 C46 10 46 17 41 22" fill="none" stroke="{HONEY}" stroke-width="2.4" stroke-linecap="round"/>'),
    "play": (f'<circle cx="24" cy="24" r="20" fill="{SLATE}"/><path d="M24 4 A20 20 0 0 0 4 24 L24 24Z" fill="{SLATE_L}" opacity=".35"/>'
             f'<path d="M19 14 L35 24 L19 34 Z" fill="#FFFFFF"/>'),
    "clock": (f'<circle cx="24" cy="24" r="19" fill="{PAPER}"/><circle cx="24" cy="24" r="19" fill="none" stroke="{SLATE_L}" stroke-width="4"/>'
              f'<path d="M24 13 V24 L31 28" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'),
    "target": (f'<circle cx="22" cy="26" r="18" fill="{CORAL}"/><circle cx="22" cy="26" r="12.5" fill="{PAPER}"/>'
               f'<circle cx="22" cy="26" r="7" fill="{CORAL}"/><circle cx="22" cy="26" r="2.6" fill="{PAPER}"/>'
               f'<path d="M23 25 L40 8" stroke="{SLATE_D}" stroke-width="2.6" stroke-linecap="round"/>'
               f'<polygon points="36,4 44,4 44,12 40,8" fill="{HONEY}"/>'),
    "brain": (f'<path d="M24 8 C20 4 12 5 11 11 C5 12 4 19 7 22 C3 26 5 34 11 35 C12 41 20 43 24 39 Z" fill="{PINK}" opacity=".85"/>'
              f'<path d="M24 8 C28 4 36 5 37 11 C43 12 44 19 41 22 C45 26 43 34 37 35 C36 41 28 43 24 39 Z" fill="#F59DB6"/>'
              f'<path d="M24 9 V39 M15 17 C18 18 19 21 18 24 M33 17 C30 18 29 21 30 24 M14 29 C17 28 19 30 19 33 M34 29 C31 28 29 30 29 33" '
              f'fill="none" stroke="#C2577A" stroke-width="1.8" stroke-linecap="round"/>'),
    "hat": (f'<path d="M8 32 C8 15 16 8 24 8 C32 8 40 15 40 32 Z" fill="{CORAL}"/>'
            f'<rect x="5" y="29" width="38" height="8" rx="4" fill="#E9D8C2"/><circle cx="24" cy="8" r="5" fill="#E9D8C2"/>'),
    "glasses": (f'<circle cx="14" cy="26" r="8.5" fill="#FFFFFF" opacity=".5"/><circle cx="34" cy="26" r="8.5" fill="#FFFFFF" opacity=".5"/>'
                f'<circle cx="14" cy="26" r="8.5" fill="none" stroke="#5B4A3A" stroke-width="3"/>'
                f'<circle cx="34" cy="26" r="8.5" fill="none" stroke="#5B4A3A" stroke-width="3"/>'
                f'<path d="M22.5 25 C23.5 22 24.5 22 25.5 25" fill="none" stroke="#5B4A3A" stroke-width="3"/>'),
    "palette": (f'<path d="M24 5 C12 5 4 13 4 23 C4 33 12 42 21 42 C25 42 26 39 24 36 C22 33 24 30 28 30 H34 '
                f'C40 30 44 26 44 20 C44 11 35 5 24 5Z" fill="{SAND}"/>'
                f'<circle cx="14" cy="22" r="4" fill="{CORAL}"/><circle cx="20" cy="13" r="4" fill="{HONEY}"/>'
                f'<circle cx="31" cy="13" r="4" fill="{EUC}"/><circle cx="37" cy="21" r="3.6" fill="{SLATE}"/>'),
    "scene": (f'<rect x="4" y="8" width="40" height="32" rx="5" fill="{SLATE_L}"/>'
              f'<circle cx="33" cy="18" r="5" fill="{HONEY_L}"/>'
              f'<path d="M4 33 C12 25 18 27 24 31 C30 24 38 24 44 30 V35 C44 38 42 40 39 40 H9 C6 40 4 38 4 35Z" fill="{EUC}"/>'),
    # ---- world map props --------------------------------------------------
    "palm": (f'<path d="M23 44 C22 33 23 24 27 16" fill="none" stroke="{BARK}" stroke-width="4.5" stroke-linecap="round"/>'
             f'<path d="M27 16 C21 9 12 10 7 15 C14 14 20 15 27 16Z" fill="{EUC}"/>'
             f'<path d="M27 16 C31 8 40 7 45 12 C38 12 33 13 27 16Z" fill="{EUC}"/>'
             f'<path d="M27 16 C26 7 31 3 37 2 C33 7 30 11 27 16Z" fill="{EUC_L}"/>'
             f'<path d="M27 16 C34 15 40 19 42 26 C37 21 32 18 27 16Z" fill="{EUC_D}"/>'
             f'<path d="M27 16 C20 17 14 22 13 28 C18 22 22 19 27 16Z" fill="{EUC_D}"/>'
             f'<circle cx="26" cy="18" r="2.6" fill="{BARK_D}"/><circle cx="29.5" cy="18.5" r="2.4" fill="{BARK_D}"/>'),
    "shell": (f'<path d="M24 41 C12 41 5 33 6 22 C7 13 15 7 24 7 C33 7 41 13 42 22 C43 33 36 41 24 41Z" fill="#F2C6B4"/>'
              f'<path d="M24 41 L10 15 M24 41 L18 9 M24 41 L24 7 M24 41 L30 9 M24 41 L38 15" stroke="#D99A84" stroke-width="2"/>'
              f'<path d="M17 41 H31 L28 45 H20Z" fill="#D99A84"/>'),
    "crab": (f'<ellipse cx="24" cy="29" rx="14" ry="10" fill="{CORAL}"/>'
             f'<ellipse cx="22" cy="26" rx="8" ry="4" fill="{CORAL_L}" opacity=".6"/>'
             f'<circle cx="9" cy="14" r="5" fill="{CORAL}"/><circle cx="39" cy="14" r="5" fill="{CORAL}"/>'
             f'<path d="M9 13 L12 9 M39 13 L36 9" stroke="{PAPER}" stroke-width="2"/>'
             f'<path d="M12 18 L15 23 M36 18 L33 23 M11 33 L5 37 M13 36 L8 41 M37 33 L43 37 M35 36 L40 41" stroke="{CORAL_D}" stroke-width="2.6" stroke-linecap="round"/>'
             f'<path d="M20 20 V15 M28 20 V15" stroke="{CORAL_D}" stroke-width="2"/>'
             f'<circle cx="20" cy="14" r="2.4" fill="{INK}"/><circle cx="28" cy="14" r="2.4" fill="{INK}"/>'),
    "wave": (f'<path d="M3 26 C8 17 15 17 20 24 C24 30 30 30 33 24 C35 20 33 15 29 16 C34 11 44 15 45 24 '
             f'C46 33 39 38 31 38 H3 Z" fill="{SLATE_L}"/>'
             f'<path d="M3 32 C10 30 14 33 20 33 C27 33 32 30 45 32 V38 H3 Z" fill="{SLATE}"/>'
             f'<path d="M30 18 C33 17 35 19 35 21" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'),
    "gumtree": (f'<rect x="21" y="26" width="6" height="18" rx="2" fill="#D9CFC2"/>'
                f'<path d="M24 30 L17 22 M24 33 L31 25" stroke="#D9CFC2" stroke-width="3" stroke-linecap="round"/>'
                f'<circle cx="16" cy="19" r="10" fill="{EUC}"/><circle cx="32" cy="18" r="10" fill="{EUC_D}"/>'
                f'<circle cx="24" cy="11" r="10" fill="{EUC_L}"/>'),
    "fern": (f'<path d="M24 45 C24 32 21 18 12 6" fill="none" stroke="{EUC_D}" stroke-width="2.6" stroke-linecap="round"/>'
             + "".join(f'<ellipse cx="{x}" cy="{y}" rx="6" ry="2.6" transform="rotate({r} {x} {y})" fill="{c}"/>'
                       for x, y, r, c in [(16, 12, -30, EUC_L), (23, 17, 25, EUC), (17, 21, -25, EUC),
                                          (26, 25, 20, EUC_L), (19, 30, -20, EUC_L), (28, 33, 15, EUC),
                                          (21, 38, -15, EUC)])),
    "mushroom": (f'<path d="M18 26 H30 L31 42 C31 44 17 44 17 42Z" fill="{PAPER}"/>'
                 f'<path d="M5 26 C5 14 14 7 24 7 C34 7 43 14 43 26 Z" fill="{CORAL}"/>'
                 f'<circle cx="15" cy="17" r="3" fill="{PAPER}"/><circle cx="27" cy="12" r="2.6" fill="{PAPER}"/>'
                 f'<circle cx="34" cy="20" r="3.2" fill="{PAPER}"/>'),
    "bird": (f'<ellipse cx="22" cy="27" rx="14" ry="11" fill="{SLATE_L}"/>'
             f'<circle cx="33" cy="17" r="8" fill="{SLATE_L}"/>'
             f'<path d="M40 17 L47 19 L40 21Z" fill="{HONEY}"/>'
             f'<path d="M12 25 C18 22 26 24 28 31 C21 33 15 31 12 25Z" fill="{SLATE}"/>'
             f'<path d="M8 27 L1 23 L6 32Z" fill="{SLATE}"/>'
             f'<circle cx="35" cy="15" r="2" fill="{INK}"/>'
             f'<path d="M20 38 V43 M26 38 V43" stroke="{HONEY_D}" stroke-width="2" stroke-linecap="round"/>'),
    "flower": (f'<path d="M24 26 V45" stroke="{EUC_D}" stroke-width="3" stroke-linecap="round"/>'
               f'<ellipse cx="17" cy="38" rx="6" ry="3" transform="rotate(-30 17 38)" fill="{EUC}"/>'
               + "".join(f'<ellipse cx="24" cy="10" rx="5" ry="8" transform="rotate({a} 24 18)" fill="{HONEY_L}"/>'
                         for a in range(0, 360, 60))
               + f'<circle cx="24" cy="18" r="5" fill="{HONEY_D}"/>'),
    "sheep": (f'<rect x="13" y="32" width="3.5" height="10" rx="1.5" fill="{INK}"/>'
              f'<rect x="29" y="32" width="3.5" height="10" rx="1.5" fill="{INK}"/>'
              + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#FFFFFF"/>'
                        for x, y, r in [(14, 25, 8), (22, 21, 9), (30, 25, 8), (22, 30, 8), (12, 31, 6), (32, 31, 6)])
              + f'<ellipse cx="39" cy="23" rx="6" ry="7" fill="{INK}"/>'
              f'<circle cx="40.5" cy="21" r="1.4" fill="#FFFFFF"/>'),
    "grass": (f'<path d="M8 44 C10 32 8 24 4 16 C12 22 15 32 15 44Z" fill="{EUC}"/>'
              f'<path d="M17 44 C18 30 20 18 26 6 C25 20 25 32 25 44Z" fill="{EUC_L}"/>'
              f'<path d="M26 44 C28 32 33 22 42 16 C37 24 34 34 34 44Z" fill="{EUC_D}"/>'),
    "cloud": (f'<path d="M12 36 C5 36 3 30 6 26 C8 22 12 21 15 22 C16 14 22 10 28 11 C34 12 38 17 38 22 '
              f'C43 22 46 26 45 31 C44 35 41 36 38 36 Z" fill="#FFFFFF"/>'
              f'<path d="M12 36 C8 36 6 34 6 31 C14 33 30 33 45 30 C44 35 41 36 38 36Z" fill="#DDE6EE"/>'),
    "moon": (f'<path d="M30 6 C20 8 13 16 13 26 C13 36 21 44 31 44 C36 44 40 42 43 39 C30 40 21 31 21 20 C21 14 24 9 30 6Z" fill="{HONEY_L}"/>'
             f'<circle cx="23" cy="31" r="2.2" fill="{HONEY}" opacity=".6"/><circle cx="29" cy="38" r="1.6" fill="{HONEY}" opacity=".6"/>'),
    "spotlight": (f'<path d="M16 16 L4 46 H44 L32 16 Z" fill="{HONEY_L}" opacity=".45"/>'
                  f'<rect x="13" y="4" width="22" height="14" rx="4" fill="{INK}"/>'
                  f'<rect x="15" y="14" width="18" height="5" rx="2" fill="{HONEY_L}"/>'
                  f'<rect x="19" y="36" width="10" height="10" rx="2" fill="{PLUM}"/>'),
    "sun": (f'<circle cx="24" cy="24" r="10" fill="{HONEY}"/>'
            + "".join(f'<rect x="22.5" y="3" width="3" height="7" rx="1.5" transform="rotate({a} 24 24)" fill="{HONEY_L}"/>'
                      for a in range(0, 360, 45))),
    "hills": (f'<circle cx="35" cy="14" r="6" fill="{HONEY_L}"/>'
              f'<path d="M2 40 C8 24 16 18 24 24 C30 16 40 18 46 32 V44 H2Z" fill="{EUC}"/>'
              f'<path d="M2 44 C10 34 20 32 30 37 C36 34 42 34 46 37 V44Z" fill="{EUC_D}"/>'),
    "island": (f'<ellipse cx="24" cy="40" rx="20" ry="5" fill="{SLATE_L}"/>'
               f'<path d="M8 40 C12 33 36 33 40 40Z" fill="#EBD3A0"/>'
               f'<g transform="translate(6 -3) scale(.75)">'
               f'<path d="M23 44 C22 33 23 24 27 16" fill="none" stroke="{BARK}" stroke-width="4.5" stroke-linecap="round"/>'
               f'<path d="M27 16 C21 9 12 10 7 15 C14 14 20 15 27 16Z" fill="{EUC}"/>'
               f'<path d="M27 16 C31 8 40 7 45 12 C38 12 33 13 27 16Z" fill="{EUC}"/>'
               f'<path d="M27 16 C26 7 31 3 37 2 C33 7 30 11 27 16Z" fill="{EUC_L}"/>'
               f'<path d="M27 16 C34 15 40 19 42 26 C37 21 32 18 27 16Z" fill="{EUC_D}"/></g>'),
    "safe": (f'<path d="M24 5 L40 11 V23 C40 33 33 40 24 44 C15 40 8 33 8 23 V11 Z" fill="{SLATE}"/>'
             f'<path d="M24 5 L40 11 V23 C40 33 33 40 24 44 Z" fill="{SLATE_D}" opacity=".35"/>'
             f'<path d="M16 24 L22 30 L33 18" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'),
    "download": (f'<rect x="8" y="30" width="32" height="12" rx="4" fill="{SAND}"/>'
                 f'<rect x="21" y="6" width="6" height="20" rx="3" fill="{EUC}"/>'
                 f'<path d="M14 20 L24 31 L34 20 Z" fill="{EUC}"/>'),
}

# What each world, task kind, badge and quest is drawn as.
WORLD_ART = {"Coconut Beach": "island", "Eucalyptus Forest": "gumtree", "Rolling Hills": "hills",
             "Starlight Stage": "spotlight"}
WORLD_PROPS = {"Coconut Beach": ["palm", "shell", "crab", "wave"],
               "Eucalyptus Forest": ["fern", "mushroom", "bird", "gumtree"],
               "Rolling Hills": ["flower", "sheep", "grass", "cloud"],
               "Starlight Stage": ["star", "sparkle", "notes", "moon"]}
KIND_ART = {"setup": "tuning", "learn": "chords", "review": "review", "switch": "switch", "strum": "strum",
            "arcade": "arcade", "drop": "drop", "song": "notes", "ear": "ear", "notation": "notation",
            "compose": "quill", "calibrate": "mic"}
BADGE_ART = {"first_chord": "chords", "chord_collector": "uke", "chord_master": "crown",
             "quick_switch": "switch", "lightning_hands": "bolt", "arcade_star": "arcade",
             "first_song": "notes", "performer": "mic", "songwriter": "quill", "note_reader": "notation",
             "on_a_roll": "flame", "week_warrior": "trophy", "leaf_catcher": "leaf", "real_strummer": "uke",
             "first_lesson": "map", "journey_week": "pin", "graduate": "cap"}
QUEST_ART = {"event": "target", "learn": "chords", "play_drop": "drop", "play_arcade": "arcade",
             "play_switch": "switch", "play_ear": "ear", "play_song": "notes", "play_notation": "notation",
             "lesson_day": "map", "xp_total": "bolt"}


def quest_art(quest: dict) -> str:
    """Icon for a quest (works for quests saved before icons were art names)."""
    check = quest.get("check", {})
    if quest.get("id") == "focus" and check.get("type") == "event":
        return "target"
    for key in (quest.get("pool_id"), check.get("source"), check.get("type")):
        if key in QUEST_ART:
            return QUEST_ART[key]
    by_title = {"Catch the leaves": "drop", "Arcade groove": "arcade", "Quick hands": "switch",
                "Ear check": "ear", "Sing-along": "notes", "Read the dots": "notation",
                "Learn a new chord": "chords"}
    return by_title.get(quest.get("title"), "scroll")


def svg(name: str, size: int = 32, cls: str = "", title: str | None = None) -> str:
    body = ICONS.get(name) or ICONS["star"]
    label = f'<title>{title}</title>' if title else ""
    role = 'role="img"' if title else 'aria-hidden="true"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="{size}" height="{size}" '
            f'class="koa-art {cls}" {role}>{label}{body}</svg>')


def icon(name: str, size: int = 32, cls: str = "", title: str | None = None):
    """Place an illustration in the page."""
    return ui.html(svg(name, size, cls, title), sanitize=False).classes("koa-art-wrap")


def medal_svg(badge_id: str, earned: bool, size: int = 88) -> str:
    """A ribboned medallion with the badge's emblem; greyed out with a lock until earned."""
    emblem = ICONS.get(BADGE_ART.get(badge_id, "star"))
    ring, face, rib_a, rib_b = ((HONEY, HONEY_L, CORAL, SLATE) if earned
                                else ("#CFC8BA", "#ECE7DD", "#D6CFC2", "#C9C2B4"))
    lock = "" if earned else f'<g transform="translate(58 60) scale(.42)">{ICONS["lock"]}</g>'
    grey = "" if earned else ' style="filter:grayscale(1);opacity:.55"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 84" width="{size}" height="{size * 84 // 80}" '
            f'class="koa-medal" aria-hidden="true">'
            f'<path d="M26 2 H38 L44 30 H32 Z" fill="{rib_a}"/><path d="M54 2 H42 L36 30 H48 Z" fill="{rib_b}"/>'
            f'<circle cx="40" cy="50" r="29" fill="{ring}"/><circle cx="40" cy="48" r="29" fill="{ring}"/>'
            f'<circle cx="40" cy="48" r="23" fill="{face}"/>'
            f'<path d="M17 48 A23 23 0 0 1 63 48" fill="#FFFFFF" opacity=".25"/>'
            f'<g transform="translate(24 32) scale(.67)"{grey}>{emblem}</g>{lock}</svg>')


_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u2300-\u23FF]")


def plain(text: str) -> str:
    """Text without emoji (for titles stored in older plans and quests)."""
    return re.sub(r"\s{2,}", " ", _EMOJI.sub("", text or "")).strip()


def stars_svg(n: int, size: int = 22, total: int = 3) -> str:
    """A row of filled/empty stars for mastery ratings."""
    return ('<span class="inline-flex gap-0.5" aria-label="%d of %d stars">' % (n, total)
            + "".join(svg("star" if k < n else "star_empty", size) for k in range(total)) + "</span>")


def stars_row(n: int, size: int = 22, total: int = 3):
    return ui.html(stars_svg(n, size, total), sanitize=False).classes("koa-art-wrap")
