#!/usr/bin/env python3
"""Build every SVG asset for the profile README.

The hero banner (assets/hero.svg) is the design source. This script never
touches hero.svg or quotes.svg. Every other asset follows the banner palette,
type, geometry and motion language.

Usage: python scripts/generate_assets.py
"""
from __future__ import annotations

import datetime as dt
import html
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
ICON_LIB = json.loads((ROOT / "scripts" / "icons.json").read_text())["icons"]

# Palette taken from hero.svg
BG = "#060607"
PANEL = "#0A0A0C"
INK = "#EDE7DE"
MUTED = "#8A8B8F"
DIM = "#55565A"
CRIMSON = "#D3122C"
LINE = "#232327"
EDGE = "#3A3B40"
FONT = "'Helvetica Neue',Helvetica,Arial,'Liberation Sans',sans-serif"
MONO = "'SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"

RAW = "https://raw.githubusercontent.com/T-HITESH-CHOW/T-HITESH-CHOW/main/assets/"


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def num(value) -> str:
    if isinstance(value, bool) or value is None:
        return "—"
    if isinstance(value, (int, float)):
        return f"{int(round(value)):,}"
    return esc(value)


def common_defs(w: int, h: int, extra: str = "") -> str:
    return f"""<defs>
<style>.s{{font-family:{FONT}}}.m{{font-family:{MONO}}}</style>
<linearGradient id="inkg" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#C9C2B8"/></linearGradient>
<linearGradient id="metal" gradientUnits="userSpaceOnUse" x1="3" y1="1" x2="21" y2="23"><stop offset="0%" stop-color="#FFFFFF"/><stop offset="30%" stop-color="{INK}"/><stop offset="62%" stop-color="#A8A39B"/><stop offset="100%" stop-color="#5E5D5B"/></linearGradient>
<radialGradient id="cglow" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="{CRIMSON}" stop-opacity=".42"/><stop offset="55%" stop-color="{CRIMSON}" stop-opacity=".10"/><stop offset="100%" stop-color="{CRIMSON}" stop-opacity="0"/></radialGradient>
<radialGradient id="drop" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#000000" stop-opacity=".72"/><stop offset="100%" stop-color="#000000" stop-opacity="0"/></radialGradient>
<linearGradient id="plate" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#1D1E22"/><stop offset="45%" stop-color="#121316"/><stop offset="100%" stop-color="#090A0B"/></linearGradient>
<linearGradient id="tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#191A1E"/><stop offset="100%" stop-color="#0B0C0E"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#6B6D73"/><stop offset="35%" stop-color="{EDGE}"/><stop offset="100%" stop-color="#151619"/></linearGradient>
<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FFFFFF" stop-opacity=".10"/><stop offset="45%" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="{CRIMSON}" stop-opacity="0"/><stop offset="50%" stop-color="{CRIMSON}" stop-opacity=".9"/><stop offset="100%" stop-color="{CRIMSON}" stop-opacity="0"/></linearGradient>
<pattern id="grid" width="80" height="80" patternUnits="userSpaceOnUse"><path d="M80 0V80M0 80H80" fill="none" stroke="#FFFFFF" stroke-opacity=".035" stroke-width="1"/></pattern>
<clipPath id="box"><rect width="{w}" height="{h}"/></clipPath>
{extra}</defs>"""


# --------------------------------------------------------------------------- icons

def icon_defs(keys) -> str:
    """Define each icon once so the 3D extrusion can reuse it with <use>."""
    out = []
    for key in sorted(set(keys)):
        spec = ICON_LIB.get(key)
        if spec is None:
            spec = {"emblem": "?"}
        if "emblem" in spec:
            text = esc(spec["emblem"])
            fs = 13.2 if len(text) <= 2 else (9.8 if len(text) == 3 else 8.4)
            y = 16.8 if len(text) <= 2 else 15.5
            out.append(
                f'<g id="ic-{key}"><text x="12" y="{y}" text-anchor="middle" '
                f'font-family="{FONT}" font-size="{fs}" font-weight="700" '
                f'letter-spacing=".2">{text}</text></g>'
            )
        else:
            paths = []
            for p in spec.get("paths", []):
                attrs = ""
                if p.get("fill_rule"):
                    attrs += f' fill-rule="{esc(p["fill_rule"])}"'
                if p.get("clip_rule"):
                    attrs += f' clip-rule="{esc(p["clip_rule"])}"'
                paths.append(f'<path d="{p["d"]}"{attrs}/>')
            out.append(f'<g id="ic-{key}">' + "".join(paths) + "</g>")
    return "".join(out)


EXTRUSION = [
    (0.95, 1.35, "#020203"),
    (0.78, 1.10, "#050506"),
    (0.61, 0.86, "#090A0B"),
    (0.44, 0.62, "#0E0F11"),
    (0.28, 0.38, "#14151A"),
    (0.13, 0.18, "#1C1D22"),
]


def icon_art(key: str, cx: float, cy: float, size: float, idx: int,
             amp: float = 2.0, dur: float | None = None) -> str:
    """A graphite-metal 3D icon with a soft shadow and a gentle float."""
    s = size / 24.0
    if dur is None:
        dur = 7.4 + (idx % 5) * 0.85
    begin = -((idx * 2.1) % dur)
    layers = "".join(
        f'<use href="#ic-{key}" transform="translate({dx:.2f} {dy:.2f})" fill="{color}"/>'
        for dx, dy, color in EXTRUSION
    )
    face = f'<use href="#ic-{key}" fill="url(#metal)"/>'
    return (
        f'<ellipse cx="{cx:.1f}" cy="{cy + size * 0.50:.1f}" rx="{size * 0.46:.1f}" ry="{size * 0.12:.1f}" fill="url(#drop)"/>'
        f'<ellipse cx="{cx:.1f}" cy="{cy + size * 0.06:.1f}" rx="{size * 0.74:.1f}" ry="{size * 0.72:.1f}" fill="url(#cglow)"/>'
        f'<g transform="translate({cx:.1f} {cy:.1f})"><g>'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -{amp};0 0" '
        f'dur="{dur:.2f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
        f'<g transform="scale({s:.4f}) translate(-12 -12)">{layers}{face}</g>'
        f'</g></g>'
    )


