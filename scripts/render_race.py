#!/usr/bin/env python3
"""Motorsport-broadcast style for the profile cards: writes cards/race-<name>-<light|dark>.svg.

Same content as render_cards.py (PROFILE, FOCUS, PROJECTS, data/github.json), drawn like a race
timing screen: start lights, a timing tower, sectors, stints and a staggered grid. Restrained on
purpose: thin rules, one red accent, sector colours only as indicators. No real teams, series
marks or sponsors are used. Set STATIC=1 for a still render.
"""
import base64
import math
import os
from html import escape

from PIL import ImageFont

from render_cards import DATA, FOCUS, PROFILE, PROJECTS

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.environ.get("RACE_OUT") or os.path.join(ROOT, "cards")
FONT_DIR = os.path.join(ROOT, "fonts")
STATIC = bool(os.environ.get("STATIC"))
W = 880
RACE_NUMBER = "07"

# Font pairs: a display face for the name and titles, a body face for everything else.
# Each face is a list of (weight, file); weight None means a variable font.
# fonts/ArchivoExpanded.ttf is a static 700 cut; fonts/Archivo.ttf is variable over 400-500 only.
FONTSETS = {
    "archivo": dict(display=("Archivo Expanded", [(700, "ArchivoExpanded.ttf")]), display_weight=700,
                    body=("Archivo", [(None, "Archivo.ttf")]), body_scale=0.92),
}
FONTSET = FONTSETS[os.environ.get("RACE_FONT", "archivo")]
DISPLAY = f"'{FONTSET['display'][0]}', system-ui, sans-serif"
BODY = f"'{FONTSET['body'][0]}', system-ui, sans-serif"
DW = FONTSET["display_weight"]
MONO = "'JetBrains Mono', ui-monospace, monospace"

THEMES = {
    "dark": dict(bg="#0e0f12", panel="#15171b", rule="#25282e", ink="#f2f3f5", soft="#b9bdc6", muted="#7c818c",
                 red="#e8282f", purple="#a66bff", green="#2bd47d", yellow="#f2c230",
                 stints=["#e8282f", "#f2c230", "#e6e7ea", "#2bd47d", "#3b8cff", "#5c616b"]),
    "light": dict(bg="#f7f7f8", panel="#ffffff", rule="#e2e3e6", ink="#15161a", soft="#41444c", muted="#6f737c",
                  red="#d71920", purple="#7c3aed", green="#0f9d58", yellow="#c99700",
                  stints=["#d71920", "#c99700", "#9ea2aa", "#0f9d58", "#1f6feb", "#c9ccd2"]),
}
SECTORS = ("purple", "green", "yellow")

CSS = """
@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes growx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
.up{opacity:0;animation:up .6s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.fd{opacity:0;animation:fade .7s ease-out both}
.gx{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:growx .9s cubic-bezier(.2,.7,.2,1) both}
.pl{animation:pulse 1.8s ease-in-out infinite}
.bl{animation:blink 1s step-end infinite}
.rm{display:none}
@media (prefers-reduced-motion:reduce){.deco,.typer{display:none}.rm{display:inline}.up,.fd,.gx,.pl,.bl{animation:none!important;opacity:1!important;transform:none!important}}
"""
STATIC_CSS = ".up,.fd,.gx,.pl,.bl{animation:none!important;opacity:1!important;transform:none!important}"


def _fonts():
    out, seen = [], set()
    faces = [FONTSET["display"], FONTSET["body"], ("JetBrains Mono", [(None, "JetBrainsMono.ttf")])]
    for fam, files in faces:
        for weight, fn in files:
            if (fam, fn) in seen:
                continue
            seen.add((fam, fn))
            b64 = base64.b64encode(open(os.path.join(FONT_DIR, fn), "rb").read()).decode()
            out.append(f"@font-face{{font-family:'{fam}';font-weight:{weight or '100 900'};"
                       f"src:url(data:font/ttf;base64,{b64}) format('truetype')}}")
    return "".join(out)


FONT_CSS = _fonts()
_fcache = {}


