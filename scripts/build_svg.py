#!/usr/bin/env python3
"""Build the crimson-maple / golden-earth profile as animated SVGs.

Visual source: the uploaded painting of a golden-armoured knight resting in a
crimson maple tree above a misty teal valley.  Palette: warm ivory and antique
parchment, muted gold, warm brown, soft teal, crimson maple accents and deep
espresso text.  Light theme only.

Outputs (assets/):
  hero.svg                 banner: uploaded painting in an arched frame plus the name
  divider.svg              ornamental separator with the personal crest
  social-<key>.svg         social link pills (GitHub, LinkedIn, Gmail, Instagram)
  h-projects.svg           Projects heading
  h-tools.svg              Tools heading
  repo-reconx.svg          RECONX card (topographic map and nodes)
  repo-honeytrace.svg      HONEYTRACE card (honeycomb and bee)
  repo-redfence.svg        REDFENCE card (lacquer shield and circuit traces)
  tools.svg                two-row animated tool chip marquee
  footer.svg               closing landscape (no text)

All text is converted to outlines with fontTools.  Motion is CSS/SMIL only.
Usage: work/.venv/bin/python scripts/build_svg.py
"""
from __future__ import annotations

import base64
import math
import pathlib
import random
import re

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
ICONS = ROOT / "tools" / "icons"
HERO_ART = ROOT / "tools" / "hero-art.jpg"
OUT = ROOT / "assets"

# ---- palette (extracted from the uploaded banner, lifted for a light theme) --
IVORY = "#F5EEE1"
PAPER = "#EADFCB"
PARCH = "#E2D2B5"
SAND = "#D8C3A0"
GOLD = "#B8934F"
GOLD_LIGHT = "#D9B978"
GOLD_DEEP = "#8E6F38"
BROWN = "#7A5A44"
ESPRESSO = "#33241E"
CHARCOAL = "#4A3A32"
CRIMSON = "#A73B43"
CRIMSON_DEEP = "#7C2732"
ROSE = "#CE6A6A"
BLUSH = "#E3B4AC"
TEAL = "#4F7078"
TEAL_LIGHT = "#9BB3B4"
MUTED = "#7D6A58"
PRIMARY = ESPRESSO

FONT_FILES = {
    "mincho": "ShipporiMincho.ttf",
    "gothic": "ZenKaku.ttf",
    "mono": "JetBrainsMono.ttf",
}
FONT_PREFIX = {"mincho": "c", "gothic": "n", "mono": "m"}

_CACHE = {}
PHOTO_URI = "data:image/jpeg;base64," + base64.b64encode(HERO_ART.read_bytes()).decode()


def font_data(name):
    if name not in _CACHE:
        f = TTFont(str(FONTS / FONT_FILES[name]))
        _CACHE[name] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"])
    return _CACHE[name]


class Svg:
    """Small SVG document builder with shared outlined glyphs and icon defs."""

    def __init__(self, w, h, title, extra_defs=""):
        self.w, self.h, self.title = w, h, title
        self.defs = [extra_defs] if extra_defs else []
        self.css = []
        self.body = []
        self.glyphs = {}
        self.icons = {}

    def add(self, *markup):
        self.body.extend(markup)

    def css_add(self, text):
        self.css.append(text)

    def _glyph(self, font, ch):
        f, gs, cmap, upm, hmtx = font_data(font)
        gname = cmap.get(ord(ch))
        if gname is None:
            return None, 0
        gid = f"{FONT_PREFIX[font]}{ord(ch):x}"
        adv = hmtx[gname][0]
        if gid not in self.glyphs:
            pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}")
            gs[gname].draw(pen)
            self.glyphs[gid] = pen.getCommands()
        return gid, adv

    def text_width(self, font, text, size, tracking=0.0):
        f, gs, cmap, upm, hmtx = font_data(font)
        pen = 0.0
        for ch in text:
            gname = cmap.get(ord(ch))
            adv = hmtx[gname][0] if gname is not None else upm * 0.3
            pen += adv
        return pen * size / upm + tracking * max(len(text) - 1, 0)

    def wrap(self, font, text, size, max_w, tracking=0.0):
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if cur and self.text_width(font, trial, size, tracking) > max_w:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        if cur:
            lines.append(cur)
        return lines

    def text(self, font, text, x, y, size, fill=PRIMARY, tracking=0.0, anchor="start",
             opacity=None, cls="", attrs=""):
        f, gs, cmap, upm, hmtx = font_data(font)
        k = size / upm
        total = self.text_width(font, text, size, tracking)
        if anchor == "middle":
            x -= total / 2
        elif anchor == "end":
            x -= total
        uses = []
        pen = 0.0
        track_u = tracking / k
        first = True
        for ch in text:
            gid, adv = self._glyph(font, ch)
            if not first:
                pen += track_u
            if gid is not None and ch != " ":
                uses.append(f'<use href="#{gid}" x="{pen:.0f}"/>')
            pen += adv
            first = False
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        cl = f' class="{cls}"' if cls else ""
        at = (" " + attrs) if attrs else ""
        return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})" fill="{fill}"{op}{cl}{at}>'
                + "".join(uses) + "</g>")

    def icon(self, slug, x, y, size, color, viewbox=24):
        """Monochrome vector icon (Simple Icons paths or a small custom mark)."""
        k = size / 24
        if slug == "nmap":
            return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})" fill="none" stroke="{color}" '
                    f'stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="8.3"/>'
                    f'<path d="M12 1.4v4M12 18.6v4M1.4 12h4M18.6 12h4"/>'
                    f'<circle cx="12" cy="12" r="2.8" fill="{color}" stroke="none"/></g>')
        if slug == "nuclei":
            return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})" fill="none" stroke="{color}">'
                    f'<circle cx="12" cy="12" r="8.6" stroke-width="1.7"/>'
                    f'<circle cx="12" cy="12" r="4.7" stroke-width="1.7" stroke-opacity=".72"/>'
                    f'<circle cx="12" cy="12" r="1.9" fill="{color}" stroke="none"/></g>')
        svg = (ICONS / f"{slug}.svg").read_text()
        ds = re.findall(r'<path[^>]*\bd="([^"]+)"', svg)
        out = [f'<g transform="translate({x:.2f} {y:.2f}) scale({size / viewbox:.5f})" fill="{color}">']
        for i, d in enumerate(ds):
            gid = f"i-{slug}" if len(ds) == 1 else f"i-{slug}-{i}"
            if gid not in self.glyphs:
                self.glyphs[gid] = d
            out.append(f'<use href="#{gid}"/>')
        out.append("</g>")
        return "".join(out)

    def render(self):
        glyph_defs = "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in sorted(self.glyphs.items()))
        defs = glyph_defs + "".join(self.defs)
        css = "".join(self.css)
        title = self.title.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img" aria-label="{title}">'
                f"<title>{title}</title>"
                + (f"<defs>{defs}</defs>" if defs else "")
                + (f"<style>{css}</style>" if css else "")
                + "".join(self.body) + "</svg>\n")


# ---- shared helpers ---------------------------------------------------------
def ridge(fn, close_y, x0=-10, x1=None, step=6):
    x1 = x1 if x1 is not None else 1210
    pts = " L".join(f"{x} {fn(x):.1f}" for x in range(x0, x1 + 1, step))
    return f"M{x0} {close_y} L{pts} L{x1} {close_y} Z"


def ridge_line(fn, x0=0, x1=1200, step=6):
    return "M" + " L".join(f"{x} {fn(x):.1f}" for x in range(x0, x1 + 1, step))


def mountain_fn(base, peaks):
    def fn(x):
        h = max(p * max(0.0, 1 - abs(x - c) / sp) ** 1.45 for c, p, sp in peaks)
        return base - h - 1.8 * math.sin(x / 41) - 0.9 * math.sin(x / 15 + 1)
    return fn


def stops(pairs):
    return "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in pairs)


MAPLE = ("M0 -10 L2.2 -4.4 L7 -6.8 L4.6 -2 L9.8 0 L4.6 1.4 L6.6 5.6 L2.2 3.6 L0 9.6 "
         "L-2.2 3.6 L-6.6 5.6 L-4.6 1.4 L-9.8 0 L-4.6 -2 L-7 -6.8 L-2.2 -4.4 Z "
         "M0 8 L1 13 L-1 13 Z")


def leaves_layer(items, fill):
    """items: (x, y, cls, delay, scale, rot)."""
    out = []
    for x, y, cls, delay, sc, rot in items:
        inner = (f'<path class="pt {cls}" d="{MAPLE}" '
                 f'style="animation-delay:{delay:.1f}s" transform="rotate({rot})"/>')
        if sc != 1:
            inner = f'<g transform="scale({sc})">{inner}</g>'
        out.append(f'<g transform="translate({x} {y})">{inner}</g>')
    return f'<g fill="{fill}">' + "".join(out) + "</g>"


