#!/usr/bin/env python3
"""Draw the profile README cards as animated, theme-aware SVGs into cards/.

Every card is written twice, <name>-light.svg and <name>-dark.svg; the README picks one with
<picture> + prefers-color-scheme. Text content lives in PROFILE / FOCUS / PROJECTS below;
numbers (languages, repo count, live apps, stars) come from data/github.json.
Set STATIC=1 to render without animation (handy for screenshots).
"""
import base64
import json
import os
from html import escape

from PIL import ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "cards")
FONT_DIR = os.path.join(ROOT, "fonts")
DATA = json.load(open(os.path.join(ROOT, "data", "github.json"), encoding="utf-8"))

# ---- content ------------------------------------------------------------------------------
PROFILE = {
    "handle": "manidharc7",
    "name": "Manidhar Reddy",
    "role": "Full-stack & ML engineer",
    # the hero types these out in turn, on a loop
    "roles": ["Full-stack & ML engineer", "I train explainable models", "I ship React + Spring apps",
              "I deploy with Docker & CI"],
    "summary": ["I build full-stack products and machine learning systems,",
                "from explainable models to production web apps."],
    "tags": "FULL-STACK \u00b7 ML \u00b7 CLOUD",
    "focus": "ML systems \u00b7 Full-stack",
    "portfolio": "portfolio-manidhar-ch",
}

FOCUS = [
    ("ml", "Machine learning",
     "Explainable models, from raw data to predictions you can question.",
     ["XGBoost", "SHAP", "scikit-learn", "pandas"]),
    ("stack", "Full-stack",
     "Typed React frontends on secured APIs, with auth and roles.",
     ["React", "TypeScript", "Spring Boot", "FastAPI"]),
    ("cloud", "Cloud & DevOps",
     "Containerised services, shipped by CI rather than by hand.",
     ["Docker", "AWS", "Cloud Run", "Vercel"]),
]

# (card name, repo, title, description, stack, badge)  badge: "live", "team" or None (shows stars)
PROJECTS = [
    ("creditguard", "credit-risk-scorecard-main", "CreditGuard AI",
     "Scores credit risk with XGBoost and explains every decision with SHAP, with separate customer and staff roles.",
     ["XGBoost", "SHAP", "React", "Firebase", "Cloud Run"], None),
    ("finctrl", "AI-Finance-Controller", "FINCTRL",
     "AI finance controller: multi-source reconciliation, exception detection and cash forecasting.",
     ["FastAPI", "React", "TypeScript", "Tailwind"], "live"),
    ("journal", "Research_jornal_management_fullstack", "Research Journal Manager",
     "Paper submission and review platform with JWT auth, role-based workflows and Dockerised deploys.",
     ["Spring Boot", "MySQL", "React", "Docker"], None),
    ("valuation", "ISI-2026-Group1-Property-Valuation", "AI Property Valuation",
     "House-price models (Random Forest, R\u00b2 0.92) with an LLM that explains each valuation in plain English.",
     ["scikit-learn", "pandas", "Groq LLM"], "team"),
]

# ---- look ---------------------------------------------------------------------------------
THEMES = {
    "light": dict(bg="#fbfbf8", dot="#e2e2da", ink="#111418", soft="#3b4048", muted="#6b7280",
                  rule="#e3e3dc", accent="#059669", chip="#f0f0ea", chip_ink="#3b4048",
                  langs=["#059669", "#6366f1", "#f59e0b", "#e11d48", "#0ea5e9", "#a3a3a3"]),
    "dark": dict(bg="#0c1015", dot="#1b222c", ink="#eef2f6", soft="#c3cad3", muted="#8590a0",
                 rule="#232b36", accent="#34d399", chip="#151c25", chip_ink="#c3cad3",
                 langs=["#34d399", "#818cf8", "#fbbf24", "#fb7185", "#38bdf8", "#6b7280"]),
}
W = 880
SANS = "'Space Grotesk', system-ui, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, monospace"
STATIC = bool(os.environ.get("STATIC"))

