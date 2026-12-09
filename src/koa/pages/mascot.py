"""A cozy koala-with-ukulele mascot, drawn as inline SVG.

The koala wears whatever is equipped in the Koala's Den (hat, glasses and
ukulele colour), everywhere it appears.
"""

_FUR = "#9BA6AC"
_FUR_DARK = "#7E8990"
_EAR_IN = "#E7C3B7"
_NOSE = "#565A5D"
_CHEEK = "#E39A93"
_UKE = "#D8A24A"
_UKE_DARK = "#C68E3F"


_HATS = {
    "hat_beanie": """
  <path d="M56 66 Q58 8 110 8 Q162 8 164 66 Z" fill="#C25B4C"/>
  <rect x="52" y="56" width="116" height="16" rx="8" fill="#E9D8C2"/>
  <circle cx="110" cy="8" r="11" fill="#E9D8C2"/>""",
    "hat_party": """
  <path d="M86 40 L110 -18 L134 40 Z" fill="#7C9EE0"/>
  <path d="M93 24 L127 24 L130 32 L90 32 Z" fill="#F2B705"/>
  <circle cx="110" cy="-18" r="7" fill="#F27B9D"/>""",
    "hat_flowers": "".join(
        f'\n  <circle cx="{x}" cy="{y}" r="9" fill="{c}"/><circle cx="{x}" cy="{y}" r="3" fill="#F2D16B"/>'
        for x, y, c in [(66, 46, "#F27B9D"), (82, 36, "#FDFBF6"), (98, 31, "#E07856"), (114, 30, "#F27B9D"),
                        (130, 32, "#FDFBF6"), (146, 39, "#E07856"), (158, 50, "#F27B9D")]),
    "hat_straw": """
  <ellipse cx="110" cy="44" rx="84" ry="13" fill="#E8C77A" stroke="#C9A04E" stroke-width="2"/>
  <path d="M70 44 Q72 2 110 2 Q148 2 150 44 Z" fill="#EBCB82" stroke="#C9A04E" stroke-width="2"/>
  <rect x="70" y="30" width="80" height="9" fill="#6FB3A0"/>""",
    "hat_headphones": """
  <path d="M52 86 Q52 18 110 18 Q168 18 168 86" fill="none" stroke="#3E3A33" stroke-width="9"/>
  <rect x="38" y="70" width="22" height="38" rx="9" fill="#E07856"/>
  <rect x="160" y="70" width="22" height="38" rx="9" fill="#E07856"/>""",
    "hat_crown": """
  <path d="M72 44 L76 8 L93 28 L110 2 L127 28 L144 8 L148 44 Z" fill="#F2C94C" stroke="#C99A1E" stroke-width="2"/>
  <circle cx="110" cy="30" r="5" fill="#C25B4C"/><circle cx="88" cy="36" r="3.5" fill="#6FB3A0"/>
  <circle cx="132" cy="36" r="3.5" fill="#6FB3A0"/>""",
}

_GLASSES = {
    "glasses_round": """
  <circle cx="88" cy="80" r="13" fill="rgba(255,255,255,.25)" stroke="#5B4A3A" stroke-width="3"/>
  <circle cx="132" cy="80" r="13" fill="rgba(255,255,255,.25)" stroke="#5B4A3A" stroke-width="3"/>
  <line x1="101" y1="80" x2="119" y2="80" stroke="#5B4A3A" stroke-width="3"/>""",
    "glasses_shades": """
  <rect x="72" y="70" width="32" height="20" rx="8" fill="#2E2E33"/>
  <rect x="116" y="70" width="32" height="20" rx="8" fill="#2E2E33"/>
  <line x1="104" y1="77" x2="116" y2="77" stroke="#2E2E33" stroke-width="4"/>
  <line x1="78" y1="74" x2="88" y2="74" stroke="#fff" stroke-width="2" opacity=".5"/>""",
    "glasses_hearts": """
  <path d="M88 94 L74 80 Q70 68 81 68 Q86 68 88 74 Q90 68 95 68 Q106 68 102 80 Z" fill="#F27B9D"/>
  <path d="M132 94 L118 80 Q114 68 125 68 Q130 68 132 74 Q134 68 139 68 Q150 68 146 80 Z" fill="#F27B9D"/>
  <line x1="102" y1="76" x2="118" y2="76" stroke="#C2577A" stroke-width="3"/>""",
}


def _current_outfit() -> dict:
    try:
        from koa import shop

        return shop.outfit()
    except Exception:  # no database yet (e.g. a bare import) — plain koala
        return {}