def sakura_blossom(x, y, s, rot=0.0, opacity=0.95):
    petals = "".join(
        f'<path d="M0 -2.2 C3.2 -4.4 4.4 -8.4 0 -10.2 C-4.4 -8.4 -3.2 -4.4 0 -2.2Z" '
        f'transform="rotate({i * 72})"/>' for i in range(5))
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f}) scale({s:.2f})" opacity="{opacity}">'
            f'<g fill="{BLUSH}">{petals}</g>'
            f'<circle r="1.9" fill="{GOLD}"/></g>')


def leaf_cluster(cx, cy, r, n=12, spread=118, rot=0.0, color=GOLD_DEEP):
    lines = []
    for i in range(n):
        a = math.radians(rot - spread / 2 + spread * i / (n - 1))
        x1, y1 = cx + math.cos(a) * r, cy + math.sin(a) * r
        mx, my = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
        lines.append(f'<path d="M{cx:.1f} {cy:.1f} Q{mx + 2:.1f} {my - 1:.1f} {x1:.1f} {y1:.1f}"/>')
    return f'<g fill="none" stroke="{color}" stroke-width="1.25" stroke-linecap="round">' + "".join(lines) + "</g>"


def grain(seed, n, x0, x1, y0, y1, color=GOLD_DEEP, opacity=0.3, rmax=0.9):
    rng = random.Random(seed)
    dots = "".join(f'<circle cx="{rng.uniform(x0, x1):.0f}" cy="{rng.uniform(y0, y1):.0f}" '
                   f'r="{rng.uniform(.35, rmax):.1f}"/>' for _ in range(n))
    return f'<g fill="{color}" opacity="{opacity}">{dots}</g>'


def seigaiha(x0, x1, y, r, rows, color, opacity, sw=1.1):
    """Japanese wave pattern: overlapping rows of concentric arcs."""
    out = []
    for row in range(rows):
        yy = y - row * r * 0.5
        off = r if row % 2 else 0
        x = x0 - r + off
        while x < x1 + r:
            for k in range(3):
                rr = r * (1 - k * 0.3)
                out.append(f'<path d="M{x - rr:.1f} {yy:.1f} A{rr:.1f} {rr:.1f} 0 0 1 {x + rr:.1f} {yy:.1f}"/>')
            x += 2 * r
    return f'<g fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{sw}">' + "".join(out) + "</g>"


def asanoha(cx, cy, r, color=GOLD_DEEP, opacity=0.14, sw=1.0):
    """Subtle hemp-leaf star lattice used as a background pattern."""
    lines = []
    for i in range(6):
        a = math.radians(i * 60)
        x1, y1 = cx + math.cos(a) * r, cy + math.sin(a) * r
        x2, y2 = cx + math.cos(a + math.pi / 3) * r, cy + math.sin(a + math.pi / 3) * r
        lines.append(f'<path d="M{cx:.1f} {cy:.1f} L{x1:.1f} {y1:.1f}"/>')
        lines.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"/>')
    return (f'<g fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{sw}" '
            f'stroke-linejoin="round">' + "".join(lines) + "</g>")


def torii(x, y, s, color=BROWN, opacity=0.9):
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="{color}" opacity="{opacity}">'
            '<path d="M-42 -78 C-26 -73 26 -73 42 -78 L44 -68 C26 -63 -26 -63 -44 -68 Z"/>'
            '<rect x="-34" y="-64" width="68" height="6" rx="2"/>'
            '<rect x="-29" y="-58" width="6" height="58"/>'
            '<rect x="23" y="-58" width="6" height="58"/>'
            '<rect x="-36" y="-42" width="72" height="5" rx="1.5"/>'
            '<rect x="-15" y="-58" width="4" height="8"/>'
            '<rect x="11" y="-58" width="4" height="8"/></g>')


def emblem(cx, cy, r, ring=True):
    """Circular crest: crimson sun, golden mountain and teal water."""
    cid = f"em{int(cx)}_{int(cy)}_{int(r)}"
    out = [f'<g transform="translate({cx:.1f} {cy:.1f})">'
           f'<clipPath id="{cid}"><circle r="{r:.1f}"/></clipPath>'
           f'<circle r="{r:.1f}" fill="{IVORY}"' + (f' stroke="{GOLD}" stroke-width="1.2"' if ring else "") + '/>'
           f'<g clip-path="url(#{cid})">'
           f'<circle cx="{r * 0.1:.1f}" cy="{-r * 0.24:.1f}" r="{r * 0.46:.1f}" fill="{CRIMSON}" opacity=".88"/>'
           f'<path d="M{-r:.1f} {r * 0.22:.1f} L{-r * 0.36:.1f} {-r * 0.14:.1f} L{-r * 0.1:.1f} {r * 0.1:.1f} '
           f'L{r * 0.2:.1f} {-r * 0.2:.1f} L{r * 0.46:.1f} {r * 0.04:.1f} L{r * 0.66:.1f} {-r * 0.04:.1f} L{r:.1f} {r * 0.26:.1f} Z" '
           f'fill="{ESPRESSO}" opacity=".9"/>'
           f'<path d="M{-r:.1f} {r * 0.4:.1f} Q{-r * 0.5:.1f} {r * 0.3:.1f} 0 {r * 0.4:.1f} T{r:.1f} {r * 0.4:.1f} '
           f'V{r:.1f} H{-r:.1f} Z" fill="{TEAL}" opacity=".55"/>'
           f'<path d="M{-r:.1f} {r * 0.58:.1f} q{r * 0.25:.1f} {-r * 0.1:.1f} {r * 0.5:.1f} 0 t{r * 0.5:.1f} 0" '
           f'fill="none" stroke="{IVORY}" stroke-width="1" opacity=".7"/>'
           '</g></g>']
    return "".join(out)


PETAL_CSS = """
.pt{transform-box:fill-box;transform-origin:center;opacity:0}
.p1{animation:p1 15s ease-in-out infinite}
.p2{animation:p2 19s ease-in-out infinite}
.p3{animation:p3 13s ease-in-out infinite}
.p4{animation:p4 17s ease-in-out infinite}
@keyframes p1{0%{opacity:0;transform:translate(0,0) rotate(0)}8%{opacity:.95}
  40%{transform:translate(-90px,80px) rotate(170deg)}72%{transform:translate(-150px,150px) rotate(310deg)}
  90%{opacity:.85}100%{opacity:0;transform:translate(-240px,210px) rotate(470deg)}}
@keyframes p2{0%{opacity:0;transform:translate(0,0) rotate(0)}10%{opacity:.95}
  45%{transform:translate(-60px,95px) rotate(-150deg)}78%{transform:translate(-190px,150px) rotate(-300deg)}
  90%{opacity:.8}100%{opacity:0;transform:translate(-300px,200px) rotate(-450deg)}}
@keyframes p3{0%{opacity:0;transform:translate(0,0) rotate(0)}9%{opacity:.9}
  50%{transform:translate(-110px,95px) rotate(210deg)}90%{opacity:.75}
  100%{opacity:0;transform:translate(-190px,175px) rotate(400deg)}}
@keyframes p4{0%{opacity:0;transform:translate(0,0) rotate(0)}10%{opacity:.9}
  35%{transform:translate(-45px,60px) rotate(100deg)}68%{transform:translate(-135px,115px) rotate(260deg)}
  90%{opacity:.8}100%{opacity:0;transform:translate(-230px,175px) rotate(410deg)}}
.pa{opacity:0;animation:pa 16s ease-in-out infinite}
.pb{opacity:0;animation:pb 21s ease-in-out infinite}
@keyframes pa{0%{opacity:0;transform:translate(0,0)}18%{opacity:.75}70%{opacity:.5}
  100%{opacity:0;transform:translate(-26px,-95px)}}
@keyframes pb{0%{opacity:0;transform:translate(0,0)}20%{opacity:.6}70%{opacity:.4}
  100%{opacity:0;transform:translate(30px,-120px)}}
.rp{fill:none;transform-box:fill-box;transform-origin:center;opacity:0;animation:rp 8s ease-out infinite}
@keyframes rp{0%{opacity:0;transform:scale(.15)}7%{opacity:.7}55%,100%{opacity:0;transform:scale(1)}}
.in{opacity:0;animation:in 1s cubic-bezier(.2,.7,.2,1) forwards}
@keyframes in{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.flap{transform-box:fill-box;transform-origin:50% 100%;animation:flap 1.1s ease-in-out infinite alternate}
@keyframes flap{to{transform:scaleY(-.5)}}
"""


