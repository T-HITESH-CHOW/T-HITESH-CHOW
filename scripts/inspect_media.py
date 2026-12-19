#!/usr/bin/env python3
"""Inspect every asset: SVG viewBox, size, motion elements, text/icon usage.

Prints one line per file under assets/ and fails if a non-SVG asset is not one
of the generated image banners.
Usage: python scripts/inspect_media.py [--json]
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
IMAGE_ASSETS = {"banner.jpg", "footer.jpg", "repo-reconx.jpg", "repo-honeytrace.jpg", "repo-vibecheck.jpg", "repo-cse101.jpg"}


def svg_info(path: pathlib.Path):
    src = path.read_text()
    vb = re.search(r'viewBox="([^"]+)"', src)
    return {
        "viewBox": vb.group(1) if vb else "?",
        "smil": len(re.findall(r"<animate(?:Transform)?\b", src)),
        "css_keyframes": len(re.findall(r"@keyframes", src)),
        "text_glyphs": len(re.findall(r'<use href="#[cnm][0-9a-f]+"', src)),
        "icons": len(re.findall(r'<use href="#i-', src)),
        "images": src.count("<image "),
        "kb": round(path.stat().st_size / 1024, 1),
    }


def main():
    rows = []
    for path in sorted(ASSETS.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(ROOT))
        if path.suffix.lower() == ".svg":
            info = svg_info(path)
            rows.append({"path": rel, **info})
            moving = info["smil"] + info["css_keyframes"]
            print(f"{rel:<36} {info['viewBox']:<14} {info['kb']:>6.1f} KB  "
                  f"motion={moving:<2} (smil {info['smil']}, css {info['css_keyframes']})  "
                  f"text={info['text_glyphs']:<3} icons={info['icons']} images={info['images']}")
        elif path.name in IMAGE_ASSETS:
            kb = round(path.stat().st_size / 1024, 1)
            rows.append({"path": rel, "kb": kb})
            print(f"{rel:<36} {'image':<14} {kb:>6.1f} KB")
        else:
            rows.append({"path": rel, "stale": True})
            print(f"{rel:<36} STALE unexpected asset ({path.stat().st_size / 1024:.1f} KB)")
    if any(r.get("stale") for r in rows):
        print("ERROR: unexpected non-SVG assets found")
        sys.exit(1)
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