def tw(text, size, weight=400, mono=False, spacing=0.0, face="body"):
    """Text width in px using the embedded fonts (plus letter-spacing)."""
    if mono:
        return len(text) * (size * 0.6 + spacing)
    key = (face, weight)
    if key not in _fcache:
        files = FONTSET[face][1]
        var = [fn for w, fn in files if w is None]
        if var:
            f = ImageFont.truetype(os.path.join(FONT_DIR, var[0]), 200)
            f.set_variation_by_axes([weight])
        else:  # static files: take the closest weight
            fn = min(files, key=lambda wf: abs(wf[0] - weight))[1]
            f = ImageFont.truetype(os.path.join(FONT_DIR, fn), 200)
        _fcache[key] = f
    return _fcache[key].getlength(text) * size / 200 + len(text) * spacing


def bs(size):
    """Body size, scaled for the chosen body face (wider faces get a little smaller)."""
    return round(size * FONTSET["body_scale"], 1)


def fit(text, max_px, size, weight, face="display"):
    """Largest size up to `size` at which `text` fits in `max_px`."""
    return min(size, round(size * max_px / max(tw(text, size, weight, face=face), 1), 1))


def wrap(text, max_px, size, weight=400):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and tw(trial, size, weight, face="body") > max_px:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def dl(s):
    return f'style="animation-delay:{s:.2f}s"'


def smil(markup):
    return "" if STATIC else markup


def card_path(w, h, cut=18):
    """Card outline: small radius, one chamfered corner (top right)."""
    return f"M6 0 H{w - cut} L{w} {cut} V{h - 6} Q{w} {h} {w - 6} {h} H6 Q0 {h} 0 {h - 6} V6 Q0 0 6 0 Z"


def write(name, theme, w, h, body, label, left=0, top=0, bottom=12, frame=True, card_w=None, card_h=None):
    t = THEMES[theme]
    cw, ch = card_w or w, card_h or (h - top - bottom)
    frame_svg = ""
    if frame:
        shape = card_path(cw, ch)
        frame_svg = (f'<path d="{shape}" fill="{t["bg"]}" stroke="{t["rule"]}"/>'
                     # broadcast-style accent: a short red rule on the top edge
                     f'<rect class="gx" x="0" y="0" width="56" height="2" fill="{t["red"]}"/>')
    css = FONT_CSS + CSS + (STATIC_CSS if STATIC else "")
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
           f'aria-label="{escape(label)}"><title>{escape(label)}</title><style>{css}</style>'
           f'<g transform="translate({left} {top})">{frame_svg}{body}</g></svg>')
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, f"race-{name}-{theme}.svg"), "w", encoding="utf-8").write(doc)
    print(f"wrote cards/race-{name}-{theme}.svg ({len(doc) // 1024} KB)")


def label(t, x, y, text, color=None, anchor="start", cls="fd", delay=0.0, size=10.5):
    return (f'<text class="{cls}" {dl(delay)} x="{x}" y="{y}" text-anchor="{anchor}" font-family="{MONO}" font-size="{size}" '
            f'letter-spacing="1.6" fill="{color or t["muted"]}">{escape(text)}</text>')


def tags(t, x, y, items, max_w, delay):
    out, cx, cy = [], x, y
    for i, item in enumerate(items):
        w = tw(item, 10.5, mono=True) + 16
        if cx + w > x + max_w and cx > x:
            cx, cy = x, cy + 26
        out.append(f'<g class="up" {dl(delay + i * 0.05)}><rect x="{cx:.1f}" y="{cy}" width="{w:.1f}" height="20" rx="3" '
                   f'fill="{t["panel"]}" stroke="{t["rule"]}"/><text x="{cx + w / 2:.1f}" y="{cy + 13.5}" text-anchor="middle" '
                   f'font-family="{MONO}" font-size="10.5" fill="{t["soft"]}">{escape(item)}</text></g>')
        cx += w + 5
    return "".join(out), cy + 20