def koala_svg(width: int = 180, outfit: dict | None = None, at: tuple[float, float] | None = None) -> str:
    """The mascot. ``outfit`` maps slot → item id; ``None`` means "what's equipped".

    ``at=(centre_x, bottom_y)`` places it inside another SVG (e.g. sitting on a branch).
    """
    from koa.shop import UKE_COLOURS

    if outfit is None:
        outfit = _current_outfit()
    uke, uke_dark = UKE_COLOURS.get(outfit.get("uke"), (_UKE, _UKE_DARK))
    hat = _HATS.get(outfit.get("hat"), "")
    glasses = _GLASSES.get(outfit.get("glasses"), "")
    top = -26 if outfit.get("hat") in ("hat_party",) else -6 if hat else 0
    place = ""
    if at is not None:
        height = width * (210 - top) / 220
        place = f'x="{at[0] - width / 2:.1f}" y="{at[1] - height:.1f}" height="{height:.1f}"'
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" {place} viewBox="0 {top} 220 {210 - top}"
     role="img" aria-label="Ukoala mascot">
  <!-- ears -->
  <circle cx="60" cy="50" r="30" fill="{_FUR}" stroke="{_FUR_DARK}" stroke-width="2"/>
  <circle cx="160" cy="50" r="30" fill="{_FUR}" stroke="{_FUR_DARK}" stroke-width="2"/>
  <circle cx="60" cy="52" r="16" fill="{_EAR_IN}"/>
  <circle cx="160" cy="52" r="16" fill="{_EAR_IN}"/>
  <!-- head -->
  <ellipse cx="110" cy="88" rx="60" ry="54" fill="{_FUR}" stroke="{_FUR_DARK}" stroke-width="2"/>
  <!-- cheeks -->
  <circle cx="74" cy="104" r="10" fill="{_CHEEK}" opacity="0.55"/>
  <circle cx="146" cy="104" r="10" fill="{_CHEEK}" opacity="0.55"/>
  <!-- eyes -->
  <circle cx="88" cy="80" r="6" fill="#3A3A3A"/>
  <circle cx="132" cy="80" r="6" fill="#3A3A3A"/>
  <circle cx="90" cy="78" r="2" fill="#fff"/>
  <circle cx="134" cy="78" r="2" fill="#fff"/>
  <!-- nose -->
  <ellipse cx="110" cy="104" rx="20" ry="15" fill="{_NOSE}"/>
  <ellipse cx="103" cy="99" rx="5" ry="3" fill="#7c7f81"/>
  <!-- body -->
  <ellipse cx="110" cy="178" rx="52" ry="34" fill="{_FUR}" stroke="{_FUR_DARK}" stroke-width="2"/>
  <!-- ukulele held across the belly -->
  <g transform="rotate(-14 110 168)">
    <rect x="52" y="163" width="70" height="9" rx="4" fill="{uke_dark}"/>
    <ellipse cx="140" cy="167" rx="26" ry="21" fill="{uke}" stroke="{uke_dark}" stroke-width="2"/>
    <circle cx="140" cy="167" r="6.5" fill="#4A3B22"/>
    <rect x="48" y="160" width="7" height="15" rx="2" fill="#6b5a3a"/>
    <line x1="55" y1="165" x2="150" y2="165" stroke="#F2E3C6" stroke-width="1"/>
    <line x1="55" y1="167.5" x2="150" y2="167.5" stroke="#F2E3C6" stroke-width="1"/>
    <line x1="55" y1="170" x2="150" y2="170" stroke="#F2E3C6" stroke-width="1"/>
  </g>
  <!-- paws -->
  <ellipse cx="70" cy="176" rx="13" ry="10" fill="{_FUR}" stroke="{_FUR_DARK}" stroke-width="2"/>
  <ellipse cx="150" cy="184" rx="13" ry="10" fill="{_FUR}" stroke="{_FUR_DARK}" stroke-width="2"/>
  <!-- outfit -->{glasses}{hat}
</svg>
"""


def outfit_layer_svg(outfit: dict) -> str | None:
    """Just the hat and glasses, in koala coordinates (viewBox 0 -30 220 240), for overlays."""
    hat = _HATS.get(outfit.get("hat"), "")
    glasses = _GLASSES.get(outfit.get("glasses"), "")
    if not hat and not glasses:
        return None
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -30 220 240" width="220" height="240">'
            f'{glasses}{hat}</svg>')