CSS = """
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes growx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}
.up{opacity:0;animation:up .7s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.fd{opacity:0;animation:fade .8s ease-out both}
.gx{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:growx .9s cubic-bezier(.2,.7,.2,1) both}
.dr{stroke-dasharray:400;stroke-dashoffset:400;animation:draw 1.4s ease-out both}
.bl{animation:blink 1.1s step-end infinite}
.pl{animation:pulse 2s ease-in-out infinite}
.rm{display:none}
@media (prefers-reduced-motion:reduce){.deco,.typer{display:none}.rm{display:inline}.up,.fd,.gx,.dr,.bl,.pl{animation:none!important;opacity:1!important;transform:none!important;stroke-dashoffset:0!important}}
"""
STATIC_CSS = ".up,.fd,.gx,.dr,.bl,.pl{animation:none!important;opacity:1!important;transform:none!important;stroke-dashoffset:0!important}"


def _font_css():
    out = []
    for family, fn in (("Space Grotesk", "SpaceGrotesk.ttf"), ("JetBrains Mono", "JetBrainsMono.ttf")):
        b64 = base64.b64encode(open(os.path.join(FONT_DIR, fn), "rb").read()).decode()
        out.append(f"@font-face{{font-family:'{family}';font-weight:300 700;"
                   f"src:url(data:font/ttf;base64,{b64}) format('truetype')}}")
    return "".join(out)


FONT_CSS = _font_css()
_measure = {}


def text_width(text, size, weight=400, mono=False):
    """Width of text in px, measured with the same font files the cards embed."""
    if mono:
        return len(text) * size * 0.6  # JetBrains Mono advance is 600/1000 em
    key = (size, weight)
    if key not in _measure:
        f = ImageFont.truetype(os.path.join(FONT_DIR, "SpaceGrotesk.ttf"), size * 10)
        f.set_variation_by_axes([weight])
        _measure[key] = f
    return _measure[key].getlength(text) / 10


def wrap(text, max_px, size, weight=400):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and text_width(trial, size, weight) > max_px:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def smil(markup):
    """Looping SMIL animation; dropped in STATIC renders."""
    return "" if STATIC else markup


def border_trace(t, w, h, delay, dur=9):
    """A short accent light that keeps travelling around the card's edge."""
    return smil(f'<rect class="deco" x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="none" stroke="{t["accent"]}" '
                f'stroke-width="1.5" stroke-linecap="round" pathLength="100" stroke-dasharray="7 93" opacity=".85">'
                f'<animate attributeName="stroke-dashoffset" from="100" to="0" dur="{dur}s" begin="{delay}s" repeatCount="indefinite"/></rect>')


def typewriter(t, x, y, phrases, size, weight, color, begin=1.0):
    """Types each phrase character by character, holds it, erases it, then moves on; loops forever."""
    if STATIC:
        w = text_width(phrases[0], size, weight)
        return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(phrases[0])}</text>'
                f'<rect x="{x + w + 4:.1f}" y="{y - 19}" width="11" height="22" fill="{color}"/>')
    TYPE, ERASE, HOLD, GAP = 0.07, 0.03, 2.2, 0.35
    events, clock = [], 0.0  # (time, phrase index, visible width)
    for i, ph in enumerate(phrases):
        for n in range(len(ph) + 1):
            events.append((clock, i, text_width(ph[:n], size, weight)))
            clock += TYPE
        clock += HOLD
        for n in range(len(ph) - 1, -1, -1):
            events.append((clock, i, text_width(ph[:n], size, weight)))
            clock += ERASE
        clock += GAP
    total = clock
    out = []
    for i, ph in enumerate(phrases):
        times, widths = [0.0], [0.0]
        for tm, j, w in events:
            if j == i:
                times.append(tm / total)
                widths.append(w)
        times.append(min(times[-1] + 0.0001, 0.9999)); widths.append(0.0)
        kt = ";".join(f"{v:.5f}" for v in times)
        vals = ";".join(f"{v + (2 if v else 0):.1f}" for v in widths)
        out.append(f'<clipPath id="tw{i}"><rect x="{x - 2}" y="{y - 30}" height="40" width="0">'
                   f'<animate attributeName="width" calcMode="discrete" values="{vals}" keyTimes="{kt}" dur="{total:.2f}s" begin="{begin}s" repeatCount="indefinite"/></rect></clipPath>'
                   f'<text clip-path="url(#tw{i})" x="{x}" y="{y}" font-family="{SANS}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(ph)}</text>')
    kt = ";".join(f"{tm / total:.5f}" for tm, _, _ in events)
    xs = ";".join(f"{x + w + 4:.1f}" for _, _, w in events)
    cursor = (f'<rect class="bl" x="{x + 4}" y="{y - 19}" width="11" height="22" fill="{color}">'
              f'<animate attributeName="x" calcMode="discrete" values="{xs}" keyTimes="{kt}" dur="{total:.2f}s" begin="{begin}s" repeatCount="indefinite"/></rect>')
    plain = f'<text class="rm" x="{x}" y="{y}" font-family="{SANS}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(phrases[0])}</text>'
    return f'<g class="typer">{"".join(out)}{cursor}</g>{plain}'


