#!/usr/bin/env python3
"""Render the vector-graphic profile assets for THE LAST CROWN.

  * assets/tools/armoury.gif          royal crest + orbiting technology logos (seamless)
  * assets/stack/technology-strip.gif gently scrolling technology logo chips (seamless)

All orbital speeds and marquee offsets complete integer cycles per loop, so the GIFs
loop without a seam. Logos are real product marks (Simple Icons / official sources).
Usage: work/.venv/bin/python scripts/render_graphics.py [tools|stack|all]
"""
from __future__ import annotations

import io
import math
import pathlib
import random
import shutil
import subprocess
import sys

import cairosvg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
ICONS = ROOT / "tools" / "icons"
WORK = ROOT / "work"
PNG_ICONS = ROOT / "work" / "icons_png"
ASSETS = ROOT / "assets"
FRAMES = ROOT / "work" / "frames"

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

F_MONO_M = FONTS / "JetBrainsMono-Medium.ttf"
F_MONO_B = FONTS / "JetBrainsMono-Bold.ttf"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def gifsicle_bin():
    for cand in ("/tmp/gifsicle_pkg/usr/bin/gifsicle", shutil.which("gifsicle")):
        if cand and pathlib.Path(cand).exists():
            return cand
    return None


def encode_gif(frames_dir, fps, gif_path, colors=128, width=None, dither="none", lossy=80):
    pattern = str(frames_dir / "f_%04d.png")
    gif_path.parent.mkdir(parents=True, exist_ok=True)
    vf = f"split[a][b];[a]palettegen=max_colors={colors}:stats_mode=diff:reserve_transparent=0[p];"
    vf += f"[b][p]paletteuse=dither={dither}:diff_mode=rectangle"
    if width:
        vf = f"scale={width}:-2:flags=lanczos," + vf
    raw = gif_path.with_suffix(".raw.gif")
    run(["ffmpeg", "-y", "-framerate", str(fps), "-i", pattern, "-vf", vf, "-loop", "0", str(raw)])
    gs = gifsicle_bin()
    if gs and lossy:
        run([gs, "-O3", f"--lossy={lossy}", "-o", str(gif_path), str(raw)])
        raw.unlink(missing_ok=True)
    else:
        raw.replace(gif_path)
    print(f"  -> {gif_path.relative_to(ROOT)}  {gif_path.stat().st_size / 1024:.0f} KB")


# ---- icon preparation ------------------------------------------------------
# slug: (source file, brand colour or None for native, label)
ICON_SPECS = {
    "python": ("python.svg", "#3776AB"),
    "c": ("c.svg", "#659AD2"),
    "gnubash": ("gnubash.svg", "#F2EDE7"),
    "linux": ("linux.svg", "#FCC624"),
    "kalilinux": ("kalilinux.svg", "#5A8FB8"),
    "wireshark": ("wireshark.svg", "#4DB8E8"),
    "burpsuite": ("burpsuite.svg", "#FF6633"),
    "metasploit": ("metasploit.svg", "#F2EDE7"),
    "sqlite": ("sqlite.svg", "#5FA8D3"),
    "postgresql": ("postgresql.svg", "#5B8FD9"),
    "fastapi": ("fastapi.svg", "#009688"),
    "docker": ("docker.svg", "#2496ED"),
    "git": ("git.svg", "#F05032"),
    "github": ("github.svg", "#F2EDE7"),
    "vscode": ("vscode_dev.svg", None),
    "langchain": ("langchain.svg", "#5FD3A6"),
    "langgraph": ("langgraph.svg", "#F2EDE7"),
    "pytorch": ("pytorch.svg", "#EE4C2C"),
    "openrouter": ("openrouter.svg", "#F2EDE7"),
    "huggingface": ("huggingface.svg", "#FFD21E"),
    "owasp": ("owasp.svg", "#F2EDE7"),
    "postman": ("postman.svg", "#FF6C37"),
    "openai": ("openai.svg", "#F2EDE7"),
    "sqlalchemy": ("sqlalchemy.svg", "#D71F00"),
    "typer": ("typer.svg", "#F2EDE7"),
    "ruff": ("ruff.svg", "#D7FF87"),
    "pytest": ("pytest.svg", "#0A9EDC"),
    "nmap": ("nmap.png", None),
    "nuclei": ("nuclei.png", "#E94560"),
}