def typewriter(t, x, y, phrases, size, weight, color, begin=1.2):
    """Role line in the body face; types each phrase, holds, erases, loops."""
    if STATIC:
        return f'<text x="{x}" y="{y}" font-family="{BODY}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(phrases[0])}</text>'
    TYPE, ERASE, HOLD, GAP = 0.06, 0.025, 2.4, 0.3
    events, clock = [], 0.0
    for i, ph in enumerate(phrases):
        for n in range(len(ph) + 1):
            events.append((clock, i, tw(ph[:n], size, weight)))
            clock += TYPE
        clock += HOLD
        for n in range(len(ph) - 1, -1, -1):
            events.append((clock, i, tw(ph[:n], size, weight)))
            clock += ERASE
        clock += GAP
    total, out = clock, []
    for i, ph in enumerate(phrases):
        times, widths = [0.0], [0.0]
        for tm, j, w in events:
            if j == i:
                times.append(tm / total)
                widths.append(w)
        times.append(min(times[-1] + 0.0001, 0.9999)); widths.append(0.0)
        out.append(f'<clipPath id="rt{i}"><rect x="{x - 2}" y="{y - 24}" height="32" width="0"><animate attributeName="width" calcMode="discrete" '
                   f'values="{";".join(f"{v + (2 if v else 0):.1f}" for v in widths)}" keyTimes="{";".join(f"{v:.5f}" for v in times)}" '
                   f'dur="{total:.2f}s" begin="{begin}s" repeatCount="indefinite"/></rect></clipPath>'
                   f'<text clip-path="url(#rt{i})" x="{x}" y="{y}" font-family="{BODY}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(ph)}</text>')
    cursor = (f'<rect class="bl" x="{x + 3}" y="{y - 16}" width="2" height="20" fill="{t["red"]}"><animate attributeName="x" calcMode="discrete" '
              f'values="{";".join(f"{x + w + 3:.1f}" for _, _, w in events)}" keyTimes="{";".join(f"{tm / total:.5f}" for tm, _, _ in events)}" '
              f'dur="{total:.2f}s" begin="{begin}s" repeatCount="indefinite"/></rect>')
    plain = f'<text class="rm" x="{x}" y="{y}" font-family="{BODY}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(phrases[0])}</text>'
    return f'<g class="typer">{"".join(out)}{cursor}</g>{plain}'


def speed_trace(x0, x1, y_top, y_bot, n=90):
    """A smooth, deterministic 'speed over a lap' curve: straights near the top, braking dips for corners."""
    corners = [(0.12, 0.55), (0.27, 0.8), (0.41, 0.35), (0.55, 0.9), (0.68, 0.5), (0.83, 0.75), (0.95, 0.4)]
    pts = []
    for k in range(n + 1):
        u = k / n
        v = 0.08 + 0.04 * math.sin(u * 23)
        for c, depth in corners:
            v += depth * math.exp(-((u - c) / 0.028) ** 2)
        v = min(v, 1.0)
        pts.append((x0 + (x1 - x0) * u, y_top + (y_bot - y_top) * v))
    return "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)


