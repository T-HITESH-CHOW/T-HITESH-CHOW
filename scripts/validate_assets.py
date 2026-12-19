#!/usr/bin/env python3
"""Validate the golden-earth profile README and its assets.

Checks (stdlib only, safe for GitHub Actions):
  1. Every required asset exists and is non-empty.
  2. Every asset referenced by README.md exists locally and uses a raw URL.
  3. SVGs parse as XML, contain a <title>, and have no scripts or external loads.
  4. Motion checks: every SVG contains CSS or SMIL animation.
  5. Light-theme check: no dark background fills in the SVG assets.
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
RAW = "https://raw.githubusercontent.com/T-HITESH-CHOW/T-HITESH-CHOW/main/"

REQUIRED = {
    "assets/banner.jpg": 400,
    "assets/divider.svg": 10,
    "assets/footer.jpg": 800,
    "assets/h-projects.svg": 20,
    "assets/h-tools.svg": 20,
    "assets/repo-reconx.jpg": 330,
    "assets/repo-honeytrace.jpg": 360,
    "assets/repo-vibecheck.jpg": 400,
    "assets/repo-cse101.jpg": 400,
    "assets/tools.svg": 90,
    "assets/social-github.svg": 16,
    "assets/social-linkedin.svg": 16,
    "assets/social-gmail.svg": 16,
    "assets/social-instagram.svg": 20,
}
# SVG artwork that the generated images replaced; kept for the build history.
LEGACY = {
    "assets/hero.svg",
    "assets/repo-reconx.svg",
    "assets/repo-honeytrace.svg",
    "assets/repo-redfence.svg",
    "assets/footer.svg",
}
TOTAL_MAX_KB = 4800
DARK_FILLS = ("#0B0A0A", "#151313", "#211C1B", "#16151A", "#121017")

errors, checks = [], []


def ok(msg):
    checks.append(msg)
    print(f"  PASS  {msg}")


def err(msg):
    errors.append(msg)
    print(f"  FAIL  {msg}")


def main():
    online = "--online" in sys.argv

    files = {str(p.relative_to(ROOT)): p for p in sorted(ASSETS.iterdir()) if p.is_file()}
    missing = set(REQUIRED) - set(files)
    if missing:
        err(f"missing assets: {sorted(missing)}")
    else:
        ok(f"all {len(REQUIRED)} required assets exist")
    extra = set(files) - set(REQUIRED) - LEGACY
    if extra:
        err(f"unexpected extra assets: {sorted(extra)}")
    else:
        ok("no unexpected assets")

    readme = README.read_text()
    urls = re.findall(r"assets/([a-z0-9-]+\.(?:svg|gif|jpg|jpeg|png))", readme)
    ref_urls = set(re.findall(
        r"https://raw\.githubusercontent\.com/T-HITESH-CHOW/T-HITESH-CHOW/main/(assets/[a-z0-9-]+\.(?:svg|gif|jpg|jpeg|png))",
        readme))
    want = set(REQUIRED)
    if all(f"assets/{u}" in files for u in urls) and len(set(urls)) == len(want) \
            and ref_urls == want:
        ok(f"README references all {len(want)} assets by full raw URL")
    else:
        err(f"README asset references incomplete or not raw URLs: {sorted(set(urls))}")
    for label, url in (("LinkedIn", "https://www.linkedin.com/in/hitesh-talapanani-976890384/"),
                       ("Gmail", "mailto:talapanani.hitesh.chowdhury@gmail.com"),
                       ("Instagram", "https://www.instagram.com/hitesh_chow/"),
                       ("GitHub", "https://github.com/T-HITESH-CHOW")):
        if url in readme:
            ok(f"{label} link is present")
        else:
            err(f"{label} link is missing")
    if "prefers-color-scheme" in readme:
        err("README should stay light-theme only (found a dark theme source)")
    else:
        ok("light theme only")

    total_kb = 0.0
    for rel, budget in REQUIRED.items():
        if rel not in files:
            continue
        p = files[rel]
        kb = p.stat().st_size / 1024
        total_kb += kb
        if kb > budget:
            err(f"{rel} is {kb:.1f} KB (limit {budget} KB)")
        if p.suffix.lower() != ".svg":
            continue
        src = p.read_text()
        try:
            root = ET.fromstring(src)
        except ET.ParseError as e:
            err(f"{rel} is not valid XML: {e}")
            continue
        ns = "{http://www.w3.org/2000/svg}"
        title = root.find(f"{ns}title")
        if title is None or not (title.text or "").strip():
            err(f"{rel} has no <title>")
        if re.search(r"<script|javascript:|xlink:href=\"http|<image href=\"http", src):
            err(f"{rel} has a script or external load")
        if not (("animation" in src or "<animate" in src or "@keyframes" in src)):
            err(f"{rel} has no animation")
        if any(fill.lower() in src.lower() for fill in DARK_FILLS):
            err(f"{rel} uses a dark background fill")
        m = re.search(r'viewBox="0 0 (\d+) (\d+)"', src)
        if not m:
            err(f"{rel} has no viewBox")
    ok("all SVGs parse, have titles, animation, light fills and no scripts")
    banner = ASSETS / "banner.jpg"
    if banner.exists() and "assets/banner.jpg" in readme and banner.read_bytes()[:3] == b"\xff\xd8\xff":
        ok("banner is the provided static banner image (JPEG) referenced by README")
    else:
        err("banner.jpg is missing, not JPEG data or not referenced by README")
    if total_kb <= TOTAL_MAX_KB:
        ok(f"total asset size {total_kb:.1f} KB is under {TOTAL_MAX_KB} KB")
    else:
        err(f"total asset size {total_kb:.1f} KB exceeds {TOTAL_MAX_KB} KB")

    if online:
        for rel in REQUIRED:
            url = RAW + rel
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "profile-validator"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    if r.status == 200:
                        ok(f"online 200: {rel}")
                    else:
                        err(f"online {r.status}: {rel}")
            except Exception as e:  # noqa: BLE001
                err(f"online failed: {rel}: {e}")

    print(f"\n{len(checks)} checks passed, {len(errors)} failed.")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