def dl(s):
    return f'style="animation-delay:{s:.2f}s"'


def svg(name, theme, w, h, body, label, pad_left=0, pad_right=0, pad_bottom=12):
    """Wrap a card body; padding is transparent space so cards tile with even gaps in the README."""
    t = THEMES[theme]
    cw, ch = w - pad_left - pad_right, h - pad_bottom
    grid = (f'<pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse">'
            + smil('<animateTransform attributeName="patternTransform" type="translate" from="0 0" to="20 20" dur="14s" repeatCount="indefinite"/>')
            + f'<circle cx="2" cy="2" r="1" fill="{t["dot"]}"/></pattern>')
    frame = (f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="16" fill="{t["bg"]}" stroke="{t["rule"]}"/>'
             f'<rect x=".5" y=".5" width="{cw - 1}" height="{ch - 1}" rx="16" fill="url(#g)"/>')
    css = FONT_CSS + CSS + (STATIC_CSS if STATIC else "")
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title><style>{css}</style>'
           f'<defs>{grid}</defs><g transform="translate({pad_left} 0)">{frame}{body}</g></svg>')
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}-{theme}.svg")
    open(path, "w", encoding="utf-8").write(doc)
    print(f"wrote cards/{name}-{theme}.svg ({len(doc) // 1024} KB)")


def header(t, x, y, label, right=None, right_x=None, delay=0.0):
    out = f'<text class="fd" {dl(delay)} x="{x}" y="{y}" font-family="{MONO}" font-size="11" letter-spacing="1.5" fill="{t["muted"]}">{escape(label)}</text>'
    if right:
        out += (f'<text class="fd" {dl(delay)} x="{right_x}" y="{y}" text-anchor="end" font-family="{MONO}" '
                f'font-size="11" letter-spacing="1.5" fill="{t["muted"]}">{escape(right)}</text>')
    return out


def chips(t, x, y, items, max_w, delay):
    """Pill tags that wrap onto a second row; returns (svg, bottom y)."""
    out, cx, cy = [], x, y
    for i, item in enumerate(items):
        w = text_width(item, 11, mono=True) + 16
        if cx + w > x + max_w and cx > x:
            cx, cy = x, cy + 28
        out.append(f'<g class="up" {dl(delay + i * 0.06)}><rect x="{cx:.1f}" y="{cy}" width="{w:.1f}" height="22" rx="11" '
                   f'fill="{t["chip"]}" stroke="{t["rule"]}"/><text x="{cx + w / 2:.1f}" y="{cy + 15}" text-anchor="middle" '
                   f'font-family="{MONO}" font-size="11" fill="{t["chip_ink"]}">{escape(item)}</text></g>')
        cx += w + 6
    return "".join(out), cy + 22


