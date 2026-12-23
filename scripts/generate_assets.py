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
    "h-about.svg": ("ABOUT", "01 / PROFILE", "CYBERSECURITY ENGINEER & RESEARCHER"),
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
        f'<text x="104" y="58" class="s" font-size="36" font-weight="bold" letter-spacing=".6" fill="url(#inkg)">{esc(title)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.22;1" dur=".9s" fill="freeze"/></text>'
        f'<text x="1520" y="53" text-anchor="end" class="m" font-size="11" letter-spacing="2.6" fill="{MUTED}">{esc(right)}</text>'
        f'<text x="1520" y="72" text-anchor="end" class="m" font-size="9.5" letter-spacing="2.6" fill="#44454A">{esc(kicker)}</text>'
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


# --------------------------------------------------------------------------- intro

def build_intro() -> str:
    w, h = 1600, 218
    label = "Cybersecurity engineer and researcher."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
        + common_defs(w, h)
        + f'<rect width="{w}" height="{h}" fill="{BG}"/>'
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>'
        f'<ellipse cx="1320" cy="60" rx="300" ry="170" fill="url(#cglow)" opacity=".55">'
        f'<animate attributeName="opacity" values=".35;.7;.35" dur="9s" repeatCount="indefinite"/></ellipse>'
        f'<line x1="0" y1="217.5" x2="{w}" y2="217.5" stroke="#1D1E21"/>'
        f'<text x="80" y="58" class="m" font-size="12" letter-spacing="3.2" fill="{MUTED}">PROFILE / CYBERSECURITY ENGINEER &amp; RESEARCHER</text>'
        f'<rect x="80" y="88" width="6" height="90" fill="{CRIMSON}"/>'
        f'<g><animateTransform attributeName="transform" type="translate" values="0 14;0 14;0 0" keyTimes="0;.25;1" dur="1.1s" fill="freeze"/>'
        f'<text x="112" y="128" class="s" font-size="56" font-weight="bold" letter-spacing="-1.4" fill="url(#inkg)">CYBERSECURITY ENGINEER.<animate attributeName="opacity" values="0;0;1" keyTimes="0;.3;1" dur="1.1s" fill="freeze"/></text></g>'
        f'<g><animateTransform attributeName="transform" type="translate" values="0 10;0 10;0 0" keyTimes="0;.45;1" dur="1.5s" fill="freeze"/>'
        f'<text x="114" y="172" class="s" font-size="28" font-weight="bold" letter-spacing="1.2" fill="{CRIMSON}">AND RESEARCHER.<animate attributeName="opacity" values="0;0;1" keyTimes="0;.5;1" dur="1.5s" fill="freeze"/></text></g>'
        f'<text x="80" y="202" class="m" font-size="10" letter-spacing="2.6" fill="#4E4F53">OFFENSIVE SECURITY  /  AI SECURITY  /  ENGINEERING</text>'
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
    w, h = 220, 264
    px, py, pw, ph = 18, 12, 184, 196
    aria = f"{label} social icon. Graphite metal badge with off-white mark and crimson light."
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(aria)}">',
        common_defs(w, h, icon_defs([icon_key])),
        f'<ellipse cx="110" cy="216" rx="86" ry="18" fill="url(#cglow)" opacity=".55">'
        f'<animate attributeName="opacity" values=".3;.65;.3" dur="{8.2 + idx * 0.4:.1f}s" repeatCount="indefinite"/></ellipse>',
    ]
    # extrusion layers for the plate
    for dy, color in ((10, "#020203"), (7.5, "#050506"), (5, "#08090A"), (2.5, "#0C0D0F")):
        body.append(f'<path d="{plate_path(px, py + dy, pw, ph)}" fill="{color}"/>')
    body += [
        f'<path d="{plate_path(px, py, pw, ph)}" fill="url(#plate)" stroke="url(#edge)" stroke-width="1.4"/>',
        f'<path d="{plate_path(px + 7, py + 7, pw - 14, ph - 14, 12)}" fill="none" stroke="#FFFFFF" stroke-opacity=".06"/>',
        f'<path d="{plate_path(px + 2, py + 2, pw - 4, ph - 4, 15)}" fill="url(#sheen)"/>',
        f'<ellipse cx="158" cy="40" rx="80" ry="64" fill="url(#cglow)" opacity=".55"/>',
        # crimson corner ticks
        f'<path d="M{px + 24} {py + 1.5} H{px + 62}" stroke="{CRIMSON}" stroke-width="2"/>',
        f'<path d="M{px + pw - 1.5} {py + ph - 62} V{py + ph - 24}" stroke="{CRIMSON}" stroke-width="2" opacity=".7"/>',
        icon_art(icon_key, 110, 106, 92, idx, amp=2.6, dur=8.0 + idx * 0.6),
        f'<text x="110" y="240" text-anchor="middle" class="s" font-size="16" font-weight="bold" letter-spacing="2.6" fill="{INK}">{esc(label.upper())}</text>',
        f'<text x="110" y="256" text-anchor="middle" class="m" font-size="8.5" letter-spacing="2.4" fill="#55565A">0{idx + 1} / CHANNEL</text>',
        "</svg>",
    ]
    return "".join(body)


