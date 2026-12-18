#!/usr/bin/env python3
"""Inspect every profile media asset: dimensions, frames, fps, duration, size, loop seam.

Stdlib-only GIF/PNG/JPEG/MP4 header parsing. If Pillow is installed, GIFs also get a
loop-continuity metric: the frame-to-frame difference across the wrap (last -> first)
is compared with the average difference between ordinary consecutive frames.
Usage: python scripts/inspect_media.py
"""
from __future__ import annotations

import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def gif_info(path: pathlib.Path):
    data = path.read_bytes()
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        return None
    w, h = struct.unpack("<HH", data[6:10])
    flags = data[10]
    pos = 13
    if flags & 0x80:
        pos += 3 * (2 ** ((flags & 7) + 1))
    frames, delay_cs, loop = 0, 0, None
    while pos < len(data):
        b = data[pos]
        if b == 0x3B:
            break
        if b == 0x21:
            label = data[pos + 1]
            pos += 2
            if label == 0xF9 and data[pos] >= 4:
                delay_cs += struct.unpack("<H", data[pos + 2:pos + 4])[0]
            elif label == 0xFF and data[pos] >= 11 and data[pos + 1:pos + 12] == b"NETSCAPE2.0":
                loop = struct.unpack("<H", data[pos + 14:pos + 16])[0]
            while True:
                n = data[pos]
                pos += 1
                if n == 0:
                    break
                pos += n
        elif b == 0x2C:
            frames += 1
            iflags = data[pos + 9]
            pos += 10
            if iflags & 0x80:
                pos += 3 * (2 ** ((iflags & 7) + 1))
            pos += 1
            while True:
                n = data[pos]
                pos += 1
                if n == 0:
                    break
                pos += n
        else:
            break
    return {"width": w, "height": h, "frames": frames, "duration_s": round(delay_cs / 100.0, 2),
            "fps": round(frames / (delay_cs / 100.0), 2) if delay_cs else 0, "loop": loop}


def png_info(path: pathlib.Path):
    b = path.read_bytes()[:24]
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", b[16:24])
    return {"width": w, "height": h}


def jpeg_info(path: pathlib.Path):
    data = path.read_bytes()
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return {"width": w, "height": h}
        seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + seg_len
    return {}


def loop_continuity(path: pathlib.Path):
    try:
        from PIL import Image, ImageChops, ImageStat
    except Exception:
        return None
    im = Image.open(path)
    n = getattr(im, "n_frames", 1)
    if n < 3:
        return None
    def mad(a, b):
        diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
        return sum(ImageStat.Stat(diff).mean) / 3.0
    im.seek(0)
    first = im.convert("RGB")
    im.seek(n - 1)
    last = im.convert("RGB")
    wrap = mad(last, first)
    # sample a few consecutive pairs for the baseline motion
    pairs = []
    for idx in (1, n // 4, n // 2, (3 * n) // 4):
        im.seek(idx - 1)
        a = im.convert("RGB")
        im.seek(idx)
        b = im.convert("RGB")
        pairs.append(mad(a, b))
    avg = sum(pairs) / len(pairs)
    return {"wrap_mad": round(wrap, 3), "avg_step_mad": round(avg, 3),
            "seamless": wrap <= max(avg * 1.6, avg + 0.6)}


def main():
    rows = []
    for path in sorted(ASSETS.rglob("*")):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        info = {"path": str(path.relative_to(ROOT)), "size_kb": round(path.stat().st_size / 1024, 1)}
        if ext == ".gif":
            info.update(gif_info(path) or {})
            lc = loop_continuity(path)
            if lc:
                info.update(lc)
            info["type"] = "gif"
        elif ext == ".png":
            info.update(png_info(path) or {})
            info["type"] = "png"
        elif ext in (".jpg", ".jpeg"):
            info.update(jpeg_info(path) or {})
            info["type"] = "jpeg"
        elif ext == ".mp4":
            info["type"] = "mp4"
            info["size_mb"] = round(info["size_kb"] / 1024, 2)
        elif ext == ".svg":
            info["type"] = "svg"
        else:
            continue
        rows.append(info)

    for r in rows:
        if r["type"] == "gif":
            seam = ""
            if "seamless" in r:
                seam = f" | loop seam {'OK' if r['seamless'] else 'CHECK'} (wrap {r['wrap_mad']} vs step {r['avg_step_mad']})"
            print(f"{r['path']:<48} {r['width']}x{r['height']:<4} {r['frames']:>4} frames @ {r['fps']:>4} fps  "
                  f"{r['duration_s']:>5}s  {r['size_kb']:>7} KB{seam}")
        elif r["type"] in ("png", "jpeg"):
            print(f"{r['path']:<48} {r.get('width', '?')}x{r.get('height', '?')}  {r['size_kb']:>7} KB")
        elif r["type"] == "mp4":
            print(f"{r['path']:<48} mp4 source  {r['size_mb']} MB")
        else:
            print(f"{r['path']:<48} svg  {r['size_kb']} KB")
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