# ---- cards --------------------------------------------------------------------------------
def hero(theme):
    t, h = THEMES[theme], 300
    langs = list(DATA["languages"])[:3]
    rows = [
        ("STACK", " \u00b7 ".join(langs), t["ink"]),
        ("REPOS", f'{DATA["public_repos"]} public projects', t["ink"]),
        ("LIVE", f'{len(DATA["live_apps"])} apps deployed', t["ink"]),
        ("PORTFOLIO", f'{PROFILE["portfolio"]} \u2197', t["accent"]),
    ]
    spec = []
    for i, (k, v, color) in enumerate(rows):
        y = 96 + i * 46
        spec.append(
            f'<g class="up" {dl(0.6 + i * 0.12)}>'
            f'<text x="556" y="{y}" font-family="{MONO}" font-size="10.5" letter-spacing="1.5" fill="{t["muted"]}">{k}</text>'
            f'<text x="556" y="{y + 19}" font-family="{SANS}" font-weight="500" font-size="15" fill="{color}">{escape(v)}</text></g>'
            + (f'<rect class="gx" {dl(0.7 + i * 0.12)} x="556" y="{y + 31}" width="284" height="1" fill="{t["rule"]}"/>' if i < len(rows) - 1 else "")
        )
    summary = "".join(
        f'<text class="up" {dl(0.45 + i * 0.08)} x="40" y="{216 + i * 23}" font-family="{SANS}" font-size="15.5" fill="{t["soft"]}">{escape(s)}</text>'
        for i, s in enumerate(PROFILE["summary"]))
    body = f"""
<circle class="pl" cx="45" cy="40" r="4" fill="{t['accent']}"/>
{header(t, 56, 44, PROFILE['handle'], PROFILE['tags'], 840)}
<rect class="gx" {dl(0.1)} x="40" y="60" width="800" height="1" fill="{t['rule']}"/>
<rect x="524" y="76" width="1" height="196" fill="{t['rule']}" class="fd" {dl(0.5)}/>
<text class="up" {dl(0.15)} x="38" y="140" font-family="{SANS}" font-weight="700" font-size="56" letter-spacing="-1.5" fill="{t['ink']}">{escape(PROFILE['name'])}</text>
<g class="up" {dl(0.3)}>{typewriter(t, 40, 178, PROFILE['roles'], 24, 500, t['accent'])}</g>
{summary}
{''.join(spec)}
{border_trace(t, W, h, 1.5, 12)}
"""
    svg("hero", theme, W, h + 12, body, f"{PROFILE['name']}, {PROFILE['role']}. {' '.join(PROFILE['summary'])}")


def icon(kind, t, x, y, delay):
    a, m = t["accent"], t["muted"]
    if kind == "ml":  # a small 3-layer network
        layers = [[(x + 4, y + 8), (x + 4, y + 28)], [(x + 20, y + 2), (x + 20, y + 18), (x + 20, y + 34)], [(x + 36, y + 18)]]
        lines = "".join(f'<line class="dr" {dl(delay)} x1="{p[0]}" y1="{p[1]}" x2="{q[0]}" y2="{q[1]}" stroke="{m}" stroke-width="1.2"/>'
                        for la, lb in zip(layers, layers[1:]) for p in la for q in lb)
        dots = "".join(f'<circle class="up" {dl(delay + 0.3)} cx="{px}" cy="{py}" r="3.5" fill="{a}"/>' for la in layers for px, py in la)
        # signals flowing input -> hidden -> output
        routes = [(layers[0][0], layers[1][0]), (layers[0][1], layers[1][2]), (layers[0][0], layers[1][1])]
        pulses = "".join(smil(
            f'<circle class="deco" r="2" fill="{a}" opacity=".9"><animateMotion dur="2.4s" begin="{1.5 + k * 0.8}s" repeatCount="indefinite" '
            f'path="M{p[0]} {p[1]} L{q[0]} {q[1]} L{layers[2][0][0]} {layers[2][0][1]}"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" dur="2.4s" begin="{1.5 + k * 0.8}s" repeatCount="indefinite"/></circle>')
            for k, (p, q) in enumerate(routes))
        return lines + dots + pulses
    if kind == "stack":  # three layers: UI, API, data, bobbing in turn
        return "".join(f'<g>' + smil(f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0;0 0" '
                                       f'keyTimes="0;.15;.3;1" dur="2.4s" begin="{1.5 + (2 - i) * 0.25}s" repeatCount="indefinite"/>')
                       + f'<rect class="up" {dl(delay + i * 0.12)} x="{x + i * 4}" y="{y + 26 - i * 12}" width="{32 - i * 4}" height="9" rx="2.5" '
                       f'fill="{a if i == 2 else "none"}" stroke="{a}" stroke-width="1.4"/></g>' for i in range(3))
    # cloud: containers and a deploy arrow
    order = [0, 1, 3, 2]  # containers light up clockwise
    boxes = "".join(f'<rect class="up" {dl(delay + i * 0.1)} x="{x + (i % 2) * 14}" y="{y + 6 + (i // 2) * 14}" width="11" height="11" rx="2" '
                    f'fill="{a}" fill-opacity="{1 if i == 0 else 0}" stroke="{a}" stroke-width="1.4">'
                    + smil(f'<animate attributeName="fill-opacity" values="0;1;1;0;0" keyTimes="0;.08;.3;.4;1" dur="3.2s" '
                           f'begin="{1.5 + order.index(i) * 0.8}s" repeatCount="indefinite"/>')
                    + '</rect>' for i in range(4))
    arrow = (f'<g>' + smil('<animateTransform attributeName="transform" type="translate" values="0 0;4 0;0 0" dur="1.6s" repeatCount="indefinite"/>')
             + f'<path class="dr" {dl(delay + 0.3)} d="M{x + 30} {y + 19} h8 m-4 -4 l4 4 l-4 4" fill="none" stroke="{m}" stroke-width="1.4"/></g>')
    return boxes + arrow