# ---- HERO -------------------------------------------------------------------
def build_hero():
    W, H = 1200, 560
    s = Svg(W, H, "HITESH_CHOW, Cybersecurity Engineer and Researcher. A golden-armoured knight rests "
                  "in a crimson maple tree above a misty teal valley, framed in warm parchment with gold "
                  "ornaments, drifting red leaves and soft paper texture.")
    AX, AY, AW, AH = 836, 24, 330, 516
    arch = f"M{AX} 540 V205 A{AW / 2} 176 0 0 1 {AX + AW} 205 V540 Z"
    far = mountain_fn(470, [(120, 110, 280), (420, 62, 230), (690, 82, 240)])
    near = mountain_fn(492, [(60, 74, 230), (350, 50, 230), (640, 44, 220)])
    ground = lambda x: 520 - 0.018 * x - 5 * math.sin(x / 190 + .4) - 2 * math.sin(x / 58)

    s.css_add(PETAL_CSS + """
.glow{animation:glowp 8s ease-in-out infinite}
@keyframes glowp{50%{opacity:.55}}
.mist{animation:mist 44s ease-in-out infinite alternate}
@keyframes mist{from{transform:translateX(-26px)}to{transform:translateX(32px)}}
.branch{transform-box:fill-box;transform-origin:100% 0%;animation:brsway 8s ease-in-out infinite alternate}
@keyframes brsway{from{transform:rotate(-1deg)}to{transform:rotate(1.1deg)}}
.flock{animation:flock 80s linear infinite}
@keyframes flock{0%{transform:translate(0,0)}100%{transform:translate(-1420px,22px)}}
""")

    s.defs.append(
        f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#F8F2E7"), (.42, "#F2E8D6"), (.78, "#EADCC3"), (1, "#E1CFB0")])}</linearGradient>'
        f'<radialGradient id="warm"><stop offset="0" stop-color="{ROSE}" stop-opacity=".32"/>'
        f'<stop offset=".55" stop-color="{GOLD_LIGHT}" stop-opacity=".18"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="mistg"><stop offset="0" stop-color="{IVORY}" stop-opacity=".95"/>'
        f'<stop offset=".6" stop-color="{IVORY}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{IVORY}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="ground" x1="0" y1="{ground(0):.0f}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#DCC8A5"), (.6, "#C9B08A"), (1, "#B99B72")])}</linearGradient>'
        f'<linearGradient id="archfade" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{GOLD}" stop-opacity="0"/>'
        f'<stop offset=".75" stop-color="{GOLD_DEEP}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{ESPRESSO}" stop-opacity=".32"/></linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
        f'<clipPath id="arch"><path d="{arch}"/></clipPath>'
    )

    s.add('<g clip-path="url(#frame)">')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    # paper grain
    s.add(grain(7, 150, 0, W, 0, H, GOLD_DEEP, .26, .8))
    # soft enso brush ring behind the name
    s.add(f'<circle cx="356" cy="252" r="178" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".13" '
          f'stroke-width="13" stroke-linecap="round" stroke-dasharray="870 260" transform="rotate(-58 356 252)"/>')
    s.add(f'<circle cx="356" cy="252" r="192" fill="none" stroke="{CRIMSON}" stroke-opacity=".1" stroke-width="1.2"/>')
    # faint hemp-leaf lattice at the left edge
    for ax, ay in ((52, 86), (112, 86), (172, 86), (52, 150), (112, 150), (52, 426), (112, 426), (172, 426)):
        s.add(asanoha(ax, ay, 26, GOLD_DEEP, .16, 1))
    s.add(seigaiha(-20, 830, 552, 34, 4, GOLD_DEEP, .16, 1.1))

    # distant mountains and mist at the bottom
    s.add(f'<path d="{ridge(far, H, -10, 840)}" fill="{TEAL}" opacity=".26"/>')
    s.add(f'<g class="mist"><ellipse cx="300" cy="472" rx="320" ry="24" fill="url(#mistg)"/>'
          f'<ellipse cx="700" cy="480" rx="260" ry="20" fill="url(#mistg)"/></g>')
    s.add(f'<path d="{ridge(near, H, -10, 840)}" fill="{TEAL}" opacity=".36"/>')
    s.add(f'<g class="mist"><ellipse cx="470" cy="500" rx="380" ry="18" fill="url(#mistg)"/></g>')
    s.add(f'<path d="{ridge(ground, H, -10, 845)}" fill="url(#ground)"/>')
    s.add(f'<path d="{ridge_line(ground, 0, 840)}" fill="none" stroke="{GOLD_LIGHT}" stroke-width="1.4" stroke-opacity=".6"/>')
    s.add(f'<g fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".32" stroke-width="1">'
          '<path d="M-10 540 C 160 520 330 532 500 524 C 660 516 760 508 845 504"/>'
          '<path d="M-10 552 C 150 536 340 548 520 540"/></g>')
    # small torii on the left ridge and a few birds
    s.add(f'<g opacity=".82">{torii(176, 508, 0.72, BROWN)}</g>')
    birds = []
    for bx, by, sc, d in ((0, 0, .95, 0), (24, 9, .82, -.35), (44, -5, .75, -.7), (62, 11, .68, -.2)):
        birds.append(f'<g transform="translate({bx} {by}) scale({sc})">'
                     f'<path class="flap" d="M-9 0 Q-4.5 -6 0 0 Q4.5 -6 9 0" fill="none" stroke="{BROWN}" '
                     f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="animation-delay:{d}s"/></g>')
    s.add(f'<g class="flock" style="animation-delay:-30s"><g transform="translate(1310 150)" opacity=".6">'
          + "".join(birds) + "</g></g>")

    # the uploaded painting in an arched golden window
    s.add(f'<circle class="glow" cx="{AX + AW / 2}" cy="280" r="300" fill="url(#warm)"/>')
    s.add(f'<rect x="{AX - 12}" y="{AY - 6}" width="{AW + 24}" height="{AH + 14}" rx="174" fill="{ESPRESSO}" opacity=".12"/>')
    s.add(f'<image href="{PHOTO_URI}" x="{AX}" y="{AY}" width="{AW}" height="{AH}" '
          f'preserveAspectRatio="xMidYMid slice" clip-path="url(#arch)"/>')
    s.add(f'<g clip-path="url(#arch)"><rect x="{AX}" y="{AY + AH - 150}" width="{AW}" height="150" fill="url(#archfade)"/></g>')
    s.add(f'<path d="{arch}" fill="none" stroke="{ESPRESSO}" stroke-opacity=".35" stroke-width="6"/>')
    s.add(f'<path d="{arch}" fill="none" stroke="{GOLD}" stroke-width="3.2"/>')
    s.add(f'<path d="M{AX - 7} 544 V205 A{AW / 2 + 7} 183 0 0 1 {AX + AW + 7} 205 V544 Z" fill="none" '
          f'stroke="{GOLD_DEEP}" stroke-opacity=".75" stroke-width="1.3"/>')
    s.add(f'<path d="M{AX - 14} 548 V205 A{AW / 2 + 14} 190 0 0 1 {AX + AW + 14} 205 V548 Z" fill="none" '
          f'stroke="{GOLD}" stroke-opacity=".45" stroke-width="1"/>')
    # little gold corner ornaments on the window base
    s.add(f'<path d="M{AX - 14} 536 h18 M{AX - 14} 536 v-18 M{AX + AW + 14} 536 h-18 M{AX + AW + 14} 536 v-18" '
          f'fill="none" stroke="{GOLD_DEEP}" stroke-width="1.6" stroke-linecap="round"/>')
    s.add(f'<circle cx="{AX - 5}" cy="548" r="2" fill="{CRIMSON}"/><circle cx="{AX + AW + 5}" cy="548" r="2" fill="{CRIMSON}"/>')

    # crimson maple branch reaching left from the window
    br = [f'<g fill="none" stroke="{BROWN}" stroke-linecap="round">'
          f'<path d="M{AX + 4} 126 C 800 110 756 120 706 96" stroke-width="4.2"/>'
          f'<path d="M780 112 C 762 96 746 88 724 84" stroke-width="2.4"/>'
          f'<path d="M744 118 C 732 132 718 142 700 146" stroke-width="2.2"/></g>']
    for lx, ly, ls, lr, lc in ((706, 96, 1.05, -24, CRIMSON), (724, 84, .85, 18, CRIMSON_DEEP),
                               (700, 146, .8, 42, ROSE), (760, 106, .7, -8, CRIMSON)):
        br.append(f'<g transform="translate({lx} {ly}) rotate({lr}) scale({ls})" fill="{lc}">'
                  f'<path d="M0 -10 L2.2 -4.4 L7 -6.8 L4.6 -2 L9.8 0 L4.6 1.4 L6.6 5.6 L2.2 3.6 L0 9.6 '
                  f'L-2.2 3.6 L-6.6 5.6 L-4.6 1.4 L-9.8 0 L-4.6 -2 L-7 -6.8 L-2.2 -4.4 Z"/></g>')
    s.add('<g class="branch">' + "".join(br) + "</g>")

    # falling maple leaves and gold dust
    leaves = [(760, 150, "p1", -2, .8, 12), (690, 120, "p2", -8, .65, -30), (640, 320, "p3", -5, .7, 20),
              (770, 400, "p4", -12, .75, 55), (560, 160, "p2", -15, .55, -12), (700, 250, "p1", -10, .6, 38),
              (520, 430, "p3", -3, .6, -40), (800, 300, "p4", -6, .55, 15)]
    s.add(leaves_layer([l for l in leaves if l[0] < 800], CRIMSON))
    s.add(leaves_layer([(x, y + 6, c, d - 2, sc, r) for x, y, c, d, sc, r in leaves[:4]], CRIMSON_DEEP))
    s.add(leaves_layer([(x + 22, y - 18, c, d - 4, sc, r) for x, y, c, d, sc, r in leaves[4:]], ROSE))
    s.add(leaves_layer([(112, 200, "p1", -4, .6, 20), (200, 150, "p3", -12, .5, -25)], CRIMSON))
    rng = random.Random(13)
    parts = []
    for i in range(20):
        x, y = rng.uniform(40, 810), rng.uniform(170, 520)
        parts.append(f'<circle class="{"pa" if i % 2 else "pb"}" cx="{x:.0f}" cy="{y:.0f}" '
                     f'r="{rng.uniform(.8, 1.9):.1f}" style="animation-delay:-{rng.uniform(0, 18):.1f}s"/>')
    s.add(f'<g fill="{GOLD}" opacity=".58">' + "".join(parts) + "</g>")

    # text block
    s.add('<g class="in" style="animation-delay:.12s">' + emblem(86, 126, 21) + "</g>")
    s.add('<g class="in" style="animation-delay:.2s">'
          f'<path d="M126 126 H360" stroke="{GOLD}" stroke-opacity=".6" stroke-width="1"/>'
          f'<circle cx="366" cy="126" r="2.4" fill="{CRIMSON}"/></g>')
    name = "HITESH_CHOW"
    nx, ny, nsize, ntrack = 74, 256, 64, 4.2
    nw = s.text_width("mincho", name, nsize, ntrack)
    s.add('<g class="in" style="animation-delay:.3s">'
          + s.text("mincho", name, nx, ny, nsize, fill=ESPRESSO, tracking=ntrack) + "</g>")
    sx = nx + nw + 22
    s.add('<g class="in" style="animation-delay:.62s">'
          f'<rect x="{sx:.1f}" y="{ny - 36}" width="32" height="32" rx="5" fill="{CRIMSON}"/>'
          f'<rect x="{sx + 3.5:.1f}" y="{ny - 32.5}" width="25" height="25" rx="3" fill="none" stroke="{IVORY}" stroke-opacity=".6" stroke-width="1"/>'
          + s.text("mincho", "H", sx + 16, ny - 12, 22, fill=IVORY, anchor="middle") + "</g>")
    s.add('<g class="in" style="animation-delay:.5s">'
          f'<path d="M{nx + 2:.1f} {ny + 22:.1f} H{nx + 150:.1f}" stroke="{GOLD}" stroke-width="1.6" stroke-linecap="round"/>'
          f'<path d="M{nx + 162:.1f} {ny + 22:.1f} l5 -5 l5 5 l-5 5 Z" fill="{IVORY}" stroke="{GOLD_DEEP}" stroke-width="1.2"/>'
          + s.text("gothic", "Cybersecurity Engineer and Researcher", nx + 2, ny + 58, 21, fill=CHARCOAL, tracking=1.6)
          + "</g>")
    # small red seal mark bottom-left of the text block
    s.add('<g class="in" style="animation-delay:.7s">'
          + sakura_blossom(nx + 12, ny + 96, .55, 12, .8)
          + f'<path d="M{nx + 34} {ny + 96} H{nx + 118}" stroke="{CRIMSON}" stroke-opacity=".6" stroke-width="1.2" stroke-linecap="round"/>'
          + "</g>")

    s.add("</g>")
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{GOLD}" stroke-opacity=".85" stroke-width="1.4"/>')
    s.add(f'<rect x="8.5" y="8.5" width="{W - 17}" height="{H - 17}" rx="12" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".4" stroke-width="1"/>')
    s.add(f'<path d="M10 34 V14 H30 M{W - 10} 34 V14 H{W - 30} M10 {H - 34} V{H - 14} H30 M{W - 10} {H - 34} V{H - 14} H{W - 30}" '
          f'fill="none" stroke="{CRIMSON}" stroke-opacity=".75" stroke-width="1.8" stroke-linecap="round"/>')
    (OUT / "hero.svg").write_text(s.render())
    return "hero.svg"


# ---- DIVIDER ----------------------------------------------------------------
def build_divider():
    W, H = 1200, 48
    s = Svg(W, H, "Ornamental divider with a small crimson sun, gold mountain and teal wave crest emblem")
    s.css_add(".ln{stroke-dasharray:1 1;animation:ln 1.6s cubic-bezier(.6,0,.2,1) both}"
              "@keyframes ln{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
              ".em{transform-box:fill-box;transform-origin:center;animation:em 6s ease-in-out infinite alternate}"
              "@keyframes em{from{transform:scale(.98)}to{transform:scale(1.03)}}")
    s.defs.append(f'<linearGradient id="dl" gradientUnits="userSpaceOnUse" x1="24" y1="0" x2="566" y2="0">'
                  f'<stop offset="0" stop-color="{GOLD}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{GOLD}" stop-opacity=".9"/></linearGradient>'
                  f'<linearGradient id="dr" gradientUnits="userSpaceOnUse" x1="634" y1="0" x2="1176" y2="0">'
                  f'<stop offset="0" stop-color="{GOLD}" stop-opacity=".9"/>'
                  f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>')
    s.add(f'<path class="ln" d="M24 24 H566" stroke="url(#dl)" stroke-width="1.1" pathLength="1"/>')
    s.add(f'<path class="ln" d="M634 24 H1176" stroke="url(#dr)" stroke-width="1.1" pathLength="1"/>')
    s.add(f'<g class="em">{emblem(600, 24, 17)}</g>')
    s.add(f'<circle cx="578" cy="24" r="1.8" fill="{GOLD}"/><circle cx="622" cy="24" r="1.8" fill="{GOLD}"/>')
    s.add(f'<path d="M540 24 l4 -4 l4 4 l-4 4 Z" fill="{CRIMSON}" opacity=".85"/>'
          f'<path d="M648 24 l4 -4 l4 4 l-4 4 Z" fill="{CRIMSON}" opacity=".85"/>')
    (OUT / "divider.svg").write_text(s.render())
    return "divider.svg"


# ---- HEADINGS ---------------------------------------------------------------
def build_heading(key, title):
    W, H = 1200, 62
    s = Svg(W, H, f"{title} section heading")
    s.css_add(".ln{stroke-dasharray:1 1;animation:ln 1.5s cubic-bezier(.6,0,.2,1) .2s both}"
              "@keyframes ln{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
              ".in{animation:in .9s cubic-bezier(.2,.7,.2,1) both}"
              "@keyframes in{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}")
    s.defs.append(f'<linearGradient id="hl" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">'
                  f'<stop offset="0" stop-color="{GOLD}" stop-opacity=".9"/>'
                  f'<stop offset=".6" stop-color="{GOLD}" stop-opacity=".4"/>'
                  f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>')
    s.add('<g class="in">' + emblem(20, 33, 15) + "</g>")
    tw = s.text_width("mincho", title, 30, 3.2)
    s.add('<g class="in" style="animation-delay:.1s">'
          + s.text("mincho", title, 50, 43, 30, fill=ESPRESSO, tracking=3.2) + "</g>")
    lx = 50 + tw + 26
    s.add(f'<path class="ln" d="M{lx:.1f} 34 H{W - 26}" stroke="url(#hl)" stroke-width="1.3" pathLength="1"/>')
    s.add(f'<path d="M{lx:.1f} 34 l5 -5 l5 5 l-5 5 Z" fill="{IVORY}" stroke="{CRIMSON}" stroke-width="1.3"/>')
    s.add(f'<path d="M{W - 34} 34 l4 -4 l4 4 l-4 4 Z" fill="{GOLD}" opacity=".8"/>')
    (OUT / f"h-{key}.svg").write_text(s.render())
    return f"h-{key}.svg"


# ---- SOCIAL PILLS -----------------------------------------------------------
SOCIALS = [
    ("github", "GitHub", "https://github.com/T-HITESH-CHOW"),
    ("linkedin", "LinkedIn", "https://www.linkedin.com/in/hitesh-talapanani-976890384/"),
    ("gmail", "Gmail", "mailto:talapanani.hitesh.chowdhury@gmail.com"),
    ("instagram", "Instagram", "https://www.instagram.com/hitesh_chow/"),
]


def build_pill(key, label, index):
    H, pad, isz, gap, fs = 44, 18, 17, 10, 13.5
    s = Svg(10, H, f"{label} link")
    s.css_add("@keyframes in{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:none}}"
              f".in{{animation:in .8s cubic-bezier(.2,.7,.2,1) {0.15 + index * 0.08:.2f}s both}}")
    tw = s.text_width("mono", label, fs, 0.5)
    W = int(round(pad + isz + gap + tw + pad)) + 1
    s.w = W
    s.add('<g class="in">')
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - .75}" fill="#F9F3E7"/>')
    s.add(f'<rect x="2.6" y="2.6" width="{W - 5.2}" height="{H - 5.2}" rx="{H / 2 - 2.6}" fill="none" '
          f'stroke="{GOLD}" stroke-opacity=".35" stroke-width=".8"/>')
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - .75}" fill="none" '
          f'stroke="{GOLD}" stroke-opacity=".85" stroke-width="1.3"/>')
    s.add(f'<circle cx="{pad - 6}" cy="{H / 2}" r="1.8" fill="{CRIMSON}"/>')
    s.add(s.icon(key, pad + 3, (H - isz) / 2, isz, ESPRESSO))
    s.add(s.text("mono", label, pad + 3 + isz + gap - 2, H / 2 + 4.4, fs, fill=ESPRESSO, tracking=0.5))
    s.add("</g>")
    (OUT / f"social-{key}.svg").write_text(s.render())
    return f"social-{key}.svg", W


