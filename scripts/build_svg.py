#!/usr/bin/env python3
"""Build the golden-earth Japanese editorial profile as animated SVGs.

Theme: light warm ivory and antique paper with muted gold, warm brown and deep
espresso.  Art direction: a quiet Japanese landscape (sun, mist, mountains, a
solitary samurai silhouette, pine, a little sakura and a torii gate).

Outputs (assets/):
  hero.svg                 main hero artwork with the name and role
  divider.svg              ornamental separator with the personal emblem
  social-<key>.svg         social link pills (GitHub, LinkedIn, Gmail, Instagram)
  h-projects.svg           Projects heading
  h-tools.svg              Tools heading
  repo-reconx.svg          RECONX card (topographic map and nodes)
  repo-honeytrace.svg      HONEYTRACE card (honeycomb and bee)
  repo-redfence.svg        REDFENCE card (shield and circuit pattern)
  tools.svg                two-row animated tool chip marquee
  footer.svg               closing landscape (no text)

All text is converted to outlines with fontTools.  Motion is CSS/SMIL only.
Usage: work/.venv/bin/python scripts/build_svg.py
"""
from __future__ import annotations

import math
import pathlib
import random
import re

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
ICONS = ROOT / "tools" / "icons"
ICON_B64 = ROOT / "tools" / "icons_b64"
OUT = ROOT / "assets"

# ---- palette ---------------------------------------------------------------
IVORY = "#F5F0E6"
PAPER = "#E9DFC9"
GOLD = "#B89A5A"
GOLD_LIGHT = "#D2BB8C"
GOLD_DEEP = "#96793F"
BROWN = "#80664A"
ESPRESSO = "#332A22"
CHARCOAL = "#49433B"
RUST = "#A35D3F"          # only for the tiny name seal and one accent line
MUTED = "#7A6852"
PRIMARY = ESPRESSO

FONT_FILES = {
    "mincho": "ShipporiMincho.ttf",
    "gothic": "ZenKaku.ttf",
    "mono": "JetBrainsMono.ttf",
}
FONT_PREFIX = {"mincho": "c", "gothic": "n", "mono": "m"}

_CACHE = {}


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


def petals_layer(items, fill):
    """items: (x, y, cls, delay, scale)."""
    out = []
    for x, y, cls, delay, sc in items:
        inner = f'<path class="pt {cls}" d="M0 -4.4C2.7 -4.4 4 -.7 0 4.4C-4 -.7 -2.7 -4.4 0 -4.4Z" style="animation-delay:{delay:.1f}s"/>'
        if sc != 1:
            inner = f'<g transform="scale({sc})">{inner}</g>'
        out.append(f'<g transform="translate({x} {y})">{inner}</g>')
    return f'<g fill="{fill}">' + "".join(out) + "</g>"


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


# ---- decorative motif helpers ----------------------------------------------
def sakura_blossom(x, y, s, rot=0.0, opacity=0.95):
    petals = "".join(
        f'<path d="M0 -2.2 C3.2 -4.4 4.4 -8.4 0 -10.2 C-4.4 -8.4 -3.2 -4.4 0 -2.2Z" '
        f'transform="rotate({i * 72})"/>' for i in range(5))
    return (f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f}) scale({s:.2f})" opacity="{opacity}">'
            f'<g fill="#DDB9AC">{petals}</g>'
            f'<circle r="1.9" fill="{GOLD}"/></g>')


def pine_cluster(cx, cy, r, n=11, spread=118, rot=0.0, color=ESPRESSO):
    lines = []
    for i in range(n):
        a = math.radians(rot - spread / 2 + spread * i / (n - 1))
        x1, y1 = cx + math.cos(a) * r, cy + math.sin(a) * r
        mx, my = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
        lines.append(f'<path d="M{cx:.1f} {cy:.1f} Q{mx + 2:.1f} {my - 1:.1f} {x1:.1f} {y1:.1f}"/>')
    return f'<g fill="none" stroke="{color}" stroke-width="1.25" stroke-linecap="round">' + "".join(lines) + "</g>"


def torii(x, y, s, color=BROWN, opacity=0.9):
    """Minimal torii gate silhouette, base centred at (x, y)."""
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="{color}" opacity="{opacity}">'
            # top curved lintel
            '<path d="M-42 -78 C-26 -73 26 -73 42 -78 L44 -68 C26 -63 -26 -63 -44 -68 Z"/>'
            '<rect x="-34" y="-64" width="68" height="6" rx="2"/>'
            '<rect x="-29" y="-58" width="6" height="58"/>'
            '<rect x="23" y="-58" width="6" height="58"/>'
            '<rect x="-36" y="-42" width="72" height="5" rx="1.5"/>'
            '<rect x="-15" y="-58" width="4" height="8"/>'
            '<rect x="11" y="-58" width="4" height="8"/>'
            '</g>')


def samurai(x, y, s, color=ESPRESSO, cls="sam"):
    """Calm standing samurai silhouette, facing left. Feet at (x, y), about 122 tall."""
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="{color}">'
            f'<g class="{cls}">'
            # shadow-not shadow: hakama
            '<path d="M-27 0 L-17 -53 L17 -53 L27 0 L10 0 L0 -29 L-10 0 Z"/>'
            # torso
            '<path d="M-16 -52 L-18 -86 C-18 -95 -9 -102 0 -102 C9 -102 18 -95 18 -86 L16 -52 Z"/>'
            # haori sleeves
            '<g class="sleeve">'
            '<path d="M-16 -92 C-28 -80 -32 -64 -28 -47 L-14 -51 L-13 -75 Z"/>'
            '<path d="M16 -92 C27 -82 32 -67 28 -51 L15 -54 L14 -77 Z"/>'
            '</g>'
            # head and topknot
            '<circle cx="0" cy="-113" r="10.4"/>'
            '<path d="M3 -122 C7 -128 13 -128 15 -124 C12 -122 8 -121 4 -119 Z"/>'
            '<path d="M-10 -114 L-13 -112 L-10 -110 Z"/>'
            # sheathed katana at the left hip
            '<path d="M-10 -57 L27 -29" fill="none" stroke="' + color + '" stroke-width="2.6" stroke-linecap="round"/>'
            '<path d="M-11 -58 L-27 -67" fill="none" stroke="' + color + '" stroke-width="3.2" stroke-linecap="round"/>'
            '<path d="M-11 -53 L-8 -62" fill="none" stroke="' + color + '" stroke-width="1.8" stroke-linecap="round"/>'
            '</g></g>')