# --------------------------------------------------------------------------- skills

STACK_PANELS = [
    ("skills-programming.svg", "01", "PROGRAMMING", [
        ("Python", "python"), ("C", "c"), ("Bash", "bash"),
    ]),
    ("skills-ai-development.svg", "02", "AI DEVELOPMENT", [
        ("Vibe Coding", "openai"), ("AI Agents", "probot"),
        ("Multi-Tool Workflows", "githubactions"), ("Prompt Engineering", "googlegemini"),
    ]),
    ("skills-offensive.svg", "03", "OFFENSIVE SECURITY", [
        ("Kali Linux", "kalilinux"), ("Nmap", "emblem-nmap"), ("Burp Suite", "burpsuite"),
        ("Metasploit", "metasploit"), ("OWASP ZAP", "owasp"), ("Wireshark", "wireshark"),
        ("SQLmap", "emblem-sqlmap"), ("Nuclei", "emblem-nuclei"), ("Subfinder", "emblem-subfinder"),
        ("FFUF", "emblem-ffuf"), ("Gobuster", "emblem-gobuster"),
    ]),
    ("skills-ai-security.svg", "04", "AI & AI SECURITY", [
        ("OpenRouter", "openrouter"), ("LangChain", "langchain"), ("LangGraph", "langgraph"),
        ("PyTorch", "pytorch"), ("Hugging Face", "huggingface"), ("FastAPI", "fastapi"),
        ("OWASP LLM Top 10", "owasp"),
    ]),
    ("skills-infrastructure.svg", "05", "INFRASTRUCTURE", [
        ("Git", "git"), ("GitHub", "github"), ("Docker", "docker"), ("Linux", "linux"),
        ("PostgreSQL", "postgresql"), ("SQLite", "sqlite"), ("VS Code", "vscode"), ("Postman", "postman"),
    ]),
]


def build_skills(filename: str, kicker: str, title: str, items, idx_offset: int) -> str:
    w = 1200
    cols = 6
    tile_w, tile_h, gap = 176, 158, 12
    x0, top = 42, 112
    rows = (len(items) + cols - 1) // cols
    h = top + rows * tile_h + max(0, rows - 1) * gap + 26
    labels = ", ".join(label for label, _ in items)
    aria = f"{title}: {labels}."
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(aria)}">',
        common_defs(w, h, icon_defs([key for _, key in items])),
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>',
        f'<ellipse cx="1090" cy="10" rx="280" ry="170" fill="url(#cglow)" opacity=".5">'
        f'<animate attributeName="opacity" values=".3;.7;.3" dur="10s" repeatCount="indefinite"/></ellipse>',
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{LINE}"/>',
        f'<rect x="0" y="0" width="3" height="{h}" fill="{CRIMSON}"/>',
        f'<text x="42" y="38" class="m" font-size="10.5" letter-spacing="3" fill="{MUTED}">STACK / {esc(kicker)}</text>',
        f'<text x="42" y="76" class="s" font-size="33" font-weight="bold" letter-spacing=".4" fill="url(#inkg)">{esc(title)}<animate attributeName="opacity" values="0;0;1" keyTimes="0;.2;1" dur=".9s" fill="freeze"/></text>',
        f'<text x="1158" y="42" text-anchor="end" class="m" font-size="10" letter-spacing="2.4" fill="#44454A">{len(items):02d} TOOLS</text>',
        f'<line x1="42" y1="96" x2="1158" y2="96" stroke="#FFFFFF" stroke-opacity=".08"/>',
        f'<rect x="42" y="95" width="64" height="2" fill="{CRIMSON}"/>',
    ]
    for i, (label, key) in enumerate(items):
        row, col = divmod(i, cols)
        x = x0 + col * (tile_w + gap)
        y = top + row * (tile_h + gap)
        idx = idx_offset + i
        body.append(
            f'<g>'
            f'<path d="{plate_path(x, y + 4, tile_w, tile_h, 9)}" fill="#030304"/>'
            f'<path d="{plate_path(x, y, tile_w, tile_h, 9)}" fill="url(#tile)" stroke="#2A2B30" stroke-width="1"/>'
            f'<path d="{plate_path(x + 4, y + 4, tile_w - 8, tile_h - 8, 7)}" fill="url(#sheen)"/>'
            f'<path d="M{x + 10} {y + 1.5} H{x + 34}" stroke="{CRIMSON}" stroke-width="2"/>'
            + icon_art(key, x + tile_w / 2, y + 62, 58, idx, amp=2.0, dur=7.2 + (idx % 4) * 0.8)
            + f'<text x="{x + tile_w / 2:.1f}" y="{y + 131}" text-anchor="middle" class="s" '
              f'font-size="{11.4 if len(label) > 17 else 12.6}" font-weight="bold" '
              f'letter-spacing="{0.4 if len(label) > 17 else 0.7}" fill="#D9D4CC">{esc(label.upper())}</text>'
            f'</g>'
        )
    body.append("</svg>")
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
        })
    return out