# --------------------------------------------------------------------------- headings

HEADINGS = {
    "h-socials.svg": ("SOCIALS", "02 / CHANNELS", "DIRECT LINKS"),
    "h-work.svg": ("SELECTED WORK", "03 / PROJECTS", "LIVE STATUS"),
    "h-stack.svg": ("STACK", "04 / TOOLKIT", "TOOLS / SYSTEMS"),
    "h-live.svg": ("LIVE GITHUB", "05 / TELEMETRY", "AUTOMATED BY GITHUB ACTIONS"),
}


def build_heading(title: str, kicker: str, right: str) -> str:
    w, h = 1600, 92
    label = f"{title} section heading"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
        + common_defs(w, h)
        + f'<rect width="{w}" height="{h}" fill="{BG}"/>'
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>'
        f'<line x1="0" y1="91.5" x2="{w}" y2="91.5" stroke="#1D1E21"/>'
        f'<rect x="80" y="30" width="5" height="34" fill="{CRIMSON}"/>'
        f'<g><animateTransform attributeName="transform" type="translate" values="0 12;0 12;0 0" keyTimes="0;.22;1" dur=".95s" fill="freeze"/>'
        f'<text x="104" y="58" class="s" font-size="36" font-weight="bold" letter-spacing=".6" fill="url(#inkg)">{esc(title)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.25;1" dur=".95s" fill="freeze"/></text></g>'
        f'<text x="1520" y="53" text-anchor="end" class="m" font-size="11" letter-spacing="2.6" fill="{MUTED}">{esc(right)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.4;1" dur="1.1s" fill="freeze"/></text>'
        f'<text x="1520" y="72" text-anchor="end" class="m" font-size="9.5" letter-spacing="2.6" fill="#44454A">{esc(kicker)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.45;1" dur="1.2s" fill="freeze"/></text>'
        f'<rect x="80" y="82" width="120" height="2" fill="{CRIMSON}"><animate attributeName="width" values="0;0;120" keyTimes="0;.3;1" dur="1.1s" fill="freeze"/></rect>'
        f'<rect x="200" y="82" width="1320" height="1" fill="#FFFFFF" fill-opacity=".06"/>'
        f'</svg>'
    )


def build_divider() -> str:
    w, h = 1600, 30
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Section divider">'
        + common_defs(w, h)
        + f'<line x1="80" y1="15" x2="1520" y2="15" stroke="#34353A" stroke-width="1"/>'
        f'<rect x="80" y="14" width="160" height="2" fill="url(#sweep)">'
        f'<animateTransform attributeName="transform" type="translate" values="-80 0;1360 0" dur="16s" repeatCount="indefinite"/></rect>'
        f'<path d="M80 10 L85 15 L80 20 L75 15 Z" fill="{CRIMSON}"/>'
        f'<path d="M1520 10 L1525 15 L1520 20 L1515 15 Z" fill="#4A4B50"/>'
        f'</svg>'
    )


# --------------------------------------------------------------------------- about

def build_about() -> str:
    """One banner-style About block: heading, intro and both paragraphs together."""
    w, h = 1600, 360
    p1a = "Cybersecurity engineer and researcher. I explore the intersection of offensive security,"
    p1b = "artificial intelligence and security engineering."
    current = "autonomous security agents, AI red teaming, attack surface intelligence, vulnerability research."
    label = f"About: {p1a} {p1b} Currently: {current}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
        + common_defs(w, h)
        + f'<rect width="{w}" height="{h}" fill="{BG}"/>'
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>'
        f'<ellipse cx="1340" cy="40" rx="320" ry="190" fill="url(#cglow)" opacity=".55">'
        f'<animate attributeName="opacity" values=".3;.68;.3" dur="9s" repeatCount="indefinite"/></ellipse>'
        f'<line x1="0" y1="{h - 0.5}" x2="{w}" y2="{h - 0.5}" stroke="#1D1E21"/>'
        f'<text x="80" y="54" class="m" font-size="12" letter-spacing="3.2" fill="{MUTED}">ABOUT / 01 / PROFILE</text>'
        f'<text x="1520" y="54" text-anchor="end" class="m" font-size="10.5" letter-spacing="2.4" fill="#44454A">T-HITESH-CHOW / PROFILE</text>'
        f'<rect x="80" y="88" width="6" height="92" fill="{CRIMSON}"/>'
        f'<g><animateTransform attributeName="transform" type="translate" values="0 14;0 14;0 0" keyTimes="0;.22;1" dur="1.1s" fill="freeze"/>'
        f'<text x="112" y="130" class="s" font-size="56" font-weight="bold" letter-spacing="-1.4" fill="url(#inkg)">CYBERSECURITY ENGINEER.<animate attributeName="opacity" values="0;0;1" keyTimes="0;.28;1" dur="1.1s" fill="freeze"/></text></g>'
        f'<g><animateTransform attributeName="transform" type="translate" values="0 10;0 10;0 0" keyTimes="0;.4;1" dur="1.5s" fill="freeze"/>'
        f'<text x="114" y="174" class="s" font-size="28" font-weight="bold" letter-spacing="1.2" fill="{CRIMSON}">AND RESEARCHER.<animate attributeName="opacity" values="0;0;1" keyTimes="0;.45;1" dur="1.5s" fill="freeze"/></text></g>'
        f'<line x1="80" y1="204" x2="1520" y2="204" stroke="#FFFFFF" stroke-opacity=".1"/>'
        f'<rect x="80" y="203" width="120" height="2" fill="{CRIMSON}"><animate attributeName="width" values="0;0;120" keyTimes="0;.35;1" dur="1.2s" fill="freeze"/></rect>'
        f'<text x="80" y="244" class="s" font-size="24" fill="#D8D3CB">{esc(p1a)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.5;1" dur="1.5s" fill="freeze"/></text>'
        f'<text x="80" y="276" class="s" font-size="24" fill="#D8D3CB">{esc(p1b)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.55;1" dur="1.5s" fill="freeze"/></text>'
        f'<text x="80" y="324" class="m" font-size="11" letter-spacing="2.4" fill="{CRIMSON}">CURRENTLY</text>'
        f'<text x="196" y="324" class="s" font-size="20" fill="#D8D3CB">{esc(current)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.62;1" dur="1.7s" fill="freeze"/></text>'
        f'</svg>'
    )


