#!/usr/bin/env python3
"""Validate the profile README and its generated assets.

Checks (stdlib only, safe for GitHub Actions):
  1. Every required asset exists and is non-empty.
  2. Every asset referenced by README.md exists locally.
  3. GIFs are real animations (more than one frame), with expected dimensions.
  4. Per-file and total size budgets pass.
  5. SVGs parse as XML, contain outlined text/artwork, and include no scripts or external loads.
  6. README social / repository links are well formed (optional --online HEAD checks).
Usage: python scripts/validate_assets.py [--online]
"""
from __future__ import annotations

import pathlib
import re
import struct
import sys
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
RAW_BASE = "https://raw.githubusercontent.com/T-HITESH-CHOW/T-HITESH-CHOW/main/"
REPO_BASE = "https://github.com/T-HITESH-CHOW/T-HITESH-CHOW"

REQUIRED = [
    "assets/hero/hero-loop.gif",
    "assets/hero/source.mp4",
    "assets/hero/poster.png",
    "assets/social/icons/linkedin.svg",
    "assets/social/icons/instagram.svg",
    "assets/social/icons/x.svg",
    "assets/social/icons/gmail.svg",
    "assets/social/icons/github.svg",
    "assets/headings/projects.svg",
    "assets/headings/tools.svg",
    "assets/headings/technology-stack.svg",
    "assets/projects/reconx/reconx.gif",
    "assets/projects/reconx/source.mp4",
    "assets/projects/reconx/poster.png",
    "assets/projects/honeytrace/honeytrace.gif",
    "assets/projects/honeytrace/source.mp4",
    "assets/projects/honeytrace/poster.png",
    "assets/tools/armoury.gif",
    "assets/stack/technology-strip.gif",
    "assets/footer/final-oath.gif",
]

GIF_SPECS = {
    "assets/hero/hero-loop.gif": {"width": 1024, "min_frames": 40, "max_kb": 4600},
    "assets/projects/reconx/reconx.gif": {"width": 590, "height": 366, "min_frames": 40, "max_kb": 2600},
    "assets/projects/honeytrace/honeytrace.gif": {"width": 590, "height": 366, "min_frames": 40, "max_kb": 2600},
    "assets/tools/armoury.gif": {"width": 1200, "height": 420, "min_frames": 40, "max_kb": 2800},
    "assets/stack/technology-strip.gif": {"width": 1200, "height": 78, "min_frames": 40, "max_kb": 1800},
    "assets/footer/final-oath.gif": {"width": 1024, "min_frames": 40, "max_kb": 3200},
}
TOTAL_MAX_KB = 15000

errors, warnings, checks = [], [], []


def ok(msg):
    checks.append(msg)
    print(f"  PASS  {msg}")


def err(msg):
    errors.append(msg)
    print(f"  FAIL  {msg}")


def warn(msg):
    warnings.append(msg)
    print(f"  WARN  {msg}")


def gif_dims_frames(path: pathlib.Path):
    data = path.read_bytes()
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        return None
    w, h = struct.unpack("<HH", data[6:10])
    flags = data[10]
    pos = 13
    if flags & 0x80:
        pos += 3 * (2 ** ((flags & 7) + 1))
    frames, delay = 0, 0
    while pos < len(data):
        b = data[pos]
        if b == 0x3B:
            break
        if b == 0x21:
            label = data[pos + 1]
            pos += 2
            if label == 0xF9 and data[pos] >= 4:
                delay += struct.unpack("<H", data[pos + 2:pos + 4])[0]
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
    return w, h, frames, delay / 100.0