# ---- PROJECT CARDS ----------------------------------------------------------
CARD_W, CARD_H, BAND = 590, 300, 150
CARD_CSS = PETAL_CSS + """
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 5s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:.25;transform:scale(.85)}50%{opacity:.85;transform:scale(1.12)}}
.dash{stroke-dasharray:5 7;animation:dash 9s linear infinite}
@keyframes dash{to{stroke-dashoffset:-72}}
.hex{transform-box:fill-box;transform-origin:center;animation:hexg 6s ease-in-out infinite}
@keyframes hexg{50%{opacity:.45;transform:scale(.94)}}
.fly{animation:fly 7s ease-in-out infinite}
@keyframes fly{0%,100%{transform:translate(0,0) rotate(-4deg)}50%{transform:translate(7px,-7px) rotate(4deg)}}
.shield{transform-box:fill-box;transform-origin:center;animation:sh 7s ease-in-out infinite}
@keyframes sh{0%,100%{opacity:.35;transform:scale(.97)}50%{opacity:.8;transform:scale(1.04)}}
.orbit{transform-box:fill-box;transform-origin:center;animation:spin 60s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
"""


def card_shell(title, subtitle, version, desc, art):
    W, H, band = CARD_W, CARD_H, BAND
    s = Svg(W, H, f"{title}: {subtitle}")
    s.css_add(CARD_CSS + "@keyframes in{from{opacity:0;transform:translateY(9px)}to{opacity:1;transform:none}}"
              ".in{animation:in .9s cubic-bezier(.2,.7,.2,1) both}")
    s.defs.append(
        f'<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBF6EC"/>'
        f'<stop offset="1" stop-color="{IVORY}"/></linearGradient>'
        f'<clipPath id="card"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16"/></clipPath>'
        f'<clipPath id="bandclip"><rect x=".5" y=".5" width="{W - 1}" height="{band}" rx="16"/>'
        f'<rect x=".5" y="{band - 18}" width="{W - 1}" height="18.5"/></clipPath>')
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="url(#panel)"/>')
    s.add(f'<g clip-path="url(#bandclip)">{art}</g>')
    s.add(f'<path d="M0 {band}.5 H{W}" stroke="{GOLD}" stroke-opacity=".55" stroke-width="1"/>')
    s.add(f'<path d="M0 {band + 4}.5 H{W}" stroke="{GOLD}" stroke-opacity=".2" stroke-width=".8"/>')
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{GOLD}" stroke-opacity=".75" stroke-width="1.2"/>')
    s.add(f'<rect x="5.5" y="5.5" width="{W - 11}" height="{H - 11}" rx="12" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".22" stroke-width=".8"/>')

    # title
    s.add('<g class="in" style="animation-delay:.15s">'
          + s.text("mincho", title, 30, band + 48, 29, fill=ESPRESSO, tracking=1.8) + "</g>")
    # version / status pill (right aligned)
    vfs = 12.0
    vtw = s.text_width("mono", version, vfs, 0.5)
    pw = vtw + 26
    px = W - 30 - pw
    s.add('<g class="in" style="animation-delay:.28s">'
          f'<rect x="{px:.1f}" y="{band + 24}" width="{pw:.1f}" height="26" rx="13" fill="{IVORY}" stroke="{GOLD}" stroke-opacity=".85" stroke-width="1.1"/>'
          f'<circle cx="{px + 12:.1f}" cy="{band + 37}" r="2.1" fill="{CRIMSON}"/>'
          + s.text("mono", version, px + 19, band + 41.3, vfs, fill=BROWN, tracking=0.5) + "</g>")
    # subtitle
    s.add('<g class="in" style="animation-delay:.24s">'
          + s.text("gothic", subtitle, 30, band + 74, 15.5, fill=BROWN, tracking=0.5) + "</g>")
    # description
    lines = s.wrap("gothic", desc, 14.5, W - 60, 0.2)[:2]
    s.add('<g class="in" style="animation-delay:.36s">'
          + "".join(s.text("gothic", ln, 30, band + 102 + i * 22, 14.5, fill=CHARCOAL, tracking=0.2)
                    for i, ln in enumerate(lines)) + "</g>")
    # small gold corner ticks in the band
    ticks = (f'<path d="M18 18 h14 M18 18 v14 M{W - 18} 18 h-14 M{W - 18} 18 v14" fill="none" '
             f'stroke="{GOLD_DEEP}" stroke-opacity=".8" stroke-width="1.3" stroke-linecap="round"/>')
    s.add(ticks)
    return s