# --------------------------------------------------------------------------- socials

SOCIALS = [
    ("github", "GitHub", "social-github.svg"),
    ("linkedin", "LinkedIn", "social-linkedin.svg"),
    ("instagram", "Instagram", "social-instagram.svg"),
    ("gmail", "Email", "social-email.svg"),
]


def plate_path(x: float, y: float, w: float, h: float, cut: float = 16) -> str:
    return (
        f"M{x + cut:.1f} {y:.1f} H{x + w - cut:.1f} L{x + w:.1f} {y + cut:.1f} "
        f"V{y + h - cut:.1f} L{x + w - cut:.1f} {y + h:.1f} H{x + cut:.1f} "
        f"L{x:.1f} {y + h - cut:.1f} V{y + cut:.1f} Z"
    )


def build_social(icon_key: str, label: str, idx: int) -> str:
    """Horizontal social pill, like the reference profile: icon left, label right."""
    text = label.upper()
    fs = 13.0
    tw = len(text) * (fs * 0.66 + 1.3) + 2
    w = int(math.ceil(14 + 22 + 10 + tw + 18))
    h = 46
    aria = f"{label} link. Graphite metal pill with off-white mark and crimson highlight."
    extra = icon_defs([icon_key]) + (
        f'<clipPath id="pill"><path d="{plate_path(0.5, 0.5, w - 1, h - 1, 10)}"/></clipPath>'
    )
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(aria)}">',
        common_defs(w, h, extra),
        f'<ellipse cx="{w / 2:.1f}" cy="{h - 1:.1f}" rx="{w * 0.42:.1f}" ry="{h * 0.22:.1f}" fill="url(#cglow)" opacity=".45">'
        f'<animate attributeName="opacity" values=".25;.62;.25" dur="{7.6 + idx * 0.5:.1f}s" repeatCount="indefinite"/></ellipse>',
    ]
    for dy, color in ((4, "#020203"), (2.5, "#060607"), (1.2, "#0B0C0E")):
        body.append(f'<path d="{plate_path(0.5, 0.5 + dy, w - 1, h - 1, 10)}" fill="{color}"/>')
    body += [
        f'<path d="{plate_path(0.5, 0.5, w - 1, h - 1, 10)}" fill="url(#plate)" stroke="url(#edge)" stroke-width="1.3"/>',
        f'<g clip-path="url(#pill)">',
        f'<path d="{plate_path(0.5, 0.5, w - 1, h - 1, 10)}" fill="url(#sheen)"/>',
        f'<ellipse cx="{w - 26}" cy="0" rx="54" ry="30" fill="url(#cglow)" opacity=".5"/>',
        f'</g>',
        f'<path d="M14 2 H36" stroke="{CRIMSON}" stroke-width="1.8"/>',
        mini_icon(icon_key, 25, 23, 22),
        f'<text x="47" y="27.5" class="s" font-size="{fs}" font-weight="bold" letter-spacing="1.3" fill="{INK}">{esc(text)}</text>',
        "</svg>",
    ]
    return "".join(body)


# --------------------------------------------------------------------------- stack

STACK_ROWS = [
    ("PROGRAMMING", [
        ("Python", "python"), ("C", "c"), ("Bash", "bash"),
    ]),
    ("AI DEVELOPMENT", [
        ("Vibe Coding", "openai"), ("AI Agents", "probot"),
        ("Multi-Tool Workflows", "githubactions"), ("Prompt Engineering", "googlegemini"),
    ]),
    ("OFFENSIVE SECURITY", [
        ("Kali Linux", "kalilinux"), ("Nmap", "emblem-nmap"), ("Burp Suite", "burpsuite"),
        ("Metasploit", "metasploit"), ("OWASP ZAP", "owasp"), ("Wireshark", "wireshark"),
        ("SQLmap", "emblem-sqlmap"), ("Nuclei", "emblem-nuclei"), ("Subfinder", "emblem-subfinder"),
        ("FFUF", "emblem-ffuf"), ("Gobuster", "emblem-gobuster"),
    ]),
    ("AI & AI SECURITY", [
        ("OpenRouter", "openrouter"), ("LangChain", "langchain"), ("LangGraph", "langgraph"),
        ("PyTorch", "pytorch"), ("Hugging Face", "huggingface"), ("FastAPI", "fastapi"),
        ("OWASP LLM Top 10", "owasp"),
    ]),
    ("INFRASTRUCTURE", [
        ("Git", "git"), ("GitHub", "github"), ("Docker", "docker"), ("Linux", "linux"),
        ("PostgreSQL", "postgresql"), ("SQLite", "sqlite"), ("VS Code", "vscode"), ("Postman", "postman"),
    ]),
]