# ---- hero: start lights, name, timing tower, speed trace ---------------------------------
def hero(theme):
    t, h = THEMES[theme], 350
    CYCLE, STEP, OUT_AT = 10.0, 0.4, 2.6  # lights on every STEP s, all out at OUT_AT, repeat every CYCLE s
    on_until = f'keyTimes="0;{OUT_AT / CYCLE:.4f};{(OUT_AT + 3) / CYCLE:.4f}" dur="{CYCLE}s" repeatCount="indefinite"'
    lights = []
    for i in range(5):
        x = 40 + i * 16
        lights.append(f'<rect x="{x}" y="38" width="11" height="11" rx="2" fill="{t["rule"]}"/>')
        if not STATIC:
            on = 0.4 + i * STEP
            lights.append(f'<rect x="{x}" y="38" width="11" height="11" rx="2" fill="{t["red"]}" opacity="0">'
                          f'<animate attributeName="opacity" calcMode="discrete" values="0;1;0;0" '
                          f'keyTimes="0;{on / CYCLE:.4f};{OUT_AT / CYCLE:.4f};1" dur="{CYCLE}s" repeatCount="indefinite"/></rect>')
    if STATIC:
        status = label(t, 130, 48, "LIGHTS OUT", t["green"], cls="")
    else:
        status = (f'<text x="130" y="48" font-family="{MONO}" font-size="10.5" letter-spacing="1.6" fill="{t["muted"]}">GRID'
                  f'<animate attributeName="opacity" calcMode="discrete" values="1;0;1" {on_until}/></text>'
                  f'<text x="130" y="48" font-family="{MONO}" font-size="10.5" letter-spacing="1.6" fill="{t["green"]}" opacity="0">LIGHTS OUT'
                  f'<animate attributeName="opacity" calcMode="discrete" values="0;1;0" {on_until}/></text>')

    langs = list(DATA["languages"])[:3]
    rows = [("STACK", " · ".join(langs), "purple"), ("REPOS", f'{DATA["public_repos"]} public projects', "green"),
            ("LIVE", f'{len(DATA["live_apps"])} apps deployed', "yellow"), ("PORTFOLIO", f'{PROFILE["portfolio"]} ↗', "red")]
    tower = [f'<rect class="fd" {dl(0.3)} x="568" y="70" width="272" height="{36 + len(rows) * 42}" rx="4" fill="{t["panel"]}" stroke="{t["rule"]}"/>',
             label(t, 584, 92, "TIMING", delay=0.4),
             f'<circle class="pl" cx="790" cy="88.5" r="3" fill="{t["green"]}"/>', label(t, 826, 92, "LIVE", t["green"], "end", delay=0.4),
             f'<rect class="gx" {dl(0.45)} x="584" y="100" width="240" height="1" fill="{t["rule"]}"/>']
    for i, (k, v, c) in enumerate(rows):
        y = 110 + i * 42
        tower.append(
            f'<g class="up" {dl(0.5 + i * 0.08)}>'
            f'<text x="584" y="{y + 26}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{i + 1}</text>'
            f'<rect x="600" y="{y + 9}" width="2" height="24" fill="{t[c]}"/>'
            f'<text x="612" y="{y + 17}" font-family="{MONO}" font-size="9.5" letter-spacing="1.4" fill="{t["muted"]}">{k}</text>'
            f'<text x="612" y="{y + 34}" font-family="{BODY}" font-weight="500" font-size="{bs(14.5)}" fill="{t["red"] if c == "red" else t["ink"]}">{escape(v)}</text></g>')
        # a fastest-lap highlight that runs down the tower once per cycle
        tower.append(smil(f'<rect class="deco" x="576" y="{y + 4}" width="256" height="36" rx="3" fill="{t["purple"]}" opacity="0">'
                          f'<animate attributeName="opacity" values="0;0;.13;0;0" keyTimes="0;{(3.2 + i * 0.45) / CYCLE:.3f};{(3.4 + i * 0.45) / CYCLE:.3f};'
                          f'{(3.9 + i * 0.45) / CYCLE:.3f};1" dur="{CYCLE}s" repeatCount="indefinite"/></rect>'))

    path = speed_trace(40, 840, 304, 326)
    trace = (f'<path class="fd" {dl(0.8)} d="{path}" fill="none" stroke="{t["rule"]}" stroke-width="1.5"/>'
             + smil(f'<path class="deco" d="{path}" fill="none" stroke="{t["red"]}" stroke-width="1.5" pathLength="100" stroke-dasharray="100 100" stroke-dashoffset="100">'
                    f'<animate attributeName="stroke-dashoffset" values="100;0;0;-100" keyTimes="0;.55;.8;1" dur="{CYCLE}s" begin="{OUT_AT}s" repeatCount="indefinite"/></path>')
             + label(t, 40, 296, "SPEED TRACE", delay=0.8, size=9.5) + label(t, 840, 296, "LAP TELEMETRY", anchor="end", delay=0.8, size=9.5))
    summary = "".join(f'<text class="up" {dl(0.6 + i * 0.08)} x="40" y="{212 + i * 22}" font-family="{BODY}" font-size="{bs(16)}" fill="{t["soft"]}">{escape(s)}</text>'
                      for i, s in enumerate(PROFILE["summary"]))
    body = f"""
{''.join(lights)}{status}
{label(t, 840, 48, '#' + RACE_NUMBER + ' · ' + PROFILE['handle'].upper(), anchor='end')}
<rect class="gx" {dl(0.1)} x="40" y="62" width="500" height="1" fill="{t['rule']}"/>
<text class="up" {dl(0.15)} x="38" y="126" font-family="{DISPLAY}" font-weight="{DW}" font-size="{fit(PROFILE['name'], 500, 54, DW)}" letter-spacing="-.5" fill="{t['ink']}">{escape(PROFILE['name'])}</text>
<g class="up" {dl(0.3)}>{typewriter(t, 40, 168, PROFILE['roles'], bs(22), 500, t['red'])}</g>
{summary}
{''.join(tower)}
{trace}
"""
    write("hero", theme, W, h + 12, body, f"{PROFILE['name']}, {PROFILE['role']}. {' '.join(PROFILE['summary'])}")