def emblem(cx, cy, r, ring=True):
    """Circular crest: sun, mountain and water inside a fine ring."""
    cid = f"em{int(cx)}_{int(cy)}_{int(r)}"
    out = [f'<g transform="translate({cx:.1f} {cy:.1f})">'
           f'<clipPath id="{cid}"><circle r="{r:.1f}"/></clipPath>'
           f'<circle r="{r:.1f}" fill="{IVORY}"' + (f' stroke="{GOLD}" stroke-width="1.2"' if ring else "") + '/>'
           f'<g clip-path="url(#{cid})">'
           f'<circle cx="{r * 0.08:.1f}" cy="{-r * 0.2:.1f}" r="{r * 0.4:.1f}" fill="{GOLD}" opacity=".85"/>'
           f'<path d="M{-r:.1f} {r * 0.28:.1f} L{-r * 0.32:.1f} {-r * 0.12:.1f} L{-r * 0.08:.1f} {r * 0.12:.1f} '
           f'L{r * 0.16:.1f} {-r * 0.06:.1f} L{r:.1f} {r * 0.34:.1f} Z" fill="{ESPRESSO}" opacity=".92"/>'
           f'<path d="M{-r:.1f} {r * 0.42:.1f} Q{-r * 0.5:.1f} {r * 0.32:.1f} 0 {r * 0.42:.1f} T{r:.1f} {r * 0.42:.1f} '
           f'V{r:.1f} H{-r:.1f} Z" fill="{PAPER}"/>'
           f'<path d="M{-r:.1f} {r * 0.52:.1f} q{r * 0.25:.1f} {-r * 0.1:.1f} {r * 0.5:.1f} 0 t{r * 0.5:.1f} 0" '
           f'fill="none" stroke="{GOLD_DEEP}" stroke-width=".9" opacity=".85"/>'
           f'<path d="M{-r:.1f} {r * 0.66:.1f} q{r * 0.25:.1f} {-r * 0.1:.1f} {r * 0.5:.1f} 0 t{r * 0.5:.1f} 0" '
           f'fill="none" stroke="{GOLD_DEEP}" stroke-width=".9" opacity=".6"/>'
           '</g></g>']
    return "".join(out)