STAR_PATH = "M12 3.2l2.6 5.5 6 .8-4.4 4.1 1.1 5.9L12 16.6l-5.3 2.9 1.1-5.9L3.4 9.5l6-.8z"
FORK_PATH = ("M6 3.5a2 2 0 1 0 0 4a2 2 0 1 0 0-4zM18 3.5a2 2 0 1 0 0 4a2 2 0 1 0 0-4z"
             "M12 16.5a2 2 0 1 0 0 4a2 2 0 1 0 0-4zM6 7.5v1.5a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3V7.5M12 12v4.5")


def mini_icon(key: str, cx: float, cy: float, size: float) -> str:
    s = size / 24.0
    uses = "".join(
        f'<use href="#ic-{key}" transform="translate({dx:.2f} {dy:.2f})" fill="{color}"/>'
        for dx, dy, color in EXTRUSION[:3]
    )
    return (
        f'<ellipse cx="{cx:.1f}" cy="{cy + size * 0.45:.1f}" rx="{size * 0.36:.1f}" ry="{size * 0.10:.1f}" fill="url(#drop)"/>'
        f'<g transform="translate({cx:.1f} {cy:.1f})"><g transform="scale({s:.3f}) translate(-12 -12)">'
        f'{uses}<use href="#ic-{key}" fill="url(#metal)"/></g></g>'
    )


def build_stack() -> str:
    """Compact stack board: category labels on the left, chip rows sliding slowly."""
    w = 1200
    row_h, gap, pad = 44, 10, 20
    rows = len(STACK_ROWS)
    h = pad * 2 + rows * row_h + (rows - 1) * gap
    vx, vw = 190, 1000
    all_keys = [key for _, items in STACK_ROWS for _, key in items]
    aria = "Stack: " + "; ".join(
        f"{category}: " + ", ".join(label for label, _ in items)
        for category, items in STACK_ROWS
    ) + "."
    extra = icon_defs(all_keys) + (
        '<linearGradient id="edgefade" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0%" stop-color="#fff" stop-opacity="0"/><stop offset="9%" stop-color="#fff"/>'
        '<stop offset="91%" stop-color="#fff"/><stop offset="100%" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    )
    for i in range(rows):
        ry = pad + i * (row_h + gap)
        extra += (
            f'<mask id="mrow{i}" maskUnits="userSpaceOnUse" x="{vx}" y="{ry}" width="{vw}" height="{row_h}">'
            f'<rect x="{vx}" y="{ry}" width="{vw}" height="{row_h}" fill="url(#edgefade)"/></mask>'
        )
    row_defs = []
    row_markup = []
    for i, (category, items) in enumerate(STACK_ROWS):
        ry = pad + i * (row_h + gap)
        chips = []
        x = 0.0
        for label, key in items:
            fs = 12.0
            tw = len(label) * (fs * 0.63 + 0.8) + 2
            cw = float(math.ceil(12 + 20 + 8 + tw + 14))
            chip_y = ry + (row_h - 40) / 2
            chips.append(
                f'<path d="{plate_path(x, chip_y + 2, cw, 40, 8)}" fill="#030304"/>'
                f'<path d="{plate_path(x, chip_y, cw, 40, 8)}" fill="url(#tile)" stroke="#2A2B30" stroke-width="1"/>'
                f'<path d="M{x + 9:.1f} {chip_y + 1.5:.1f} H{x + 23:.1f}" stroke="{CRIMSON}" stroke-width="1.6"/>'
                + mini_icon(key, x + 22, chip_y + 20, 20)
                + f'<text x="{x + 42:.1f}" y="{chip_y + 25:.1f}" class="s" font-size="{fs}" font-weight="bold" letter-spacing=".8" fill="#D9D4CC">{esc(label.upper())}</text>'
            )
            x += cw + 10
        row_w = x
        copies = int(math.ceil((vw + row_w) / row_w)) + 1
        dur = max(18.0, row_w / 24.0)
        values = f"0 0;-{row_w:.1f} 0" if i % 2 == 0 else f"-{row_w:.1f} 0;0 0"
        row_defs.append(f'<g id="srow{i}">{"".join(chips)}</g>')
        uses = "".join(
            f'<use href="#srow{i}" transform="translate({k * row_w:.1f} 0)"/>'
            for k in range(copies)
        )
        row_markup.append(
            f'<text x="28" y="{ry + row_h / 2 + 3.5:.1f}" class="m" font-size="10" letter-spacing="2" fill="{MUTED}">{esc(category)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;{0.15 + i * 0.05:.2f};1" dur="1.1s" fill="freeze"/></text>'
            f'<line x1="176" y1="{ry + 8}" x2="176" y2="{ry + row_h - 8}" stroke="#FFFFFF" stroke-opacity=".07"/>'
            f'<g mask="url(#mrow{i})"><animate attributeName="opacity" values="0;0;1" keyTimes="0;{0.12 + i * 0.07:.2f};1" dur="1.2s" fill="freeze"/>'
            f'<g transform="translate({vx} 0)"><g>'
            f'<animateTransform attributeName="transform" type="translate" values="{values}" '
            f'dur="{dur:.1f}s" repeatCount="indefinite"/>{uses}</g></g></g>'
        )
    extra += "".join(row_defs)
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(aria)}">',
        common_defs(w, h, extra),
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>',
        f'<ellipse cx="1090" cy="0" rx="300" ry="170" fill="url(#cglow)" opacity=".45">'
        f'<animate attributeName="opacity" values=".25;.62;.25" dur="10s" repeatCount="indefinite"/></ellipse>',
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{LINE}"/>',
        f'<rect x="0" y="0" width="3" height="{h}" fill="{CRIMSON}"/>',
        *row_markup,
        "</svg>",
    ]
    return "".join(body)