# ---- sectors (what I do) ------------------------------------------------------------------
def sectors(theme):
    t, col_w, cols, bottom = THEMES[theme], 248, [], 0
    LAP = 7.5
    for i, (_, title, desc, tools) in enumerate(FOCUS):
        x, d0, color = 40 + i * 280, 0.2 + i * 0.12, t[SECTORS[i]]
        lines = wrap(desc, col_w, bs(14.5))
        text = "".join(f'<text class="up" {dl(d0 + 0.15)} x="{x}" y="{130 + j * 21}" font-family="{BODY}" font-size="{bs(14.5)}" fill="{t["soft"]}">{escape(l)}</text>'
                       for j, l in enumerate(lines))
        tg, end = tags(t, x, 130 + len(lines) * 21 - 4, tools, col_w, d0 + 0.3)
        bottom = max(bottom, end)
        a, b = i / 3, (i + 1) / 3  # the lap runs S1 -> S2 -> S3; each bar fills while the lap is in it
        fill = (f'<rect x="{x}" y="100" width="{col_w}" height="2" fill="{color}"/>' if STATIC else
                f'<rect class="deco" x="{x}" y="100" height="2" fill="{color}" width="0">'
                f'<animate attributeName="width" values="0;0;{col_w};{col_w};0" keyTimes="0;{a:.3f};{b:.3f};.97;1" dur="{LAP}s" begin="1s" repeatCount="indefinite"/></rect>')
        cols.append(
            f'<g class="up" {dl(d0)}>' + label(t, x, 68, f"SECTOR {i + 1}", color, cls="")
            + f'<text x="{x}" y="90" font-family="{DISPLAY}" font-weight="{DW}" font-size="{fit(title, col_w, 20, DW)}" fill="{t["ink"]}">{escape(title)}</text></g>'
            f'<rect class="gx" {dl(d0 + 0.1)} x="{x}" y="100" width="{col_w}" height="2" fill="{t["rule"]}"/>'
            + fill + text + tg)
    body = label(t, 40, 40, "01 — SECTORS · WHAT I DO") + "".join(cols)
    write("sectors", theme, W, bottom + 34 + 12, body, "What I do: " + "; ".join(f"{f[1]}: {f[2]}" for f in FOCUS))


# ---- stints (languages) -------------------------------------------------------------------
def strategy(theme):
    t, h = THEMES[theme], 176
    langs = list(DATA["languages"].items())
    total = sum(v for _, v in langs) or 1
    top = langs[:5] + ([("Other", sum(v for _, v in langs[5:]))] if len(langs) > 5 else [])
    x0, x1, y = 40, 840, 70
    span = x1 - x0
    stints, legend, x, lx = [], [], float(x0), 40.0
    for i, (lang, v) in enumerate(top):
        w = span * v / total
        color = t["stints"][min(i, len(t["stints"]) - 1)]
        stints.append(f'<rect class="gx" {dl(0.3 + i * 0.1)} x="{x:.1f}" y="{y}" width="{max(w - 4, 1.5):.1f}" height="6" rx="1" fill="{color}"/>')
        pct = f"{100 * v / total:.0f}%" if v / total >= 0.01 else "<1%"
        name_w = tw(lang, bs(14.5), 500)
        legend.append(f'<g class="up" {dl(0.7 + i * 0.06)}><circle cx="{lx + 6}" cy="114" r="5.5" fill="none" stroke="{color}" stroke-width="2.5"/>'
                      f'<text x="{lx + 18}" y="119" font-family="{BODY}" font-weight="500" font-size="{bs(14.5)}" fill="{t["ink"]}">{escape(lang)}</text>'
                      f'<text x="{lx + 23 + name_w:.1f}" y="119" font-family="{MONO}" font-size="11.5" fill="{t["muted"]}">{escape(pct)}</text></g>')
        lx += 23 + name_w + tw(pct, 11.5, mono=True) + 24
        x += w
    ticks = "".join(f'<rect x="{x0 + span * k / 10 - (1 if k == 10 else 0):.1f}" y="{y + 12}" width="1" height="{6 if k % 5 == 0 else 3}" fill="{t["muted"]}" opacity=".5"/>'
                    for k in range(11))
    marker = smil(f'<g class="deco"><rect x="0" y="{y - 5}" width="2" height="16" fill="{t["ink"]}"/>'
                  f'<animateTransform attributeName="transform" type="translate" values="{x0} 0;{x1 - 2} 0;{x1 - 2} 0" keyTimes="0;.85;1" '
                  f'dur="7s" begin="1.4s" repeatCount="indefinite"/></g>')
    note = f'+ {DATA["notebook_repos"]} Jupyter notebook projects in data science and ML'
    body = (label(t, 40, 40, "02 — STINTS · CODE BY LANGUAGE")
            + label(t, 840, 40, f'{DATA["public_repos"]} REPOS · UPDATED DAILY', anchor="end")
            + "".join(stints) + f'<g class="fd" {dl(0.9)}>{ticks}</g>' + marker + "".join(legend)
            + label(t, 40, 152, note, delay=1.0))
    write("strategy", theme, W, h + 12, body,
          "Code by language: " + ", ".join(f"{k} {100 * v / total:.0f}%" for k, v in top) + ". " + note)