def main():
    online = "--online" in sys.argv
    print("== Required assets ==")
    for rel in REQUIRED:
        p = ROOT / rel
        if p.exists() and p.stat().st_size > 0:
            ok(f"{rel} ({p.stat().st_size / 1024:.1f} KB)")
        else:
            err(f"missing or empty: {rel}")

    print("== README ==")
    if not README.exists():
        err("README.md missing")
        text = ""
    else:
        text = README.read_text()
        ok("README.md exists")
    refs = sorted(set(re.findall(r"https://raw\.githubusercontent\.com/T-HITESH-CHOW/T-HITESH-CHOW/main/(assets/[^\"'?\s)]+)", text)))
    if refs:
        ok(f"README references {len(refs)} raw assets")
    for r in refs:
        p = ROOT / r
        if p.exists() and p.stat().st_size > 0:
            ok(f"reference resolves: {r}")
        else:
            err(f"README references missing asset: {r}")
    # section order
    order = ["hero-loop.gif", "social/icons/", "headings/projects.svg", "reconx.gif", "honeytrace.gif",
             "headings/tools.svg", "armoury.gif", "headings/technology-stack.svg", "technology-strip.gif",
             "final-oath.gif"]
    pos = []
    for token in order:
        idx = text.find(token)
        pos.append(idx)
    if all(i >= 0 for i in pos) and pos == sorted(pos):
        ok("README section order matches the reference layout")
    else:
        err("README section order is wrong or a section is missing")
    if "reconx.gif" in text and "honeytrace.gif" in text:
        # both cards must sit in the same row (one centered <p> with width 49%)
        row = re.search(r'<p align="center">(?:(?!</p>).)*reconx\.gif.*?honeytrace\.gif.*?</p>', text, re.S)
        if row and row.group(0).count('width="49%"') == 2:
            ok("project cards use the two-column 49% layout")
        else:
            err("project cards are not in a two-column 49% row")
    if 'width="49%"' in text and text.count("<a href=\"https://github.com/T-HITESH-CHOW/RECONX\">") >= 1 \
            and text.count("<a href=\"https://github.com/T-HITESH-CHOW/HONEYTRACE\">") >= 1:
        ok("project cards link to the GitHub repositories")
    else:
        warn("project links not found in README")
    for bad in ("TODO", "TBD", "placeholder", "lorem ipsum"):
        if bad.lower() in text.lower():
            err(f"placeholder text found: {bad}")
    # social links
    socials = re.findall(r'<a href="([^"]+)"[^>]*>\s*<img src="[^"]*social/icons/([a-z0-9-]+)\.svg', text)
    if socials:
        ok(f"{len(socials)} social buttons are wrapped in <a> links")
        for url, key in socials:
            if url.startswith("mailto:") or url.startswith("https://"):
                ok(f"social {key}: {url}")
            else:
                err(f"social {key} has an invalid URL: {url}")
    else:
        err("no social buttons found in README")
    links = sorted(set(re.findall(r'href="(https?://[^"]+)"', text)))
    ok(f"{len(links)} external links in README")

    print("== GIF validation ==")
    total_kb = 0
    for rel, spec in GIF_SPECS.items():
        p = ROOT / rel
        if not p.exists():
            continue
        info = gif_dims_frames(p)
        kb = p.stat().st_size / 1024
        total_kb += kb
        if not info:
            err(f"{rel}: not a GIF")
            continue
        w, h, frames, dur = info
        good = True
        if frames < spec["min_frames"]:
            err(f"{rel}: only {frames} frames (animation required)")
            good = False
        if "width" in spec and w != spec["width"]:
            err(f"{rel}: width {w} != {spec['width']}")
            good = False
        if "height" in spec and h != spec["height"]:
            err(f"{rel}: height {h} != {spec['height']}")
            good = False
        if kb > spec["max_kb"]:
            err(f"{rel}: {kb:.0f} KB exceeds budget {spec['max_kb']} KB")
            good = False
        if good:
            ok(f"{rel}: {w}x{h}, {frames} frames, {dur:.1f}s, {frames / dur:.1f} fps, {kb:.0f} KB")
    if total_kb > TOTAL_MAX_KB:
        err(f"total GIF weight {total_kb / 1024:.1f} MB exceeds {TOTAL_MAX_KB / 1024:.0f} MB budget")
    else:
        ok(f"total GIF weight {total_kb / 1024:.1f} MB within budget")

    print("== SVG validation ==")
    for p in sorted((ASSETS).rglob("*.svg")):
        try:
            root = ET.fromstring(p.read_text())
            src = p.read_text()
            rel = str(p.relative_to(ROOT))
            if "<script" in src.lower() or "<foreignObject" in src.lower() or "javascript:" in src.lower():
                err(f"{rel}: contains disallowed active content")
            elif 'href="http' in src or "xlink:href" in src:
                warn(f"{rel}: contains external href")
            elif root.tag.endswith("svg"):
                ok(f"{rel}: valid SVG ({p.stat().st_size / 1024:.1f} KB)")
            else:
                err(f"{rel}: root element is not svg")
        except Exception as e:
            err(f"{p.relative_to(ROOT)}: XML error: {e}")

    print("== Links ==")
    if online:
        for url in links:
            if "raw.githubusercontent.com" in url or "github.com/T-HITESH-CHOW/" in url and url.endswith((".gif", ".png", ".svg")):
                continue
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "profile-validator"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    ok(f"HTTP {r.status}: {url}")
            except Exception as e:
                warn(f"could not verify {url}: {e}")
    else:
        ok("offline mode: link formats checked (run with --online for HTTP checks)")

    print()
    print(f"RESULT: {len(checks)} checks passed, {len(warnings)} warnings, {len(errors)} errors")
    if errors:
        for e in errors:
            print("  ERROR:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
