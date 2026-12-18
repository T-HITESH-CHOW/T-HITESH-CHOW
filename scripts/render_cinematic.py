#!/usr/bin/env python3
"""Render THE LAST CROWN cinematic profile assets.

Turns the generated key-art stills into seamless video-first loops:
  * 2.5D camera drift / slow zoom (camera move)
  * drifting fog and cloud layers (tileable noise, periodic)
  * additive light: sun, lanterns, crown, watchtower scanning beam
  * falling crimson leaves + rising embers (periodic, seamless)
  * Cinzel / JetBrains Mono text overlays
  * project cards = animated artwork band + dark text panel

Outputs MP4 source, optimized GIF, and PNG poster for each scene.
Usage: work/.venv/bin/python scripts/render_cinematic.py [hero|reconx|honeytrace|footer|all]
"""
from __future__ import annotations

import math
import os
import pathlib
import random
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "tools" / "fonts"
RAW = ROOT / "assets" / "keyart"          # generated key-art plates
WORK = ROOT / "work"
ASSETS = ROOT / "assets"
FRAMES = ROOT / "work" / "frames"

# ---- THE LAST CROWN palette ------------------------------------------------
BG = "#0B0A0A"
SURFACE = "#151313"
STONE = "#211C1B"
CRIMSON = "#982B38"
DEEP_CRIMSON = "#5D1723"
GOLD = "#C9A45C"
GOLD_LIGHT = "#E8C987"
GOLD_DARK = "#8C6A33"
SILVER = "#C4C6CA"
MUTED = "#A8A09A"
PRIMARY = "#F2EDE7"

F_CINZEL_B = FONTS / "Cinzel-Bold.ttf"
F_CINZEL_SB = FONTS / "Cinzel-SemiBold.ttf"
F_MONO_M = FONTS / "JetBrainsMono-Medium.ttf"
F_MONO_B = FONTS / "JetBrainsMono-Bold.ttf"
F_INTER_R = FONTS / "Inter-Regular.ttf"
F_INTER_M = FONTS / "Inter-Medium.ttf"


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(path, size):
    return ImageFont.truetype(str(path), size)


# ---- tileable periodic noise ----------------------------------------------
def fbm_tile(w, h, seed, fx=4, fy=2, octaves=4, persistence=0.55):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / w * 2 * np.pi
    v = yy / h * 2 * np.pi
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for _ in range(octaves):
        layer = np.zeros((h, w), np.float32)
        for _ in range(5):
            kx = int(rng.integers(1, fx + 1)) * int(rng.choice([-1, 1]))
            ky = int(rng.integers(0, fy + 1)) if fy > 0 else 0
            layer += np.sin(kx * u + ky * v + rng.random() * 2 * np.pi)
        out += amp * layer
        tot += amp
        amp *= persistence
        fx *= 2
        fy *= 2
    out /= tot
    out = (out - out.min()) / (out.max() - out.min() + 1e-6)
    return out


# ---- camera ----------------------------------------------------------------
class Camera:
    """Slow periodic drift + breathing zoom over a large cover-scaled plate."""

    def __init__(self, path, out_w, out_h, over=1.12):
        im = Image.open(path).convert("RGB")
        self.out_w, self.out_h, self.over = out_w, out_h, over
        s = max(out_w * over / im.width, out_h * over / im.height)
        self.big = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        self.bw, self.bh = self.big.size

    def box(self, t, z_base=1.02, z_amp=0.035, dx=14, dy=7, fx=0.5, fy=0.5, phase=0.0):
        """Locked-plate framing around (fx, fy).

        The plate stays fixed so GIF inter-frame compression stays efficient; depth and
        movement come from the parallax atmosphere, light and particles above it.
        """
        ww = self.out_w * self.over / z_base
        wh = self.out_h * self.over / z_base
        cxb = fx * self.bw
        cyb = fy * self.bh
        x0 = min(max(cxb - ww / 2, 0), self.bw - ww)
        y0 = min(max(cyb - wh / 2, 0), self.bh - wh)
        return (x0, y0, x0 + ww, y0 + wh)

    def crop(self, box):
        x0, y0, x1, y1 = box
        return self.big.crop((int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))).resize(
            (self.out_w, self.out_h), Image.BILINEAR)

    def map(self, box, nx, ny):
        x0, y0, x1, y1 = box
        return ((nx * self.bw - x0) * self.out_w / (x1 - x0),
                (ny * self.bh - y0) * self.out_h / (y1 - y0))