def build_reconx():
    W, band = CARD_W, BAND
    cx, cy = 432, 76
    art = [f'<rect width="{W}" height="{band}" fill="url(#rxbg)"/>', grain(31, 110, 0, W, 0, band, GOLD_DEEP, .3, .8)]
    # crimson sun behind the map
    art.append(f'<circle cx="{cx}" cy="{cy}" r="64" fill="{CRIMSON}" opacity=".14"/>')
    art.append(f'<circle cx="{cx}" cy="{cy}" r="64" fill="none" stroke="{CRIMSON}" stroke-opacity=".4" stroke-width="1.2"/>')
    art.append(f'<circle class="pulse" cx="{cx}" cy="{cy}" r="74" fill="{GOLD}" opacity=".2"/>')
    # topographic contour loops
    for k in range(6):
        rx = 26 + k * 19
        ry = 16 + k * 12
        pts = []
        for i in range(48):
            a = 2 * math.pi * i / 48
            wob = 1 + 0.11 * math.sin(3 * a + k * .8) + 0.07 * math.sin(5 * a + k * 1.3)
            px = cx + math.cos(a) * rx * wob + k * 2.2
            py = cy + math.sin(a) * ry * wob * 0.86
            pts.append(f"{'M' if i == 0 else 'L'}{px:.1f} {py:.1f}")
        col = TEAL if k in (1, 4) else GOLD_DEEP
        art.append(f'<path d="{" ".join(pts)} Z" fill="none" stroke="{col}" stroke-opacity="{0.58 - k * 0.055:.2f}" stroke-width="1"/>')
    # scale marks and grid
    art.append(f'<g stroke="{BROWN}" stroke-opacity=".5" stroke-width="1">'
               '<path d="M34 114 H116 M34 109 V119 M58 111 V117 M82 111 V117 M106 109 V119"/>'
               '<path d="M30 132 H72" stroke-dasharray="2 4"/></g>')
    art.append(f'<circle cx="34" cy="114" r="2.2" fill="{CRIMSON}"/>')
    art.append(seigaiha(4, 120, 148, 18, 2, TEAL, .28, .9))
    # little compass rose
    art.append(f'<g transform="translate(556 38)"><circle r="11" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".7" stroke-width="1"/>'
               f'<path d="M0 -11 L2.6 -2.6 L11 0 L2.6 2.6 L0 11 L-2.6 2.6 L-11 0 L-2.6 -2.6 Z" fill="{GOLD}" opacity=".8"/>'
               f'<circle r="1.8" fill="{CRIMSON}"/></g>')
    # network nodes and links
    nodes = [(300, 84), (340, 46), (392, 68), (418, 44), (462, 58), (510, 88),
             (478, 112), (420, 104), (362, 104), (446, 82), (540, 122)]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 0),
             (2, 7), (7, 9), (9, 4), (5, 10), (9, 6), (2, 9)]
    for i, (a, b) in enumerate(edges):
        x1, y1 = nodes[a]
        x2, y2 = nodes[b]
        col = TEAL if i % 4 == 3 else BROWN
        art.append(f'<path class="dash" d="M{x1} {y1} L{x2} {y2}" stroke="{col}" stroke-opacity=".6" stroke-width="1.05"/>')
    for i, (x, y) in enumerate(nodes):
        accent = i == 4
        crimson = i in (2, 7)
        fill = CRIMSON if crimson else (GOLD_DEEP if accent else ESPRESSO)
        art.append(f'<circle cx="{x}" cy="{y}" r="{4.8 if accent or crimson else 3.4}" fill="{fill}"/>')
        if i in (4, 9, 2, 5):
            art.append(f'<circle class="rp" cx="{x}" cy="{y}" r="11" stroke="{CRIMSON if crimson else GOLD}" stroke-width="1.1" '
                       f'style="animation-delay:-{i * 1.3:.1f}s"/>')
    for x, y in ((270, 44), (566, 96), (316, 128)):
        art.append(f'<path d="M{x - 4} {y} H{x + 4} M{x} {y - 4} V{y + 4}" stroke="{GOLD_DEEP}" stroke-opacity=".65" stroke-width="1"/>')
    art.append(f'<defs><linearGradient id="rxbg" x1="0" y1="0" x2="1" y2="1">'
               f'<stop offset="0" stop-color="#FAF4E9"/><stop offset="1" stop-color="#EBDCC3"/></linearGradient></defs>')
    s = card_shell("RECONX", "Authorized Reconnaissance Framework", "v0.3.0",
                   "Scope-enforced reconnaissance and web security assessment framework with an "
                   "attack-surface graph.", "".join(art))
    (OUT / "repo-reconx.svg").write_text(s.render())
    return "repo-reconx.svg"