def focus(theme):
    t, col_w, cols, bottom = THEMES[theme], 250, [], 0
    for i, (kind, title, desc, tools) in enumerate(FOCUS):
        x, d0 = 40 + i * 280, 0.2 + i * 0.15
        lines = wrap(desc, col_w, 13.5)
        text = "".join(f'<text class="up" {dl(d0 + 0.2)} x="{x}" y="{150 + j * 20}" font-family="{SANS}" font-size="13.5" fill="{t["soft"]}">{escape(l)}</text>'
                       for j, l in enumerate(lines))
        tags, end = chips(t, x, 150 + len(lines) * 20, tools, col_w, d0 + 0.4)
        bottom = max(bottom, end)
        cols.append(icon(kind, t, x, 62, d0)
                    + f'<text class="up" {dl(d0 + 0.1)} x="{x}" y="124" font-family="{SANS}" font-weight="600" font-size="19" fill="{t["ink"]}">{escape(title)}</text>'
                    + text + tags)
    body = header(t, 40, 40, "01 \u2014 WHAT I DO") + "".join(cols) + border_trace(t, W, bottom + 34, 3.5, 12)
    svg("focus", theme, W, bottom + 34 + 12, body, "What I do: " + "; ".join(f"{f[1]}: {f[2]}" for f in FOCUS))


def languages(theme):
    t, h = THEMES[theme], 172
    langs = list(DATA["languages"].items())
    total = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = sum(v for _, v in langs[5:])
    if rest:
        top.append(("Other", rest))
    x, bar, legend, lx = 40.0, [], [], 40.0
    for i, (lang, v) in enumerate(top):
        w = 800 * v / total
        color = t["langs"][min(i, len(t["langs"]) - 1)]
        bar.append(f'<rect class="gx" {dl(0.3 + i * 0.1)} x="{x:.1f}" y="66" width="{max(w - 3, 2):.1f}" height="12" rx="3" fill="{color}"/>')
        pct = f"{100 * v / total:.0f}%" if v / total >= 0.01 else "<1%"
        label_w = text_width(lang, 13.5, 500)
        legend.append(f'<g class="up" {dl(0.6 + i * 0.08)}><circle cx="{lx + 5}" cy="{112}" r="5" fill="{color}"/>'
                      f'<text x="{lx + 16}" y="{117}" font-family="{SANS}" font-weight="500" font-size="13.5" fill="{t["ink"]}">{escape(lang)}</text>'
                      f'<text x="{lx + 22 + label_w:.1f}" y="{117}" font-family="{MONO}" font-size="12" fill="{t["muted"]}">{escape(pct)}</text></g>')
        lx += 22 + label_w + text_width(pct, 12, mono=True) + 26
        x += w
    bar_shape = "".join(bar).replace(' class="gx"', "")  # same rects, without the entrance animation
    note = f'+ {DATA["notebook_repos"]} Jupyter notebook projects in data science and ML'
    body = (header(t, 40, 40, "02 \u2014 CODE BY LANGUAGE", f'{DATA["public_repos"]} REPOS \u00b7 REFRESHED DAILY', 840)
            + "".join(bar)
            + smil(f'<defs><linearGradient id="sw"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                   f'<stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                   f'<clipPath id="barclip">{bar_shape}</clipPath></defs>'
                   f'<g class="deco" clip-path="url(#barclip)"><rect x="-120" y="60" width="120" height="24" fill="url(#sw)">'
                   f'<animate attributeName="x" values="-120;960;960" keyTimes="0;.45;1" dur="5s" begin="1.8s" repeatCount="indefinite"/></rect></g>')
            + "".join(legend)
            + f'<text class="fd" {dl(1.1)} x="40" y="150" font-family="{MONO}" font-size="11.5" fill="{t["muted"]}">{escape(note)}</text>')
    svg("languages", theme, W, h + 12, body,
        "Code by language: " + ", ".join(f"{k} {100 * v / total:.0f}%" for k, v in top) + ". " + note)


