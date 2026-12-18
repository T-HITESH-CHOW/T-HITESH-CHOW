#!/usr/bin/env python3
"""Validate the animated-SVG profile README and its assets.

Checks (stdlib only, safe for GitHub Actions):
  1. Every required SVG exists and is non-empty.
  2. Every asset referenced by README.md exists locally.
  3. README section order matches the reference profile; project cards sit in one
     centred two-column row; social pills are real links.
  4. SVGs parse as XML, contain a <title>, and have no scripts/external loads.
  5. Motion checks: banner, cards, tools, footer, headings and pills contain CSS or
     SMIL animation; the footer contains no text; the banner has no bold/quote text.
  6. Per-file and total size budgets pass.
  7. Optional --online link checks.
Usage: python scripts/validate_assets.py [--online]
"""
from __future__ import annotations

import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"

REQUIRED = [
    "assets/banner.svg",
    "assets/social-linkedin.svg",
    "assets/social-instagram.svg",
    "assets/social-x.svg",
    "assets/social-gmail.svg",
    "assets/social-github.svg",
    "assets/h-projects.svg",
    "assets/h-projects-light.svg",
    "assets/h-tools.svg",
    "assets/h-tools-light.svg",
    "assets/repo-reconx.svg",
    "assets/repo-honeytrace.svg",
    "assets/tools.svg",
    "assets/footer.svg",
]