# --------------------------------------------------------------------------- project cards

def project_slug(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum()) or "project"


def load_projects(live: dict) -> list[dict]:
    projects = live.get("projects")
    if isinstance(projects, list) and projects:
        return [p for p in projects if isinstance(p, dict)]
    cfg_path = DATA / "projects.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {"projects": []}
    out = []
    for p in cfg.get("projects", []):
        if not isinstance(p, dict):
            continue
        out.append({
            "name": p.get("name") or "PROJECT",
            "description": p.get("description") or "",
            "status": p.get("manual_status") or "STATUS UNAVAILABLE",
            "status_state": "manual" if p.get("manual_status") else "unknown",
            "href": None,
            "meta": "",
            "language": None,
            "stars": None,
            "forks": None,
            "pushed_at": None,
        })
    return out


def truncate(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def wrap_text(text: str, max_width: float, font_size: float) -> list[str]:
    words = str(text).split()
    if not words:
        return []
    lines: list[str] = []
    cur = ""
    for word in words:
        cand = word if not cur else cur + " " + word
        if len(cand) * font_size * 0.53 <= max_width or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > 3:
        lines = lines[:3]
        lines[2] = truncate(lines[2] + " …", 90)
    return lines


def build_work_card(project: dict, idx: int, total: int) -> str:
    """Project card like the reference: art band, name, description, footer stats and status."""
    w, h, band = 590, 248, 66
    name = str(project.get("name") or "PROJECT")
    desc = " ".join(str(project.get("description") or "").split())
    status = truncate(project.get("status") or "STATUS UNAVAILABLE", 28).upper()
    state = project.get("status_state") or "unknown"
    language = str(project.get("language") or "").upper()
    stars = project.get("stars")
    forks = project.get("forks")
    has_stats = stars is not None or forks is not None or bool(language)
    aria = f"{name}: {desc}. Status: {status}."
    dot_color = CRIMSON if state in ("active", "manual") else (MUTED if state == "muted" else DIM)
    est_status_w = len(status) * 6.9 + 4
    dot_cx = 562 - est_status_w - 12
    active_anim = ""
    halo = ""
    if state == "active":
        halo = (
            f'<circle cx="{dot_cx:.1f}" cy="221" r="8" fill="{CRIMSON}" opacity=".18">'
            f'<animate attributeName="opacity" values=".08;.28;.08" dur="4.8s" repeatCount="indefinite"/></circle>'
        )
        active_anim = (
            f'<animate attributeName="opacity" values=".5;1;.5" dur="4.8s" '
            f'begin="{-(idx * 0.7) % 4.8:.2f}s" repeatCount="indefinite"/>'
        )
    extra = (
        f'<clipPath id="cardclip"><path d="{plate_path(0.5, 0.5, w - 1, h - 1, 14)}"/></clipPath>'
        '<linearGradient id="bandg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#1A1B20"/><stop offset="100%" stop-color="#0B0C0E"/></linearGradient>'
    )
    glow_x = 430 + (idx % 3) * 55
    particles = "".join(
        f'<circle cx="{60 + ((idx * 53 + k * 107) % 480)}" cy="{12 + ((idx * 29 + k * 23) % 42)}" '
        f'r="{1.6 if k == 0 else 1.1}" fill="{CRIMSON if k == 0 else INK}" opacity=".35">'
        f'<animate attributeName="opacity" values=".12;.6;.12" dur="{5.5 + k * 0.9:.1f}s" '
        f'begin="{-(idx * 0.6 + k * 0.9) % 9:.1f}s" repeatCount="indefinite"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -7;0 0" '
        f'dur="{7.0 + k * 0.8:.1f}s" begin="{-(idx * 0.5 + k * 0.8) % 9:.1f}s" repeatCount="indefinite"/></circle>'
        for k in range(5)
    )
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(aria)}">',
        common_defs(w, h, extra),
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>',
        f'<g clip-path="url(#cardclip)">',
        f'<rect width="{w}" height="{band}" fill="url(#bandg)"/>',
        f'<rect width="{w}" height="{band}" fill="url(#grid)"/>',
        f'<polygon points="{glow_x - 60},0 {w},0 {w},34 {glow_x + 40},{band}" fill="#FFFFFF" fill-opacity=".028"/>',
        f'<polygon points="0,{band} 180,0 250,0 70,{band}" fill="#FFFFFF" fill-opacity=".02"/>',
        f'<ellipse cx="{glow_x}" cy="0" rx="190" ry="86" fill="url(#cglow)" opacity=".55">'
        f'<animate attributeName="opacity" values=".3;.7;.3" dur="{8.5 + (idx % 3):.1f}s" repeatCount="indefinite"/></ellipse>',
        f'<g><animateTransform attributeName="transform" type="translate" values="0 0;18 0;0 0" dur="{12 + (idx % 3):.1f}s" repeatCount="indefinite"/>'
        f'<path d="M{glow_x - 60} 0 L{glow_x + 40} {band} M{glow_x + 10} 0 L{glow_x + 110} {band} M{glow_x + 80} 0 L{glow_x + 170} {band}" stroke="#FFFFFF" stroke-opacity=".05" stroke-width="1"/></g>',
        particles,
        f'<rect x="-180" y="0" width="180" height="{band}" fill="url(#sweep)" opacity=".2">'
        f'<animateTransform attributeName="transform" type="translate" values="-180 0;760 0" dur="{7.5 + (idx % 3):.1f}s" repeatCount="indefinite"/></rect>',
        f'<rect x="0" y="{band - 2}" width="140" height="2" fill="{CRIMSON}"><animate attributeName="width" values="0;0;140" keyTimes="0;.25;1" dur="1.1s" fill="freeze"/></rect>',
        f'<line x1="0" y1="{band}.5" x2="{w}" y2="{band}.5" stroke="{LINE}"/>',
        f'</g>',
        f'<path d="M576 0 H590 V14" fill="none" stroke="{CRIMSON}" stroke-width="2" opacity=".55"/>',
        f'<g><animateTransform attributeName="transform" type="translate" values="0 12;0 12;0 0" keyTimes="0;.2;1" dur=".95s" fill="freeze"/>'
        f'<text x="28" y="114" class="s" font-size="26" font-weight="bold" letter-spacing=".3" fill="url(#inkg)">{esc(name.upper())}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.24;1" dur=".95s" fill="freeze"/></text></g>',
    ]
    desc_lines = wrap_text(desc, w - 56, 15.5)
    if desc_lines:
        desc_svg = "".join(
            f'<text x="28" y="{146 + i * 22}" class="s" font-size="15.5" fill="#9A9B9F">{esc(line)}</text>'
            for i, line in enumerate(desc_lines)
        )
        body.append(
            f'<g><animateTransform attributeName="transform" type="translate" values="0 10;0 10;0 0" keyTimes="0;.22;1" dur="1s" fill="freeze"/>'
            f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;.28;1" dur="1s" fill="freeze"/>{desc_svg}</g>'
        )
    body.append(f'<line x1="28" y1="204" x2="562" y2="204" stroke="#FFFFFF" stroke-opacity=".06"/>')
    foot = []
    if has_stats:
        foot_x = 28.0
        if stars is not None:
            foot.append(f'<path d="{STAR_PATH}" transform="translate({foot_x:.1f} 213) scale(.62)" fill="{MUTED}"/>')
            foot.append(f'<text x="{foot_x + 20:.1f}" y="226" class="s" font-size="13.5" fill="#B8B3AB">{esc(num(stars))}</text>')
            foot_x += 20 + len(num(stars)) * 7.4 + 16
        if forks is not None:
            foot.append(f'<path d="{FORK_PATH}" transform="translate({foot_x:.1f} 213) scale(.62)" fill="none" stroke="{MUTED}" stroke-width="2.2" stroke-linecap="round"/>')
            foot.append(f'<text x="{foot_x + 20:.1f}" y="226" class="s" font-size="13.5" fill="#B8B3AB">{esc(num(forks))}</text>')
            foot_x += 20 + len(num(forks)) * 7.4 + 16
        if language:
            foot.append(f'<text x="{foot_x + 2:.1f}" y="226" class="s" font-size="13.5" fill="#B8B3AB">{esc(language)}</text>')
    else:
        foot.append(f'<text x="28" y="226" class="m" font-size="9.5" letter-spacing="1.8" fill="{DIM}">NOT LISTED ON GITHUB</text>')
    foot.append(halo)
    foot.append(f'<circle cx="{dot_cx:.1f}" cy="221" r="3.4" fill="{dot_color}">{active_anim}</circle>')
    foot.append(
        f'<text x="562" y="226" text-anchor="end" class="m" font-size="9.5" letter-spacing="1.2" fill="{INK if state == "active" else MUTED}">{esc(status)}</text>'
    )
    body.append(
        f'<g><animate attributeName="opacity" values="0;0;1" keyTimes="0;.45;1" dur="1.2s" fill="freeze"/>{"".join(foot)}</g>'
    )
    body += [
        f'<path d="{plate_path(0.5, 0.5, w - 1, h - 1, 14)}" fill="none" stroke="{LINE}"/>',
        "</svg>",
    ]
    return "".join(body)


