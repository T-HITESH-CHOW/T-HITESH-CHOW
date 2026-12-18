#!/usr/bin/env python3
"""Build THE LAST CROWN profile as minimal animated SVGs (Jahanzaib-style format).

Outputs (assets/):
  banner.svg            minimal medieval dusk scene, knight resting under crimson tree
  social-<key>.svg      rounded social pills (LinkedIn, Instagram, X, Gmail, GitHub)
  h-projects.svg        Projects heading
  h-tools.svg           Tools heading
  repo-reconx.svg       RECONX — The Watchtower project card (animated art band)
  repo-honeytrace.svg   HONEYTRACE — The Forbidden Fortress project card
  tools.svg             two-row animated tool chip marquee (real logos)
  footer.svg            closing panoramic scene (no text)

All text is outlined (fontTools), all motion is CSS/SMIL inside the SVG, and every
weight is regular/medium — no bold text or quotes anywhere.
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
BG = "#0B0A0A"
SURFACE = "#151313"
STONE = "#211C1B"
CRIMSON = "#982B38"
DEEP_CRIMSON = "#5D1723"
GOLD = "#C9A45C"
GOLD_LIGHT = "#E8C987"
SILVER = "#C4C6CA"
MUTED = "#A8A09A"
PRIMARY = "#F2EDE7"

FONT_FILES = {
    "cinzel": "Cinzel-Regular.ttf",
    "inter": "Inter-Regular.ttf",
    "mono": "JetBrainsMono-Medium.ttf",
}
FONT_PREFIX = {"cinzel": "c", "inter": "n", "mono": "m"}

_CACHE = {}


def font_data(name):
    if name not in _CACHE:
        f = TTFont(str(FONTS / FONT_FILES[name]))
        _CACHE[name] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"])
    return _CACHE[name]


class Svg:
    """Small SVG document builder with shared glyph + icon defs."""

    def __init__(self, w, h, title, extra_defs=""):
        self.w, self.h, self.title = w, h, title
        self.defs = [extra_defs] if extra_defs else []
        self.css = []
        self.body = []
        self.glyphs = {}       # id -> d
        self.icons = {}        # id -> markup reference
        self._icon_done = set()
        self._glyph_count = 0

    def add(self, *markup):
        self.body.extend(markup)

    def css_add(self, text):
        self.css.append(text)

    # ---- text as outlined glyphs (deduplicated) ----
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

    # ---- icons ----
    def icon(self, slug, x, y, size, color, viewbox=24):
        """Real product mark: vector paths from Simple Icons, or embedded PNG mark."""
        if slug in ("nmap", "nuclei", "vscode"):
            b64 = (ICON_B64 / f"{slug}.txt").read_text().strip()
            return (f'<image href="data:image/png;base64,{b64}" x="{x:.2f}" y="{y:.2f}" '
                    f'width="{size:.2f}" height="{size:.2f}" preserveAspectRatio="xMidYMid meet"/>')
        if slug == "linkedin":
            k = size / 20
            t, _ = self._text_only("inter", "in", 3.0, 15.2, 14.5, fill=BG, tracking=-0.6, cache_key="li")
            return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.4f})">'
                    f'<rect x="0" y="0" width="20" height="20" rx="4" fill="{color}"/>{t}</g>')
        if slug == "globe":
            k = size / 24
            d = ("M12 2.5a9.5 9.5 0 1 0 0 19a9.5 9.5 0 1 0 0-19zM2.5 12h19M12 2.5"
                 "c-2.6 2.8-3.9 6-3.9 9.5s1.3 6.7 3.9 9.5c2.6-2.8 3.9-6 3.9-9.5S14.6 5.3 12 2.5z")
            return (f'<path d="{d}" transform="translate({x:.2f} {y:.2f}) scale({k:.4f})" fill="none" '
                    f'stroke="{color}" stroke-width="{1.6 / k:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')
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

    def _text_only(self, font, text, x, y, size, fill=PRIMARY, tracking=0.0, cache_key=""):
        """Text using separate glyph ids (used inside transformed icon groups)."""
        f, gs, cmap, upm, hmtx = font_data(font)
        k = size / upm
        uses = []
        pen = 0.0
        first = True
        for ch in text:
            gname = cmap.get(ord(ch))
            gid = f"{cache_key}{ord(ch):x}"
            adv = hmtx[gname][0]
            if not first:
                pen += tracking / k
            if ch != " ":
                if gid not in self.glyphs:
                    penp = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}")
                    gs[gname].draw(penp)
                    self.glyphs[gid] = penp.getCommands()
                uses.append(f'<use href="#{gid}" x="{pen:.0f}"/>')
            pen += adv
            first = False
        return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})" fill="{fill}">'
                + "".join(uses) + "</g>"), pen * k

    def render(self):
        glyph_defs = "".join(f'<path id="{gid}" d="{d}"/>' for gid, d in sorted(self.glyphs.items()))
        defs = glyph_defs + "".join(self.defs)
        css = "".join(self.css)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img" aria-label="{self.title}">'
                f"<title>{self.title}</title>"
                + (f"<defs>{defs}</defs>" if defs else "")
                + (f"<style>{css}</style>" if css else "")
                + "".join(self.body) + "</svg>\n")


# ---- shared scene helpers ---------------------------------------------------
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def stars(svg, count, x0, x1, y0, y1, seed, lo=0.8, hi=1.7):
    rng = random.Random(seed)
    for _ in range(count):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        r = rng.uniform(lo, hi)
        dur = rng.uniform(3.2, 6.5)
        delay = rng.uniform(0, 6)
        col = rng.choice(["#F2EDE7", "#E8C987", "#C4C6CA"])
        op = rng.uniform(0.35, 0.9)
        svg.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{col}" fill-opacity="{op:.2f}" '
                f'class="tw" style="animation-duration:{dur:.1f}s;animation-delay:-{delay:.1f}s"/>')
    svg.css_add("@keyframes tw{0%,100%{opacity:.2}50%{opacity:.95}}"
                ".tw{animation:tw 5s ease-in-out infinite}")


def cloud(x, y, s, fill, opacity=0.55):
    return (f'<g transform="translate({x} {y}) scale({s})" opacity="{opacity}">'
            f'<path d="M0 0 C2 -16 18 -24 32 -17 C42 -34 70 -35 82 -15 C102 -22 122 -10 122 0 Z" fill="{fill}"/>'
            f'<path d="M-34 0 C-32 -9 -22 -13 -13 -9 C-7 -18 8 -18 15 -8 C26 -11 36 -4 38 0 Z" fill="{fill}" opacity=".8"/>'
            f"</g>")


def leaf(x, y, s, color, cls, dur, delay, opacity=0.95):
    d = "M0 -7 C6 -4 7 3 0 8 C-7 3 -6 -4 0 -7 Z"
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.2f})">'
            f'<path class="lf {cls}" style="animation-duration:{dur:.1f}s;animation-delay:-{delay:.1f}s" '
            f'd="{d}" fill="{color}" fill-opacity="{opacity}"/></g>')


LEAF_CSS = ("@keyframes lfA{from{transform:translate(0,-30px) rotate(0deg)}to{transform:translate(-78px,480px) rotate(300deg)}}"
            "@keyframes lfB{from{transform:translate(0,-30px) rotate(0deg)}to{transform:translate(58px,480px) rotate(-260deg)}}"
            "@keyframes lfC{from{transform:translate(0,-30px) rotate(0deg)}to{transform:translate(-26px,480px) rotate(210deg)}}"
            ".lf{animation-timing-function:linear;animation-iteration-count:infinite}")


def falling_leaves(svg, n, x0, x1, y0, y1, seed, smin=0.55, smax=1.15, dur=(9, 15),
                   colors=(CRIMSON, "#B94350", "#D4665A", "#7A1F2B", GOLD)):
    rng = random.Random(seed)
    for _ in range(n):
        x = rng.uniform(x0, x1)
        y = rng.uniform(y0, y1)
        cls = rng.choice(["lfA", "lfB", "lfC"])
        svg.add(leaf(x, y, rng.uniform(smin, smax), rng.choice(colors), cls,
                     rng.uniform(*dur), rng.uniform(0, 14), rng.uniform(0.7, 0.98)))


def mountains(pts, base_y, w, fill, opacity=1.0, h=None):
    """pts: [(x, y), ...] silhouette points; closes down to base_y."""
    d = f"M0 {base_y} L" + " L".join(f"{x} {y}" for x, y in pts) + f" L{w} {base_y} Z"
    return f'<path d="{d}" fill="{fill}" opacity="{opacity}"/>'


def tree(svg, x, y, s, seed=1, canopy_scale=1.0):
    """Crimson autumn tree. Origin = trunk base centre; grows upward."""
    rng = random.Random(seed)
    # trunk + roots + main branches
    svg.add(f'<g transform="translate({x} {y}) scale({s})">')
    svg.add('<path d="M-24 4 C-20 -6 -18 -40 -12 -150 C-10 -190 -4 -210 2 -232 '
            'L10 -232 C16 -206 20 -180 20 -150 C22 -60 26 -8 34 4 C18 8 -8 8 -24 4 Z" fill="#1A1118"/>')
    svg.add('<path d="M0 -196 C-40 -222 -112 -232 -176 -224 C-124 -242 -58 -244 -2 -220 Z" fill="#1A1118"/>')
    svg.add('<path d="M4 -214 C28 -252 74 -270 128 -262 C84 -280 32 -270 2 -238 Z" fill="#1A1118"/>')
    svg.add('<path d="M-6 -170 C-38 -188 -78 -190 -116 -178 C-84 -200 -40 -204 -4 -188 Z" fill="#1A1118"/>')
    svg.add('<path d="M8 -186 C40 -206 86 -208 120 -196 C86 -220 40 -218 6 -200 Z" fill="#1A1118"/>')
    svg.add('<path d="M14 -120 C30 -132 52 -134 70 -126 C52 -146 28 -144 12 -132 Z" fill="#1A1118"/>')
    # bark hints
    svg.add('<path d="M-8 -188 C-8 -120 -4 -52 0 -4 M8 -180 C10 -120 12 -60 16 -6" stroke="#2A1A24" '
            'stroke-width="2" fill="none" opacity=".8"/>')
    # canopy clumps: back -> mid -> light (toward upper-left sun side)
    cx, cy = -52 * canopy_scale, -280
    layers = [
        (26, "#45101C", 1.45, -6), (28, "#631725", 1.18, 0), (24, "#83202F", 0.95, 6),
        (17, "#9E2F3E", 0.76, 10), (9, "#C4555A", 0.58, 12), (2, "#C9A45C", 0.34, 4),
    ]
    for count, col, rad, dy in layers:
        for _ in range(count):
            ang = rng.uniform(0, 2 * math.pi)
            rr = rng.random() ** 0.6
            px = cx + math.cos(ang) * rr * 208 * canopy_scale * (0.9 + 0.1 * rng.random())
            py = cy + dy + math.sin(ang) * rr * 86 * (0.85 + 0.15 * rng.random())
            r = rng.uniform(20, 42) * rad * canopy_scale
            svg.add(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{r:.0f}" fill="{col}"/>')
    svg.add("</g>")


def castle(x, y, s, fill="#1C1222", win="#E8C987", flag=CRIMSON, glow=None):
    parts = [f'<g transform="translate({x} {y}) scale({s})">']
    if glow:
        parts.append(f'<ellipse cx="0" cy="-52" rx="96" ry="58" fill="url(#castleGlow)" opacity="{glow}"/>')
    # walls with crenellations
    parts.append(f'<path d="M-64 0 V-46 h9 v-9 h9 v9 h14 v-10 h10 v10 h44 v-10 h10 v10 h14 v-9 h9 v9 h9 V0 Z" fill="{fill}"/>')
    # left tower
    parts.append(f'<rect x="-66" y="-88" width="20" height="48" fill="{fill}"/>')
    parts.append(f'<path d="M-71 -88 L-56 -118 L-41 -88 Z" fill="{fill}"/>')
    parts.append(f'<path d="M-56 -118 V-136" stroke="{fill}" stroke-width="2.5"/><path d="M-56 -136 l15 5 l-15 5 Z" fill="{flag}"/>')
    # right tower
    parts.append(f'<rect x="46" y="-78" width="18" height="38" fill="{fill}"/>')
    parts.append(f'<path d="M42 -78 L55 -104 L68 -78 Z" fill="{fill}"/>')
    parts.append(f'<path d="M55 -104 V-120" stroke="{fill}" stroke-width="2.2"/><path d="M55 -120 l13 4 l-13 4 Z" fill="{flag}"/>')
    # main keep spire
    parts.append(f'<rect x="-12" y="-86" width="24" height="40" fill="{fill}"/>')
    parts.append(f'<path d="M-17 -86 L0 -118 L17 -86 Z" fill="{fill}"/>')
    parts.append(f'<path d="M0 -118 V-134" stroke="{fill}" stroke-width="2.5"/><path d="M0 -134 l14 4 l-14 4 Z" fill="{flag}"/>')
    # gate arch
    parts.append(f'<path d="M-9 0 V-22 A9 9 0 0 1 9 -22 V0 Z" fill="{BG}"/>')
    # lit windows
    for wx, wy in ((-56, -74), (55, -66), (0, -72), (-22, -34), (24, -34), (-44, -34), (44, -34)):
        parts.append(f'<rect x="{wx - 1.6}" y="{wy}" width="3.2" height="6" rx="1.2" fill="{win}"/>')
    parts.append("</g>")
    return "".join(parts)


def tower_scene(x, y, s, glow_id="towerGlow"):
    """Stone watchtower silhouette with crimson lantern room. Origin = base centre."""
    p = [f'<g transform="translate({x} {y}) scale({s})">']
    p.append(f'<ellipse cx="0" cy="-166" rx="70" ry="46" fill="url(#{glow_id})" class="pulse"/>')
    # tower body
    p.append('<path d="M-30 0 L-23 -96 L-27 -108 H27 L23 -96 L30 0 Z" fill="#150D16"/>')
    p.append('<path d="M-27 -108 V-116 h7 v5 h8 v-5 h8 v5 h8 v-5 h7 v8 Z" fill="#150D16"/>')
    # lantern room
    p.append('<rect x="-17" y="-146" width="34" height="30" fill="#150D16"/>')
    p.append(f'<rect x="-11" y="-141" width="22" height="20" rx="2" fill="{GOLD_LIGHT}" class="pulse"/>')
    p.append('<path d="M-14 -146 H14 M0 -146 V-116 M-6 -146 V-116 M6 -146 V-116" stroke="#150D16" stroke-width="2.4"/>')
    # roof spire
    p.append('<path d="M-22 -146 L0 -184 L22 -146 Z" fill="#150D16"/>')
    p.append(f'<path d="M0 -184 V-202" stroke="#150D16" stroke-width="2.4"/><path d="M0 -202 l14 4 l-14 4 Z" fill="{CRIMSON}"/>')
    # stone texture
    p.append('<path d="M-18 -80 h10 M2 -76 h12 M-14 -58 h14 M4 -52 h10 M-20 -36 h12 M0 -30 h14" stroke="#2A1B28" stroke-width="2" opacity=".8"/>')
    # doorway
    p.append(f'<path d="M-8 0 V-22 A8 8 0 0 1 8 -22 V0 Z" fill="{BG}"/>')
    p.append("</g>")
    return "".join(p)


def knight_seated(x, y, s=1.0):
    """Knight in battle-worn silver plate and crimson cloak, resting against the tree."""
    return f'''<g transform="translate({x} {y}) scale({s})">
  <!-- crimson cloak pooled behind -->
  <path d="M16 -58 C-14 -52 -50 -26 -74 -8 C-88 2 -84 15 -66 18 L16 19 Z" fill="#6E1B28"/>
  <path d="M11 -51 C-16 -41 -44 -20 -64 -6" stroke="#982B38" stroke-width="3" fill="none" opacity=".85"/>
  <!-- pale inner lining at the hip -->
  <path d="M10 -30 C-8 -24 -26 -10 -36 3 L-22 7 C-12 -4 2 -15 16 -19 Z" fill="#C9C2B8" opacity=".55"/>
  <!-- far leg (lower, shaded) -->
  <path d="M1 4 C-21 2 -45 5 -65 12 L-67 20 C-45 16 -22 12 -4 13 Z" fill="#8F9298"/>
  <path d="M-65 12 L-79 14 C-84 16 -84 22 -77 23 L-64 20 Z" fill="#63666C"/>
  <!-- near leg -->
  <path d="M3 -8 C-19 -16 -45 -18 -70 -9 L-76 0 C-52 -7 -27 -3 -6 4 Z" fill="#B9BCC2"/>
  <path d="M-70 -9 L-84 -7 C-89 -5 -89 2 -82 4 L-68 2 Z" fill="#7E8288"/>
  <path d="M-42 -13 L-43 -4 M-22 -13 L-23 -5" stroke="#767A80" stroke-width="2"/>
  <ellipse cx="-4" cy="-2" rx="11" ry="9" fill="#D8DBDF"/>
  <!-- torso cuirass -->
  <path d="M-3 -9 C1 -28 8 -46 21 -58 L39 -47 C28 -32 23 -16 21 2 Z" fill="#C4C6CA"/>
  <path d="M6 -30 C10 -42 17 -52 26 -57" stroke="#EDEFF1" stroke-width="3" fill="none" opacity=".75"/>
  <path d="M3 -19 L23 -7" stroke="#8E9096" stroke-width="2" opacity=".7"/>
  <!-- pauldron -->
  <ellipse cx="33" cy="-52" rx="14" ry="11" fill="#D8DBDF" stroke="#8E9096" stroke-width="1.6"/>
  <!-- arm resting on knee -->
  <path d="M30 -46 C17 -38 2 -31 -15 -27" stroke="#C4C6CA" stroke-width="9" stroke-linecap="round" fill="none"/>
  <path d="M31 -47 C18 -39 3 -32 -14 -28" stroke="#EDEFF1" stroke-width="2.2" stroke-linecap="round" fill="none" opacity=".55"/>
  <circle cx="-18" cy="-26" r="6" fill="#8E9096"/>
  <!-- helmet + plume -->
  <circle cx="42" cy="-68" r="12" fill="#C4C6CA"/>
  <path d="M33 -70 h13" stroke="#150D16" stroke-width="2.6" stroke-linecap="round"/>
  <path d="M35 -61 C39 -58 45 -58 49 -61" stroke="#8E9096" stroke-width="1.8" fill="none"/>
  <path d="M41 -79 C43 -86 52 -88 58 -84 C51 -84 46 -81 44 -76 Z" fill="#982B38"/>
  <path d="M46 -79 C62 -91 78 -86 86 -70 C72 -78 60 -76 50 -66 Z" fill="#982B38"/>
  <path d="M48 -75 C60 -83 72 -80 80 -70" stroke="#C9584E" stroke-width="2" fill="none" opacity=".8"/>
  <!-- sword resting along the ground -->
  <path d="M-6 0 L-46 30 L-42 36 L-2 6 Z" fill="#D8DBDF"/>
  <path d="M-6 0 L-46 30" stroke="#F2EDE7" stroke-width="1.4" opacity=".55"/>
  <rect x="-12" y="-6" width="20" height="4.6" rx="2" transform="rotate(-38 -2 -4)" fill="{GOLD}"/>
  <circle cx="-1" cy="-1" r="4.2" fill="{GOLD}"/>
</g>'''


def knight_standing(x, y, s=1.0):
    """Knight standing with sword, crimson cloak. Origin = feet centre."""
    return f'''<g transform="translate({x} {y}) scale({s})">
  <!-- cape -->
  <path d="M8 -80 C-16 -74 -36 -46 -44 -6 L-28 0 C-24 -34 -8 -64 12 -74 Z" fill="#7A1F2B"/>
  <path d="M4 -72 C-14 -62 -28 -38 -36 -10" stroke="#A33343" stroke-width="2.6" fill="none" opacity=".8"/>
  <!-- legs -->
  <path d="M-10 -46 L-13 -4 L-4 -1 L1 -46 Z" fill="#B9BCC2"/>
  <path d="M3 -46 L2 -2 L12 -2 L13 -46 Z" fill="#9EA1A7"/>
  <path d="M-13 -4 L-16 2 L-2 2 L-4 -1 Z" fill="#6E7278"/>
  <path d="M2 -2 L1 3 L14 3 L12 -2 Z" fill="#6E7278"/>
  <ellipse cx="-6" cy="-46" rx="6" ry="5" fill="#D8DBDF"/>
  <ellipse cx="8" cy="-46" rx="6" ry="5" fill="#D8DBDF"/>
  <!-- cuirass + tabard -->
  <path d="M-14 -82 L16 -82 L20 -42 L-12 -42 Z" fill="#C4C6CA"/>
  <path d="M-4 -82 H6 V-44 H-4 Z" fill="#982B38"/>
  <path d="M-6 -62 h12 M-4 -56 h8" stroke="{GOLD}" stroke-width="1.6"/>
  <ellipse cx="-16" cy="-80" rx="8" ry="7" fill="#D8DBDF"/>
  <ellipse cx="18" cy="-80" rx="8" ry="7" fill="#D8DBDF"/>
  <!-- arms -->
  <path d="M-16 -76 C-22 -64 -26 -54 -26 -46" stroke="#C4C6CA" stroke-width="7" stroke-linecap="round" fill="none"/>
  <path d="M18 -76 C22 -66 24 -56 22 -48" stroke="#B9BCC2" stroke-width="7" stroke-linecap="round" fill="none"/>
  <!-- sword -->
  <path d="M-27 -52 L-27 4 L-22 4 L-22 -52 Z" fill="#D8DBDF"/>
  <path d="M-27 -52 L-22 -52" stroke="#F2EDE7" stroke-width="1.4"/>
  <rect x="-34" y="-54" width="19" height="4" rx="2" fill="{GOLD}"/>
  <rect x="-27" y="-62" width="5" height="9" fill="#5D1723"/>
  <circle cx="-24.5" cy="-64" r="3.6" fill="{GOLD}"/>
  <!-- helmet -->
  <circle cx="2" cy="-94" r="10" fill="#C4C6CA"/>
  <path d="M-6 -95 h12" stroke="#150D16" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M6 -102 C8 -110 18 -112 24 -106 C17 -107 12 -104 9 -98 Z" fill="#982B38"/>
  <path d="M11 -102 C24 -114 40 -108 46 -92 C34 -100 24 -98 15 -90 Z" fill="#982B38"/>
</g>'''


# ---- banner -----------------------------------------------------------------
def build_banner():
    W, H = 1200, 440
    defs = '''
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#100B12"/><stop offset=".44" stop-color="#281624"/>
  <stop offset=".62" stop-color="#6A2330"/><stop offset=".705" stop-color="#B4604A"/>
  <stop offset=".742" stop-color="#C9A45C"/><stop offset=".775" stop-color="#3A1C27"/>
  <stop offset="1" stop-color="#0F0A10"/>
</linearGradient>
<radialGradient id="sunGlow" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#F6DDA8" stop-opacity=".85"/><stop offset=".45" stop-color="#E8B877" stop-opacity=".35"/>
  <stop offset="1" stop-color="#C9A45C" stop-opacity="0"/>
</radialGradient>
<radialGradient id="mist" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#E4D3C4" stop-opacity=".22"/><stop offset="1" stop-color="#C4C6CA" stop-opacity="0"/>
</radialGradient>
<radialGradient id="castleGlow" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#E8C987" stop-opacity=".35"/><stop offset="1" stop-color="#C9A45C" stop-opacity="0"/>
</radialGradient>
<linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#1E1422"/><stop offset="1" stop-color="#0C0810"/>
</linearGradient>'''
    s = Svg(W, H, "The Last Crown — a lone knight rests beneath a crimson autumn tree, with a distant castle and misty mountains at dusk", defs)
    s.css_add(LEAF_CSS)
    s.css_add("@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
              ".in{animation:in 1.2s cubic-bezier(.2,.7,.2,1) both}"
              "@keyframes glowPulse{0%,100%{opacity:.55}50%{opacity:.9}}"
              ".glow{animation:glowPulse 7s ease-in-out infinite}")
    s.add(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
    stars(s, 46, 20, 1180, 14, 230, seed=5)
    # sun + halo
    s.add('<circle cx="545" cy="132" r="120" fill="url(#sunGlow)" class="glow"/>')
    s.add('<circle cx="545" cy="132" r="30" fill="#F4DDAE"/><circle cx="545" cy="132" r="23" fill="#F9E9C6" opacity=".7"/>')
    # thin cloud strips
    s.add('<g opacity=".55"><animateTransform attributeName="transform" type="translate" values="0 0;-22 0;0 0" dur="120s" repeatCount="indefinite"/>'
          + cloud(250, 84, 1.05, "#4A2C40", 0.65) + cloud(660, 64, 0.8, "#3F2739", 0.55) + cloud(800, 150, 0.9, "#3A2436", 0.45) + '</g>')
    # far mountains
    s.add(mountains([(0, 242), (70, 206), (150, 232), (230, 190), (310, 224), (390, 200), (470, 238), (560, 212),
                     (650, 236), (730, 206), (810, 232), (900, 214), (1000, 236), (1100, 208), (1200, 232)], 300, W, "#4A2A3E", 0.85))
    # sun haze behind mountains
    s.add('<ellipse cx="420" cy="262" rx="300" ry="46" fill="url(#sunGlow)" opacity=".5"/>')
    # distant castle on the left ridge
    s.add(castle(150, 286, 1.0, fill="#1D1322", glow=0.9))
    # mid mountains
    s.add(f'<path d="M0 440 V282 L90 252 L180 280 L280 244 L360 272 L470 252 L560 284 L680 262 '
          f'L790 286 L900 258 L1010 284 L1110 262 L1200 280 V440 Z" fill="#2B1A2C"/>')
    # drifting mist layers (parallax)
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;28 0;0 0" dur="90s" repeatCount="indefinite"/>'
          '<ellipse cx="240" cy="296" rx="300" ry="26" fill="url(#mist)"/>'
          '<ellipse cx="760" cy="304" rx="360" ry="30" fill="url(#mist)"/></g>')
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;-26 0;0 0" dur="110s" repeatCount="indefinite"/>'
          '<ellipse cx="520" cy="322" rx="420" ry="26" fill="url(#mist)"/>'
          '<ellipse cx="1060" cy="316" rx="260" ry="24" fill="url(#mist)"/></g>')
    # foreground hill
    s.add(f'<path d="M0 322 C140 306 320 318 470 330 C620 342 760 330 900 344 C1020 356 1120 352 1200 360 V{H} H0 Z" fill="url(#ground)"/>')
    # back grass tufts
    rng = random.Random(11)
    tufts = []
    for _ in range(70):
        gx = rng.uniform(0, 1200)
        gy = rng.uniform(336, 438)
        gh = rng.uniform(7, 20)
        col = rng.choice(["#241826", "#2C1C2A", "#1A111C"])
        tufts.append(f'<path d="M{gx:.0f} {gy:.0f} q{rng.uniform(-3,3):.1f} {-gh/2:.1f} {rng.uniform(-5,5):.1f} {-gh:.1f}" stroke="{col}" stroke-width="2" fill="none"/>')
    s.add("".join(tufts))
    # the crimson tree + resting knight
    tree(s, 1002, 432, 0.95, seed=7)
    s.add(f'<ellipse cx="922" cy="418" rx="124" ry="13" fill="#0A070C" opacity=".55"/>')
    s.add(knight_seated(924, 396, 1.18))
    # foreground grass around knight
    for gx, gy, gh in ((876, 428, 20), (900, 424, 14), (1020, 430, 22), (1066, 426, 16), (1110, 432, 24), (70, 440, 20), (130, 442, 26), (420, 440, 18), (640, 442, 22)):
        s.add(f'<path d="M{gx} {gy} q-3 -{gh//2} -7 -{gh} M{gx} {gy} q2 -{gh//2} 4 -{gh}" stroke="#1C1220" stroke-width="2.4" fill="none"/>')
    # falling leaves + gold motes
    falling_leaves(s, 26, 40, 1190, 30, 300, seed=17, smin=0.55, smax=1.2, dur=(10, 17))
    rng = random.Random(23)
    for _ in range(12):
        mx, my = rng.uniform(60, 1150), rng.uniform(240, 410)
        s.add(f'<circle cx="{mx:.0f}" cy="{my:.0f}" r="{rng.uniform(1.0, 2.0):.1f}" fill="{GOLD_LIGHT}" '
              f'fill-opacity="{rng.uniform(0.35, 0.8):.2f}" class="tw" style="animation-duration:{rng.uniform(3, 6):.1f}s;animation-delay:-{rng.uniform(0, 5):.1f}s"/>')
    # minimal name block — regular weight, no tagline, no quote
    g = '<g class="in">'
    g += s.text("cinzel", "HITESH TALAPANANI", 74, 78, 30, fill=PRIMARY, tracking=6.5, opacity=0.95)
    g += f'<rect x="76" y="93" width="70" height="1.5" fill="{GOLD}" opacity=".9"/>'
    g += s.text("inter", "cybersecurity  ·  ai security  ·  open source", 76, 118, 13.0, fill="#D9C39A", tracking=1.5, opacity=0.92)
    g += "</g>"
    s.add(g)
    (OUT / "banner.svg").write_text(s.render())
    return "banner.svg"


# ---- footer -----------------------------------------------------------------
def build_footer():
    W, H = 1200, 190
    defs = '''
<linearGradient id="fsky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#100B12"/><stop offset=".5" stop-color="#281624"/>
  <stop offset=".78" stop-color="#6A2330"/><stop offset=".92" stop-color="#B4604A"/>
  <stop offset="1" stop-color="#2A1622"/>
</linearGradient>
<radialGradient id="fmist" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#E4D3C4" stop-opacity=".28"/><stop offset="1" stop-color="#C4C6CA" stop-opacity="0"/>
</radialGradient>
<radialGradient id="crownGlow" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#F6DDA8" stop-opacity=".9"/><stop offset=".5" stop-color="#C9A45C" stop-opacity=".32"/>
  <stop offset="1" stop-color="#C9A45C" stop-opacity="0"/>
</radialGradient>
<linearGradient id="fground" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#1E1422"/><stop offset="1" stop-color="#0B0810"/>
</linearGradient>'''
    s = Svg(W, H, "The Last Crown — knight beneath the crimson tree at dusk, glowing crown, distant castle", defs)
    s.css_add(LEAF_CSS)
    s.css_add("@keyframes tw{0%,100%{opacity:.2}50%{opacity:.95}}.tw{animation:tw 5s ease-in-out infinite}"
              "@keyframes glowPulse{0%,100%{opacity:.5}50%{opacity:.95}}.pulse{animation:glowPulse 5s ease-in-out infinite}")
    s.add(f'<rect width="{W}" height="{H}" fill="url(#fsky)"/>')
    stars(s, 34, 12, 1188, 8, 84, seed=41, lo=0.6, hi=1.3)
    s.add('<circle cx="190" cy="56" r="42" fill="url(#crownGlow)" opacity=".55"/><circle cx="190" cy="56" r="15" fill="#F4DDAE"/>')
    s.add(mountains([(0, 128), (80, 104), (160, 122), (250, 96), (340, 120), (430, 100), (520, 126), (610, 108),
                     (700, 128), (790, 104), (880, 126), (980, 108), (1090, 126), (1200, 112)], 160, W, "#3E2638", 0.9))
    s.add(castle(352, 142, 0.72, fill="#1C1222", glow=0.8))
    s.add(mountains([(0, 156), (110, 140), (230, 156), (360, 142), (480, 158), (620, 144), (760, 160), (900, 146),
                     (1040, 158), (1140, 146), (1200, 154)], 178, W, "#241627"))
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;24 0;0 0" dur="80s" repeatCount="indefinite"/>'
          '<ellipse cx="300" cy="156" rx="300" ry="16" fill="url(#fmist)"/>'
          '<ellipse cx="820" cy="160" rx="340" ry="18" fill="url(#fmist)"/></g>')
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;-22 0;0 0" dur="100s" repeatCount="indefinite"/>'
          '<ellipse cx="600" cy="172" rx="420" ry="16" fill="url(#fmist)"/></g>')
    s.add(f'<path d="M0 164 C160 152 320 162 500 168 C680 174 840 164 1000 170 C1080 173 1150 170 1200 172 V{H} H0 Z" fill="url(#fground)"/>')
    # grass tufts
    rng = random.Random(51)
    tufts = []
    for _ in range(80):
        gx = rng.uniform(0, 1200)
        gy = rng.uniform(168, 190)
        gh = rng.uniform(5, 14)
        col = rng.choice(["#251826", "#2C1C2B", "#1A111C"])
        tufts.append(f'<path d="M{gx:.0f} {gy:.0f} q{rng.uniform(-3,3):.1f} {-gh/2:.1f} {rng.uniform(-5,5):.1f} {-gh:.1f}" stroke="{col}" stroke-width="2" fill="none"/>')
    s.add("".join(tufts))
    # tree right
    tree(s, 1076, 190, 0.52, seed=13, canopy_scale=1.0)
    # glowing crown on a stone
    s.add('<ellipse cx="836" cy="158" rx="70" ry="34" fill="url(#crownGlow)" class="pulse"/>')
    s.add('<path d="M808 178 q28 -12 56 0 l4 10 h-64 Z" fill="#1E1522"/>')
    s.add(f'''<g transform="translate(836 170)">
  <path d="M-17 0 L-20 -16 L-10 -9 L0 -21 L10 -9 L20 -16 L17 0 Z" fill="{GOLD}" stroke="#8C6A33" stroke-width="1.4" stroke-linejoin="round"/>
  <rect x="-17" y="-3" width="34" height="6" rx="2" fill="{GOLD}" stroke="#8C6A33" stroke-width="1.2"/>
  <circle cx="0" cy="-12" r="2.6" fill="{CRIMSON}"/><circle cx="-17" cy="-14" r="2" fill="{CRIMSON}"/><circle cx="17" cy="-14" r="2" fill="{CRIMSON}"/>
</g>''')
    # knight standing guard
    s.add('<ellipse cx="938" cy="182" rx="44" ry="7" fill="#09070C" opacity=".6"/>')
    s.add(knight_standing(938, 182, 0.88))
    # falling leaves
    falling_leaves(s, 16, 40, 1180, 20, 140, seed=61, smin=0.4, smax=0.85, dur=(8, 14))
    (OUT / "footer.svg").write_text(s.render())
    return "footer.svg"


# ---- project cards ----------------------------------------------------------
CARD_W, CARD_H, BAND = 590, 248, 84


def card_shell(s, title, tagline, desc_lines, stars_n, forks_n, lang, updated):
    inner = f'<clipPath id="cardClip"><rect x="0" y="0" width="{CARD_W}" height="{CARD_H}" rx="16"/></clipPath>'
    s.defs.insert(0, inner)
    # ---- text block (fades in like the reference cards) ----
    d0 = 0.15
    g = f'<g class="in" style="animation-delay:{d0}s">'
    g += s.text("cinzel", title, 26, BAND + 40, 26, fill=PRIMARY, tracking=1.4)
    g += s.text("mono", tagline, 564, BAND + 38, 10.4, fill=GOLD, tracking=2.2, anchor="end", opacity=0.95)
    for i, ln in enumerate(desc_lines):
        g += s.text("inter", ln, 26, BAND + 68 + i * 21, 15, fill=MUTED, tracking=0.2)
    g += "</g>"
    s.add(g)
    # footer line: stars, forks, language | updated
    fy = CARD_H - 22
    foot = f'<g class="in" style="animation-delay:{d0 + 0.12:.2f}s">'
    # star icon (vector)
    cx, cy, r = 33, fy - 4.5, 6.4
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.44
        pts.append(f"{cx + rr * math.cos(ang):.1f},{cy + rr * math.sin(ang):.1f}")
    foot += f'<polygon points="{" ".join(pts)}" fill="none" stroke="{MUTED}" stroke-width="1.4" stroke-linejoin="round"/>'
    foot += s.text("inter", str(stars_n), 45, fy, 14.5, fill=MUTED)
    # fork icon
    foot += f'<g transform="translate(74 {fy - 14})" fill="none" stroke="{MUTED}" stroke-width="1.4" stroke-linecap="round">' \
            '<circle cx="4" cy="3" r="2"/><circle cx="12" cy="3" r="2"/><circle cx="8" cy="11" r="2"/>' \
            '<path d="M4 5v1.5a3 3 0 0 0 3 3h2a3 3 0 0 0 3-3V5M8 9v0"/></g>'
    foot += s.text("inter", str(forks_n), 94, fy, 14.5, fill=MUTED)
    foot += s.text("inter", lang, 122, fy, 14.5, fill=MUTED)
    foot += s.text("mono", updated, 564, fy, 11.5, fill="#8D827B", anchor="end", tracking=0.3)
    foot += "</g>"
    s.add(foot)
    # rounded outline + divider
    s.add(f'<rect x=".75" y=".75" width="{CARD_W - 1.5}" height="{CARD_H - 1.5}" rx="15.25" fill="none" stroke="#3A2E2C" stroke-width="1.5"/>')
    s.add(f'<path d="M0 {BAND}.5 H{CARD_W}" stroke="{GOLD}" stroke-opacity=".35" stroke-width="1"/>')
    s.add(f'<rect x="0" y="{BAND - 1}" width="96" height="2" fill="{CRIMSON}" opacity=".95"/>')
    s.add(f'<rect x="0" y="{BAND - 1}" width="34" height="2" fill="{GOLD}"/>')
    return inner


def build_reconx():
    s = Svg(CARD_W, CARD_H, "RECONX — The Watchtower: scope-checked reconnaissance and web security assessment framework",
            '''<linearGradient id="rsky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#150D16"/><stop offset=".40" stop-color="#3E1522"/><stop offset=".70" stop-color="#7E2A32"/><stop offset=".88" stop-color="#C46A46"/><stop offset="1" stop-color="#D9A45E"/>
</linearGradient>
<linearGradient id="rbeam" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#FF9078" stop-opacity=".85"/><stop offset=".55" stop-color="#C43A48" stop-opacity=".45"/><stop offset="1" stop-color="#982B38" stop-opacity="0"/>
</linearGradient>
<radialGradient id="towerGlow" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#FFD9A0" stop-opacity=".95"/><stop offset=".5" stop-color="#E8654E" stop-opacity=".4"/><stop offset="1" stop-color="#982B38" stop-opacity="0"/>
</radialGradient>
<radialGradient id="rmist" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#E8D7C8" stop-opacity=".26"/><stop offset="1" stop-color="#C4C6CA" stop-opacity="0"/>
</radialGradient>''')
    s.css_add("@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
              ".in{animation:in .9s cubic-bezier(.2,.7,.2,1) both}"
              "@keyframes tw{0%,100%{opacity:.2}50%{opacity:.95}}.tw{animation:tw 4s ease-in-out infinite}"
              "@keyframes pulse{0%,100%{opacity:.55}50%{opacity:1}}.pulse{animation:pulse 2.8s ease-in-out infinite}"
              "@keyframes ring{from{opacity:.75;transform:scale(.35)}to{opacity:0;transform:scale(1.5)}}"
              ".ring{transform-box:fill-box;transform-origin:center;animation:ring 3.6s ease-out infinite}")
    s.add(f'<rect x=".5" y=".5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="16" fill="{SURFACE}"/>')
    s.add('<g clip-path="url(#cardClip)">')
    # sky
    s.add(f'<rect x="0" y="0" width="{CARD_W}" height="{BAND}" fill="url(#rsky)"/>')
    stars(s, 22, 10, 580, 4, 44, seed=31, lo=0.5, hi=1.1)
    # far ridge + distant mountain kingdom
    s.add(mountains([(0, 62), (50, 46), (100, 58), (160, 40), (230, 56), (300, 44), (360, 58), (430, 46), (500, 58), (590, 50)], 84, CARD_W, "#3A2033", 0.9))
    s.add(castle(112, 78, 0.40, fill="#1A1120", glow=0.75))
    # front ridge
    s.add(f'<path d="M0 72 C90 62 180 70 290 74 C380 77 450 72 520 70 C550 69 575 72 590 74 V{BAND} H0 Z" fill="#170F1A"/>')
    # watchtower + sweeping crimson beam
    tx, ty, ts = 404, 82, 0.37
    lx, ly = tx, ty - 131 * ts
    s.add(f'<g><animateTransform attributeName="transform" type="rotate" values="-11 {lx} {ly};13 {lx} {ly};-11 {lx} {ly}" dur="6.5s" repeatCount="indefinite"/>'
          f'<path d="M{lx} {ly} L{lx - 290} {ly - 22} L{lx - 290} {ly + 28} Z" fill="url(#rbeam)" opacity=".46"/></g>')
    s.add(tower_scene(tx, ty, ts))
    # pulsing signal rings at the base
    for i, d in enumerate(("0s", "-1.2s", "-2.4s")):
        s.add(f'<ellipse cx="{tx}" cy="{ty - 1}" rx="30" ry="5.5" fill="none" stroke="#F0836A" stroke-width="1.1" '
              f'class="ring" style="animation-delay:{d}"/>')
    # drifting mist
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;-26 0;0 0" dur="70s" repeatCount="indefinite"/>'
          '<ellipse cx="190" cy="78" rx="190" ry="10" fill="url(#rmist)"/><ellipse cx="470" cy="81" rx="140" ry="9" fill="url(#rmist)"/></g>')
    s.add("</g>")
    card_shell(s, "RECONX", "THE WATCHTOWER",
               ["Scope-checked reconnaissance and web security", "assessment framework with an attack-surface graph."],
               1, 0, "Python", "Updated Dec 2026")
    (OUT / "repo-reconx.svg").write_text(s.render())
    return "repo-reconx.svg"


def build_honeytrace():
    s = Svg(CARD_W, CARD_H, "HONEYTRACE — The Forbidden Fortress: adaptive deception and attacker-intelligence platform",
            '''<linearGradient id="hsky" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#120B13"/><stop offset=".5" stop-color="#38131F"/><stop offset=".86" stop-color="#7E2630"/><stop offset="1" stop-color="#3A1620"/>
</linearGradient>
<radialGradient id="hgate" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#FF9A7A" stop-opacity=".85"/><stop offset=".5" stop-color="#D8434A" stop-opacity=".32"/><stop offset="1" stop-color="#982B38" stop-opacity="0"/>
</radialGradient>
<radialGradient id="hmist" cx=".5" cy=".5" r=".5">
  <stop offset="0" stop-color="#C9D0DA" stop-opacity=".24"/><stop offset="1" stop-color="#C4C6CA" stop-opacity="0"/>
</radialGradient>''')
    s.css_add("@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
              ".in{animation:in .9s cubic-bezier(.2,.7,.2,1) both}"
              "@keyframes tw{0%,100%{opacity:.2}50%{opacity:.95}}.tw{animation:tw 4s ease-in-out infinite}"
              "@keyframes flick{0%,100%{opacity:.55}40%{opacity:1}70%{opacity:.7}}.flick{animation:flick 2.4s ease-in-out infinite}")
    s.add(f'<rect x=".5" y=".5" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="16" fill="{SURFACE}"/>')
    s.add('<g clip-path="url(#cardClip)">')
    s.add(f'<rect x="0" y="0" width="{CARD_W}" height="{BAND}" fill="url(#hsky)"/>')
    stars(s, 24, 10, 580, 4, 42, seed=43, lo=0.5, hi=1.1)
    # jagged mountains
    s.add(mountains([(0, 68), (60, 50), (120, 64), (190, 44), (260, 62), (330, 48), (400, 64), (470, 46), (540, 62), (590, 54)], 84, CARD_W, "#2C1A2C", 0.9))
    # fortress silhouette (layered keep + towers)
    fx, fy, fsc = 372, 82, 0.40
    s.add(f'<g transform="translate({fx} {fy}) scale({fsc})">')
    # outer walls
    s.add('<path d="M-120 0 V-58 h12 v-10 h12 v10 h20 v-12 h14 v12 h54 v-12 h14 v12 h20 v-10 h12 v10 h12 V0 Z" fill="#140C16"/>')
    # towers
    for tx0, th, rw in ((-124, 78, 24), (-58, 96, 26), (34, 104, 30), (102, 82, 24)):
        s.add(f'<rect x="{tx0 - rw / 2}" y="{-th}" width="{rw}" height="{th}" fill="#140C16"/>')
        s.add(f'<path d="M{tx0 - rw / 2 - 7} {-th} L{tx0} {-th - 34} L{tx0 + rw / 2 + 7} {-th} Z" fill="#140C16"/>')
        s.add(f'<path d="M{tx0} {-th - 34} V{-th - 48}" stroke="#140C16" stroke-width="2.4"/>')
        s.add(f'<path d="M{tx0} {-th - 48} l13 4 l-13 4 Z" fill="{CRIMSON}"/>')
    # gate glow + arch
    s.add('<ellipse cx="0" cy="-24" rx="62" ry="38" fill="url(#hgate)" class="flick"/>')
    s.add(f'<path d="M-15 0 V-34 A15 15 0 0 1 15 -34 V0 Z" fill="{BG}"/>')
    # tower windows (tiny warm lights)
    for i, (wx, wy) in enumerate(((-124, -48), (-58, -66), (-58, -38), (34, -70), (34, -34), (102, -46), (-24, -40), (18, -44), (-84, -38), (70, -38))):
        s.add(f'<circle cx="{wx}" cy="{wy}" r="10" fill="#E8654E" opacity=".22" class="flick" style="animation-delay:-{i * 0.35:.2f}s"/>')
        s.add(f'<circle cx="{wx}" cy="{wy}" r="3.4" fill="#FFC29A" class="flick" style="animation-delay:-{i * 0.35:.2f}s"/>')
    s.add("</g>")
    # lantern dots along the causeway
    for i, (lx, ly) in enumerate(((178, 79), (222, 80), (288, 80), (462, 80), (506, 79))):
        s.add(f'<circle cx="{lx}" cy="{ly}" r="4.6" fill="#E8654E" opacity=".22" class="flick" style="animation-delay:-{i * 0.4:.2f}s"/>')
        s.add(f'<circle cx="{lx}" cy="{ly}" r="1.5" fill="#FFC29A" class="flick" style="animation-delay:-{i * 0.4:.2f}s"/>')
    # causeway
    s.add(f'<path d="M0 80 C140 74 280 80 420 80 C500 80 560 80 590 80 V{BAND} H0 Z" fill="#170E19"/>')
    # drifting mist
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;24 0;0 0" dur="64s" repeatCount="indefinite"/>'
          '<ellipse cx="180" cy="76" rx="190" ry="9" fill="url(#hmist)"/><ellipse cx="440" cy="80" rx="160" ry="8" fill="url(#hmist)"/></g>')
    s.add('<g><animateTransform attributeName="transform" type="translate" values="0 0;-20 0;0 0" dur="80s" repeatCount="indefinite"/>'
          '<ellipse cx="320" cy="83" rx="230" ry="7" fill="url(#hmist)"/></g>')
    s.add("</g>")
    card_shell(s, "HONEYTRACE", "THE FORBIDDEN FORTRESS",
               ["Adaptive deception and attacker-intelligence", "platform for defensive security monitoring."],
               1, 0, "Python", "Updated Dec 2026")
    (OUT / "repo-honeytrace.svg").write_text(s.render())
    return "repo-honeytrace.svg"


# ---- headings ---------------------------------------------------------------
def build_heading(key, title):
    """Section heading; dark variant for dark themes, light variant for light themes."""
    W, H = 1200, 56
    for light in (False, True):
        text_col = "#1F2328" if light else PRIMARY
        gold = "#8A6A2F" if light else GOLD
        s = Svg(W, H, title,
                f'<linearGradient id="ln" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">'
                f'<stop offset="0" stop-color="{gold}" stop-opacity=".85"/><stop offset=".5" stop-color="{gold}" stop-opacity=".28"/>'
                f'<stop offset=".85" stop-color="{CRIMSON}" stop-opacity=".4"/><stop offset="1" stop-color="{CRIMSON}" stop-opacity="0"/>'
                "</linearGradient>")
        s.css_add(".ln{stroke-dasharray:1 1;animation:ln 1.4s cubic-bezier(.6,0,.2,1) .15s both}"
                  "@keyframes ln{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
                  ".in{animation:in .8s cubic-bezier(.2,.7,.2,1) both}"
                  "@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}")
        s.add('<g class="in">')
        s.add(f'<path d="M3 28 L12 18 L21 28 L12 38 Z" fill="none" stroke="{gold}" stroke-width="1.5"/>')
        s.add(f'<path d="M12 21.5 L17.5 28 L12 34.5 L6.5 28 Z" fill="{CRIMSON}"/>')
        s.add(s.text("cinzel", title, 30, 38, 29, fill=text_col, tracking=2.0))
        tw = s.text_width("cinzel", title, 29, 2.0)
        s.add("</g>")
        lx = 30 + tw + 26
        s.add(f'<path class="ln" d="M{lx:.1f} 30 H{W - 4}" stroke="url(#ln)" stroke-width="1.5" pathLength="1"/>')
        s.add(f'<circle cx="{lx:.1f}" cy="30" r="2.5" fill="{gold}"/><circle cx="{W - 6}" cy="30" r="1.7" fill="{CRIMSON}"/>')
        name = f"h-{key}-light.svg" if light else f"h-{key}.svg"
        (OUT / name).write_text(s.render())
    return f"h-{key}.svg"


# ---- social pills -----------------------------------------------------------
SOCIALS = [
    ("linkedin", "linkedin", "LinkedIn", "https://www.linkedin.com/in/hitesh-talapanani-976890384/", "#3B8BD6"),
    ("instagram", "instagram", "Instagram", "https://www.instagram.com/hitesh_chow/", "#E4405F"),
    ("x", "x", "X", "https://x.com/THitesh_chow", PRIMARY),
    ("gmail", "gmail", "Gmail", "mailto:talapanani.hitesh.chowdhury@gmail.com", "#EA4335"),
    ("github", "github", "GitHub", "https://github.com/T-HITESH-CHOW", PRIMARY),
]


def build_pill(key, kind, label, index):
    H, pad, isz, gap, fs = 44, 16, 19, 9, 14.0
    defs = (f'<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{SILVER}" stop-opacity=".8"/>'
            f'<stop offset=".5" stop-color="{GOLD}" stop-opacity=".8"/>'
            f'<stop offset="1" stop-color="{CRIMSON}" stop-opacity=".85"/></linearGradient>'
            f'<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#1B1818"/><stop offset="1" stop-color="{SURFACE}"/></linearGradient>')
    s = Svg(10, H, label, defs)
    s.css_add("@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
              f".in{{animation:in .7s cubic-bezier(.2,.7,.2,1) {0.12 + index * 0.07:.2f}s both}}")
    # measure using a probe instance then rebuild with exact width
    probe = Svg(10, H, label)
    tw = probe.text_width("mono", label, fs, 0.3)
    W = int(round(pad + isz + gap + tw + pad)) + 1
    s.w = W
    s.add('<g class="in">')
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - 0.75}" fill="url(#fill)"/>')
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - 0.75}" fill="none" stroke="url(#rim)" stroke-width="1.5"/>')
    s.add(f'<path d="M{pad + 6} {H - 4.2} H{W - pad - 6}" stroke="{CRIMSON}" stroke-opacity=".35" stroke-width="1" stroke-linecap="round"/>')
    s.add(s.icon(kind, pad, (H - isz) / 2, isz, dict((k, c) for k, _, _, _, c in SOCIALS)[key]))
    s.add(s.text("mono", label, pad + isz + gap, H / 2 + 4.8, fs, fill=PRIMARY, tracking=0.3))
    s.add("</g>")
    # include glyphs referenced from the probe
    for gid, d in probe.glyphs.items():
        s.glyphs[gid] = d
    (OUT / f"social-{key}.svg").write_text(s.render())
    return f"social-{key}.svg", W


# ---- tools marquee (two rows of chips, Jahanzaib format) --------------------
TOOLS_ROWS = [
    [("python", "Python", "#3776AB"), ("c", "C", "#659AD2"), ("gnubash", "Bash", PRIMARY),
     ("linux", "Linux", "#FCC624"), ("kalilinux", "Kali Linux", "#5A8FB8"), ("wireshark", "Wireshark", "#4DB8E8"),
     ("burpsuite", "Burp Suite", "#FF6633"), ("metasploit", "Metasploit", PRIMARY), ("nmap", "Nmap", None)],
    [("nuclei", "Nuclei", None), ("sqlite", "SQLite", "#5FA8D3"), ("postgresql", "PostgreSQL", "#5B8FD9"),
     ("fastapi", "FastAPI", "#009688"), ("langgraph", "LangGraph", PRIMARY), ("pytorch", "PyTorch", "#EE4C2C"),
     ("docker", "Docker", "#2496ED"), ("git", "Git", "#F05032"), ("github", "GitHub", PRIMARY), ("vscode", "VS Code", None)],
]


def build_tools():
    W, chip_h, gap, isz, row_gap = 1200, 50, 12, 22, 14
    H = 2 * chip_h + row_gap + 4
    labels = ", ".join(lbl for row in TOOLS_ROWS for _, lbl, _ in row)
    s = Svg(W, H, f"Tools: {labels}",
            '<linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            '<stop offset=".085" stop-color="#fff"/><stop offset=".915" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#edge)"/></mask>')
    fs = 15.0
    # precompute chip widths
    def chip_w(label):
        return int(round(16 + isz + 10 + s.text_width("mono", label, fs, 0.2) + 20))
    row_widths = [sum(chip_w(l) + gap for _, l, _ in row) for row in TOOLS_ROWS]
    css = []
    for ri in range(2):
        rw = row_widths[ri]
        dur = rw / 34.0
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
        cop = math.ceil(W / row_widths[ri]) + 1
        # build one tile of chips in defs-like string, reused via <use>
        chips = []
        x = 0.0
        for slug, label, color in row:
            w = chip_w(label)
            chips.append(f'<rect x="{x + .5:.1f}" y="{y + .5}" width="{w - 1}" height="{chip_h - 1}" rx="{chip_h / 2 - .5}" '
                         f'fill="{SURFACE}" stroke="#3A2D2B" stroke-width="1"/>')
            chips.append(f'<path d="M{x + 20:.1f} {y + 11:.1f} H{x + w - 20:.1f}" stroke="{GOLD}" stroke-opacity=".14" stroke-width="1"/>')
            chips.append(s.icon(slug, x + 16, y + (chip_h - isz) / 2, isz, color or PRIMARY))
            chips.append(s.text("mono", label, x + 16 + isz + 10, y + chip_h / 2 + 4.6, fs, fill=PRIMARY, tracking=0.2))
            x += w + gap
        tile = "".join(chips)
        tid = f"tile{ri}"
        s.defs.append(f'<g id="{tid}">{tile}</g>')
        copies = "".join(f'<use href="#{tid}" x="{c * row_widths[ri]}"/>' for c in range(cop))
        s.add(f'<g class="r{ri}">{copies}</g>')
    s.add("</g>")
    (OUT / "tools.svg").write_text(s.render())
    return "tools.svg"


def main():
    OUT.mkdir(exist_ok=True)
    made = [build_banner(), build_footer(), build_reconx(), build_honeytrace(),
            build_heading("projects", "Projects"), build_heading("tools", "Tools"), build_tools()]
    for i, (key, kind, label, url, color) in enumerate(SOCIALS):
        name, w = build_pill(key, kind, label, i)
        made.append(f"{name} ({w}x44)")
    for m in made:
        p = OUT / m.split(" ")[0]
        print(f"  {m:<34} {p.stat().st_size / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