# ---- HERO -------------------------------------------------------------------
def build_hero():
    W, H = 1200, 460
    s = Svg(W, H, "Hitesh Talapanani, also known as HITESH_CHOW, cybersecurity engineer and researcher. "
                  "A lone samurai stands under a golden sun over misty mountains and warm paper-coloured fields.")
    sun_x, sun_y, sun_r = 880, 172, 124
    s.css_add(PETAL_CSS + """
.sun{transform-box:fill-box;transform-origin:center;animation:sunp 8s ease-in-out infinite}
@keyframes sunp{50%{opacity:.8;transform:scale(1.035)}}
.glow{animation:glowp 8s ease-in-out infinite}
@keyframes glowp{50%{opacity:.55}}
.ringr{transform-box:fill-box;transform-origin:center;animation:spin 120s linear infinite}
.ringd{transform-box:fill-box;transform-origin:center;animation:spin 180s linear infinite reverse}
@keyframes spin{to{transform:rotate(360deg)}}
.mist{animation:mist 42s ease-in-out infinite alternate}
@keyframes mist{from{transform:translateX(-34px)}to{transform:translateX(38px)}}
.mist2{animation:mist2 58s ease-in-out infinite alternate}
@keyframes mist2{from{transform:translateX(40px)}to{transform:translateX(-46px)}}
.pine{transform-box:fill-box;transform-origin:100% 0%;animation:pinesway 9s ease-in-out infinite alternate}
@keyframes pinesway{from{transform:rotate(-.9deg)}to{transform:rotate(1deg)}}
.sakura{transform-box:fill-box;transform-origin:0% 0%;animation:saksway 7s ease-in-out infinite alternate}
@keyframes saksway{from{transform:rotate(-1.1deg)}to{transform:rotate(1.2deg)}}
.sam{transform-box:fill-box;transform-origin:50% 100%;animation:samb 6.5s ease-in-out infinite}
@keyframes samb{50%{transform:scaleY(1.012)}}
.sleeve{transform-box:fill-box;transform-origin:50% 0%;animation:sleeve 5.5s ease-in-out infinite alternate}
@keyframes sleeve{from{transform:rotate(-1.6deg)}to{transform:rotate(1.8deg)}}
.flock{animation:flock 75s linear infinite}
@keyframes flock{0%{transform:translate(0,0)}100%{transform:translate(-1420px,26px)}}
""")

    far = mountain_fn(342, [(180, 96, 260), (470, 58, 200), (760, 40, 180), (1020, 86, 250)])
    mid = mountain_fn(354, [(90, 58, 220), (380, 40, 210), (690, 30, 190), (1140, 66, 240)])
    ground = lambda x: (388 - 0.03 * x - 6 * math.sin(x / 210 + .6) - 2.5 * math.sin(x / 64))

    s.defs.append(
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#F8F3E9"), (.45, "#F2EAD9"), (.78, "#EADDC3"), (1, "#E3D4B6")])}</linearGradient>'
        f'<radialGradient id="sunfill" cx=".42" cy=".4" r=".65">'
        f'<stop offset="0" stop-color="#EDDCB6"/><stop offset=".62" stop-color="#D3B77E"/>'
        f'<stop offset="1" stop-color="#BE9F60"/></radialGradient>'
        f'<radialGradient id="sunglow"><stop offset="0" stop-color="{GOLD_LIGHT}" stop-opacity=".55"/>'
        f'<stop offset=".55" stop-color="{GOLD}" stop-opacity=".18"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="mistg"><stop offset="0" stop-color="{IVORY}" stop-opacity=".95"/>'
        f'<stop offset=".6" stop-color="{IVORY}" stop-opacity=".55"/><stop offset="1" stop-color="{IVORY}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="ground" x1="0" y1="{ground(0):.0f}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#D8C49D"), (.6, "#C4AB7E"), (1, "#B29465")])}</linearGradient>'
        f'<linearGradient id="ridgeGold" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{GOLD}" stop-opacity="0"/><stop offset=".5" stop-color="{GOLD}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
    )

    s.add('<g clip-path="url(#frame)">')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')

    # sun with a soft glow and two slow fine rings
    s.add(f'<circle class="glow" cx="{sun_x}" cy="{sun_y}" r="235" fill="url(#sunglow)"/>')
    s.add(f'<circle class="sun" cx="{sun_x}" cy="{sun_y}" r="{sun_r}" fill="url(#sunfill)"/>')
    s.add(f'<circle class="ringr" cx="{sun_x}" cy="{sun_y}" r="{sun_r + 34}" fill="none" stroke="{GOLD}" '
          f'stroke-opacity=".42" stroke-width="1.1" stroke-dasharray="2 13" stroke-linecap="round"/>')
    s.add(f'<circle class="ringd" cx="{sun_x}" cy="{sun_y}" r="{sun_r + 52}" fill="none" stroke="{BROWN}" '
          f'stroke-opacity=".22" stroke-width="1"/>')

    # far mountains, mist, mid mountains
    s.add(f'<path d="{ridge(far, 372)}" fill="#DAC8A6" opacity=".88"/>')
    s.add(f'<path d="{ridge_line(far)}" fill="none" stroke="{GOLD}" stroke-width="1.2" stroke-opacity=".35"/>')
    s.add(f'<g class="mist"><ellipse cx="330" cy="342" rx="300" ry="26" fill="url(#mistg)"/>'
          f'<ellipse cx="900" cy="352" rx="360" ry="24" fill="url(#mistg)"/></g>')
    s.add(f'<path d="{ridge(mid, 380)}" fill="#C6AD84" opacity=".86"/>')
    s.add(f'<path d="{ridge_line(mid)}" fill="none" stroke="{GOLD_DEEP}" stroke-width="1.1" stroke-opacity=".3"/>')
    s.add(f'<g class="mist2"><ellipse cx="620" cy="350" rx="420" ry="22" fill="url(#mistg)"/>'
          f'<ellipse cx="150" cy="368" rx="250" ry="18" fill="url(#mistg)"/>'
          f'<ellipse cx="1110" cy="362" rx="230" ry="18" fill="url(#mistg)"/></g>')

    # warm earth plain
    s.add(f'<path d="{ridge(ground, H)}" fill="url(#ground)"/>')
    s.add(f'<path d="{ridge_line(ground)}" fill="none" stroke="#EADBB9" stroke-width="1.6" stroke-opacity=".65"/>')

    # field contour lines and terraces on the earth
    contours = [
        "M-10 404 C 150 388 300 404 470 398 C 640 392 800 382 980 380 C 1080 379 1150 372 1210 366",
        "M-10 422 C 130 408 285 422 455 416 C 640 409 800 400 1000 397 C 1090 396 1160 390 1210 384",
        "M-10 442 C 160 430 310 442 480 436 C 650 430 830 420 1020 417 C 1110 416 1170 412 1210 408",
        "M640 460 C 700 436 830 428 980 428 C 1080 428 1150 422 1210 414",
    ]
    s.add(f'<g fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".34" stroke-width="1.05">'
          + "".join(f'<path d="{d}"/>' for d in contours) + "</g>")
    # small grass tufts on the right ridge
    rng = random.Random(21)
    tufts = []
    for _ in range(26):
        x = rng.uniform(700, 1195)
        y = ground(x) + rng.uniform(1, 4)
        h = rng.uniform(4, 9)
        tufts.append(f'M{x:.0f} {y:.1f} q-1.5 {-h / 2:.1f} -3 {-h:.1f} M{x:.0f} {y:.1f} q1 {-h / 2:.1f} 2.5 {-h:.1f}')
    s.add(f'<path d="{" ".join(tufts)}" fill="none" stroke="{BROWN}" stroke-opacity=".55" stroke-width="1" stroke-linecap="round"/>')

    # torii and tiny pines on the left field
    s.add(f'<g opacity=".82">{torii(252, 392, 0.86, BROWN)}</g>')
    s.add(f'<g fill="{BROWN}" opacity=".78">'
          '<path d="M316 390 L310 368 L316 376 L321 366 L327 390 Z"/>'
          '<path d="M186 392 L181 374 L186 380 L190 372 L195 392 Z"/>'
          '<path d="M344 388 L340 372 L344 377 L348 370 L352 388 Z"/></g>')

    # drifting gold particles
    parts = []
    for i in range(22):
        x = rng.uniform(40, 1140)
        y = rng.uniform(150, 430)
        r = rng.uniform(0.9, 2.0)
        cls = "pa" if i % 2 else "pb"
        parts.append(f'<circle class="{cls}" cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" style="animation-delay:-{rng.uniform(0, 18):.1f}s"/>')
    s.add(f'<g fill="{GOLD}" opacity=".62">' + "".join(parts) + "</g>")

    # birds in the distance
    birds = []
    for bx, by, sc, d in ((0, 0, 1.0, 0), (24, 9, .85, -.35), (44, -5, .78, -.7), (62, 11, .7, -.2)):
        birds.append(f'<g transform="translate({bx} {by}) scale({sc})">'
                     f'<path class="flap" d="M-9 0 Q-4.5 -6 0 0 Q4.5 -6 9 0" fill="none" stroke="{BROWN}" '
                     f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="animation-delay:{d}s"/></g>')
    s.add(f'<g class="flock" style="animation-delay:-28s"><g transform="translate(1310 146)" opacity=".72">'
          + "".join(birds) + "</g></g>")

    # pine branch from the top-right corner
    pine = [f'<g fill="none" stroke="{ESPRESSO}" stroke-linecap="round">'
            '<path d="M1220 6 C1160 26 1110 34 1052 62" stroke-width="7" stroke-opacity=".9"/>'
            '<path d="M1140 30 C1106 24 1084 34 1058 30" stroke-width="3.4" stroke-opacity=".9"/>'
            '<path d="M1100 44 C1082 56 1066 70 1034 74" stroke-width="3.2" stroke-opacity=".9"/>'
            '<path d="M1170 18 C1150 46 1132 62 1100 82" stroke-width="2.8" stroke-opacity=".9"/></g>']
    for cx, cy, r, rot in ((1052, 64, 30, 196), (1058, 30, 28, 178), (1034, 76, 30, 200),
                           (1100, 84, 24, 210), (1186, 16, 30, 164)):
        pine.append(pine_cluster(cx, cy, r, n=13, spread=122, rot=rot))
    s.add('<g class="pine">' + "".join(pine) + "</g>")

    # samurai silhouette on the ridge, facing the sun
    gx = 958
    s.add(f'<ellipse cx="{gx}" cy="{ground(gx) + 2:.1f}" rx="34" ry="4.5" fill="{ESPRESSO}" opacity=".18"/>')
    s.add(samurai(gx, ground(gx) + 1.5, 1.12))

    # sakura branch from the top-left corner (kept above the name)
    sak = ['<g fill="none" stroke="#6B5644" stroke-linecap="round">'
           '<path d="M-8 14 C36 22 74 28 118 46" stroke-width="4.6"/>'
           '<path d="M50 26 C62 42 72 52 76 66" stroke-width="2.4"/>'
           '<path d="M88 36 C100 28 112 24 126 24" stroke-width="2.4"/>'
           '<path d="M28 21 C22 34 16 42 8 48" stroke-width="2.2"/></g>']
    for bx, by, bs, br in ((118, 47, .58, 12), (126, 26, .5, 40), (76, 67, .52, 70), (8, 49, .46, 25),
                           (52, 24, .4, 55), (98, 32, .42, 10), (144, 28, .36, 30)):
        sak.append(sakura_blossom(bx, by, bs, br))
    sak.append(f'<circle cx="118" cy="47" r="2" fill="{GOLD}"/>')
    s.add('<g class="sakura">' + "".join(sak) + "</g>")

    # falling petals: a few near the sakura, a small drift across the sun side
    p = [(118, 60, "p1", -1.5, 1.0), (86, 76, "p2", -7, .85), (132, 38, "p3", -11, .9),
         (206, 86, "p4", -4, .8), (266, 118, "p1", -9.5, .7),
         (760, 108, "p3", -6, .8), (1120, 120, "p2", -3, .9), (1158, 168, "p4", -12, .8),
         (1060, 210, "p1", -14, .75), (680, 190, "p2", -16, .7), (890, 300, "p4", -8, .65)]
    s.add(petals_layer(p, "#D6B3A5"))

    # name, seal and role
    name = "HITESH_CHOW"
    nx, ny, nsize, ntrack = 72, 186, 62, 4.0
    nw = s.text_width("mincho", name, nsize, ntrack)
    s.add('<g class="in" style="animation-delay:.18s">'
          + s.text("mincho", name, nx, ny, nsize, fill=ESPRESSO, tracking=ntrack) + "</g>")
    # small seal after the name
    sx = nx + nw + 20
    s.add('<g class="in" style="animation-delay:.5s">'
          f'<rect x="{sx:.1f}" y="{ny - 34}" width="30" height="30" rx="5" fill="{RUST}"/>'
          f'<rect x="{sx + 3.5:.1f}" y="{ny - 30.5}" width="23" height="23" rx="3" fill="none" stroke="{IVORY}" stroke-opacity=".55" stroke-width="1"/>'
          + s.text("mincho", "H", sx + 15, ny - 11, 21, fill=IVORY, anchor="middle") + "</g>")
    s.add('<g class="in" style="animation-delay:.42s">'
          f'<path d="M{nx + 2:.1f} {ny + 20:.1f} H{nx + 66:.1f}" stroke="{GOLD}" stroke-width="1.6" stroke-linecap="round"/>'
          + s.text("gothic", "Cybersecurity Engineer and Researcher", nx + 2, ny + 50, 20.5, fill="#5C4B39", tracking=1.5)
          + "</g>")

    s.add("</g>")
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="#D5C3A1"/>')
    s.add(f'<rect x="7.5" y="7.5" width="{W - 15}" height="{H - 15}" rx="12" fill="none" stroke="{GOLD}" stroke-opacity=".28"/>')
    (OUT / "hero.svg").write_text(s.render())
    return "hero.svg"


# ---- DIVIDER ----------------------------------------------------------------
def build_divider():
    W, H = 1200, 48
    s = Svg(W, H, "Ornamental divider with a small sun, mountain and wave crest emblem")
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
    s.add(f'<path d="M{lx:.1f} 34 l5 -5 l5 5 l-5 5 Z" fill="{IVORY}" stroke="{GOLD}" stroke-width="1.2"/>')
    s.add(f'<circle cx="{W - 26}" cy="34" r="2" fill="{GOLD}"/>')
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
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - .75}" fill="#F8F3EA"/>')
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - .75}" fill="none" '
          f'stroke="{GOLD}" stroke-opacity=".75" stroke-width="1.3"/>')
    s.add(f'<circle cx="{pad - 6}" cy="{H / 2}" r="1.7" fill="{GOLD}"/>')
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
        f'<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBF7EF"/>'
        f'<stop offset="1" stop-color="{IVORY}"/></linearGradient>'
        f'<clipPath id="card"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16"/></clipPath>'
        f'<clipPath id="bandclip"><rect x=".5" y=".5" width="{W - 1}" height="{band}" rx="16"/>'
        f'<rect x=".5" y="{band - 18}" width="{W - 1}" height="18.5"/></clipPath>')
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="url(#panel)"/>')
    s.add(f'<g clip-path="url(#bandclip)">{art}</g>')
    s.add(f'<path d="M0 {band}.5 H{W}" stroke="#D8C8A8" stroke-width="1"/>')
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="#D8C8A8"/>')

    # title
    s.add('<g class="in" style="animation-delay:.15s">'
          + s.text("mincho", title, 30, band + 48, 29, fill=ESPRESSO, tracking=1.8) + "</g>")
    # version / status pill (right aligned)
    vfs = 12.0
    vtw = s.text_width("mono", version, vfs, 0.5)
    pw = vtw + 26
    px = W - 30 - pw
    s.add('<g class="in" style="animation-delay:.28s">'
          f'<rect x="{px:.1f}" y="{band + 24}" width="{pw:.1f}" height="26" rx="13" fill="{IVORY}" stroke="{GOLD}" stroke-opacity=".8" stroke-width="1.1"/>'
          f'<circle cx="{px + 12:.1f}" cy="{band + 37}" r="2" fill="{GOLD_DEEP}"/>'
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
             f'stroke="{GOLD}" stroke-opacity=".75" stroke-width="1.3" stroke-linecap="round"/>')
    s.add(ticks)
    return s


