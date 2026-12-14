"""Authored SVG art: the mascot Joje (a flask), type shapes, streak flame, confetti.

Joje's liquid takes the colour of a variable type, so the mascot repeats the
game's one fixed mapping (colour + shape = type).
"""
import random

INK = "#14213D"
TYPE_COLOR = {"nom": "#E0412A", "ord": "#2F5BEA", "dis": "#F4B013", "con": "#0B8770", None: "#BFD9D0"}

_BODY = "M47 44 L47 62 L18 114 Q11 131 31 133 L89 133 Q109 131 102 114 L73 62 L73 44 Z"
# glassware bodies for Joje and the player avatars: (outline path, rim rect x, y, w)
BODIES = {
    "flask": (_BODY, 41, 36, 38),
    "tube": ("M36 44 L36 110 Q36 134 60 134 Q84 134 84 110 L84 44 Z", 30, 36, 60),
    "beaker": ("M27 44 L32 127 Q32 134 39 134 L81 134 Q88 134 88 127 L93 44 Z", 20, 36, 80),
    "round": ("M50 44 L50 64 A36 36 0 1 0 70 64 L70 44 Z", 44, 36, 32),
}


def joje(mood="idle", fill=None, level=0.42, size=140, cls="", body="flask", label="Joje"):
    """mood: idle | think | happy | sad | party. body: flask | tube | beaker | round."""
    path, rx, ry, rw = BODIES[body]
    color = TYPE_COLOR.get(fill, fill or TYPE_COLOR[None])
    top = 133 - (133 - 62) * level
    uid = "j" + str(abs(hash((mood, str(fill), level, size, cls, body))) % 10**6)
    eyes = {
        "idle": '<circle cx="48" cy="100" r="4.2"/><circle cx="72" cy="100" r="4.2"/>',
        "think": '<circle cx="49" cy="97" r="4.2"/><circle cx="73" cy="97" r="4.2"/>'
                 '<path d="M42 89 L54 87 M66 86 L78 89" stroke-width="3.5" fill="none"/>',
        "happy": '<path d="M42 101 Q48 93 54 101 M66 101 Q72 93 78 101" fill="none" stroke-width="4.5"/>',
        "sad": '<circle cx="48" cy="101" r="4"/><circle cx="72" cy="101" r="4"/>'
               '<path d="M41 95 L53 91 M67 91 L79 95" stroke-width="3.5" fill="none"/>',
        "party": '<path d="M42 101 Q48 93 54 101 M66 101 Q72 93 78 101" fill="none" stroke-width="4.5"/>',
    }[mood]
    mouth = {
        "idle": '<path d="M53 111 Q60 117 67 111" fill="none" stroke-width="4"/>',
        "think": '<path d="M54 114 L66 112" fill="none" stroke-width="4"/>',
        "happy": f'<path d="M50 109 Q60 124 70 109 Z" fill="{INK}" stroke-width="3"/>',
        "sad": '<path d="M52 117 Q60 109 68 117" fill="none" stroke-width="4"/>',
        "party": f'<path d="M49 108 Q60 126 71 108 Z" fill="{INK}" stroke-width="3"/>',
    }[mood]
    cheeks = ('<ellipse cx="38" cy="110" rx="5" ry="3" fill="#F28B7D" stroke="none" opacity=".7"/>'
              '<ellipse cx="82" cy="110" rx="5" ry="3" fill="#F28B7D" stroke="none" opacity=".7"/>'
              if mood in ("happy", "party", "idle") else "")
    arms = ""
    if mood == "party":
        arms = (f'<path d="M24 100 Q10 86 8 70" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>'
                f'<path d="M96 100 Q110 86 112 70" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    elif mood == "think":
        arms = f'<path d="M96 104 Q108 100 100 90" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>'
    extra = ""
    if mood == "sad":
        extra = '<path d="M92 64 Q97 73 92 78 Q87 73 92 64 Z" fill="#7FB6F0" stroke="none"/>'
    if mood == "think":
        extra = (f'<circle cx="92" cy="30" r="4" fill="none" stroke="{INK}" stroke-width="2.5"/>'
                 f'<circle cx="102" cy="18" r="6" fill="none" stroke="{INK}" stroke-width="2.5"/>')
    if mood == "party":
        extra = ('<path d="M20 30 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="#F4B013" stroke="none"/>'
                 '<path d="M100 20 l2.5 6 6 2.5 -6 2.5 -2.5 6 -2.5 -6 -6 -2.5 6 -2.5z" fill="#2F5BEA" stroke="none"/>')
    bubbles = ('<g class="jb"><circle cx="40" cy="126" r="3"/><circle cx="76" cy="122" r="2.4"/>'
               '<circle cx="60" cy="128" r="2"/></g>')
    return (
        f'<svg class="joje {cls}" viewBox="0 0 120 140" width="{size}" height="{size * 140 / 120:.0f}" '
        f'role="img" aria-label="{label}"><defs><clipPath id="{uid}"><path d="{path}"/></clipPath></defs>'
        f'{arms}<path d="{path}" fill="#fff"/>'
        f'<g clip-path="url(#{uid})"><rect class="jl" x="0" y="{top:.0f}" width="120" height="140" fill="{color}"/>'
        f'<path d="M0 {top:.0f} Q15 {top - 5:.0f} 30 {top:.0f} T60 {top:.0f} T90 {top:.0f} T120 {top:.0f} V{top + 6:.0f} H0Z" '
        f'fill="#fff" opacity=".28"/><g fill="#fff" opacity=".55">{bubbles}</g></g>'
        f'<path d="{path}" fill="none" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
        f'<rect x="{rx}" y="{ry}" width="{rw}" height="10" rx="4" fill="{INK}"/>'
        f'<path d="M58 50 L58 70" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/>'
        f'<g transform="translate(0 -13)"><g stroke="{INK}" fill="{INK}" stroke-linecap="round">{eyes}{mouth}</g>{cheeks}</g>{extra}</svg>'
    )


def shape(ty, size=22, color=None, stroke=None):
    """Type shape: triangle (nominal), diamond (ordinal), circle (discrete), square (continuous)."""
    c = color or TYPE_COLOR[ty]
    st = f' stroke="{stroke}" stroke-width="2.5"' if stroke else ""
    body = {
        "nom": '<path d="M12 3 L22 20 L2 20 Z" stroke-linejoin="round"/>',
        "ord": '<path d="M12 2 L22 12 L12 22 L2 12 Z" stroke-linejoin="round"/>',
        "dis": '<circle cx="12" cy="12" r="9.5"/>',
        "con": '<rect x="3" y="3" width="18" height="18" rx="2.5"/>',
    }[ty]
    return f'<svg class="shp" viewBox="0 0 24 24" width="{size}" height="{size}" fill="{c}"{st} aria-hidden="true">{body}</svg>'


def flame(size=20):
    return (f'<svg class="flame" viewBox="0 0 24 24" width="{size}" height="{size}" aria-hidden="true">'
            '<path d="M12 2 C13 7 18 9 18 15 A6 6 0 0 1 6 15 C6 11 9 10 9 6 C11 8 11 10 12 11 C13 8 12 5 12 2Z" '
            'fill="#E0412A"/><path d="M12 12 C13 14 15 15 15 17 A3 3 0 0 1 9 17 C9 15 11 14 12 12Z" fill="#F4B013"/></svg>')


def arrow(delta, size=16):
    if not delta:
        return ""
    up = delta > 0
    path = "M12 4 L20 14 H14 V20 H10 V14 H4 Z" if up else "M12 20 L20 10 H14 V4 H10 V10 H4 Z"
    col = "#0B8770" if up else "#E0412A"
    return (f'<span class="delta {"up" if up else "down"}"><svg viewBox="0 0 24 24" width="{size}" height="{size}" '
            f'fill="{col}" aria-hidden="true"><path d="{path}"/></svg>{abs(delta)}</span>')


def confetti(n=60, seed=1, delay=0.0):
    rng = random.Random(seed)
    cols = list(TYPE_COLOR.values())[:4]
    out = []
    for i in range(n):
        ty = rng.choice(["nom", "ord", "dis", "con"])
        out.append(
            f'<i style="left:{rng.uniform(0, 100):.1f}%;animation-delay:{delay + rng.uniform(0, 2.4):.2f}s;'
            f'animation-duration:{rng.uniform(2.6, 4.6):.2f}s;--r:{rng.randint(-200, 200)}deg">'
            f'{shape(ty, rng.randint(10, 18), cols[["nom", "ord", "dis", "con"].index(ty)])}</i>')
    return f'<div class="confetti" aria-hidden="true">{"".join(out)}</div>'


def burst(n=36, seed=2):
    """Confetti that bursts out from the middle (phone celebration)."""
    rng = random.Random(seed)
    tys = ["nom", "ord", "dis", "con"]
    out = []
    for i in range(n):
        ty = tys[i % 4]
        ang = rng.uniform(0, 6.283)
        dist = rng.uniform(120, 260)
        import math
        out.append(f'<i style="--dx:{math.cos(ang) * dist:.0f}px;--dy:{math.sin(ang) * dist - 60:.0f}px;'
                   f'--r:{rng.randint(-300, 300)}deg;animation-delay:{rng.uniform(0, .15):.2f}s">'
                   f'{shape(ty, rng.randint(10, 16))}</i>')
    return f'<div class="burst" aria-hidden="true">{"".join(out)}</div>'


# ---------------------------------------------------------------- player characters (one medical character each)
def _face(mood, cx, cy, s=1.0, ink=INK):
    """Joje's face, moved to (cx, cy) and scaled by s."""
    e = 12 * s
    if mood in ("happy", "party"):
        eyes = (f'<path d="M{cx - e - 6 * s} {cy + 1} Q{cx - e} {cy - 7 * s} {cx - e + 6 * s} {cy + 1} '
                f'M{cx + e - 6 * s} {cy + 1} Q{cx + e} {cy - 7 * s} {cx + e + 6 * s} {cy + 1}" fill="none" stroke-width="{4 * s:.1f}"/>')
    else:
        eyes = f'<circle cx="{cx - e}" cy="{cy}" r="{4 * s:.1f}"/><circle cx="{cx + e}" cy="{cy}" r="{4 * s:.1f}"/>'
    if mood == "sad":
        eyes += (f'<path d="M{cx - e - 7 * s} {cy - 6 * s} L{cx - e + 5 * s} {cy - 10 * s} '
                 f'M{cx + e - 5 * s} {cy - 10 * s} L{cx + e + 7 * s} {cy - 6 * s}" stroke-width="{3 * s:.1f}" fill="none"/>')
    my = cy + 10 * s
    mouth = {
        "idle": f'<path d="M{cx - 7 * s} {my} Q{cx} {my + 6 * s} {cx + 7 * s} {my}" fill="none" stroke-width="{3.6 * s:.1f}"/>',
        "think": f'<path d="M{cx - 6 * s} {my + 3 * s} L{cx + 6 * s} {my + 1 * s}" fill="none" stroke-width="{3.6 * s:.1f}"/>',
        "sad": f'<path d="M{cx - 8 * s} {my + 6 * s} Q{cx} {my - 2 * s} {cx + 8 * s} {my + 6 * s}" fill="none" stroke-width="{3.6 * s:.1f}"/>',
    }.get(mood, f'<path d="M{cx - 10 * s} {my - 1} Q{cx} {my + 15 * s} {cx + 10 * s} {my - 1} Z" fill="{ink}" stroke-width="{3 * s:.1f}"/>')
    cheeks = ""
    if mood in ("happy", "party", "idle"):
        cheeks = (f'<ellipse cx="{cx - 22 * s}" cy="{my}" rx="{5 * s}" ry="{3 * s}" fill="#F28B7D" stroke="none" opacity=".75"/>'
                  f'<ellipse cx="{cx + 22 * s}" cy="{my}" rx="{5 * s}" ry="{3 * s}" fill="#F28B7D" stroke="none" opacity=".75"/>')
    return f'<g fill="{ink}" stroke="{ink}" stroke-linecap="round" stroke-linejoin="round">{eyes}{mouth}</g>{cheeks}'


_O = f'stroke="{INK}" stroke-width="5" stroke-linejoin="round"'
# id: (English name, body svg, face x, face y, face scale)
CHARACTERS = {
    "flask": ("Flask", None, 0, 0, 1),
    "tube": ("Test tube", None, 0, 0, 1),
    "capsule": ("Capsule",
                f'<path d="M30 70 V48 a30 30 0 0 1 60 0 V70 Z" fill="#EF6FAE" {_O}/>'
                f'<path d="M30 70 V100 a30 30 0 0 0 60 0 V70 Z" fill="#fff" {_O}/>'
                '<path d="M40 40 q4 -12 14 -14" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity=".7"/>',
                60, 92, .85),
    "syringe": ("Syringe",
                f'<rect x="38" y="6" width="44" height="9" rx="3" fill="{INK}"/><rect x="55" y="13" width="10" height="22" fill="{INK}"/>'
                f'<rect x="30" y="34" width="60" height="78" rx="8" fill="#fff" {_O}/>'
                '<rect x="33" y="70" width="54" height="39" rx="5" fill="#7FC8F8"/>'
                f'<path d="M60 112 V136" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
                f'<path d="M30 52 h12 M30 66 h12" stroke="{INK}" stroke-width="3"/>',
                60, 76, .8),
    "heart": ("Heart",
              f'<path d="M60 128 C20 98 8 76 10 56 C12 34 34 22 52 32 C56 34 58 37 60 40 C62 37 64 34 68 32 '
              f'C86 22 108 34 110 56 C112 76 100 98 60 128 Z" fill="#E0412A" {_O}/>'
              '<path d="M24 54 q2 -14 16 -18" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity=".6"/>',
              60, 70, 1),
    "drop": ("Blood drop",
             f'<path d="M60 10 C60 10 22 60 22 88 A38 38 0 0 0 98 88 C98 60 60 10 60 10 Z" fill="#C8102E" {_O}/>'
             '<path d="M38 82 q2 -16 12 -26" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity=".55"/>',
             60, 92, 1, "#fff"),
    "tooth": ("Tooth",
              f'<path d="M30 22 C44 12 52 22 60 22 C68 22 76 12 90 22 C104 32 100 62 94 80 C90 96 90 126 80 128 '
              f'C70 130 70 100 60 100 C50 100 50 130 40 128 C30 126 30 96 26 80 C20 62 16 32 30 22 Z" fill="#fff" {_O}/>',
              60, 56, .9),
    "plaster": ("Plaster",
                f'<g transform="rotate(-35 60 70)"><rect x="4" y="44" width="112" height="52" rx="26" fill="#F2C9A0" {_O}/>'
                f'<rect x="36" y="44" width="48" height="52" fill="#FBE6CF" {_O}/>'
                f'<g fill="#D9A273"><circle cx="18" cy="62" r="2.4"/><circle cx="18" cy="78" r="2.4"/><circle cx="102" cy="62" r="2.4"/><circle cx="102" cy="78" r="2.4"/></g></g>',
                60, 66, .8),
    "thermo": ("Thermometer",
               f'<path d="M48 24 a12 12 0 0 1 24 0 V88 a26 26 0 1 1 -24 0 Z" fill="#fff" {_O}/>'
               '<path d="M54 60 V92 a20 20 0 1 0 12 0 V60 Z" fill="#E0412A"/>'
               f'<path d="M72 34 h-8 M72 46 h-8 M72 58 h-8" stroke="{INK}" stroke-width="3"/>',
               60, 106, .7, "#fff"),
    "ivbag": ("IV bag",
              f'<path d="M54 6 h12 v10 h-12 Z" fill="{INK}"/>'
              f'<path d="M26 16 H94 V96 Q94 112 78 112 H42 Q26 112 26 96 Z" fill="#fff" {_O}/>'
              '<path d="M29 58 H91 V96 Q91 109 78 109 H42 Q29 109 29 96 Z" fill="#8FD6C4"/>'
              f'<path d="M60 112 V138" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
              f'<path d="M36 28 h22" stroke="{INK}" stroke-width="3"/>',
              60, 74, .85),
    "virus": ("Microbe",
              ''.join(f'<g transform="rotate({a} 60 72)"><path d="M60 26 V14" stroke="{INK}" stroke-width="5"/>'
                      f'<circle cx="60" cy="12" r="6" fill="#F4B013" stroke="{INK}" stroke-width="4"/></g>' for a in range(0, 360, 45))
              + f'<circle cx="60" cy="72" r="42" fill="#7BC96F" {_O}/>'
              '<circle cx="40" cy="56" r="5" fill="#5DAE52"/><circle cx="84" cy="94" r="6" fill="#5DAE52"/>',
              60, 74, .95),
    "brain": ("Brain",
              f'<path d="M60 26 C50 14 30 18 28 32 C14 34 8 52 16 62 C6 72 12 92 26 94 C28 110 46 118 60 108 '
              f'C74 118 92 110 94 94 C108 92 114 72 104 62 C112 52 106 34 92 32 C90 18 70 14 60 26 Z" fill="#F5A3B8" {_O}/>'
              f'<path d="M60 28 V106 M30 44 q10 4 12 14 M90 44 q-10 4 -12 14 M22 76 q10 -2 14 6 M98 76 q-10 -2 -14 6" '
              f'stroke="{INK}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".5"/>',
              60, 72, .85),
}
AVATARS = list(CHARACTERS)
AVATAR_NAME = {k: v[0] for k, v in CHARACTERS.items()}


def avatar(aid, size=36, mood="happy", cls="av"):
    """A player character. Flask and test tube reuse Joje's glassware; the rest are drawn here."""
    if aid not in CHARACTERS:
        aid = AVATARS[0]
    if aid == "flask":
        return joje(mood, "#8E6CF0", level=0.3, size=size, cls=cls, label="Flask")
    if aid == "tube":
        return joje(mood, "#F58A3A", level=0.3, size=size, cls=cls, body="tube", label="Test tube")
    spec = CHARACTERS[aid]
    name, body, fx, fy, fs = spec[:5]
    ink = spec[5] if len(spec) > 5 else INK
    face = _face("happy" if mood == "party" else mood, fx, fy, fs, ink)
    stars = ""
    if mood == "party":
        stars = ('<path d="M12 20 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="#F4B013"/>'
                 '<path d="M106 14 l2.5 6 6 2.5 -6 2.5 -2.5 6 -2.5 -6 -6 -2.5 6 -2.5z" fill="#2F5BEA"/>')
    return (f'<svg class="joje {cls}" viewBox="0 0 120 140" width="{size}" height="{size * 140 / 120:.0f}" '
            f'role="img" aria-label="{name}">{body}{face}{stars}</svg>')