# --------------------------------------------------------------------------- live stats

HEAT_COLORS = ["#141418", "#3A0C14", "#64101B", "#9A1122", "#D3122C"]
LANG_COLORS = ["#D3122C", "#9B1022", "#6E0D19", "#4A4C52", "#33343A", "#26272B"]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def heat_level(count: int) -> int:
    if count <= 0:
        return 0
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 6:
        return 3
    return 4


def streaks(days: list[tuple[dt.date, int]]) -> tuple[int, int]:
    days = sorted(days)
    longest = current = 0
    prev: dt.date | None = None
    for d, count in days:
        if count > 0:
            if prev is not None and (d - prev).days == 1:
                current += 1
            else:
                current = 1
            longest = max(longest, current)
            prev = d
        else:
            current = 0
            prev = d
    # current streak ends on the most recent day
    if not days or days[-1][1] == 0:
        current = 0
    return current, longest


def build_live_stats(live: dict) -> str:
    w, h = 1200, 680
    totals = live.get("totals") if isinstance(live.get("totals"), dict) else {}
    generated = live.get("generated_label") or "NOT SYNCED"
    partial = bool(live.get("partial"))
    sync_text = f"SYNCED {generated}" + (" · PARTIAL DATA" if partial else "")
    label = (
        f"Live GitHub telemetry: {num(totals.get('contributions'))} contributions in the last year, "
        f"{num(totals.get('public_repos'))} public repositories, {num(totals.get('stars'))} stars, "
        f"{num(totals.get('followers'))} followers. Updated {generated}."
    )

    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">',
        common_defs(w, h),
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>',
        f'<ellipse cx="1080" cy="0" rx="300" ry="180" fill="url(#cglow)" opacity=".5">'
        f'<animate attributeName="opacity" values=".3;.72;.3" dur="10s" repeatCount="indefinite"/></ellipse>',
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{LINE}"/>',
        f'<rect x="0" y="0" width="3" height="{h}" fill="{CRIMSON}"/>',
        f'<text x="48" y="42" class="m" font-size="11" letter-spacing="3.4" fill="{MUTED}">GITHUB / LIVE TELEMETRY</text>',
        f'<text x="1152" y="42" text-anchor="end" class="m" font-size="10" letter-spacing="2.2" fill="{DIM}">{esc(sync_text)}</text>',
    ]

    # stat blocks
    stats = [
        ("CONTRIBUTIONS", totals.get("contributions")),
        ("PUBLIC REPOSITORIES", totals.get("public_repos")),
        ("TOTAL STARS", totals.get("stars")),
        ("FOLLOWERS", totals.get("followers")),
    ]
    xs = [48, 312, 576, 840]
    for i, ((lbl, val), x) in enumerate(zip(stats, xs)):
        if i:
            body.append(f'<line x1="{x - 20}" y1="82" x2="{x - 20}" y2="150" stroke="#FFFFFF" stroke-opacity=".07"/>')
        body.append(
            f'<text x="{x}" y="116" class="s" font-size="44" font-weight="bold" letter-spacing="-1.2" fill="url(#inkg)">{num(val)}</text>'
            f'<text x="{x}" y="142" class="m" font-size="10" letter-spacing="2.2" fill="{MUTED}">{lbl}</text>'
        )
    body.append(f'<line x1="48" y1="172" x2="1152" y2="172" stroke="#FFFFFF" stroke-opacity=".08"/>')

    # contributions
    contrib = live.get("contributions") if isinstance(live.get("contributions"), dict) else None
    weeks = contrib.get("weeks") if contrib else None
    total_contrib = contrib.get("total") if contrib else totals.get("contributions")
    body.append(
        f'<text x="48" y="202" class="m" font-size="10" letter-spacing="2.4" fill="{MUTED}">CONTRIBUTION ACTIVITY / LAST YEAR</text>'
        f'<text x="1152" y="202" text-anchor="end" class="m" font-size="10" letter-spacing="2" fill="{INK}">{num(total_contrib)} CONTRIBUTIONS IN THE LAST YEAR</text>'
    )
    if weeks:
        gx, gy, step, cell = 48, 244, 15.0, 11.5
        groups = []
        day_records: list[tuple[dt.date, int]] = []
        labels: list[tuple[float, str]] = []
        last_month = None
        last_label_x = -999.0
        for wi, week in enumerate(weeks[:53]):
            if not isinstance(week, list):
                continue
            col = []
            for day in week:
                if not isinstance(day, dict):
                    continue
                date_s = day.get("date") or ""
                try:
                    d = dt.date.fromisoformat(date_s)
                except ValueError:
                    continue
                count = int(day.get("count") or 0)
                row = (d.weekday() + 1) % 7
                x = gx + wi * step
                y = gy + row * step
                col.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2" '
                    f'fill="{HEAT_COLORS[heat_level(count)]}"/>'
                )
                day_records.append((d, count))
                if last_month != d.month:
                    if x - last_label_x >= 28:
                        labels.append((x, MONTHS[d.month - 1]))
                        last_label_x = x
                    last_month = d.month
            if col:
                begin = -((wi * 0.16) % 9.0)
                groups.append(
                    f'<g opacity="1"><animate attributeName="opacity" values=".68;1;.68" dur="9s" '
                    f'begin="{begin:.2f}s" repeatCount="indefinite"/>' + "".join(col) + "</g>"
                )
        body.append("".join(
            f'<text x="{x:.1f}" y="{gy - 12}" class="m" font-size="9.5" letter-spacing="1.6" fill="{DIM}">{m}</text>'
            for x, m in labels
        ))
        body.append("".join(groups))
        current, longest = streaks(day_records)
        body.append(
            f'<text x="880" y="256" class="m" font-size="10" letter-spacing="2" fill="{MUTED}">CURRENT STREAK</text>'
            f'<text x="880" y="290" class="s" font-size="30" font-weight="bold" fill="{INK}">{current}'
            f'<tspan class="m" font-size="10" letter-spacing="2" fill="{DIM}"> {"DAY" if current == 1 else "DAYS"}</tspan></text>'
            f'<text x="1020" y="256" class="m" font-size="10" letter-spacing="2" fill="{MUTED}">LONGEST STREAK</text>'
            f'<text x="1020" y="290" class="s" font-size="30" font-weight="bold" fill="{INK}">{longest}'
            f'<tspan class="m" font-size="10" letter-spacing="2" fill="{DIM}"> {"DAY" if longest == 1 else "DAYS"}</tspan></text>'
            f'<text x="880" y="338" class="m" font-size="9" letter-spacing="1.8" fill="{DIM}">LESS</text>'
        )
        for i, color in enumerate(HEAT_COLORS):
            body.append(f'<rect x="{918 + i * 16}" y="329" width="11" height="11" rx="2" fill="{color}"/>')
        body.append(f'<text x="{918 + 5 * 16}" y="338" class="m" font-size="9" letter-spacing="1.8" fill="{DIM}">MORE</text>')
    else:
        body.append(
            f'<rect x="48" y="244" width="1104" height="102" fill="{PANEL}" stroke="{LINE}"/>'
            f'<text x="600" y="300" text-anchor="middle" class="m" font-size="11" letter-spacing="2.4" fill="{MUTED}">CONTRIBUTION DATA TEMPORARILY UNAVAILABLE</text>'
        )

    body.append(f'<line x1="48" y1="368" x2="1152" y2="368" stroke="#FFFFFF" stroke-opacity=".08"/>')

    # languages
    body.append(f'<text x="48" y="398" class="m" font-size="10" letter-spacing="2.4" fill="{MUTED}">LANGUAGES / PUBLIC REPOSITORIES</text>')
    langs = live.get("languages") if isinstance(live.get("languages"), list) else []
    langs = [l for l in langs if isinstance(l, dict) and l.get("name")]
    if langs:
        top = langs[:5]
        rest_pct = round(sum(float(l.get("percent") or 0) for l in langs[5:]), 1)
        entries = [(str(l["name"]), float(l.get("percent") or 0)) for l in top]
        if rest_pct >= 0.1:
            entries.append(("Other", rest_pct))
        entries = entries[:6]
        total_pct = sum(p for _, p in entries) or 1.0
        body.append(f'<rect x="48" y="420" width="552" height="12" fill="#111114" stroke="{LINE}"/>')
        cx = 48.0
        for i, (_, pct) in enumerate(entries):
            seg_w = max(2.0, 552.0 * pct / total_pct - 1.5)
            body.append(
                f'<rect x="{cx:.1f}" y="420" width="{seg_w:.1f}" height="12" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>'
            )
            cx += 552.0 * pct / total_pct
        for i, (name, pct) in enumerate(entries):
            col, row = divmod(i, 3)
            lx = 48 + col * 276
            ly = 458 + row * 24
            body.append(
                f'<rect x="{lx}" y="{ly - 9}" width="8" height="8" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>'
                f'<text x="{lx + 16}" y="{ly}" class="s" font-size="13" fill="{INK}">{esc(name)}</text>'
                f'<text x="{lx + 260}" y="{ly}" text-anchor="end" class="m" font-size="10.5" fill="{MUTED}">{pct:.1f}%</text>'
            )
    else:
        body.append(
            f'<rect x="48" y="420" width="552" height="66" fill="{PANEL}" stroke="{LINE}"/>'
            f'<text x="324" y="458" text-anchor="middle" class="m" font-size="10.5" letter-spacing="2" fill="{MUTED}">LANGUAGE DATA TEMPORARILY UNAVAILABLE</text>'
        )

    # recent activity
    body.append(f'<text x="648" y="398" class="m" font-size="10" letter-spacing="2.4" fill="{MUTED}">RECENT ACTIVITY / LATEST PUBLIC COMMITS</text>')
    commits = live.get("recent_commits") if isinstance(live.get("recent_commits"), list) else []
    commits = [c for c in commits if isinstance(c, dict) and c.get("message")]
    if commits:
        for i, c in enumerate(commits[:4]):
            top_y = 430 + i * 48
            repo = truncate(str(c.get("repo") or ""), 24).upper()
            message = truncate(str(c.get("message") or ""), 64)
            date_txt = ""
            try:
                d = dt.datetime.fromisoformat(str(c.get("date") or "").replace("Z", "+00:00"))
                date_txt = f"{MONTHS[d.month - 1]} {d.day:02d}"
            except ValueError:
                date_txt = ""
            body.append(
                f'<circle cx="654" cy="{top_y - 4}" r="3.2" fill="{CRIMSON}">'
                f'<animate attributeName="opacity" values=".45;1;.45" dur="5.6s" begin="{-(i * 1.1) % 5.6:.2f}s" repeatCount="indefinite"/></circle>'
                f'<text x="676" y="{top_y}" class="m" font-size="10" letter-spacing="1.6" fill="{CRIMSON}">{esc(repo)}</text>'
                f'<text x="1152" y="{top_y}" text-anchor="end" class="m" font-size="9.5" letter-spacing="1.4" fill="{DIM}">{esc(date_txt)}</text>'
                f'<text x="676" y="{top_y + 19}" class="s" font-size="14" fill="#D9D4CC">{esc(message)}</text>'
                f'<line x1="648" y1="{top_y + 34}" x2="1152" y2="{top_y + 34}" stroke="#FFFFFF" stroke-opacity=".05"/>'
            )
    else:
        msg = "ACTIVITY DATA TEMPORARILY UNAVAILABLE" if partial else "NO RECENT PUBLIC COMMITS FOUND"
        body.append(
            f'<rect x="648" y="420" width="504" height="66" fill="{PANEL}" stroke="{LINE}"/>'
            f'<text x="900" y="458" text-anchor="middle" class="m" font-size="10.5" letter-spacing="2" fill="{MUTED}">{msg}</text>'
        )

    body += [
        f'<line x1="48" y1="630" x2="1152" y2="630" stroke="#FFFFFF" stroke-opacity=".08"/>',
        f'<text x="48" y="654" class="m" font-size="9.5" letter-spacing="2" fill="{DIM}">LIVE DATA / GITHUB API · CACHED IN REPOSITORY</text>',
        f'<text x="1152" y="654" text-anchor="end" class="m" font-size="9.5" letter-spacing="2" fill="#3E3F44">AUTHORISED TESTING ONLY</text>',
        "</svg>",
    ]
    return "".join(body)


# --------------------------------------------------------------------------- main

def load_live() -> dict:
    path = DATA / "live.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (ValueError, OSError):
        return {}


def write_asset(name: str, content: str) -> None:
    path = ASSETS / name
    path.write_text(content)
    print(f"  wrote assets/{name:<28} {len(content) / 1024:6.1f} KB")


def generate_all() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    live = load_live()

    for filename, (title, kicker, right) in HEADINGS.items():
        write_asset(filename, build_heading(title, kicker, right))
    write_asset("divider.svg", build_divider())
    write_asset("about.svg", build_about())

    for idx, (icon_key, label, filename) in enumerate(SOCIALS):
        write_asset(filename, build_social(icon_key, label, idx))

    write_asset("stack.svg", build_stack())

    projects = load_projects(live)
    for idx, project in enumerate(projects):
        slug = project_slug(str(project.get("name") or "project"))
        write_asset(f"work-{slug}.svg", build_work_card(project, idx, len(projects)))

    write_asset("live-stats.svg", build_live_stats(live))
    print(f"Done. {len(list(ASSETS.iterdir()))} asset files present.")


if __name__ == "__main__":
    generate_all()