# ---- light / atmosphere ----------------------------------------------------
def add_glow(arr, cx, cy, radius, color, strength):
    h, w = arr.shape[:2]
    if radius <= 0:
        return
    x0, x1 = max(0, int(cx - 3 * radius)), min(w, int(cx + 3 * radius) + 1)
    y0, y1 = max(0, int(cy - 3 * radius)), min(h, int(cy + 3 * radius) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (radius * radius)
    g = np.exp(-d2 * 1.4) * strength
    c = np.array(color, np.float32)
    arr[y0:y1, x0:x1] += c * g[..., None]


def add_beam(arr, cx, cy, angle_deg, half_deg, length, color, strength, downward=True):
    """Soft volumetric cone from (cx, cy) pointing along angle_deg (90 = down)."""
    h, w = arr.shape[:2]
    reach = int(length)
    x0, x1 = max(0, int(cx - reach)), min(w, int(cx + reach) + 1)
    y0, y1 = max(0, int(cy - reach)), min(h, int(cy + reach) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    ang = np.degrees(np.arctan2(dy, dx))
    diff = (ang - angle_deg + 180) % 360 - 180
    dist = np.sqrt(dx * dx + dy * dy)
    g = np.exp(-0.5 * (diff / half_deg) ** 2)
    g *= 1.0 / (1.0 + dist / (length * 0.30))
    g *= np.clip(dist / 14.0, 0, 1)
    if downward:
        g *= np.clip(dy / 26.0, 0, 1)
    else:
        g *= np.clip(-dy / 26.0, 0, 1)
    c = np.array(color, np.float32)
    arr[y0:y1, x0:x1] += c * (g * strength)[..., None]


def add_fog(arr, tex, t, wraps, color, strength, band_center, band_width, gain=1.8):
    h, w = arr.shape[:2]
    shift = int(((t * wraps) % 1.0) * w)
    ts = np.roll(tex, shift, axis=1)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    mask = np.exp(-((yy - band_center) / band_width) ** 2)
    a = np.clip(ts * gain, 0, 1) ** 1.5 * mask * strength
    c = np.array(color, np.float32)
    # screen-style blend: arr + a * c * (1 - arr/255)
    arr += a[..., None] * c * (1.0 - arr / 255.0)


def add_texture_light(arr, tex, t, wraps, color, strength, band_center, band_width):
    add_fog(arr, tex, t, wraps, color, strength, band_center, band_width, gain=1.6)


# ---- falling leaves / embers ----------------------------------------------
LEAF_COLORS = ["#982B38", "#B23A45", "#7E1F2B", "#C9584E", "#D98E4A", "#C9A45C", "#6E1621"]


def make_leaf_sprite(color, seed, alpha=235):
    """Pre-render one maple-like leaf at 128 px for fast per-frame rotation."""
    rng = random.Random(seed)
    S = 128
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(0.0, -1.0), (0.20, -0.40), (0.80, -0.58), (0.44, 0.02), (0.88, 0.56),
           (0.26, 0.36), (0.08, 0.94), (-0.08, 0.94), (-0.26, 0.36), (-0.88, 0.56),
           (-0.44, 0.02), (-0.80, -0.58), (-0.20, -0.40)]
    jitter = [(px * (1 + rng.uniform(-0.08, 0.08)), py * (1 + rng.uniform(-0.06, 0.06))) for px, py in pts]
    R = S * 0.44
    poly = [(S / 2 + px * R, S / 2 + py * R) for px, py in jitter]
    rgb = hex_rgb(color)
    bright = tuple(min(255, int(v * 1.25 + 10)) for v in rgb)
    dark = tuple(max(0, int(v * 0.62)) for v in rgb)
    d.polygon(poly, fill=bright + (alpha,))
    # inner shading and vein
    d.line([(S / 2, S / 2 - R * 0.85), (S / 2, S / 2 + R * 0.9)], fill=dark + (200,), width=3)
    d.line([(S / 2, S / 2), (S / 2 + R * 0.45, S / 2 - R * 0.3)], fill=dark + (150,), width=2)
    d.line([(S / 2, S / 2), (S / 2 - R * 0.45, S / 2 - R * 0.3)], fill=dark + (150,), width=2)
    return img


class Leaves:
    def __init__(self, w, h, count, seed, size=(5, 19), wind_wraps=-1, fall_wraps=(1, 2), alpha=235):
        rng = random.Random(seed)
        self.w, self.h = w, h
        self.items = []
        colors = LEAF_COLORS[:]
        sprites = {}
        for c in colors:
            sprites[c] = make_leaf_sprite(c, rng.randint(0, 9999), alpha=alpha)
        for i in range(count):
            layer = rng.random()                      # 0 = far, 1 = near
            s = size[0] + (size[1] - size[0]) * (layer ** 1.4)
            color = rng.choice(colors)
            wrap = fall_wraps[0] if layer < 0.5 else fall_wraps[1]
            if fall_wraps[0] == fall_wraps[1]:
                wrap = fall_wraps[0]
            self.items.append({
                "x0": rng.random(), "y0": rng.random(), "s": s, "sprite": sprites[color],
                "fall": wrap * rng.choice([-1, 1]) if abs(wrap) > 1 else -abs(wrap),
                "wind": wind_wraps * (0.55 + 0.75 * layer),
                "sway": rng.uniform(8, 34) * (0.5 + layer),
                "sway_f": rng.randint(1, 3),
                "phase": rng.random() * 2 * math.pi,
                "rot0": rng.uniform(0, 360), "rot_f": rng.choice([-2, -1, 1, 2]),
                "flut_f": rng.randint(1, 3), "flut_p": rng.random() * 2 * math.pi,
                "alpha": 0.55 + 0.45 * layer,
            })

    def draw(self, frame, t):
        """Paste leaves on a PIL RGB frame. All motion is periodic in t."""
        w, h = self.w, self.h
        span_x, span_y = w + 160, h + 120
        for it in self.items:
            # periodic position: wraps move an integer number of spans per loop
            x = (it["x0"] * span_x + t * it["wind"] * span_x + it["sway"] * math.sin(2 * math.pi * it["sway_f"] * t + it["phase"])) % span_x - 80
            y = (it["y0"] * span_y + t * it["fall"] * span_y) % span_y - 60
            angle = it["rot0"] + 360 * it["rot_f"] * t
            sx = 0.30 + 0.70 * abs(math.cos(2 * math.pi * it["flut_f"] * t + it["flut_p"]))
            box = max(2, int(2 * it["s"]))
            spr = it["sprite"].rotate(angle, resample=Image.BICUBIC, expand=False)
            sw = max(1, int(box * sx))
            spr = spr.resize((sw, box), Image.BILINEAR)
            if it["alpha"] < 0.999:
                a = spr.getchannel("A").point(lambda v, k=it["alpha"]: int(v * k))
                spr.putalpha(a)
            frame.paste(spr, (int(x - sw / 2), int(y - box / 2)), spr)


class Embers:
    def __init__(self, w, h, count, seed, colors=((255, 150, 90), (255, 92, 70), (201, 164, 92)),
                 size=(1.0, 2.8), rise=(1, 2)):
        rng = random.Random(seed)
        self.w, self.h, self.items = w, h, []
        for _ in range(count):
            layer = rng.random()
            self.items.append({
                "x0": rng.random(), "y0": rng.random(),
                "s": size[0] + (size[1] - size[0]) * layer,
                "rise": -rng.choice(rise),
                "wind": rng.uniform(-0.35, 0.35),
                "sway": rng.uniform(6, 22),
                "sway_f": rng.randint(1, 3),
                "phase": rng.random() * 6.283,
                "flick_f": rng.randint(2, 5),
                "flick_p": rng.random() * 6.283,
                "color": rng.choice(colors),
                "alpha": 0.45 + 0.55 * layer,
            })

    def draw(self, frame, t):
        w, h = self.w, self.h
        span_x, span_y = w + 60, h + 80
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for it in self.items:
            x = (it["x0"] * span_x + t * it["wind"] * span_x + it["sway"] * math.sin(2 * math.pi * it["sway_f"] * t + it["phase"])) % span_x - 30
            y = (it["y0"] * span_y + t * it["rise"] * span_y) % span_y - 40
            fl = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(2 * math.pi * it["flick_f"] * t + it["flick_p"]))
            a = int(255 * it["alpha"] * fl)
            r = it["s"]
            c = it["color"]
            d.ellipse((x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6), fill=c + (int(a * 0.16),))
            d.ellipse((x - r, y - r, x + r, y + r), fill=c + (a,))
        frame.paste(ov, (0, 0), ov)