def build_reconx():
    W, band = CARD_W, BAND
    cx, cy = 435, 76
    art = []
    art.append(f'<rect width="{W}" height="{band}" fill="#F7F1E5"/>')
    art.append(f'<rect width="{W}" height="{band}" fill="url(#rxbg)"/>')
    # sun disc behind the map
    art.append(f'<circle cx="{cx}" cy="{cy}" r="62" fill="{GOLD}" opacity=".16"/>')
    art.append(f'<circle cx="{cx}" cy="{cy}" r="44" fill="{GOLD}" opacity=".14"/>')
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
        art.append(f'<path d="{" ".join(pts)} Z" fill="none" stroke="{GOLD_DEEP}" stroke-opacity="{0.5 - k * 0.05:.2f}" stroke-width="1"/>')
    # faint grid marks / scale
    art.append(f'<g stroke="{BROWN}" stroke-opacity=".4" stroke-width="1">'
               '<path d="M34 114 H116 M34 109 V119 M58 111 V117 M82 111 V117 M106 109 V119"/>'
               '<path d="M30 132 H72" stroke-dasharray="2 4"/></g>')
    art.append(f'<circle cx="34" cy="114" r="2.2" fill="{BROWN}"/>')
    # network nodes and links
    nodes = [(300, 84), (340, 46), (392, 68), (418, 44), (462, 58), (510, 88),
             (478, 112), (420, 104), (362, 104), (446, 82), (556, 60)]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 0),
             (2, 7), (7, 9), (9, 4), (5, 10), (9, 6), (2, 9)]
    for a, b in edges:
        x1, y1 = nodes[a]
        x2, y2 = nodes[b]
        art.append(f'<path class="dash" d="M{x1} {y1} L{x2} {y2}" stroke="{BROWN}" stroke-opacity=".55" stroke-width="1.05"/>')
    for i, (x, y) in enumerate(nodes):
        accent = i in (4, 9)
        art.append(f'<circle cx="{x}" cy="{y}" r="{4.6 if accent else 3.4}" fill="{"#B89A5A" if accent else ESPRESSO}"/>')
        if i in (4, 9, 2, 5):
            art.append(f'<circle class="rp" cx="{x}" cy="{y}" r="11" stroke="{GOLD}" stroke-width="1.1" '
                       f'style="animation-delay:-{i * 1.3:.1f}s"/>')
    # small crosshair marks
    for x, y in ((268, 44), (570, 108), (316, 128)):
        art.append(f'<path d="M{x - 4} {y} H{x + 4} M{x} {y - 4} V{y + 4}" stroke="{GOLD_DEEP}" stroke-opacity=".6" stroke-width="1"/>')
    art.append(f'<defs><linearGradient id="rxbg" x1="0" y1="0" x2="1" y2="1">'
               f'<stop offset="0" stop-color="#FBF6EC"/><stop offset="1" stop-color="#EFE4CE"/></linearGradient></defs>')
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
    art = []
    art.append(f'<rect width="{W}" height="{band}" fill="url(#htbg)"/>')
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
    fills = {(-1, 0): "#E8D5AE", (1, 0): "#E3CDA1", (0, -1): "#EAD9B6", (0, 1): "#DCC497",
             (-1, -1): "#EDE0C3", (1, 1): "#EFE3C8", (-2, 1): "#F0E5CD", (2, -1): "#F0E5CD",
             (-1, 2): "#F1E7D1"}
    for q, r, hx, hy in cells:
        fill = fills.get((q, r), "none")
        op = ".9" if fill != "none" else ".55"
        art.append(f'<polygon points="{hex_points(hx, hy, hr - 2.2)}" fill="{fill}" fill-opacity="{op}" '
                   f'stroke="{GOLD_DEEP}" stroke-opacity=".55" stroke-width="1.05"/>')
    # central glowing cell
    art.append(f'<circle cx="{cx}" cy="{cy}" r="{hr + 12}" fill="{GOLD}" opacity=".2" class="pulse"/>')
    art.append(f'<polygon points="{hex_points(cx, cy, hr - 2.2)}" fill="url(#hexg)"/>')
    art.append(f'<polygon points="{hex_points(cx, cy, hr - 2.2)}" fill="none" stroke="{GOLD_DEEP}" stroke-width="1.3"/>')
    art.append(f'<polygon points="{hex_points(cx, cy, hr - 10)}" fill="none" stroke="{IVORY}" stroke-opacity=".6" stroke-width="1"/>')
    # honeycomb glow hexes on the left
    for hx, hy, sz, d in ((70, 46, 22, -1), (98, 84, 16, -3), (48, 108, 14, -5)):
        art.append(f'<polygon class="hex" style="animation-delay:{d}s" points="{hex_points(hx, hy, sz)}" '
                   f'fill="none" stroke="{GOLD}" stroke-opacity=".6" stroke-width="1.2"/>')
    # dotted flight path and a minimal bee
    art.append(f'<path class="dash" d="M118 74 C 180 34 236 96 288 62" fill="none" stroke="{BROWN}" '
               f'stroke-opacity=".55" stroke-width="1.2" stroke-linecap="round"/>')
    bee = (f'<g transform="translate(212 66)"><g class="fly">'
           f'<ellipse cx="-5" cy="-8" rx="7" ry="4.2" fill="{IVORY}" stroke="{GOLD_DEEP}" stroke-width="1" transform="rotate(-24 -5 -8)"/>'
           f'<ellipse cx="5" cy="-8" rx="7" ry="4.2" fill="{IVORY}" stroke="{GOLD_DEEP}" stroke-width="1" transform="rotate(24 5 -8)"/>'
           f'<ellipse cx="0" cy="0" rx="9.5" ry="6.2" fill="{ESPRESSO}"/>'
           f'<path d="M-3 -5.6 v11.2 M2 -5.4 v10.8" stroke="{GOLD_LIGHT}" stroke-width="1.7"/>'
           f'<circle cx="9.5" cy="0" r="4.2" fill="{ESPRESSO}"/>'
           f'<path d="M12 -2 L17 -5 M12 2 L17 5" stroke="{ESPRESSO}" stroke-width="1" stroke-linecap="round"/>'
           f'<path d="M-6 6 L-9 11 L-4 7 Z" fill="{ESPRESSO}"/>'
           f'</g></g>')
    art.append(bee)
    art.append(f'<g stroke="{GOLD}" stroke-opacity=".45" stroke-width="1" fill="none">'
               f'<path d="M520 26 l10 0 M525 21 l0 10"/><path d="M292 120 l8 0 M296 116 l0 8"/></g>')
    defs = (f'<linearGradient id="htbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FBF5E8"/>'
            f'<stop offset="1" stop-color="#EFE2C7"/></linearGradient>'
            f'<linearGradient id="hexg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D9BF8C"/>'
            f'<stop offset="1" stop-color="{GOLD}"/></linearGradient>')
    s2 = card_shell("HONEYTRACE", "AI-Powered Honeypot & Defense Platform", "v1.0.0",
                    "Adaptive deception and attacker-intelligence platform for defensive security monitoring.",
                    defs + "".join(art))
    (OUT / "repo-honeytrace.svg").write_text(s2.render())
    return "repo-honeytrace.svg"