def grid_section(theme):
    t = THEMES[theme]
    text = "03 — GRID · SELECTED WORK"
    rule_x = 2 + tw(text, 10.5, mono=True, spacing=1.6) + 14
    body = (label(t, 2, 30, text)
            + f'<rect class="gx" {dl(0.2)} x="{rule_x:.0f}" y="26" width="{W - rule_x:.0f}" height="1" fill="{t["rule"]}"/>')
    write("grid", theme, W, 44, body, text, bottom=0, frame=False)


def grid_slot(theme, i, key, repo, title, desc, stack, badge):
    t, cw, ch = THEMES[theme], 434, 214
    stagger = 20  # right-hand slots sit a little further back, like a starting grid
    right_col = i % 2 == 1
    stars = DATA["stars"].get(repo, 0)
    if badge == "live":
        dot_x = cw - 24 - tw("ON TRACK", 10.5, mono=True, spacing=1.6) - 8
        tag = f'<circle class="pl" cx="{dot_x:.0f}" cy="35.5" r="3" fill="{t["green"]}"/>' + label(t, cw - 24, 39, "ON TRACK", t["green"], "end", "")
    elif badge == "team":
        tag = label(t, cw - 24, 39, "TEAM ENTRY", anchor="end", cls="")
    else:
        tag = label(t, cw - 24, 39, f"★ {stars}", anchor="end", cls="") if stars else ""
    d0 = 0.2 + i * 0.12
    lines = wrap(desc, cw - 48, bs(14.5))
    text = "".join(f'<text x="24" y="{122 + j * 21}" font-family="{BODY}" font-size="{bs(14.5)}" fill="{t["soft"]}">{escape(l)}</text>'
                   for j, l in enumerate(lines))
    tg, _ = tags(t, 24, ch - 40, stack, cw - 48, d0 + 0.25)
    body = (f'<g class="up" {dl(d0)}>'
            f'<rect x="24" y="24" width="32" height="20" rx="3" fill="none" stroke="{t["rule"]}"/>'
            f'<text x="40" y="38.5" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t["ink"]}">P{i + 1}</text>'
            f'{tag}'
            f'<text x="24" y="76" font-family="{DISPLAY}" font-weight="{DW}" font-size="{fit(title, cw - 80, 21, DW)}" fill="{t["ink"]}">{escape(title)} '
            f'<tspan font-family="{MONO}" font-size="13" fill="{t["muted"]}">↗</tspan></text>'
            f'<text x="24" y="92" font-family="{MONO}" font-size="9.5" letter-spacing=".6" fill="{t["muted"]}">{escape(repo)}</text>'
            f'{text}</g>{tg}')
    write(f"slot-{key}", theme, 440, ch + stagger + 12, body, f"P{i + 1} {title}: {desc} Stack: {', '.join(stack)}.",
          left=6 if right_col else 0, top=stagger if right_col else 0, bottom=12 if right_col else 12 + stagger,
          card_w=cw, card_h=ch)


if __name__ == "__main__":
    for theme in THEMES:
        hero(theme)
        sectors(theme)
        strategy(theme)
        grid_section(theme)
        for i, p in enumerate(PROJECTS):
            grid_slot(theme, i, *p)