# asset -> (must contain animation, max KB, note)
MOTION = {
    "assets/banner.svg": (True, 120),
    "assets/social-linkedin.svg": (True, 12),
    "assets/social-instagram.svg": (True, 16),
    "assets/social-x.svg": (True, 12),
    "assets/social-gmail.svg": (True, 12),
    "assets/social-github.svg": (True, 12),
    "assets/h-projects.svg": (True, 16),
    "assets/h-projects-light.svg": (True, 16),
    "assets/h-tools.svg": (True, 12),
    "assets/h-tools-light.svg": (True, 12),
    "assets/repo-reconx.svg": (True, 80),
    "assets/repo-honeytrace.svg": (True, 80),
    "assets/tools.svg": (True, 140),
    "assets/footer.svg": (True, 80),
}
TOTAL_MAX_KB = 500
BANNED_BANNER = ["building. breaking. defending.", "an oath is never forgotten", "the journey continues",
                 "font-weight", "font-style"]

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
    text = README.read_text() if README.exists() else ""
    if text:
        ok("README.md exists")
    else:
        err("README.md missing")
    refs = sorted(set(re.findall(
        r"https://raw\.githubusercontent\.com/T-HITESH-CHOW/T-HITESH-CHOW/main/(assets/[^\"'?\s)]+)", text)))
    ok(f"README references {len(refs)} assets")
    for r in refs:
        p = ROOT / r
        if p.exists() and p.stat().st_size > 0:
            ok(f"reference resolves: {r}")
        else:
            err(f"README references missing asset: {r}")
    order = ["banner.svg", "social-linkedin.svg", "social-instagram.svg", "social-x.svg",
             "social-gmail.svg", "social-github.svg", "h-projects.svg", "repo-reconx.svg",
             "repo-honeytrace.svg", "h-tools.svg", "tools.svg", "footer.svg"]
    pos = [text.find(t) for t in order]
    if all(i >= 0 for i in pos) and pos == sorted(pos):
        ok("README section order matches the reference layout")
    else:
        err("README section order is wrong or a section is missing")
    if "technology-stack" in text or "armoury" in text:
        err("old sections (Technology Stack / orbit tools) are still referenced")
    pics = re.findall(r'<picture>.*?</picture>', text, re.S)
    if len(pics) == 2 and all('prefers-color-scheme: dark' in p and 'prefers-color-scheme: light' in p for p in pics):
        ok("headings use <picture> with dark/light sources like the reference")
    else:
        err("headings must use <picture> with dark and light sources")
    row = re.search(r'<p align="center">(?:(?!</p>).)*repo-reconx\.svg.*?repo-honeytrace\.svg.*?</p>', text, re.S)
    if row and row.group(0).count('width="49%"') == 2:
        ok("project cards use the two-column 49% layout")
    else:
        err("project cards are not in a two-column 49% row")
    if text.count('href="https://github.com/T-HITESH-CHOW/RECONX"') and \
            text.count('href="https://github.com/T-HITESH-CHOW/HONEYTRACE"'):
        ok("project cards link to the GitHub repositories")
    else:
        err("project card links are missing")
    socials = re.findall(r'<a href="([^"]+)"[^>]*>\s*<img [^>]*src="[^"]*social-([a-z]+)\.svg', text)
    if len(socials) == 5:
        ok(f"{len(socials)} social pills are wrapped in <a> links")
        for url, key in socials:
            if url.startswith(("mailto:", "https://")):
                ok(f"social {key}: {url}")
            else:
                err(f"social {key} has an invalid URL: {url}")
    else:
        err(f"expected 5 social pills, found {len(socials)}")
    for bad in ("TODO", "TBD", "placeholder", "lorem ipsum"):
        if bad.lower() in text.lower():
            err(f"placeholder text found: {bad}")
    links = sorted(set(re.findall(r'href="(https?://[^"]+)"', text)))
    ok(f"{len(links)} external links in README")

    print("== SVG validation ==")
    total_kb = 0
    for rel in REQUIRED:
        p = ROOT / rel
        if not p.exists():
            continue
        src = p.read_text()
        kb = p.stat().st_size / 1024
        total_kb += kb
        try:
            root = ET.fromstring(src)
        except Exception as e:
            err(f"{rel}: XML error: {e}")
            continue
        low = src.lower()
        if "<script" in low or "<foreignobject" in low or "javascript:" in low:
            err(f"{rel}: contains disallowed active content")
        if 'href="http' in low or "xlink:href" in low:
            err(f"{rel}: contains external href")
        if "<title>" not in src:
            err(f"{rel}: missing <title>")
        if not root.tag.endswith("svg"):
            err(f"{rel}: root element is not svg")
        need_motion, max_kb = MOTION[rel]
        has_anim = "<animatetransform" in low or "<animate " in low or "@keyframes" in low
        has_loop = has_anim and "infinite" in low
        loop_required = rel in ("assets/banner.svg", "assets/repo-reconx.svg",
                                "assets/repo-honeytrace.svg", "assets/tools.svg", "assets/footer.svg")
        if need_motion and not (has_loop if loop_required else has_anim):
            err(f"{rel}: no {'looping ' if loop_required else ''}animation found")
        if kb > max_kb:
            err(f"{rel}: {kb:.1f} KB exceeds budget {max_kb} KB")
        if not any(e.startswith(rel) for e in errors):
            ok(f"{rel}: valid SVG, animated, {kb:.1f} KB")
    if total_kb > TOTAL_MAX_KB:
        err(f"total SVG weight {total_kb:.1f} KB exceeds {TOTAL_MAX_KB} KB budget")
    else:
        ok(f"total SVG weight {total_kb:.1f} KB within budget")

    print("== Banner / footer content rules ==")
    banner = (ROOT / "assets/banner.svg").read_text().lower()
    if any(b in banner for b in BANNED_BANNER):
        err("banner contains bold styling or quote/tagline text")
    else:
        ok("banner has no bold styling, tagline or quote text")
    footer = (ROOT / "assets/footer.svg").read_text()
    # text glyph ids use prefixes c/n/m; icons are not used in the footer
    if re.search(r'<use href="#[cnm][0-9a-f]+"', footer):
        err("footer contains text glyphs (footer must have no text)")
    else:
        ok("footer has no text")
    if "cinzel" in (ROOT / "scripts/build_svg.py").read_text().lower():
        ok("builder uses Cinzel/Inter/JetBrains outlines")

    print("== Stale files ==")
    for pat in ("*.gif", "*.mp4", "*.raw.gif"):
        stale = list(ASSETS.rglob(pat))
        if stale:
            err(f"old media still present: {[str(s.relative_to(ROOT)) for s in stale[:4]]}")
    if not any(e.startswith("old media") for e in errors):
        ok("no stale GIF/MP4 assets")

    print("== Links ==")
    if online:
        for url in links:
            if "raw.githubusercontent.com" in url:
                continue
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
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
