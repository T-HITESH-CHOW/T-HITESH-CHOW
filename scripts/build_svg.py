#!/usr/bin/env python3
"""Build the vector SVG parts of the profile: social buttons and section headings.

All text is converted to outlines with fontTools (Cinzel / JetBrains Mono / Inter),
so GitHub renders the exact typography without needing the fonts installed.
Icons are real platform marks taken from Simple Icons (CC0) with a small custom
stroke globe for the website button and a drawn LinkedIn badge.
Outputs:
  assets/social/icons/<key>.svg
  assets/headings/<key>.svg
"""
from __future__ import annotations

import pathlib
import re

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
ICONS = ROOT / "tools" / "icons"
OUT_SOCIAL = ROOT / "assets" / "social" / "icons"
OUT_HEAD = ROOT / "assets" / "headings"

BG = "#0B0A0A"
SURFACE = "#151313"
CRIMSON = "#982B38"
DEEP_CRIMSON = "#5D1723"
GOLD = "#C9A45C"
GOLD_LIGHT = "#E8C987"
SILVER = "#C4C6CA"
MUTED = "#A8A09A"
PRIMARY = "#F2EDE7"

_FONT_CACHE = {}


def load_font(name):
    if name not in _FONT_CACHE:
        path = FONTS / name
        f = TTFont(str(path))
        _FONT_CACHE[name] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"])
    return _FONT_CACHE[name]


def hex_alpha(hex_color, alpha):
    return f'fill="{hex_color}" fill-opacity="{alpha}"'


def text_paths(font_name, text, x, y, size, fill=PRIMARY, tracking=0.0, anchor="start",
               opacity=None):
    """Return (svg markup, width_px) for text rendered as outline paths."""
    f, gs, cmap, upm, hmtx = _FONT_CACHE.get(font_name) or load_font(font_name)
    k = size / upm
    glyphs = []
    pen_x = 0.0
    prev = None
    total = 0.0
    for ch in text:
        gname = cmap.get(ord(ch)) or cmap.get(ord("?"))
        adv = hmtx[gname][0]
        if ch != " ":
            pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}")
            gs[gname].draw(pen)
            d = pen.getCommands()
            if d:
                glyphs.append((ch, pen_x, d))
        pen_x += adv + tracking / k
        prev = ch
    total = pen_x * k - tracking
    if anchor == "middle":
        x -= total / 2
    elif anchor == "end":
        x -= total
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    parts = [f'<g fill="{fill}"{op}>']
    for ch, px, d in glyphs:
        parts.append(f'<path transform="translate({x + px * k:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})" d="{d}"/>')
    parts.append("</g>")
    return "".join(parts), total


def icon_paths(slug, x, y, size, color, viewbox=24):
    """Simple Icons path(s) on a 24x24 grid, recoloured and placed at (x, y)."""
    svg = (ICONS / f"{slug}.svg").read_text()
    ds = re.findall(r'<path[^>]*\bd="([^"]+)"', svg)
    k = size / viewbox
    out = [f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f})" fill="{color}">']
    for d in ds:
        out.append(f'<path d="{d}"/>')
    out.append("</g>")
    return "".join(out)


def stroke_globe(x, y, size, color, width=1.6):
    k = size / 24
    d = ("M12 2.5a9.5 9.5 0 1 0 0 19a9.5 9.5 0 1 0 0-19zM2.5 12h19M12 2.5"
         "c-2.6 2.8-3.9 6-3.9 9.5s1.3 6.7 3.9 9.5c2.6-2.8 3.9-6 3.9-9.5S14.6 5.3 12 2.5z")
    return (f'<path d="{d}" transform="translate({x:.2f} {y:.2f}) scale({k:.4f})" fill="none" '
            f'stroke="{color}" stroke-width="{width / k:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')


# ---- social buttons --------------------------------------------------------
# key, icon kind, label, url, brand colour
# Verified from the GitHub profile, profile README and public accounts only.
SOCIALS = [
    ("linkedin", "linkedin", "LinkedIn", "https://www.linkedin.com/in/hitesh-talapanani-976890384/", "#3B8BD6"),
    ("instagram", "instagram", "Instagram", "https://www.instagram.com/hitesh_chow/", "#E4405F"),
    ("x", "x", "X", "https://x.com/THitesh_chow", "#F2EDE7"),
    ("gmail", "gmail", "Gmail", "mailto:talapanani.hitesh.chowdhury@gmail.com", "#EA4335"),
    ("github", "github", "GitHub", "https://github.com/T-HITESH-CHOW", "#F2EDE7"),
]

# Optional buttons, enabled when a verified URL is supplied in SOCIAL_EXTRA.
# key: (icon kind, label, url, brand colour)
SOCIAL_EXTRA = {}


def social_icon(kind, x, y, size, color):
    if kind == "website":
        return stroke_globe(x, y, size, GOLD if color is None else color)
    if kind == "linkedin":
        k = size / 20
        out = [f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.4f})">',
               f'<rect x="0" y="0" width="20" height="20" rx="4" fill="{color}"/>']
        # white "in" mark as outlines from Inter SemiBold
        in_svg, _ = text_paths("Inter-SemiBold.ttf", "in", 3.0, 15.2, 14.5, fill="#0B0A0A", tracking=-0.6)
        out.append(in_svg)
        out.append("</g>")
        return "".join(out)
    return icon_paths(kind, x, y, size, color)