def truncate(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def build_work_card(project: dict, idx: int, total: int) -> str:
    w, h = 1200, 112
    name = str(project.get("name") or "PROJECT")
    desc = truncate(project.get("description") or "", 84)
    status = truncate(project.get("status") or "STATUS UNAVAILABLE", 34).upper()
    state = project.get("status_state") or "unknown"
    meta = truncate(project.get("meta") or "", 46).upper()
    aria = f"{name}: {desc}. Status: {status}."
    dot_color = CRIMSON if state in ("active", "manual") else (MUTED if state == "muted" else DIM)
    est_status_w = len(status) * 8.2 + 4
    dot_cx = 1160 - est_status_w - 14
    active_anim = ""
    halo = ""
    if state == "active":
        halo = (
            f'<circle cx="{dot_cx:.1f}" cy="40" r="9" fill="{CRIMSON}" opacity=".18">'
            f'<animate attributeName="opacity" values=".08;.28;.08" dur="4.8s" repeatCount="indefinite"/></circle>'
        )
        active_anim = (
            f'<animate attributeName="opacity" values=".5;1;.5" dur="4.8s" '
            f'begin="{-(idx * 0.7) % 4.8:.2f}s" repeatCount="indefinite"/>'
        )
    body = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(aria)}">',
        common_defs(w, h),
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>',
        f'<ellipse cx="1100" cy="0" rx="240" ry="120" fill="url(#cglow)" opacity=".35"/>',
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{LINE}"/>',
        f'<rect x="0" y="0" width="3" height="{h}" fill="{CRIMSON}"/>',
        f'<path d="M1182 0 H1200 V18" fill="none" stroke="{CRIMSON}" stroke-width="2" opacity=".55"/>',
        f'<text x="36" y="45" class="s" font-size="28" font-weight="bold" letter-spacing=".4" fill="url(#inkg)">{esc(name.upper())}</text>',
        f'<text x="36" y="76" class="s" font-size="16.5" fill="#9A9B9F">{esc(desc)}</text>',
        halo,
        f'<circle cx="{dot_cx:.1f}" cy="40" r="4" fill="{dot_color}">{active_anim}</circle>',
        f'<text x="1160" y="44" text-anchor="end" class="m" font-size="11" letter-spacing="1.3" fill="{INK if state == "active" else MUTED}">{esc(status)}</text>',
        f'<text x="1160" y="74" text-anchor="end" class="m" font-size="10.3" letter-spacing="1.1" fill="{DIM}">{esc(meta)}</text>',
        f'<text x="1160" y="97" text-anchor="end" class="m" font-size="9" letter-spacing="1.8" fill="#3E3F44">PROJECT {idx + 1:02d} / {total:02d}</text>',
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
        f'<text x="48" y="202" class="m" font-size="10" letter-spacing="2.4" fill="{MUTED}">CONTRIBUTION ACTIVITY / LAST 12 MONTHS</text>'
        f'<text x="1152" y="202" text-anchor="end" class="m" font-size="10" letter-spacing="2" fill="{INK}">{num(total_contrib)} CONTRIBUTIONS</text>'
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
    write_asset("intro.svg", build_intro())

    for idx, (icon_key, label, filename) in enumerate(SOCIALS):
        write_asset(filename, build_social(icon_key, label, idx))

    idx_offset = 0
    for filename, kicker, title, items in STACK_PANELS:
        write_asset(filename, build_skills(filename, kicker, title, items, idx_offset))
        idx_offset += len(items)

    projects = load_projects(live)
    for idx, project in enumerate(projects):
        slug = project_slug(str(project.get("name") or "project"))
        write_asset(f"work-{slug}.svg", build_work_card(project, idx, len(projects)))

    write_asset("live-stats.svg", build_live_stats(live))
    print(f"Done. {len(list(ASSETS.iterdir()))} asset files present.")


if __name__ == "__main__":
    generate_all()