def build_redfence():
    W, band = CARD_W, BAND
    art = []
    art.append(f'<rect width="{W}" height="{band}" fill="url(#rfbg)"/>')
    cx, cy = 430, 78
    # faint radial rings
    for r in (74, 56, 38):
        art.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{GOLD}" stroke-opacity=".35" stroke-width="1" '
                   f'stroke-dasharray="{"3 7" if r == 74 else "none"}"/>')
    art.append(f'<circle class="orbit" cx="{cx}" cy="{cy}" r="88" fill="none" stroke="{BROWN}" stroke-opacity=".3" '
               f'stroke-width="1" stroke-dasharray="2 10" stroke-linecap="round"/>')
    # side fence rails
    art.append(f'<g stroke="{BROWN}" stroke-opacity=".5" stroke-width="1.3" fill="none">'
               '<path d="M40 90 H330 M40 74 H330" stroke-dasharray="1 0"/>'
               '<path d="M70 62 V102 M120 62 V102 M170 62 V102 M220 62 V102 M270 62 V102"/>'
               '<path d="M112 62 l16 -10 v50 l-16 -10 Z" fill="#F8F2E6" fill-opacity=".55"/>'
               '<path d="M212 62 l16 -10 v50 l-16 -10 Z" fill="#F8F2E6" fill-opacity=".55"/></g>')
    art.append(f'<path d="M330 82 H390 M475 82 H545" stroke="{GOLD_DEEP}" stroke-opacity=".55" stroke-width="1.2"/>')
    # shield
    art.append(f'<circle class="shield" cx="{cx}" cy="{cy}" r="54" fill="{GOLD}" opacity=".5"/>')
    shield = f"M{cx} {cy - 50} L{cx + 44} {cy - 34} V{cy + 2} C{cx + 44} {cy + 30} {cx + 18} {cy + 48} {cx} {cy + 56} C{cx - 18} {cy + 48} {cx - 44} {cy + 30} {cx - 44} {cy + 2} V{cy - 34} Z"
    art.append(f'<defs><clipPath id="shclip"><path d="{shield}"/></clipPath></defs>')
    art.append(f'<path d="{shield}" fill="#F8F2E6" stroke="{ESPRESSO}" stroke-width="1.8"/>')
    art.append(f'<g clip-path="url(#shclip)">')
    # circuit traces inside the shield
    traces = [
        f"M{cx - 30} {cy - 20} H{cx - 12} V{cy + 8} H{cx + 8}",
        f"M{cx + 30} {cy - 20} H{cx + 12} V{cy + 2}",
        f"M{cx} {cy - 38} V{cy - 14} H{cx - 18}",
        f"M{cx - 26} {cy + 26} H{cx - 8} V{cy + 38}",
        f"M{cx + 26} {cy + 22} H{cx + 10} V{cy + 36}",
        f"M{cx} {cy - 14} V{cy + 20} H{cx + 16}",
    ]
    for d in traces:
        art.append(f'<path class="dash" d="{d}" fill="none" stroke="{GOLD_DEEP}" stroke-width="1.5" stroke-opacity=".85"/>')
    for nx, ny in ((cx - 30, cy - 20), (cx + 30, cy - 20), (cx - 8, cy + 38), (cx + 10, cy + 36),
                   (cx + 16, cy + 20), (cx - 18, cy - 14), (cx + 8, cy + 8)):
        art.append(f'<circle cx="{nx}" cy="{ny}" r="3" fill="{ESPRESSO}"/>')
    art.append(f'<circle class="pulse" cx="{cx}" cy="{cy - 2}" r="11" fill="{RUST}" opacity=".85"/>')
    art.append(f'<circle cx="{cx}" cy="{cy - 2}" r="4.2" fill="{IVORY}"/>')
    # fence bars through the bottom of the shield
    bars = "".join(f'<path d="M{cx - 36 + i * 12} {cy + 18} V{cy + 62}" stroke="{BROWN}" stroke-opacity=".45" stroke-width="1.2"/>' for i in range(7))
    art.append(bars + "</g>")
    art.append(f'<path d="{shield}" fill="none" stroke="{ESPRESSO}" stroke-width="1.8"/>')
    art.append(f'<path d="M{cx} {cy - 50} L{cx + 44} {cy - 34} V{cy + 2} C{cx + 44} {cy + 30} {cx + 18} {cy + 48} {cx} {cy + 56}" '
               f'fill="none" stroke="{GOLD}" stroke-width="1" stroke-opacity=".75"/>')
    art.append(f'<circle cx="556" cy="34" r="3" fill="{GOLD}" opacity=".8"/><circle cx="556" cy="48" r="1.8" fill="{BROWN}" opacity=".6"/>')
    defs = (f'<linearGradient id="rfbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FAF4E9"/>'
            f'<stop offset="1" stop-color="#EDE0C9"/></linearGradient>')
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
                         f'fill="#F8F3E9" stroke="{GOLD}" stroke-opacity=".65" stroke-width="1"/>')
            chips.append(s.icon(slug, x + 16, y + (chip_h - isz) / 2, isz, ESPRESSO))
            chips.append(s.text("mono", label, x + 16 + isz + 10, y + chip_h / 2 + 4.4, fs, fill=ESPRESSO, tracking=0.3))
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
    W, H = 1200, 210
    s = Svg(W, H, "A quiet golden-earth landscape at dusk: a low sun over misty mountains and warm fields, "
                  "a pine on the left, a torii gate and a small samurai silhouette on the ridge")
    s.css_add(PETAL_CSS + """
.glow{animation:glowf 9s ease-in-out infinite}
@keyframes glowf{50%{opacity:.55}}
.mist{animation:mistf 46s ease-in-out infinite alternate}
@keyframes mistf{from{transform:translateX(-36px)}to{transform:translateX(40px)}}
.pine{transform-box:fill-box;transform-origin:0% 100%;animation:pin 10s ease-in-out infinite alternate}
@keyframes pin{from{transform:rotate(-.8deg)}to{transform:rotate(.9deg)}}
.flock{animation:flockf 80s linear infinite}
@keyframes flockf{0%{transform:translate(0,0)}100%{transform:translate(-1420px,18px)}}
""")
    sun_x, sun_y = 610, 130
    far = mountain_fn(150, [(150, 56, 260), (430, 34, 200), (760, 44, 240), (1040, 60, 230)])
    mid = mountain_fn(162, [(60, 34, 200), (330, 26, 200), (700, 24, 190), (1160, 40, 220)])
    ground = lambda x: 172 - 0.022 * x - 5 * math.sin(x / 180 + .4) - 2 * math.sin(x / 55)
    s.defs.append(
        f'<linearGradient id="fsky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#F7F1E5"), (.5, "#F0E6D1"), (1, "#E6D7BA")])}</linearGradient>'
        f'<radialGradient id="fsun" cx=".42" cy=".4" r=".65"><stop offset="0" stop-color="#EDDCB6"/>'
        f'<stop offset=".62" stop-color="#D3B77E"/><stop offset="1" stop-color="#BE9F60"/></radialGradient>'
        f'<radialGradient id="fglow"><stop offset="0" stop-color="{GOLD_LIGHT}" stop-opacity=".6"/>'
        f'<stop offset=".55" stop-color="{GOLD}" stop-opacity=".2"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="fmist"><stop offset="0" stop-color="{IVORY}" stop-opacity=".95"/>'
        f'<stop offset=".6" stop-color="{IVORY}" stop-opacity=".55"/><stop offset="1" stop-color="{IVORY}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="fground" x1="0" y1="160" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
        f'{stops([(0, "#D8C49D"), (.6, "#C1A77A"), (1, "#AD8F60")])}</linearGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
    )
    s.add('<g clip-path="url(#frame)">')
    s.add(f'<rect width="{W}" height="{H}" fill="url(#fsky)"/>')
    s.add(f'<circle class="glow" cx="{sun_x}" cy="{sun_y}" r="190" fill="url(#fglow)"/>')
    s.add(f'<circle cx="{sun_x}" cy="{sun_y}" r="78" fill="url(#fsun)"/>')
    s.add(f'<circle cx="{sun_x}" cy="{sun_y}" r="98" fill="none" stroke="{GOLD}" stroke-opacity=".35" stroke-width="1.1" '
          f'stroke-dasharray="2 12" stroke-linecap="round"/>')
    s.add(f'<path d="{ridge(far, 190)}" fill="#DAC8A6" opacity=".85"/>')
    s.add(f'<g class="mist"><ellipse cx="300" cy="152" rx="270" ry="20" fill="url(#fmist)"/>'
          f'<ellipse cx="900" cy="158" rx="300" ry="18" fill="url(#fmist)"/></g>')
    s.add(f'<path d="{ridge(mid, 190)}" fill="#C6AD84" opacity=".85"/>')
    s.add(f'<g class="mist"><ellipse cx="640" cy="160" rx="360" ry="16" fill="url(#fmist)"/></g>')
    s.add(f'<path d="{ridge(ground, H)}" fill="url(#fground)"/>')
    s.add(f'<path d="{ridge_line(ground)}" fill="none" stroke="#EADBB9" stroke-width="1.5" stroke-opacity=".6"/>')
    for d in ("M-10 190 C 180 176 330 190 520 184 C 700 178 880 170 1060 168 C 1130 167 1180 164 1210 160",
              "M-10 202 C 170 192 350 204 540 198 C 730 192 900 184 1100 181"):
        s.add(f'<path d="{d}" fill="none" stroke="{GOLD_DEEP}" stroke-opacity=".32" stroke-width="1"/>')
    # torii and pines on the far ridge
    s.add(f'<g opacity=".82">{torii(420, 166, 0.62, BROWN)}</g>')
    s.add(f'<g fill="{BROWN}" opacity=".78">'
          '<path d="M468 166 L463 149 L468 155 L472 147 L477 166 Z"/>'
          '<path d="M366 168 L362 153 L366 158 L370 151 L374 168 Z"/></g>')
    # birds
    birds = []
    for bx, by, sc, d in ((0, 0, .9, 0), (22, 8, .78, -.3), (40, -4, .7, -.6)):
        birds.append(f'<g transform="translate({bx} {by}) scale({sc})">'
                     f'<path class="flap" d="M-9 0 Q-4.5 -6 0 0 Q4.5 -6 9 0" fill="none" stroke="{BROWN}" '
                     f'stroke-width="1.6" stroke-linecap="round" style="animation-delay:{d}s"/></g>')
    s.add(f'<g class="flock" style="animation-delay:-40s"><g transform="translate(1310 78)" opacity=".7">'
          + "".join(birds) + "</g></g>")
    # pine tree on the left
    gxl, gyl = 148, ground(148) + 2
    s.add(f'<g transform="translate({gxl} {gyl})"><g class="pine">'
          f'<path d="M0 0 C-3 -34 4 -64 0 -102 C-2 -116 -8 -124 -16 -132" fill="none" stroke="{ESPRESSO}" '
          f'stroke-width="6.5" stroke-linecap="round"/>'
          f'<path d="M0 -46 C-18 -54 -30 -66 -40 -82 M0 -62 C16 -70 30 -84 38 -100 M-1 -84 C-14 -94 -22 -104 -28 -116" '
          f'fill="none" stroke="{ESPRESSO}" stroke-width="3.4" stroke-linecap="round"/>')
    for cx, cy, r, rot in ((-40, -84, 26, 200), (-14, -132, 28, 190), (38, -102, 26, 168),
                           (-28, -116, 24, 198), (8, -104, 24, 170)):
        s.add(pine_cluster(cx, cy, r, n=12, spread=122, rot=rot))
    s.add("</g></g>")
    # small samurai on the right ridge
    sgx = 878
    s.add(f'<ellipse cx="{sgx}" cy="{ground(sgx) + 1:.1f}" rx="24" ry="3.2" fill="{ESPRESSO}" opacity=".16"/>')
    s.add(samurai(sgx, ground(sgx) + 1, .8))
    # gold particles and petals
    rng = random.Random(5)
    parts = []
    for i in range(16):
        x = rng.uniform(30, 1170)
        y = rng.uniform(80, 198)
        r = rng.uniform(.8, 1.7)
        parts.append(f'<circle class="{"pa" if i % 2 else "pb"}" cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" '
                     f'style="animation-delay:-{rng.uniform(0, 18):.1f}s"/>')
    s.add(f'<g fill="{GOLD}" opacity=".58">' + "".join(parts) + "</g>")
    p = [(1180, 84, "p1", -3, .85), (1130, 46, "p2", -9, .75), (1060, 96, "p3", -5, .8),
         (980, 62, "p4", -13, .7), (1204, 130, "p2", -15, .75), (760, 84, "p1", -11, .65)]
    s.add(petals_layer(p, "#D6B3A5"))
    s.add("</g>")
    s.add(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="#D5C3A1"/>')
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