def build_pill(key, kind, label, url, color, index):
    H, pad, isz, gap, fs = 46, 17, 20, 9, 14.5
    font_name = "JetBrainsMono-Medium.ttf"
    # measure label width
    _, tw = text_paths(font_name, label, 0, 0, fs, tracking=0.3)
    W = round(pad + isz + gap + tw + pad)
    W = int(W) + 1
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{label}">',
        f"<title>{label}</title>",
        "<defs>",
        '<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{SILVER}" stop-opacity=".85"/>'
        f'<stop offset=".5" stop-color="{GOLD}" stop-opacity=".85"/>'
        f'<stop offset="1" stop-color="{CRIMSON}" stop-opacity=".9"/>'
        "</linearGradient>",
        '<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#1B1818"/>'
        f'<stop offset="1" stop-color="{SURFACE}"/>'
        "</linearGradient>",
        "</defs>",
        # visible by default: the fade-in only plays when CSS animation is available
        "<style>@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
        f".in{{animation:in .7s cubic-bezier(.2,.7,.2,1) {0.12 + index * 0.07:.2f}s both}}"
        "</style>",
        '<g class="in">',
        f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - 0.75}" fill="url(#fill)"/>',
        f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{H / 2 - 0.75}" fill="none" '
        'stroke="url(#rim)" stroke-width="1.5"/>',
        # subtle crimson inner sweep at the bottom edge
        f'<path d="M{pad + 6} {H - 4.5} H{W - pad - 6}" stroke="{CRIMSON}" stroke-opacity=".35" '
        'stroke-width="1" stroke-linecap="round"/>',
        social_icon(kind, pad, (H - isz) / 2, isz, color),
    ]
    label_svg, _ = text_paths(font_name, label, pad + isz + gap, H / 2 + 5.0, fs, fill=PRIMARY, tracking=0.3)
    parts.append(label_svg)
    parts.append("</g></svg>\n")
    return "".join(parts), W


# ---- section headings ------------------------------------------------------
def build_heading(key, title):
    W, H = 1200, 58
    x_text = 30
    title_svg, tw = text_paths("Cinzel-SemiBold.ttf", title, x_text, 39, 31, fill=PRIMARY, tracking=1.8)
    lx = x_text + tw + 26
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="{title}">',
        f"<title>{title}</title>",
        "<defs>",
        f'<linearGradient id="ln-{key}" gradientUnits="userSpaceOnUse" x1="{lx:.1f}" y1="0" x2="{W}" y2="0">'
        f'<stop offset="0" stop-color="{GOLD}" stop-opacity=".85"/>'
        f'<stop offset=".45" stop-color="{GOLD}" stop-opacity=".35"/>'
        f'<stop offset=".8" stop-color="{CRIMSON}" stop-opacity=".45"/>'
        f'<stop offset="1" stop-color="{CRIMSON}" stop-opacity="0"/>'
        "</linearGradient>",
        "</defs>",
        # fully drawn by default: the line draw + fade only play when CSS animation is available
        "<style>.ln{stroke-dasharray:1 1;animation:ln 1.4s cubic-bezier(.6,0,.2,1) .15s both}"
        "@keyframes ln{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
        ".in{animation:in .8s cubic-bezier(.2,.7,.2,1) both}"
        "@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}</style>",
        # small crown-diamond crest mark
        '<g class="in">',
        f'<path d="M4 29 L13 19 L22 29 L13 39 Z" fill="none" stroke="{GOLD}" stroke-width="1.6"/>',
        f'<path d="M13 22.5 L18.5 29 L13 35.5 L7.5 29 Z" fill="{CRIMSON}"/>',
        title_svg,
        "</g>",
        f'<path class="ln" d="M{lx:.1f} 30 H{W - 4}" stroke="url(#ln-{key})" stroke-width="1.6" pathLength="1"/>',
        f'<circle cx="{lx:.1f}" cy="30" r="2.6" fill="{GOLD}"/>',
        f'<circle cx="{W - 6}" cy="30" r="1.8" fill="{CRIMSON}" fill-opacity=".9"/>',
        "</svg>\n",
    ]
    return "".join(parts)


def main():
    OUT_SOCIAL.mkdir(parents=True, exist_ok=True)
    OUT_HEAD.mkdir(parents=True, exist_ok=True)
    socials = list(SOCIALS)
    for key, (kind, label, url, color) in SOCIAL_EXTRA.items():
        socials.append((key, kind, label, url, color))
    # keep the spec order: Website, LinkedIn, Instagram, X, GitLab, YouTube, Gmail, GitHub, Discord
    order = ["website", "linkedin", "instagram", "x", "gitlab", "youtube", "gmail", "github", "discord"]
    socials.sort(key=lambda s: order.index(s[0]) if s[0] in order else 99)
    summary = []
    for i, (key, kind, label, url, color) in enumerate(socials):
        svg, w = build_pill(key, kind, label, url, color, i)
        p = OUT_SOCIAL / f"{key}.svg"
        p.write_text(svg)
        summary.append(f"{key} ({w}x46, {p.stat().st_size / 1024:.1f} KB)")
    print("socials:", ", ".join(summary))
    heads = [("projects", "Projects"), ("tools", "Tools"), ("technology-stack", "Technology Stack")]
    hsum = []
    for key, title in heads:
        svg = build_heading(key, title)
        p = OUT_HEAD / f"{key}.svg"
        p.write_text(svg)
        hsum.append(f"{key} ({p.stat().st_size / 1024:.1f} KB)")
    print("headings:", ", ".join(hsum))


if __name__ == "__main__":
    main()