def prepare_icons():
    PNG_ICONS.mkdir(parents=True, exist_ok=True)
    out = {}
    for slug, (fname, color) in ICON_SPECS.items():
        dst = PNG_ICONS / f"{slug}.png"
        src = ICONS / fname
        if not src.exists():
            continue
        if fname.endswith(".png"):
            im = Image.open(src).convert("RGBA")
            if slug == "nuclei":
                # take the square atom mark from the left of the wordmark and tint it
                mark = im.crop((0, 0, im.height, im.height))
                a = np.asarray(mark, np.float32)
                lum = a[..., :3].mean(axis=2)
                stroke = np.clip((255.0 - lum) / 255.0, 0, 1) * (a[..., 3] / 255.0)
                out_arr = np.zeros_like(a)
                out_arr[..., :3] = hex_rgb(color)
                out_arr[..., 3] = stroke * 255.0
                im = Image.fromarray(out_arr.astype(np.uint8), "RGBA")
            elif slug == "nmap":
                # keep the eye mark (top of the logo) so it reads clearly in a round badge
                im = im.crop((0, 10, im.width, 168))
            im.save(dst)
        else:
            svg = src.read_text()
            if color:
                if 'fill="#ffffff"' in svg:
                    svg = svg.replace('fill="#ffffff"', f'fill="{color}"')
                elif 'fill="#fff"' in svg:
                    svg = svg.replace('fill="#fff"', f'fill="{color}"')
                elif "fill=" not in svg.split(">", 1)[0] + svg.split(">", 1)[1][:200]:
                    svg = svg.replace("<path", f'<path fill="{color}"', 1)
                # simple-icons files carry fill on the root <svg> element
                svg = svg.replace('<svg fill="#ffffff"', f'<svg fill="{color}"')
            png = cairosvg.svg2png(bytestring=svg.encode(), output_width=256, output_height=256)
            Image.open(io.BytesIO(png)).convert("RGBA").save(dst)
        out[slug] = dst
    return out