# ---- text helpers ----------------------------------------------------------
def tracked_text(draw, x, y, text, fnt, fill, tracking=0.0, anchor="ls"):
    """Draw text with letter tracking on a baseline; anchor l/m/r + s."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * max(len(text) - 1, 0)
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, cw in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill, anchor="ls")
        x += cw + tracking
    return total


def tracked_width(draw, text, fnt, tracking=0.0):
    return sum(draw.textlength(ch, font=fnt) for ch in text) + tracking * max(len(text) - 1, 0)


def gradient_title(size, xy, text, fnt, top=GOLD_LIGHT, mid=GOLD, bottom=GOLD_DARK,
                   shadow=True, glow=0.55, anchor="ls", tracking=0.0):
    """Gold-gradient title with soft glow and drop shadow, returned as RGBA layer."""
    W, H = size
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    tracked_text(md, xy[0], xy[1], text, fnt, 255, tracking=tracking, anchor=anchor)
    bbox = mask.getbbox()
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if not bbox:
        return layer
    x0, y0, x1, y1 = bbox
    # shadow
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste((0, 0, 0, 190), (0, 0), mask)
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        layer = Image.alpha_composite(layer, ImageChops_offset(sh, 0, 3))
    # warm glow
    if glow > 0:
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gl.paste((201, 164, 92, int(255 * glow * 0.5)), (0, 0), mask)
        gl = gl.filter(ImageFilter.GaussianBlur(9))
        layer = Image.alpha_composite(layer, gl)
    # gradient fill
    ctop, cmid, cbot = np.array(hex_rgb(top), float), np.array(hex_rgb(mid), float), np.array(hex_rgb(bottom), float)
    ys = np.clip((np.arange(y0, y1) - y0) / max(1, (y1 - y0 - 1)), 0, 1)
    grad = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    for i, v in enumerate(ys):
        col = (ctop + (cmid - ctop) * (v / 0.5)) if v < 0.5 else (cmid + (cbot - cmid) * ((v - 0.5) / 0.5))
        grad[i, :, :3] = col
        grad[i, :, 3] = 255
    grad_img = Image.fromarray(grad.astype(np.uint8), "RGBA")
    sub_mask = mask.crop(bbox)
    fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fill.paste(grad_img, (x0, y0), sub_mask)
    layer = Image.alpha_composite(layer, fill)
    return layer


def ImageChops_offset(img, dx, dy):
    out = Image.new(img.mode, img.size, (0, 0, 0, 0))
    out.paste(img, (dx, dy))
    return out


# ---- encoding --------------------------------------------------------------
def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def gifsicle_bin():
    for cand in (os.environ.get("GIFSICLE"), "/tmp/gifsicle_pkg/usr/bin/gifsicle", shutil.which("gifsicle")):
        if cand and pathlib.Path(cand).exists():
            return cand
    return None


def encode(frames_dir, fps, gif_path, mp4_path=None, poster_path=None, colors=160,
           width=None, dither="bayer:bayer_scale=3", crf=19, lossy=0):
    pattern = str(frames_dir / "f_%04d.png")
    if gif_path is not None:
        gif_path.parent.mkdir(parents=True, exist_ok=True)
    if poster_path is not None:
        poster_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(frames_dir / "f_0001.png", poster_path)
    if mp4_path is not None:
        run(["ffmpeg", "-y", "-framerate", str(fps), "-i", pattern,
             "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4_path)])
    vf = f"split[a][b];[a]palettegen=max_colors={colors}:stats_mode=diff:reserve_transparent=0[p];"
    vf += f"[b][p]paletteuse=dither={dither}:diff_mode=rectangle"
    if width:
        vf = f"scale={width}:-2:flags=lanczos," + vf
    gif_kb = 0.0
    if gif_path is not None:
        raw = gif_path.with_suffix(".raw.gif")
        run(["ffmpeg", "-y", "-framerate", str(fps), "-i", pattern, "-vf", vf,
             "-loop", "0", str(raw)])
        gs = gifsicle_bin()
        if gs and lossy:
            run([gs, "-O3", f"--lossy={lossy}", "-o", str(gif_path), str(raw)])
            raw.unlink(missing_ok=True)
        else:
            raw.replace(gif_path)
        gif_kb = gif_path.stat().st_size / 1024
    mp4_kb = mp4_path.stat().st_size / 1024 if mp4_path and mp4_path.exists() else 0
    parts = []
    if gif_path is not None:
        parts.append(f"{gif_path.relative_to(ROOT)} {gif_kb:.0f} KB")
    if mp4_kb:
        parts.append(f"{mp4_path.relative_to(ROOT)} {mp4_kb:.0f} KB")
    print("  -> " + " | ".join(parts))


# ---- scene renderers -------------------------------------------------------
def render_hero():
    name = "hero"
    W, H, T, FPS = 1280, 500, 6.0, 10
    N = int(T * FPS)
    cam = Camera(RAW / "hero.jpg", W, H, over=1.14)
    cloud_tex = fbm_tile(W, H, 11, fx=3, fy=2, octaves=4)
    fog_tex = fbm_tile(W, H, 23, fx=5, fy=2, octaves=4)
    leaves = Leaves(W, H, 28, seed=7, size=(5, 20), wind_wraps=-1, fall_wraps=(1, 2))
    # text layer
    text = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text = Image.alpha_composite(text, gradient_title((W, H), (70, 300), "THE LAST CROWN",
                                                      font(F_CINZEL_B, 64), tracking=3.0, glow=0.7))
    td = ImageDraw.Draw(text)
    # thin gold rule under title
    tw = tracked_width(td, "THE LAST CROWN", font(F_CINZEL_B, 64), 3.0)
    td.line([(72, 324), (72 + tw, 324)], fill=hex_rgb(GOLD) + (190,), width=1)
    td.rectangle((72, 322, 72 + 46, 325), fill=hex_rgb(CRIMSON) + (255,))
    td.text((72, 366), "HITESH TALAPANANI", font=font(F_CINZEL_SB, 27), fill=hex_rgb(PRIMARY) + (255,), anchor="ls")
    tracked_text(td, 72, 402, "CYBERSECURITY  |  AI SECURITY  |  OPEN SOURCE", font(F_MONO_B, 14.5),
                 hex_rgb(GOLD) + (255,), tracking=2.0)
    tracked_text(td, 72, 430, "BUILDING. BREAKING. DEFENDING.", font(F_MONO_M, 14.5),
                 hex_rgb(MUTED) + (255,), tracking=2.6)
    # left + bottom darkening scrim for readability
    scrim = np.zeros((H, W, 4), np.uint8)
    xs = np.linspace(0, 1, W, dtype=np.float32)
    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    left = np.clip((0.58 - xs) / 0.58, 0, 1) ** 1.5 * 0.62
    bottom = np.clip((ys - 0.62) / 0.38, 0, 1) ** 1.4 * 0.55
    a = np.clip(left[None, :] + bottom, 0, 0.86) * 255
    scrim[..., 0], scrim[..., 1], scrim[..., 2] = 11, 10, 10
    scrim[..., 3] = a.astype(np.uint8)
    text = Image.alpha_composite(Image.fromarray(scrim, "RGBA"), text)

    frames = FRAMES / name
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    print(f"[hero] {N} frames {W}x{H} @ {FPS}fps")
    for i in range(N):
        t = i / N
        box = cam.box(t, z_base=1.02, z_amp=0.035, dx=16, dy=6, fx=0.5, fy=0.5)
        frame = cam.crop(box)
        arr = np.asarray(frame, np.float32)
        # clouds drifting over the upper sky
        add_texture_light(arr, cloud_tex, t, wraps=1, color=(232, 214, 190), strength=0.11,
                          band_center=0.16, band_width=0.26)
        # valley fog
        add_fog(arr, fog_tex, t, wraps=1, color=(196, 198, 202), strength=0.16,
                band_center=0.60, band_width=0.14)
        add_fog(arr, fog_tex, t * 1.0 + 0.37, wraps=-1, color=(201, 164, 92), strength=0.07,
                band_center=0.52, band_width=0.10)
        # warm breathing sunset + god-ray pulse
        sx, sy = cam.map(box, 0.185, 0.235)
        pulse = 0.80 + 0.20 * math.sin(2 * math.pi * t * 2)
        add_glow(arr, sx, sy, 120, (201, 164, 92), 0.34 * pulse)
        add_glow(arr, sx, sy, 42, (255, 226, 170), 0.45 * pulse)
        # gentle fireflies of gold in the mist
        add_glow(arr, *cam.map(box, 0.30, 0.70), 70, (201, 164, 92), 0.10 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 3)))
        np.clip(arr, 0, 255, out=arr)
        frame = Image.fromarray(arr.astype(np.uint8), "RGB")
        leaves.draw(frame, t)
        frame = Image.alpha_composite(frame.convert("RGBA"), text).convert("RGB")
        frame.save(frames / f"f_{i + 1:04d}.png")
    out_dir = ASSETS / "hero"
    encode(frames, FPS, out_dir / "hero-loop.gif", out_dir / "source.mp4", out_dir / "poster.png",
           colors=96, width=1024, dither="none", lossy=80)
    if os.environ.get("KEEP_FRAMES") != "1":
        shutil.rmtree(frames, ignore_errors=True)


def star_points(cx, cy, r):
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def render_project_card(art_frames, out_dir, name, title, tagline, desc_lines, tech_line, stars,
                        W=590, H=366, BAND=226):
    """Compose animated artwork band + dark card panel into the final card GIF frames."""
    card_frames = FRAMES / f"{name}_card"
    shutil.rmtree(card_frames, ignore_errors=True)
    card_frames.mkdir(parents=True)
    # ---- static lower panel ----
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    pd.rounded_rectangle((0, 0, W - 1, H - 1), radius=16, fill=hex_rgb(SURFACE) + (255,))
    for y in range(BAND, H):
        v = (y - BAND) / max(1, H - BAND)
        col = tuple(int(hex_rgb(SURFACE)[k] * (1 - 0.18 * v) + hex_rgb(BG)[k] * (0.18 * v)) for k in range(3))
        pd.line([(1, y), (W - 2, y)], fill=col + (255,))
    # gold/crimson divider under artwork
    pd.line([(0, BAND), (W, BAND)], fill=hex_rgb(GOLD) + (120,), width=1)
    pd.rectangle((0, BAND - 1, 104, BAND + 1), fill=hex_rgb(CRIMSON) + (255,))
    pd.rectangle((0, BAND - 1, 34, BAND + 1), fill=hex_rgb(GOLD) + (255,))
    # title + medieval tagline
    pd.text((28, BAND + 37), title, font=font(F_CINZEL_B, 30), fill=hex_rgb(PRIMARY) + (255,), anchor="ls")
    tracked_text(pd, W - 28, BAND + 35, tagline, font(F_MONO_B, 11.5), hex_rgb(GOLD) + (255,),
                 tracking=2.2, anchor="rs")
    for j, ln in enumerate(desc_lines):
        pd.text((28, BAND + 64 + j * 20), ln, font=font(F_INTER_R, 14.5), fill=hex_rgb(MUTED) + (255,), anchor="ls")
    tracked_text(pd, 28, H - 39, tech_line, font(F_MONO_M, 9.6), hex_rgb(SILVER) + (205,), tracking=0.3)
    tracked_text(pd, 28, H - 16, "VIEW REPOSITORY \u2192", font(F_MONO_B, 11.5), hex_rgb(GOLD) + (255,), tracking=1.6)
    pd.polygon(star_points(W - 52, H - 20, 6.2), fill=hex_rgb(GOLD) + (255,))
    tracked_text(pd, W - 28, H - 16, str(stars), font(F_MONO_M, 11.5), hex_rgb(MUTED) + (235,),
                 tracking=0.6, anchor="rs")
    # keep the panel only below the artwork band; the artwork supplies the top of the card
    pa = np.array(panel)
    pa[:BAND, :, 3] = 0
    panel = Image.fromarray(pa, "RGBA")
    # outline drawn over the whole card: fine outer rim + gold hairline
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    bd.rounded_rectangle((0, 0, W - 1, H - 1), radius=16, outline=hex_rgb("#6E625D") + (255,), width=1)
    bd.rounded_rectangle((1, 1, W - 2, H - 2), radius=15, outline=hex_rgb(GOLD) + (85,), width=1)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), radius=16, fill=255)

    # ---- walk artwork frames and composite the card ----
    art_files = sorted(art_frames.glob("f_*.png"))
    for idx, f in enumerate(art_files):
        art = Image.open(f).convert("RGBA").resize((W, BAND), Image.LANCZOS)
        card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        card.paste(art, (0, 0))
        card = Image.alpha_composite(card, panel)
        card = Image.alpha_composite(card, border)
        out = Image.new("RGB", (W, H), hex_rgb(BG))
        out.paste(card.convert("RGB"), (0, 0), mask)
        out.save(card_frames / f"f_{idx + 1:04d}.png")
    return card_frames


def render_reconx():
    name = "reconx"
    W, H, T, FPS = 1280, 492, 7.0, 12
    N = int(T * FPS)
    cam = Camera(RAW / "reconx.jpg", W, H, over=1.14)
    cloud_tex = fbm_tile(W, H, 31, fx=3, fy=2, octaves=4)
    fog_tex = fbm_tile(W, H, 43, fx=5, fy=2, octaves=4)
    fog2_tex = fbm_tile(W, H, 59, fx=4, fy=1, octaves=3)
    embers = Embers(W, H, 26, seed=71, rise=(1, 2))
    leaves = Leaves(W, H, 7, seed=17, size=(4, 13), wind_wraps=-1, fall_wraps=(1, 1), alpha=200)
    frames = FRAMES / name
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    print(f"[reconx] {N} frames {W}x{H} @ {FPS}fps")
    for i in range(N):
        t = i / N
        box = cam.box(t, z_base=1.02, z_amp=0.03, dx=12, dy=5, fx=0.5, fy=0.40)
        frame = cam.crop(box)
        arr = np.asarray(frame, np.float32)
        tx, ty = cam.map(box, 0.518, 0.262)     # watchtower lantern room
        # sweeping crimson scanning beam
        sweep = 90 + 30 * math.sin(2 * math.pi * t)
        add_beam(arr, tx, ty, sweep, 6.5, 560, (196, 56, 70), 0.85)
        add_beam(arr, tx, ty, sweep, 2.2, 520, (255, 132, 110), 0.55)
        # lantern pulse + crimson ring shimmer
        pulse = 0.78 + 0.22 * math.sin(2 * math.pi * t * 3)
        add_glow(arr, tx, ty, 34, (255, 110, 96), 0.70 * pulse)
        add_glow(arr, tx, ty, 90, (152, 43, 56), 0.42 * pulse)
        add_glow(arr, *cam.map(box, 0.50, 0.74), 130, (152, 43, 56), 0.12 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2)))
        # high clouds + valley fog
        add_texture_light(arr, cloud_tex, t, wraps=1, color=(190, 120, 110), strength=0.10,
                          band_center=0.12, band_width=0.24)
        add_fog(arr, fog_tex, t, wraps=1, color=(186, 150, 148), strength=0.20, band_center=0.66, band_width=0.14)
        add_fog(arr, fog2_tex, t + 0.4, wraps=-1, color=(201, 164, 92), strength=0.09, band_center=0.58, band_width=0.12)
        np.clip(arr, 0, 255, out=arr)
        frame = Image.fromarray(arr.astype(np.uint8), "RGB")
        leaves.draw(frame, t)
        embers.draw(frame, t)
        frame.save(frames / f"f_{i + 1:04d}.png")
    out_dir = ASSETS / "projects" / "reconx"
    out_dir.mkdir(parents=True, exist_ok=True)
    encode(frames, FPS, None, out_dir / "source.mp4")
    # card GIF
    card = render_project_card(frames, out_dir, name, "RECONX", "THE WATCHTOWER",
                               ["Scope-checked reconnaissance and web security",
                                "assessment framework with an attack-surface graph."],
                               "PYTHON \u00b7 FASTAPI \u00b7 SQLITE \u00b7 NUCLEI \u00b7 LANGGRAPH", 1)
    encode(card, FPS, out_dir / "reconx.gif", None, out_dir / "poster.png", colors=128,
           dither="none", lossy=80)
    shutil.rmtree(frames, ignore_errors=True)
    shutil.rmtree(card, ignore_errors=True)


def render_honeytrace():
    name = "honeytrace"
    W, H, T, FPS = 1280, 492, 7.0, 12
    N = int(T * FPS)
    cam = Camera(RAW / "honeytrace.jpg", W, H, over=1.14)
    cloud_tex = fbm_tile(W, H, 61, fx=3, fy=2, octaves=4)
    fog_tex = fbm_tile(W, H, 73, fx=5, fy=2, octaves=4)
    fog2_tex = fbm_tile(W, H, 89, fx=4, fy=1, octaves=3)
    embers = Embers(W, H, 20, seed=91, colors=((255, 110, 90), (255, 80, 66), (201, 164, 92)), rise=(1, 2))
    leaves = Leaves(W, H, 8, seed=29, size=(4, 12), wind_wraps=1, fall_wraps=(1, 1), alpha=190)
    # lantern light sources in source-normalised coordinates
    lanterns = [
        (0.5625, 0.694, 1.2, 0), (0.256, 0.787, 0.8, 1), (0.356, 0.752, 0.7, 2),
        (0.481, 0.729, 0.8, 3), (0.538, 0.243, 0.65, 4), (0.598, 0.220, 0.6, 5),
        (0.650, 0.278, 0.7, 6), (0.744, 0.266, 0.65, 7), (0.819, 0.255, 0.6, 8),
    ]
    frames = FRAMES / name
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    print(f"[honeytrace] {N} frames {W}x{H} @ {FPS}fps")
    for i in range(N):
        t = i / N
        box = cam.box(t, z_base=1.02, z_amp=0.03, dx=13, dy=6, fx=0.5, fy=0.43, phase=1.1)
        frame = cam.crop(box)
        arr = np.asarray(frame, np.float32)
        # moon haze top-left
        add_glow_pt = cam.map(box, 0.34, 0.06)
        add_glow(arr, add_glow_pt[0], add_glow_pt[1], 130, (170, 180, 200), 0.16)
        # crimson lantern flicker
        for nx, ny, s, k in lanterns:
            lx, ly = cam.map(box, nx, ny)
            fl = 0.62 + 0.38 * (0.5 + 0.5 * math.sin(2 * math.pi * t * (3 + k % 3) + k * 1.7))
            add_glow(arr, lx, ly, 26 * s, (255, 96, 74), 0.62 * s * fl)
            add_glow(arr, lx, ly, 82 * s, (152, 43, 56), 0.32 * s * fl)
        # drifting mist across the causeway and walls
        add_texture_light(arr, cloud_tex, t, wraps=1, color=(160, 166, 178), strength=0.10,
                          band_center=0.14, band_width=0.26)
        add_fog(arr, fog_tex, t, wraps=1, color=(168, 172, 184), strength=0.24, band_center=0.60, band_width=0.13)
        add_fog(arr, fog2_tex, t + 0.35, wraps=-1, color=(110, 120, 136), strength=0.16,
                band_center=0.74, band_width=0.12)
        np.clip(arr, 0, 255, out=arr)
        frame = Image.fromarray(arr.astype(np.uint8), "RGB")
        leaves.draw(frame, t)
        embers.draw(frame, t)
        frame.save(frames / f"f_{i + 1:04d}.png")
    out_dir = ASSETS / "projects" / "honeytrace"
    out_dir.mkdir(parents=True, exist_ok=True)
    encode(frames, FPS, None, out_dir / "source.mp4")
    card = render_project_card(frames, out_dir, name, "HONEYTRACE", "THE FORBIDDEN FORTRESS",
                               ["Adaptive deception and attacker-intelligence",
                                "platform for defensive security monitoring."],
                               "PYTHON \u00b7 FASTAPI \u00b7 SQLITE \u00b7 REACT \u00b7 POSTGRESQL", 1)
    encode(card, FPS, out_dir / "honeytrace.gif", None, out_dir / "poster.png", colors=128,
           dither="none", lossy=80)
    shutil.rmtree(frames, ignore_errors=True)
    shutil.rmtree(card, ignore_errors=True)


def render_footer():
    name = "footer"
    W, H, T, FPS = 1280, 430, 6.0, 10
    N = int(T * FPS)
    # strip the generated black bar at the bottom of the source plate
    base = Image.open(RAW / "footer.jpg").convert("RGB")
    WORK.mkdir(exist_ok=True)
    base.crop((0, 0, base.width, 622)).save(WORK / "footer_crop.jpg", quality=95)
    cam = Camera(WORK / "footer_crop.jpg", W, H, over=1.14)
    cloud_tex = fbm_tile(W, H, 101, fx=3, fy=2, octaves=4)
    fog_tex = fbm_tile(W, H, 113, fx=5, fy=2, octaves=4)
    leaves = Leaves(W, H, 24, seed=37, size=(5, 19), wind_wraps=1, fall_wraps=(1, 2))
    # text layer
    text = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text = Image.alpha_composite(text, gradient_title((W, H), (W / 2, 362), "AN OATH IS NEVER FORGOTTEN.",
                                                      font(F_CINZEL_SB, 33), tracking=3.2, anchor="ms", glow=0.7))
    td = ImageDraw.Draw(text)
    lw = tracked_width(td, "THE JOURNEY CONTINUES.", font(F_MONO_B, 14.5), 4.6)
    tracked_text(td, W / 2, 397, "THE JOURNEY CONTINUES.", font(F_MONO_B, 14.5), hex_rgb(GOLD_LIGHT) + (255,),
                 tracking=4.6, anchor="ms")
    td.line([(W / 2 - lw / 2 - 56, 392), (W / 2 - lw / 2 - 18, 392)], fill=hex_rgb(GOLD) + (190,), width=1)
    td.line([(W / 2 + lw / 2 + 18, 392), (W / 2 + lw / 2 + 56, 392)], fill=hex_rgb(GOLD) + (190,), width=1)
    # bottom scrim
    scrim = np.zeros((H, W, 4), np.uint8)
    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    a = (np.clip((ys - 0.50) / 0.50, 0, 1) ** 1.25 * 0.90) * 255
    scrim[..., 0], scrim[..., 1], scrim[..., 2] = 11, 10, 10
    scrim[..., 3] = np.broadcast_to(a, (H, W)).astype(np.uint8)
    text = Image.alpha_composite(Image.fromarray(scrim, "RGBA"), text)

    frames = FRAMES / name
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    print(f"[footer] {N} frames {W}x{H} @ {FPS}fps")
    for i in range(N):
        t = i / N
        box = cam.box(t, z_base=1.02, z_amp=0.032, dx=14, dy=5, fx=0.5, fy=0.48, phase=0.7)
        frame = cam.crop(box)
        arr = np.asarray(frame, np.float32)
        # clouds / mist / sunset
        add_texture_light(arr, cloud_tex, t, wraps=1, color=(240, 214, 180), strength=0.09,
                          band_center=0.16, band_width=0.26)
        add_fog(arr, fog_tex, t, wraps=-1, color=(214, 196, 178), strength=0.16, band_center=0.68, band_width=0.13)
        add_fog(arr, fog_tex, t + 0.5, wraps=1, color=(201, 164, 92), strength=0.07, band_center=0.60, band_width=0.10)
        sx, sy = cam.map(box, 0.47, 0.46)
        pulse = 0.85 + 0.15 * math.sin(2 * math.pi * t)
        add_glow(arr, sx, sy, 110, (201, 164, 92), 0.25 * pulse)
        # the crown: warm gold glow + soft upward light
        cx, cy = cam.map(box, 0.375, 0.685)
        cp = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * t * 2 - 1.2))
        add_glow(arr, cx, cy, 44, (255, 210, 130), 0.62 * cp)
        add_glow(arr, cx, cy, 120, (201, 164, 92), 0.34 * cp)
        add_beam(arr, cx, cy, -90, 7, 120, (201, 164, 92), 0.30 * cp, downward=False)
        np.clip(arr, 0, 255, out=arr)
        frame = Image.fromarray(arr.astype(np.uint8), "RGB")
        leaves.draw(frame, t)
        frame = Image.alpha_composite(frame.convert("RGBA"), text).convert("RGB")
        frame.save(frames / f"f_{i + 1:04d}.png")
    out_dir = ASSETS / "footer"
    out_dir.mkdir(parents=True, exist_ok=True)
    encode(frames, FPS, out_dir / "final-oath.gif", out_dir / "source.mp4", out_dir / "poster.png",
           colors=96, width=1024, dither="none", lossy=80)
    if os.environ.get("KEEP_FRAMES") != "1":
        shutil.rmtree(frames, ignore_errors=True)


SCENES = {"hero": render_hero, "reconx": render_reconx, "honeytrace": render_honeytrace, "footer": render_footer}


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = list(SCENES) if which == "all" else [which]
    for n in names:
        SCENES[n]()


if __name__ == "__main__":
    main()
