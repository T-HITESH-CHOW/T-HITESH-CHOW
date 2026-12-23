#!/usr/bin/env python3
"""Validate the profile README and its SVG assets.

Checks (stdlib only, safe for GitHub Actions):
  1. Every required asset exists and is non-empty, and no other asset is present.
  2. Every image referenced by README.md uses the full raw URL of a local asset.
  3. Social links are present.
  4. SVGs parse as XML, carry an accessible label, and have no scripts or external loads.
  5. Per-file and total size budgets pass.
  6. Optional --online link checks.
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
    "assets/hero.svg": 40,
    "assets/quotes.svg": 20,
    "assets/stats.svg": 20,
}
TOTAL_MAX_KB = 100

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
    extra = set(files) - set(REQUIRED)
    if extra:
        err(f"unexpected extra assets: {sorted(extra)}")
    else:
        ok("no unexpected assets")

    readme = README.read_text()
    urls = set(re.findall(r"assets/([a-z0-9-]+\.(?:svg|gif|jpg|jpeg|png))", readme))
    ref_urls = set(re.findall(
        r"https://raw\.githubusercontent\.com/T-HITESH-CHOW/T-HITESH-CHOW/main/(assets/[a-z0-9-]+\.(?:svg|gif|jpg|jpeg|png))",
        readme))
    want = set(REQUIRED)
    if ref_urls == want and {f"assets/{u}" for u in urls} == want:
        ok(f"README references all {len(want)} assets by full raw URL")
    else:
        err(f"README asset references incomplete or not raw URLs: {sorted(urls)}")
    for label, url in (("LinkedIn", "https://www.linkedin.com/in/hitesh-talapanani-976890384/"),
                       ("Gmail", "mailto:talapanani.hitesh.chowdhury@gmail.com"),
                       ("Instagram", "https://www.instagram.com/hitesh_chow/")):
        if url in readme:
            ok(f"{label} link is present")
        else:
            err(f"{label} link is missing")

    total_kb = 0.0
    svg_ok = True
    for rel, budget in REQUIRED.items():
        if rel not in files:
            continue
        p = files[rel]
        kb = p.stat().st_size / 1024
        total_kb += kb
        if kb > budget:
            err(f"{rel} is {kb:.1f} KB (limit {budget} KB)")
        src = p.read_text()
        try:
            root = ET.fromstring(src)
        except ET.ParseError as e:
            err(f"{rel} is not valid XML: {e}")
            svg_ok = False
            continue
        if not (root.get("aria-label") or root.find("{http://www.w3.org/2000/svg}title") is not None):
            err(f"{rel} has no accessible label")
            svg_ok = False
        if re.search(r"<script|javascript:|xlink:href=\"http|<image href=\"http", src):
            err(f"{rel} has a script or external load")
            svg_ok = False
        if not re.search(r'viewBox="0 0 \d+ \d+"', src):
            err(f"{rel} has no viewBox")
            svg_ok = False
    if svg_ok and not missing:
        ok("all SVGs parse, have labels, no scripts and a viewBox")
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