def hex_points(cx, cy, r):
    return " ".join(f"{cx + r * math.cos(math.radians(60 * i - 30)):.1f},{cy + r * math.sin(math.radians(60 * i - 30)):.1f}"
                    for i in range(6))


def build_honeytrace():
    W, band = CARD_W, BAND
    art = [f'<rect width="{W}" height="{band}" fill="url(#htbg)"/>', grain(37, 110, 0, W, 0, band, GOLD_DEEP, .3, .8)]
    # soft crimson sun wash behind the honeycomb
    art.append(f'<circle cx="436" cy="76" r="72" fill="{ROSE}" opacity=".12"/>')
    cx, cy, hr = 430, 78, 26
    cells = []
    for q in range(-2, 3):
        for r in range(-2, 3):
            if q == 0 and r == 0:
                continue
            if abs(q + r) > 2:
                continue
            hx = cx + hr * math.sqrt(3) * (q + r / 2)
            hy = cy + hr * 1.5 * r
            if not (290 < hx < 575 and 12 < hy < band - 12):
                continue
            cells.append((q, r, hx, hy))
    fills = {(-1, 0): "#E9CE98", (1, 0): "#E4C489", (0, -1): "#EDD7AC", (0, 1): "#DDBD85",
             (-1, -1): "#F0E2C5", (1, 1): "#F1E5CA", (-2, 1): "#F3E9D2", (2, -1): "#F3E9D2",
             (-1, 2): "#F4EBD6"}
    for q, r, hx, hy in cells:
        if (q, r) == (1, 0):
            fill, op = "url(#hxred)", "1"
        elif (q, r) == (-1, 0):
            fill, op = "url(#hexg)", "1"
        else:
            fill, op = fills.get((q, r), "none"), (".9" if (q, r) in fills else ".55")
        art.append(f'<polygon points="{hex_points(hx, hy, hr - 2.2)}" fill="{fill}" fill-opacity="{op}" '
                   f'stroke="{GOLD_DEEP}" stroke-opacity=".58" stroke-width="1.05"/>')
    art.append(f'<circle cx="{cx}" cy="{cy}" r="{hr + 12}" fill="{GOLD}" opacity=".2" class="pulse"/>')
    art.append(f'<polygon points="{hex_points(cx, cy, hr - 2.2)}" fill="url(#hexg)"/>')
    art.append(f'<polygon points="{hex_points(cx, cy, hr - 2.2)}" fill="none" stroke="{GOLD_DEEP}" stroke-width="1.3"/>')
    art.append(f'<polygon points="{hex_points(cx, cy, hr - 10)}" fill="none" stroke="{IVORY}" stroke-opacity=".65" stroke-width="1"/>')
    for hx, hy, sz, d in ((70, 46, 22, -1), (98, 84, 16, -3), (48, 108, 14, -5)):
        art.append(f'<polygon class="hex" style="animation-delay:{d}s" points="{hex_points(hx, hy, sz)}" '
                   f'fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".55" stroke-width="1.2"/>')
    art.append(seigaiha(4, 150, 148, 18, 2, TEAL, .26, .9))
    # dotted flight path and a minimal bee
    art.append(f'<path class="dash" d="M118 74 C 180 34 236 96 288 62" fill="none" stroke="{CRIMSON}" '
               f'stroke-opacity=".5" stroke-width="1.2" stroke-linecap="round"/>')
    bee = (f'<g transform="translate(212 66)"><g class="fly">'
           f'<ellipse cx="-5" cy="-8" rx="7" ry="4.2" fill="{IVORY}" stroke="{GOLD_DEEP}" stroke-width="1" transform="rotate(-24 -5 -8)"/>'
           f'<ellipse cx="5" cy="-8" rx="7" ry="4.2" fill="{IVORY}" stroke="{GOLD_DEEP}" stroke-width="1" transform="rotate(24 5 -8)"/>'
           f'<ellipse cx="0" cy="0" rx="9.5" ry="6.2" fill="{ESPRESSO}"/>'
           f'<path d="M-3 -5.6 v11.2 M2 -5.4 v10.8" stroke="{GOLD_LIGHT}" stroke-width="1.7"/>'
           f'<circle cx="9.5" cy="0" r="4.2" fill="{ESPRESSO}"/>'
           f'<path d="M12 -2 L17 -5 M12 2 L17 5" stroke="{ESPRESSO}" stroke-width="1" stroke-linecap="round"/>'
           f'<path d="M-6 6 L-9 11 L-4 7 Z" fill="{ESPRESSO}"/></g></g>')
    art.append(bee)
    # drifting blossom petals
    art.append(f'<g fill="{BLUSH}" opacity=".85">'
               f'<path class="pt p2" d="M322 40 C326 37 329 41 326 45 C322 46 320 43 322 40Z" style="animation-delay:-3s"/>'
               f'<path class="pt p3" d="M536 122 C540 119 543 123 540 127 C536 128 534 125 536 122Z" style="animation-delay:-8s"/></g>')
    art.append(f'<g stroke="{GOLD_DEEP}" stroke-opacity=".5" stroke-width="1" fill="none">'
               f'<path d="M520 26 l10 0 M525 21 l0 10"/><path d="M292 120 l8 0 M296 116 l0 8"/></g>')
    defs = (f'<linearGradient id="htbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FBF5E9"/>'
            f'<stop offset="1" stop-color="#EDDFC4"/></linearGradient>'
            f'<linearGradient id="hexg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E2C487"/>'
            f'<stop offset="1" stop-color="#B8934F"/></linearGradient>'
            f'<linearGradient id="hxred" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D37B76"/>'
            f'<stop offset="1" stop-color="{CRIMSON}"/></linearGradient>')
    s = card_shell("HONEYTRACE", "AI-Powered Honeypot & Defense Platform", "v1.0.0",
                   "Adaptive deception and attacker-intelligence platform for defensive security monitoring.",
                   defs + "".join(art))
    (OUT / "repo-honeytrace.svg").write_text(s.render())
    return "repo-honeytrace.svg"