def circular_icon(path, size, pad=0.16):
    """Load a square icon PNG, fit it centred into a transparent size x size tile."""
    im = Image.open(path).convert("RGBA")
    if im.width != im.height:
        s = max(im.width, im.height)
        sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
        im = sq
    inner = max(1, int(size * (1 - 2 * pad)))
    im = im.resize((inner, inner), Image.LANCZOS)
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    tile.paste(im, ((size - inner) // 2, (size - inner) // 2), im)
    return tile


# ---- royal crest -----------------------------------------------------------
CREST_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">
<defs>
  <radialGradient id="disc" cx="50%" cy="40%" r="65%">
    <stop offset="0" stop-color="#2B2020"/><stop offset=".62" stop-color="#151313"/><stop offset="1" stop-color="#0B0A0A"/>
  </radialGradient>
  <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#F3D998"/><stop offset=".45" stop-color="#C9A45C"/><stop offset="1" stop-color="#7E5D2B"/>
  </linearGradient>
  <linearGradient id="steel" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#8B8F95"/><stop offset=".5" stop-color="#E8EAED"/><stop offset="1" stop-color="#7C8086"/>
  </linearGradient>
  <linearGradient id="shield" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#7E2131"/><stop offset=".55" stop-color="#4A141E"/><stop offset="1" stop-color="#1B0C0E"/>
  </linearGradient>
  <filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="2.2"/>
  </filter>
</defs>
<circle cx="200" cy="200" r="184" fill="#0B0A0A" fill-opacity=".9"/>
<circle cx="200" cy="200" r="176" fill="#120F0F" stroke="url(#gold)" stroke-width="6"/>
<circle cx="200" cy="200" r="164" fill="url(#disc)" stroke="#5D1723" stroke-width="3.5"/>
<circle cx="200" cy="200" r="153" fill="none" stroke="#C9A45C" stroke-opacity=".42" stroke-width="1.6" stroke-dasharray="2.5 7"/>
<!-- crossed swords behind the shield -->
<g>
  <g transform="rotate(-38 200 205)">
    <path d="M200 78 L208 104 L208 272 L192 272 L192 104 Z" fill="url(#steel)" stroke="#5E6268" stroke-width="1.2"/>
    <rect x="168" y="270" width="64" height="11" rx="5" fill="url(#gold)" stroke="#7E5D2B" stroke-width="1"/>
    <rect x="193" y="280" width="14" height="40" rx="4" fill="#5D1723" stroke="url(#gold)" stroke-width="1.6"/>
    <circle cx="200" cy="324" r="8" fill="url(#gold)" stroke="#7E5D2B" stroke-width="1"/>
  </g>
  <g transform="rotate(38 200 205)">
    <path d="M200 78 L208 104 L208 272 L192 272 L192 104 Z" fill="url(#steel)" stroke="#5E6268" stroke-width="1.2"/>
    <rect x="168" y="270" width="64" height="11" rx="5" fill="url(#gold)" stroke="#7E5D2B" stroke-width="1"/>
    <rect x="193" y="280" width="14" height="40" rx="4" fill="#5D1723" stroke="url(#gold)" stroke-width="1.6"/>
    <circle cx="200" cy="324" r="8" fill="url(#gold)" stroke="#7E5D2B" stroke-width="1"/>
  </g>
</g>
<!-- shield -->
<path d="M200 122 L290 150 V228 C290 288 251 326 200 352 C149 326 110 288 110 228 V150 Z" fill="url(#shield)" stroke="url(#gold)" stroke-width="7" stroke-linejoin="round"/>
<path d="M200 136 L278 159 V227 C278 279 245 313 200 337 C155 313 122 279 122 227 V159 Z" fill="none" stroke="#C4C6CA" stroke-opacity=".5" stroke-width="2"/>
<!-- crown -->
<g>
  <path d="M162 178 L150 112 L178 138 L200 88 L222 138 L250 112 L238 178 Z" fill="url(#gold)" stroke="#6E5126" stroke-width="3.2" stroke-linejoin="round"/>
  <rect x="156" y="174" width="88" height="17" rx="5" fill="url(#gold)" stroke="#6E5126" stroke-width="2.6"/>
  <circle cx="200" cy="88" r="6.5" fill="#982B38" stroke="#6E5126" stroke-width="1.5"/>
  <circle cx="150" cy="112" r="5.5" fill="#982B38" stroke="#6E5126" stroke-width="1.5"/>
  <circle cx="250" cy="112" r="5.5" fill="#982B38" stroke="#6E5126" stroke-width="1.5"/>
  <circle cx="200" cy="182" r="5" fill="#982B38" stroke="#6E5126" stroke-width="1.2"/>
</g>
<!-- crimson gem -->
<circle cx="200" cy="258" r="15" fill="#982B38" stroke="url(#gold)" stroke-width="3.5"/>
<circle cx="195" cy="253" r="4" fill="#F2EDE7" fill-opacity=".55"/>
<!-- small heraldic stars -->
<path d="M152 226 l4 9 10 1 -7 7 2 10 -9 -5 -9 5 2 -10 -7 -7 10 -1 z" fill="url(#gold)" fill-opacity=".92"/>
<path d="M248 226 l4 9 10 1 -7 7 2 10 -9 -5 -9 5 2 -10 -7 -7 10 -1 z" fill="url(#gold)" fill-opacity=".92"/>
</svg>"""


def radial_sprite(size, color, power=2.0, peak=255):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2
    d = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
    a = np.clip(1 - d, 0, 1) ** power * peak
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ---- tools: royal crest + orbiting logos -----------------------------------
TOOLS = [
    # outer orbit (clockwise, 1 rotation / loop)
    ("python", "Python"),
    ("linux", "Linux"),
    ("kalilinux", "Kali Linux"),
    ("wireshark", "Wireshark"),
    # middle orbit (counter-clockwise, 1 rotation / loop)
    ("burpsuite", "Burp Suite"),
    ("git", "Git"),
    ("docker", "Docker"),
    ("postgresql", "PostgreSQL"),
    # inner orbit (clockwise, 2 rotations / loop)
    ("nmap", "Nmap"),
    ("nuclei", "Nuclei"),
    ("github", "GitHub"),
    ("vscode", "VS Code"),
]


def make_badge(icon_path, diameter, ring_hex):
    """Circular dark badge with a fine gold/silver ring and the real logo inside."""
    S = diameter
    img = Image.new("RGBA", (S * 4, S * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    b = 4
    # outer glow ring
    d.ellipse((b, b, S * 4 - b, S * 4 - b), fill=(11, 10, 10, 235))
    d.ellipse((b, b, S * 4 - b, S * 4 - b), outline=hex_rgb(GOLD) + (235,), width=7)
    d.ellipse((b + 12, b + 12, S * 4 - 12 - b, S * 4 - 12 - b),
              outline=hex_rgb(ring_hex) + (190,), width=5)
    d.ellipse((b + 26, b + 26, S * 4 - 26 - b, S * 4 - 26 - b), fill=hex_rgb(SURFACE) + (255,))
    img = img.resize((S, S), Image.LANCZOS)
    logo = circular_icon(icon_path, int(S * 0.60), pad=0.02)
    img.alpha_composite(logo, ((S - logo.width) // 2, (S - logo.height) // 2))
    return img


def render_tools():
    W, H, T, FPS = 1200, 420, 8.0, 12
    N = int(T * FPS)
    icons = prepare_icons()
    cx, cy = W / 2, H / 2 + 2

    # background: dark radial + faint crimson/gold wash + vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.72)) ** 2)
    t_bg = np.clip(r, 0, 1)
    inner = np.array(hex_rgb("#1D1616"), np.float32)
    outer = np.array(hex_rgb(BG), np.float32)
    bg = inner[None, None, :] * (1 - t_bg[..., None] ** 1.2) + outer[None, None, :] * (t_bg[..., None] ** 1.2)
    # subtle crimson wash at bottom, gold at top
    bg += np.exp(-(((xx - cx) / 420) ** 2 + ((yy - H * 1.05) / 150) ** 2))[..., None] * np.array([90, 22, 30], np.float32) * 0.55
    bg += np.exp(-(((xx - cx) / 460) ** 2 + ((yy + 40) / 130) ** 2))[..., None] * np.array([201, 164, 92], np.float32) * 0.10
    bg = np.clip(bg, 0, 255).astype(np.uint8)
    bg_img = Image.fromarray(bg, "RGB")

    # orbit rings overlay (pre-rendered at 2x for crisp curves)
    orbits = [
        {"rx": 448, "ry": 162, "rot": 1, "phase": 0.15, "ring": (152, 43, 56, 110), "dash": None},
        {"rx": 338, "ry": 120, "rot": -1, "phase": 0.55, "ring": (196, 198, 202, 60), "dash": None},
        {"rx": 226, "ry": 80, "rot": 2, "phase": 0.90, "ring": (201, 164, 92, 95), "dash": None},
    ]
    rings2 = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rings2)
    for o in orbits:
        rx, ry = o["rx"] * 2, o["ry"] * 2
        rd.ellipse((cx * 2 - rx, cy * 2 - ry, cx * 2 + rx, cy * 2 + ry),
                   outline=o["ring"], width=4)
    rings = rings2.resize((W, H), Image.LANCZOS)

    # crest
    WORK.mkdir(exist_ok=True)
    crest_png = cairosvg.svg2png(bytestring=CREST_SVG.encode(), write_to=str(WORK / "crest.png"),
                                output_width=400, output_height=400)
    crest_full = Image.open(WORK / "crest.png").convert("RGBA")
    crest_img = crest_full.resize((196, 196), Image.LANCZOS)
    glow_gold = radial_sprite(520, (201, 164, 92))
    glow_crimson = radial_sprite(560, (152, 43, 56))

    # badges per tool
    ring_by_slug = {"python": SILVER, "linux": GOLD, "kalilinux": SILVER, "wireshark": SILVER,
                    "burpsuite": GOLD, "git": GOLD, "docker": SILVER, "postgresql": SILVER,
                    "nmap": GOLD, "nuclei": CRIMSON, "github": SILVER, "vscode": SILVER}
    badges = {}
    for slug, label in TOOLS:
        if slug not in icons:
            continue
        badges[slug] = {
            "front": make_badge(icons[slug], 62, ring_by_slug.get(slug, GOLD)),
            "back": make_badge(icons[slug], 48, ring_by_slug.get(slug, SILVER)),
        }

    # floating particles: pre-rendered glow dots
    rng = random.Random(1234)
    particles = []
    for _ in range(30):
        layer = rng.random()
        particles.append({
            "x0": rng.random(), "y0": rng.random(),
            "s": 4 + int(8 * layer), "speed": rng.choice([-2, -1, 1, 2]),
            "color": rng.choice([(201, 164, 92), (232, 201, 135), (196, 198, 202), (200, 70, 80)]),
            "alpha": 0.25 + 0.55 * layer, "freq": rng.randint(2, 5),
            "phase": rng.random() * 6.283, "sway": rng.uniform(6, 26),
            "sway_f": rng.randint(1, 3),
        })
    dot_cache = {}

    def dot(color, s):
        key = (color, s)
        if key not in dot_cache:
            dot_cache[key] = radial_sprite(s, color, power=1.8, peak=255)
        return dot_cache[key]

    frames = FRAMES / "tools"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    print(f"[tools] {N} frames {W}x{H} @ {FPS}fps")

    for i in range(N):
        t = i / N
        frame = bg_img.copy()
        # glow behind crest
        gp = 0.50 + 0.22 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2 - 1.0))
        g1 = glow_gold.resize((520, 520), Image.BILINEAR)
        a1 = g1.getchannel("A").point(lambda v, k=gp: int(v * k * 0.75))
        g1.putalpha(a1)
        frame.paste(g1, (int(cx - 260), int(cy - 260)), g1)
        g2 = glow_crimson.resize((600, 600), Image.BILINEAR)
        a2 = g2.getchannel("A").point(lambda v, k=gp: int(v * k * 0.65))
        g2.putalpha(a2)
        frame.paste(g2, (int(cx - 300), int(cy - 300 + 20)), g2)

        frame = Image.alpha_composite(frame.convert("RGBA"), rings)
        frame = frame.convert("RGB")

        # particles (behind logos)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for p in particles:
            x = (p["x0"] * W + t * p["speed"] * W + p["sway"] * math.sin(2 * math.pi * p["sway_f"] * t + p["phase"])) % W
            y = ((p["y0"] + t * p["speed"]) % 1.0) * H
            tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * p["freq"] * t + p["phase"]))
            sp = dot(p["color"], p["s"])
            al = sp.getchannel("A").point(lambda v, k=p["alpha"] * tw: int(v * k))
            sp = sp.copy()
            sp.putalpha(al)
            ov.alpha_composite(sp, (int(x - p["s"] / 2), int(y - p["s"] / 2))) if 0 <= x < W and 0 <= y < H else None
        frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

        # collect logos with positions, depth, trails
        items = []
        for oi, o in enumerate(orbits):
            base_ang = o["phase"] * 2 * math.pi
            for k in range(4):
                idx = oi * 4 + k
                if idx >= len(TOOLS):
                    continue
                slug = TOOLS[idx][0]
                if slug not in badges:
                    continue
                ang = base_ang + k * (math.pi / 2) + 2 * math.pi * o["rot"] * t
                x = cx + o["rx"] * math.cos(ang)
                y = cy + o["ry"] * math.sin(ang)
                depth = 0.5 + 0.5 * math.sin(ang)          # 0 = far, 1 = near
                items.append({"slug": slug, "x": x, "y": y, "depth": depth, "ang": ang,
                              "orbit": o, "trail": oi})
        # trails + logos drawn back-to-front
        items.sort(key=lambda it: it["depth"])
        trail_ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
        td = ImageDraw.Draw(trail_ov)
        for it in items:
            o = it["orbit"]
            dirn = 1 if o["rot"] > 0 else -1
            segs = 16
            for j in range(segs):
                f0 = j / segs
                f1 = (j + 1) / segs
                a0 = it["ang"] - dirn * f0 * 0.95
                a1 = it["ang"] - dirn * f1 * 0.95
                x0 = (cx + o["rx"] * math.cos(a0)) * 2
                y0 = (cy + o["ry"] * math.sin(a0)) * 2
                x1 = (cx + o["rx"] * math.cos(a1)) * 2
                y1 = (cy + o["ry"] * math.sin(a1)) * 2
                fade = (1 - f0) ** 1.8
                alpha = int(150 * fade * (0.45 + 0.55 * it["depth"]))
                if it["trail"] == 2:
                    col = (201, 164, 92, alpha)      # inner: gold trail
                elif it["trail"] == 1:
                    col = (196, 198, 202, int(alpha * 0.75))  # middle: silver trail
                else:
                    col = (152, 43, 56, alpha)       # outer: crimson trail
                wdt = max(2, int((6 - 3 * f0) * (0.6 + 0.4 * it["depth"])) * 2)
                td.line([(x0, y0), (x1, y1)], fill=col, width=wdt)
        trail_img = trail_ov.resize((W, H), Image.LANCZOS)
        frame = Image.alpha_composite(frame.convert("RGBA"), trail_img).convert("RGB")
        for it in items:
            badge = badges[it["slug"]]["front" if it["depth"] >= 0.5 else "back"]
            b = badge
            if it["depth"] < 0.5:
                a = 0.62 + 0.25 * it["depth"]
                b = badge.copy()
                b.putalpha(b.getchannel("A").point(lambda v, k=a: int(v * k)))
            frame.paste(b, (int(it["x"] - b.width / 2), int(it["y"] - b.height / 2)), b)

        # crest on top (logos glide behind the medallion)
        frame = frame.convert("RGBA")
        frame.alpha_composite(crest_img, (int(cx - 98), int(cy - 98)))
        frame.convert("RGB").save(frames / f"f_{i + 1:04d}.png")

    out = ASSETS / "tools" / "armoury.gif"
    encode_gif(frames, FPS, out, colors=96, dither="none", lossy=100)
    shutil.copyfile(frames / "f_0001.png", ASSETS / "tools" / "poster.png")
    shutil.rmtree(frames, ignore_errors=True)


# ---- technology stack marquee ----------------------------------------------
STACK = [
    ("python", "Python"), ("c", "C"), ("gnubash", "Bash"), ("linux", "Linux"),
    ("kalilinux", "Kali Linux"), ("wireshark", "Wireshark"), ("burpsuite", "Burp Suite"),
    ("metasploit", "Metasploit"), ("nmap", "Nmap"), ("nuclei", "Nuclei"),
    ("sqlite", "SQLite"), ("postgresql", "PostgreSQL"), ("fastapi", "FastAPI"),
    ("langgraph", "LangGraph"), ("pytorch", "PyTorch"), ("docker", "Docker"),
    ("git", "Git"), ("github", "GitHub"), ("vscode", "VS Code"),
]


def render_stack():
    W, H, T, FPS = 1200, 78, 14.0, 10
    N = int(T * FPS)
    icons = prepare_icons()
    SS = 2  # supersample
    chip_h, icon_s, gap, pad_l, pad_r, mid = 48, 24, 12, 18, 22, 11
    fnt = ImageFont.truetype(str(F_MONO_M), 15 * SS)

    # pre-render each chip at 2x
    chips = []
    for slug, label in STACK:
        tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        tw = tmp.textlength(label, font=fnt) / SS
        w = int(math.ceil(pad_l + icon_s + mid + tw + pad_r))
        cw, chh = w * SS, chip_h * SS
        chip = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
        d = ImageDraw.Draw(chip)
        d.rounded_rectangle((1, 1, cw - 2, chh - 2), radius=chh // 2 - 1,
                            fill=hex_rgb(SURFACE) + (255,), outline=hex_rgb("#4A3A34") + (255,), width=2)
        # subtle top highlight line + crimson accent dot
        d.arc((4, 4, cw - 5, chh - 5), 200, 340, fill=hex_rgb(GOLD) + (70,), width=2)
        d.ellipse((pad_l * SS - 7 * SS, chh // 2 - 3 * SS, pad_l * SS - 1 * SS, chh // 2 + 3 * SS),
                  fill=hex_rgb(CRIMSON) + (255,))
        icon_tile = circular_icon(icons[slug], int(icon_s * SS), pad=0.06) if slug in icons else None
        if icon_tile:
            chip.alpha_composite(icon_tile, (int((pad_l + 4) * SS), (chh - int(icon_s * SS)) // 2))
        d.text(((pad_l + icon_s + mid + 2) * SS, chh // 2 + 1), label, font=fnt,
               fill=hex_rgb(PRIMARY) + (255,), anchor="lm")
        chips.append((w, chip))
    row_w = sum(w for w, _ in chips) + gap * len(chips)
    print(f"[stack] row width {row_w}px, {N} frames {W}x{H} @ {FPS}fps")

    # assemble the strip wider than needed (two copies) at 2x
    total = row_w * 2
    strip = Image.new("RGBA", (total * SS, H * SS), (0, 0, 0, 0))
    for copy in range(2):
        x = copy * row_w
        for w, chip in chips:
            strip.alpha_composite(chip, (int((x + pad_l * 0 ) * SS), (H * SS - chip.height) // 2))
            x += w + gap
    strip2 = strip.resize((total, H), Image.LANCZOS)

    # edge fade mask (blend to page background on both sides)
    xx = np.arange(W, dtype=np.float32)
    fade_w = 90.0
    mask = np.clip(xx / fade_w, 0, 1) ** 1.2 * np.clip((W - 1 - xx) / fade_w, 0, 1) ** 1.2
    mask = mask[None, :, None]

    frames = FRAMES / "stack"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    bg_arr = np.array(hex_rgb(BG), np.float32)
    for i in range(N):
        t = i / N
        offset = (t * row_w) % row_w
        strip_c = strip2.crop((int(round(offset)), 0, int(round(offset)) + W, H))
        arr = np.asarray(strip_c.convert("RGB"), np.float32)
        arr = arr * mask + bg_arr[None, None, :] * (1 - mask)
        Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(frames / f"f_{i + 1:04d}.png")
    out = ASSETS / "stack" / "technology-strip.gif"
    encode_gif(frames, FPS, out, colors=80, dither="none", lossy=80)
    shutil.copyfile(frames / "f_0001.png", ASSETS / "stack" / "poster.png")
    shutil.rmtree(frames, ignore_errors=True)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("tools", "all"):
        render_tools()
    if which in ("stack", "all"):
        render_stack()


if __name__ == "__main__":
    main()