def section(theme, label):
    t = THEMES[theme]
    rule_x = 2 + text_width(label, 11, mono=True) + len(label) * 1.5 + 14  # label width incl. letter-spacing
    body = (f'<text class="fd" x="2" y="30" font-family="{MONO}" font-size="11" letter-spacing="1.5" fill="{t["muted"]}">{escape(label)}</text>'
            f'<rect class="gx" {dl(0.2)} x="{rule_x:.0f}" y="26" width="{W - rule_x:.0f}" height="1" fill="{t["rule"]}"/>')
    # section strips are borderless, so skip the card frame
    css = FONT_CSS + CSS + (STATIC_CSS if STATIC else "")
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="44" viewBox="0 0 {W} 44" role="img" '
           f'aria-label="{escape(label)}"><title>{escape(label)}</title><style>{css}</style>{body}</svg>')
    open(os.path.join(OUT, f"section-work-{theme}.svg"), "w", encoding="utf-8").write(doc)


def project(theme, i, key, repo, title, desc, stack, badge):
    t, cw, h = THEMES[theme], 434, 216
    stars = DATA["stars"].get(repo, 0)
    if badge == "live":
        right = (f'<circle class="pl" cx="{cw - 64}" cy="36" r="4" fill="{t["accent"]}"/>'
                 + smil(f'<circle class="deco" cx="{cw - 64}" cy="36" r="4" fill="none" stroke="{t["accent"]}" stroke-width="1.5">'
                        f'<animate attributeName="r" values="4;13" dur="1.8s" repeatCount="indefinite"/>'
                        f'<animate attributeName="opacity" values=".8;0" dur="1.8s" repeatCount="indefinite"/></circle>')
                 + f'<text x="{cw - 24}" y="40" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="1.5" fill="{t["accent"]}">LIVE</text>')
    elif badge == "team":
        right = f'<text x="{cw - 24}" y="40" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="1.5" fill="{t["muted"]}">TEAM PROJECT</text>'
    else:
        right = (f'<text x="{cw - 24}" y="40" text-anchor="end" font-family="{MONO}" font-size="11" fill="{t["muted"]}">\u2605 {stars}</text>'
                 if stars else "")
    d0 = 0.15 + i * 0.12
    lines = wrap(desc, cw - 48, 14)
    text = "".join(f'<text x="24" y="{104 + j * 21}" font-family="{SANS}" font-size="14" fill="{t["soft"]}">{escape(l)}</text>'
                   for j, l in enumerate(lines))
    tags, _ = chips(t, 24, h - 46, stack, cw - 48, d0 + 0.3)
    body = (f'<g class="up" {dl(d0)}>'
            f'<text x="24" y="40" font-family="{MONO}" font-size="11" letter-spacing="1.5" fill="{t["accent"]}">P/{i + 1:02d}</text>{right}'
            f'<text x="24" y="74" font-family="{SANS}" font-weight="600" font-size="22" fill="{t["ink"]}">{escape(title)} '
            f'<tspan font-family="{MONO}" font-size="15" fill="{t["muted"]}">\u2197</tspan></text>{text}</g>{tags}'
            + border_trace(t, cw, h, 2 + i * 1.7, 10))  # staggered so the four lights never line up
    left_col = i % 2 == 0
    svg(f"project-{key}", theme, 440, h + 12, body, f"{title}: {desc} Stack: {', '.join(stack)}.",
        pad_left=0 if left_col else 6, pad_right=6 if left_col else 0)


if __name__ == "__main__":
    for theme in THEMES:
        hero(theme)
        focus(theme)
        languages(theme)
        section(theme, "03 \u2014 SELECTED WORK")
        for i, p in enumerate(PROJECTS):
            project(theme, i, *p)