def build_redfence():
    W, band = CARD_W, BAND
    cx, cy = 430, 78
    art = [f'<rect width="{W}" height="{band}" fill="url(#rfbg)"/>', grain(41, 110, 0, W, 0, band, GOLD_DEEP, .3, .8)]
    # soft teal wash and rings behind the shield
    art.append(f'<circle cx="{cx}" cy="{cy}" r="92" fill="{TEAL}" opacity=".14"/>')
    for r in (74, 56, 38):
        art.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".4" stroke-width="1" '
                   f'stroke-dasharray="{"3 7" if r == 74 else "none"}"/>')
    art.append(f'<circle class="orbit" cx="{cx}" cy="{cy}" r="88" fill="none" stroke="{CRIMSON}" stroke-opacity=".4" '
               f'stroke-width="1" stroke-dasharray="2 10" stroke-linecap="round"/>')
    # fence rails on the left
    art.append(f'<g stroke="{BROWN}" stroke-opacity=".6" stroke-width="1.3" fill="none">'
               '<path d="M40 90 H330 M40 74 H330"/>'
               '<path d="M70 62 V102 M120 62 V102 M170 62 V102 M220 62 V102 M270 62 V102"/>'
               '<path d="M112 62 l16 -10 v50 l-16 -10 Z" fill="#F8F2E6" fill-opacity=".55"/>'
               '<path d="M212 62 l16 -10 v50 l-16 -10 Z" fill="#F8F2E6" fill-opacity=".55"/></g>')
    art.append(seigaiha(4, 150, 148, 18, 2, TEAL, .28, .9))
    art.append(f'<path d="M330 82 H390 M475 82 H545" stroke="{GOLD_DEEP}" stroke-opacity=".65" stroke-width="1.2"/>')
    # shield with crimson lacquer and gold rim
    art.append(f'<circle class="shield" cx="{cx}" cy="{cy}" r="54" fill="{ROSE}" opacity=".55"/>')
    shield = (f"M{cx} {cy - 50} L{cx + 44} {cy - 34} V{cy + 2} C{cx + 44} {cy + 30} {cx + 18} {cy + 48} {cx} {cy + 56} "
              f"C{cx - 18} {cy + 48} {cx - 44} {cy + 30} {cx - 44} {cy + 2} V{cy - 34} Z")
    art.append(f'<defs><clipPath id="shclip"><path d="{shield}"/></clipPath></defs>')
    art.append(f'<path d="{shield}" fill="{ESPRESSO}" opacity=".2" transform="translate(2 3)"/>')
    art.append(f'<path d="{shield}" fill="url(#lacquer)" stroke="{GOLD}" stroke-width="3"/>')
    art.append(f'<path d="{shield}" fill="none" stroke="{ESPRESSO}" stroke-width="1" stroke-opacity=".7"/>')
    art.append('<g clip-path="url(#shclip)">')
    traces = [
        f"M{cx - 30} {cy - 20} H{cx - 12} V{cy + 8} H{cx + 8}",
        f"M{cx + 30} {cy - 20} H{cx + 12} V{cy + 2}",
        f"M{cx} {cy - 38} V{cy - 14} H{cx - 18}",
        f"M{cx - 26} {cy + 26} H{cx - 8} V{cy + 38}",
        f"M{cx + 26} {cy + 22} H{cx + 10} V{cy + 36}",
        f"M{cx} {cy - 14} V{cy + 20} H{cx + 16}",
    ]
    for d in traces:
        art.append(f'<path class="dash" d="{d}" fill="none" stroke="{GOLD_LIGHT}" stroke-width="1.5" stroke-opacity=".9"/>')
    for nx, ny in ((cx - 30, cy - 20), (cx + 30, cy - 20), (cx - 8, cy + 38), (cx + 10, cy + 36),
                   (cx + 16, cy + 20), (cx - 18, cy - 14), (cx + 8, cy + 8)):
        art.append(f'<circle cx="{nx}" cy="{ny}" r="3" fill="{GOLD_LIGHT}"/>')
    art.append(f'<circle class="pulse" cx="{cx}" cy="{cy - 2}" r="12" fill="{GOLD_LIGHT}" opacity=".85"/>')
    art.append(f'<circle cx="{cx}" cy="{cy - 2}" r="4.6" fill="{CRIMSON_DEEP}"/>')
    art.append(f'<circle cx="{cx}" cy="{cy - 2}" r="2.2" fill="{IVORY}"/>')
    bars = "".join(f'<path d="M{cx - 36 + i * 12} {cy + 18} V{cy + 62}" stroke="{GOLD}" stroke-opacity=".4" stroke-width="1.2"/>' for i in range(7))
    art.append(bars + "</g>")
    art.append(f'<path d="M{cx} {cy - 44} L{cx + 38} {cy - 30} V{cy + 2} C{cx + 38} {cy + 26} {cx + 16} {cy + 42} {cx} {cy + 49} '
               f'C{cx - 16} {cy + 42} {cx - 38} {cy + 26} {cx - 38} {cy + 2} V{cy - 30} Z" fill="none" '
               f'stroke="{GOLD_LIGHT}" stroke-opacity=".75" stroke-width="1"/>')
    art.append(f'<circle cx="556" cy="34" r="3" fill="{CRIMSON}" opacity=".85"/><circle cx="556" cy="48" r="1.8" fill="{GOLD_DEEP}"/>')
    art.append(f'<defs><linearGradient id="lacquer" x1="0" y1="0" x2="1" y2="1">'
               f'<stop offset="0" stop-color="#C15A58"/><stop offset=".55" stop-color="{CRIMSON}"/>'
               f'<stop offset="1" stop-color="{CRIMSON_DEEP}"/></linearGradient></defs>')
    defs = (f'<linearGradient id="rfbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FAF4E9"/>'
            f'<stop offset="1" stop-color="#EBDCC5"/></linearGradient>')
    s = card_shell("REDFENCE", "AI Security Platform", "In Development",
                   "A protective security layer built around clear boundaries and intelligent, "
                   "calm defence.", defs + "".join(art))
    (OUT / "repo-redfence.svg").write_text(s.render())
    return "repo-redfence.svg"


# ---- TOOLS MARQUEE ----------------------------------------------------------
TOOLS_ROWS = [
    [("python", "Python"), ("c", "C"), ("gnubash", "Bash"), ("linux", "Linux"),
     ("kalilinux", "Kali Linux"), ("wireshark", "Wireshark"), ("burpsuite", "Burp Suite"),
     ("metasploit", "Metasploit"), ("nmap", "Nmap"), ("nuclei", "Nuclei")],
    [("sqlite", "SQLite"), ("postgresql", "PostgreSQL"), ("fastapi", "FastAPI"),
     ("langgraph", "LangGraph"), ("pytorch", "PyTorch"), ("docker", "Docker"), ("git", "Git"),
     ("github", "GitHub"), ("visualstudiocode", "VS Code")],
]


def build_tools():
    W, chip_h, gap, isz, row_gap = 1200, 46, 12, 20, 14
    H = 2 * chip_h + row_gap + 4
    labels = ", ".join(lbl for row in TOOLS_ROWS for _, lbl in row)
    s = Svg(W, H, f"Tools: {labels}",
            '<linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".085" stop-color="#fff"/><stop offset=".915" stop-color="#fff"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#edge)"/></mask>')
    fs = 14.5
    css = []

    def chip_w(label):
        return int(round(16 + isz + 10 + s.text_width("mono", label, fs, 0.3) + 20))

    row_widths = []
    for ri, row in enumerate(TOOLS_ROWS):
        rw = sum(chip_w(lbl) + gap for _, lbl in row)
        row_widths.append(rw)
        dur = rw / 32.0
        if ri == 0:
            css.append(f".r{ri}{{animation:m{ri} {dur:.1f}s linear infinite}}"
                       f"@keyframes m{ri}{{from{{transform:translateX(0)}}to{{transform:translateX(-{rw}px)}}}}")
        else:
            css.append(f".r{ri}{{animation:m{ri} {dur:.1f}s linear infinite}}"
                       f"@keyframes m{ri}{{from{{transform:translateX(-{rw}px)}}to{{transform:translateX(0)}}}}")
    s.css_add("".join(css))
    s.add('<g mask="url(#m)">')
    for ri, row in enumerate(TOOLS_ROWS):
        y = 2 + ri * (chip_h + row_gap)
        chips = []
        x = 0.0
        for slug, label in row:
            w = chip_w(label)
            chips.append(f'<rect x="{x + .5:.1f}" y="{y + .5}" width="{w - 1}" height="{chip_h - 1}" rx="{chip_h / 2 - .5}" '
                         f'fill="#F9F3E7" stroke="{GOLD}" stroke-opacity=".8" stroke-width="1.1"/>')
            chips.append(f'<rect x="{x + 4.5:.1f}" y="{y + 4.5}" width="{w - 9}" height="{chip_h - 9}" rx="{chip_h / 2 - 4.5}" '
                         f'fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".22" stroke-width=".8"/>')
            chips.append(s.icon(slug, x + 16, y + (chip_h - isz) / 2, isz, ESPRESSO))
            chips.append(s.text("mono", label, x + 16 + isz + 10, y + chip_h / 2 + 4.4, fs, fill=ESPRESSO, tracking=0.3))
            chips.append(f'<circle cx="{x + w - 13:.1f}" cy="{y + chip_h / 2}" r="1.7" fill="{CRIMSON}"/>')
            x += w + gap
        tid = f"tile{ri}"
        s.defs.append(f'<g id="{tid}">' + "".join(chips) + "</g>")
        copies = "".join(f'<use href="#{tid}" x="{c * row_widths[ri]}"/>'
                         for c in range(math.ceil(W / row_widths[ri]) + 1))
        s.add(f'<g class="r{ri}">{copies}</g>')
    s.add("</g>")
    (OUT / "tools.svg").write_text(s.render())
    return "tools.svg"


# ---- FOOTER -----------------------------------------------------------------
def build_footer():
    W, H = 1200, 220
    s = Svg(W, H, "A crimson maple tree on a warm ridge above misty teal mountains at dusk, with a low "
                  "golden sun, a torii gate, drifting red leaves and fine gold light")
    s.css_add(PETAL_CSS + """
.glow{animation:glowf 9s ease-in-out infinite}
@keyframes glowf{50%{opacity:.55}}
.mist{animation:mistf 46s ease-in-out infinite alternate}
@keyframes mistf{from{transform:translateX(-36px)}to{transform:translateX(40px)}}
.tree{transform-box:fill-box;transform-origin:50% 100%;animation:tree 9s ease-in-out infinite alternate}
@keyframes tree{from{transform:rotate(-.5deg)}to{transform:rotate(.6deg)}}
.flock{animation:flockf 80s linear infinite}
@keyframes flockf{0%{transform:translate(0,0)}100%{transform:translate(-1420px,18px)}}
""")
    sun_x, sun_y = 560, 136
    far = mountain_fn(156, [(150, 62, 260), (430, 38, 200), (760, 48, 240), (1040, 64, 230)])
    mid = mountain_fn(168, [(60, 36, 200), (330, 28, 200), (700, 26, 190), (1160, 42, 220)])
    ground = lambda x: 180 - 0.02 * x - 5 * math.sin(x / 180 + .4) - 2 * math.sin(x / 55)
    s.defs.append(
        f'<linearGradient id="fsky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#F8F2E7"), (.5, "#F1E7D3"), (1, "#E6D6B9")])}</linearGradient>'
        f'<radialGradient id="fsun" cx=".42" cy=".4" r=".65"><stop offset="0" stop-color="#F0DBB0"/>'
        f'<stop offset=".6" stop-color="#D8B26C"/><stop offset="1" stop-color="#BE944E"/></radialGradient>'
        f'<radialGradient id="fglow"><stop offset="0" stop-color="{ROSE}" stop-opacity=".42"/>'
        f'<stop offset=".5" stop-color="{GOLD_LIGHT}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="fmist"><stop offset="0" stop-color="{IVORY}" stop-opacity=".95"/>'
        f'<stop offset=".6" stop-color="{IVORY}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{IVORY}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="fground" x1="0" y1="165" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#DCC8A5"), (.6, "#C6AD85"), (1, "#B2936A")])}</linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
    )
    s.add('<g clip-path="url(#frame)">')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#fsky)"/>')
    s.add(grain(53, 130, 0, W, 0, H, GOLD_DEEP, .25, .8))
    s.add(f'<circle class="glow" cx="{sun_x}" cy="{sun_y}" r="205" fill="url(#fglow)"/>')
    s.add(f'<circle cx="{sun_x}" cy="{sun_y}" r="76" fill="url(#fsun)"/>')
    s.add(f'<circle cx="{sun_x}" cy="{sun_y}" r="96" fill="none" stroke="{GOLD}" stroke-opacity=".45" stroke-width="1.1" '
          f'stroke-dasharray="2 12" stroke-linecap="round"/>')
    s.add(f'<path d="{ridge(far, 200)}" fill="{TEAL}" opacity=".3"/>')
    s.add(f'<g class="mist"><ellipse cx="300" cy="158" rx="280" ry="20" fill="url(#fmist)"/>'
          f'<ellipse cx="900" cy="164" rx="310" ry="18" fill="url(#fmist)"/></g>')
    s.add(f'<path d="{ridge(mid, 200)}" fill="{TEAL}" opacity=".42"/>')
    s.add(f'<g class="mist"><ellipse cx="640" cy="166" rx="380" ry="16" fill="url(#fmist)"/></g>')
    s.add(f'<path d="{ridge(ground, H)}" fill="url(#fground)"/>')
    s.add(f'<path d="{ridge_line(ground)}" fill="none" stroke="{GOLD_LIGHT}" stroke-width="1.5" stroke-opacity=".65"/>')
    for d in ("M-10 200 C 180 186 330 200 520 194 C 700 188 880 180 1060 178 C 1130 177 1180 174 1210 170",
              "M-10 212 C 170 202 350 214 540 208 C 730 202 900 194 1100 191"):
        s.add(f'<path d="{d}" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".36" stroke-width="1"/>')
    # torii and small pines on the left ridge
    s.add(f'<g opacity=".84">{torii(300, 172, 0.66, BROWN)}</g>')
    s.add(f'<g fill="{BROWN}" opacity=".78">'
          '<path d="M352 174 L347 156 L352 162 L356 154 L361 174 Z"/>'
          '<path d="M246 176 L242 160 L246 165 L250 158 L254 176 Z"/>'
          '<path d="M392 172 L388 158 L392 163 L395 156 L399 172 Z"/></g>')
    # birds
    birds = []
    for bx, by, sc, d in ((0, 0, .9, 0), (22, 8, .78, -.3), (40, -4, .7, -.6)):
        birds.append(f'<g transform="translate({bx} {by}) scale({sc})">'
                     f'<path class="flap" d="M-9 0 Q-4.5 -6 0 0 Q4.5 -6 9 0" fill="none" stroke="{BROWN}" '
                     f'stroke-width="1.6" stroke-linecap="round" style="animation-delay:{d}s"/></g>')
    s.add(f'<g class="flock" style="animation-delay:-40s"><g transform="translate(1310 92)" opacity=".7">'
          + "".join(birds) + "</g></g>")

    # crimson maple tree on the right
    tx, ty = 968, ground(968) + 2
    s.add(f'<ellipse cx="{tx + 12}" cy="{ty + 1:.1f}" rx="86" ry="7" fill="{ESPRESSO}" opacity=".16"/>')
    s.add(f'<g transform="translate({tx} {ty})"><g class="tree">')
    s.add(f'<path d="M6 0 C0 -34 -4 -62 6 -92 C12 -110 4 -126 18 -150" fill="none" stroke="{ESPRESSO}" '
          f'stroke-width="12" stroke-linecap="round"/>')
    s.add(f'<path d="M4 -58 C-30 -76 -50 -98 -62 -126 M4 -74 C38 -88 62 -112 76 -142 M2 -98 C-18 -114 -32 -128 -40 -148" '
          f'fill="none" stroke="{ESPRESSO}" stroke-width="6" stroke-linecap="round"/>')
    # layered crimson maple foliage in several tones (echoes the banner tree)
    rng = random.Random(77)
    canopy_pts = []
    for cx0, cy0, rx, ry, n in ((10, -132, 100, 58, 130), (-58, -122, 54, 40, 70),
                                (76, -140, 60, 42, 80), (24, -166, 62, 38, 66)):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            d = math.sqrt(rng.uniform(0, 1))
            canopy_pts.append((cx0 + math.cos(a) * d * rx, cy0 + math.sin(a) * d * ry, rng.uniform(6, 13)))
    s.add(f'<g fill="{CRIMSON_DEEP}">' + "".join(f'<circle cx="{x:.1f}" cy="{y + 4:.1f}" r="{r * 1.18:.1f}"/>' for x, y, r in canopy_pts) + "</g>")
    s.add(f'<g fill="{CRIMSON}">' + "".join(f'<circle cx="{x - 1.5:.1f}" cy="{y:.1f}" r="{r:.1f}"/>' for x, y, r in canopy_pts) + "</g>")
    s.add(f'<g fill="{ROSE}" opacity=".9">' + "".join(f'<circle cx="{x - 3.5:.1f}" cy="{y - 3.5:.1f}" r="{r * 0.6:.1f}"/>'
                                                       for x, y, r in canopy_pts[::2]) + "</g>")
    s.add(f'<g fill="{BLUSH}" opacity=".8">' +
          "".join(f'<circle cx="{x - 4.5:.1f}" cy="{y - 5:.1f}" r="{r * 0.34:.1f}"/>' for x, y, r in canopy_pts[::4]) + "</g>")
    # a few maple leaves breaking the outline
    for lx, ly, lr, ls in ((-96, -104, 24, .85), (-84, -146, -18, .75), (128, -118, 20, .8),
                           (40, -192, -26, .8), (-8, -96, 12, .7), (110, -164, 34, .72)):
        s.add(f'<g transform="translate({lx} {ly}) rotate({lr}) scale({ls})" fill="{CRIMSON}"><path d="{MAPLE}"/></g>')
    s.add("</g></g>")

    # gold dust and falling maple leaves
    parts = []
    for i in range(18):
        x, y = rng.uniform(30, 1170), rng.uniform(60, 205)
        parts.append(f'<circle class="{"pa" if i % 2 else "pb"}" cx="{x:.0f}" cy="{y:.0f}" '
                     f'r="{rng.uniform(.8, 1.8):.1f}" style="animation-delay:-{rng.uniform(0, 18):.1f}s"/>')
    s.add(f'<g fill="{GOLD}" opacity=".58">' + "".join(parts) + "</g>")
    leaves = [(1076, 98, "p1", -3, .8, 12), (1010, 60, "p2", -9, .7, -28), (920, 104, "p3", -5, .75, 22),
              (850, 72, "p4", -13, .65, -12), (1080, 140, "p2", -15, .7, 40), (760, 120, "p1", -11, .6, 5),
              (620, 88, "p3", -6, .55, -35)]
    s.add(leaves_layer(leaves, CRIMSON))
    s.add(leaves_layer([(x + 16, y - 12, c, d - 3, sc, r) for x, y, c, d, sc, r in leaves[:4]], CRIMSON_DEEP))

    s.add("</g>")
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{GOLD}" stroke-opacity=".85" stroke-width="1.3"/>')
    s.add(f'<rect x="7.5" y="7.5" width="{W - 15}" height="{H - 15}" rx="12" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".35" stroke-width="1"/>')
    (OUT / "footer.svg").write_text(s.render())
    return "footer.svg"


def main():
    OUT.mkdir(exist_ok=True)
    for p in OUT.glob("*.svg"):
        p.unlink()
    made = [build_hero(), build_divider(), build_footer(), build_reconx(), build_honeytrace(),
            build_redfence(), build_heading("projects", "Projects"), build_heading("tools", "Tools"),
            build_tools()]
    widths = []
    for i, (key, label, url) in enumerate(SOCIALS):
        name, w = build_pill(key, label, i)
        made.append(name)
        widths.append(f"{label} {w}x44")
    total = 0
    for m in made:
        p = OUT / m
        kb = p.stat().st_size / 1024
        total += kb
        print(f"  {m:<28} {kb:6.1f} KB")
    print(f"  {len(made)} files, {total:.1f} KB total; pills: " + ", ".join(widths))


if __name__ == "__main__":
    main()
