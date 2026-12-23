#!/usr/bin/env python3
"""Validate the profile README, assets, live data and project config.

Checks (stdlib only, safe for GitHub Actions):
  1. The expected asset set matches the files in assets/ exactly.
  2. README.md references every asset by its full raw URL, and nothing else.
  3. hero.svg and quotes.svg are unchanged.
  4. Social links are present.
  5. SVGs parse as XML, have accessible labels, viewBox and no scripts or external loads.
  6. Per-file and total size budgets pass.
  7. data/projects.json and data/live.json are valid and complete.
  8. README has no hard-coded project status labels.
  9. Optional --online link checks for the raw URLs on main.

Usage: python scripts/validate_assets.py [--online]
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
RAW = "https://raw.githubusercontent.com/T-HITESH-CHOW/T-HITESH-CHOW/main/"

# file -> size budget in KB
REQUIRED = {
    "assets/hero.svg": 20,
    "assets/quotes.svg": 10,
    "assets/divider.svg": 10,
    "assets/intro.svg": 25,
    "assets/h-about.svg": 14,
    "assets/h-socials.svg": 14,
    "assets/h-work.svg": 14,
    "assets/h-stack.svg": 14,
    "assets/h-live.svg": 14,
    "assets/social-github.svg": 20,
    "assets/social-linkedin.svg": 20,
    "assets/social-instagram.svg": 20,
    "assets/social-email.svg": 20,
    "assets/skills-programming.svg": 45,
    "assets/skills-ai-development.svg": 55,
    "assets/skills-offensive.svg": 110,
    "assets/skills-ai-security.svg": 75,
    "assets/skills-infrastructure.svg": 85,
    "assets/work-reconx.svg": 20,
    "assets/work-redfence.svg": 20,
    "assets/work-reconforge.svg": 20,
    "assets/work-sentinelllm.svg": 20,
    "assets/work-webscannerv01.svg": 20,
    "assets/work-vibecheck.svg": 20,
    "assets/live-stats.svg": 110,
}
TOTAL_MAX_KB = 500
FIXED_HASHES = {
    "assets/hero.svg": "3340bcb20964bffd0f4baa874b7f1194a94c12396f3398cbd7d5e47c8e42686a",
    "assets/quotes.svg": "397894dede224296ae2afffede2956fa9596790dd884fdccd1a97a1154eba92b",
}
SOCIAL_LINKS = (
    ("GitHub", "https://github.com/T-HITESH-CHOW"),
    ("LinkedIn", "https://www.linkedin.com/in/hitesh-talapanani-976890384/"),
    ("Gmail", "mailto:talapanani.hitesh.chowdhury@gmail.com"),
    ("Instagram", "https://www.instagram.com/hitesh_chow/"),
)
SVG_NS = "{http://www.w3.org/2000/svg}"

errors: list[str] = []
checks = 0


def ok(msg: str) -> None:
    global checks
    checks += 1
    print(f"  PASS  {msg}")


def err(msg: str) -> None:
    errors.append(msg)
    print(f"  FAIL  {msg}")


def main() -> None:
    online = "--online" in sys.argv

    # 1. asset set
    files = {str(p.relative_to(ROOT)): p for p in sorted(ASSETS.iterdir()) if p.is_file()}
    missing = set(REQUIRED) - set(files)
    extra = set(files) - set(REQUIRED)
    if missing:
        err(f"missing assets: {sorted(missing)}")
    else:
        ok(f"all {len(REQUIRED)} expected assets exist")
    if extra:
        err(f"unexpected extra assets: {sorted(extra)}")
    else:
        ok("no unexpected assets")

    # 2. README references
    readme = README.read_text()
    refs = re.findall(
        r"https://raw\.githubusercontent\.com/T-HITESH-CHOW/T-HITESH-CHOW/main/(assets/[a-z0-9-]+\.svg)",
        readme,
    )
    ref_set = set(refs)
    want = set(REQUIRED)
    # divider.svg is reused between sections on purpose; every other asset is used once.
    ref_counts = {rel: refs.count(rel) for rel in ref_set}
    bad_counts = {rel: n for rel, n in ref_counts.items() if (rel != "assets/divider.svg" and n != 1) or n < 1}
    if ref_set == want and not bad_counts:
        ok(f"README references all {len(want)} assets by full raw URL")
    else:
        err(f"README asset references mismatch: missing {sorted(want - ref_set)}, unexpected {sorted(ref_set - want)}, bad counts {bad_counts}")
    if re.search(r'(?:src="|]\()assets/', readme):
        err("README has a relative assets/ URL")
    else:
        ok("README uses no relative asset paths")
    if re.search(r"img\.shields\.io|github-readme-stats|github-readme-activity-graph", readme):
        err("README uses an external badge or stats service")
    else:
        ok("README uses no external badge or stats images")

    # 3. fixed assets
    for rel, want_hash in FIXED_HASHES.items():
        path = files.get(rel, ROOT / rel)
        if path.exists():
            got = hashlib.sha256(path.read_bytes()).hexdigest()
            if got == want_hash:
                ok(f"{rel} is unchanged")
            else:
                err(f"{rel} was modified (sha256 {got})")
        else:
            err(f"{rel} is missing")

    # 4. social links
    for label, url in SOCIAL_LINKS:
        if url in readme:
            ok(f"{label} link is present")
        else:
            err(f"{label} link is missing")

    # 8. no hard-coded status labels in README
    if re.search(r"In development|In Development|\|\s*Live\s*\|", readme):
        err("README contains a hard-coded project status")
    else:
        ok("README has no hard-coded project status labels")

    # 5/6. SVG checks and budgets
    total_kb = 0.0
    svg_problem = False
    for rel, budget in REQUIRED.items():
        path = files.get(rel)
        if path is None:
            svg_problem = True
            continue
        kb = path.stat().st_size / 1024
        total_kb += kb
        if kb > budget:
            err(f"{rel} is {kb:.1f} KB (limit {budget} KB)")
            svg_problem = True
        src = path.read_text()
        try:
            root = ET.fromstring(src)
        except ET.ParseError as exc:
            err(f"{rel} is not valid XML: {exc}")
            svg_problem = True
            continue
        if root.tag != SVG_NS + "svg":
            err(f"{rel} root is not <svg>")
            svg_problem = True
        if not (root.get("aria-label") or root.find(SVG_NS + "title") is not None):
            err(f"{rel} has no accessible label")
            svg_problem = True
        if re.search(r"<script|javascript:|xlink:href=\"http|<image[^>]+href=\"http|url\(['\"]?http", src):
            err(f"{rel} has a script or external load")
            svg_problem = True
        if not re.search(r'viewBox="0 0 \d+ \d+"', src):
            err(f"{rel} has no viewBox")
            svg_problem = True
    if not svg_problem:
        ok("all SVGs parse, have labels, a viewBox and no scripts or external loads")
    if total_kb <= TOTAL_MAX_KB:
        ok(f"total asset size {total_kb:.1f} KB is under {TOTAL_MAX_KB} KB")
    else:
        err(f"total asset size {total_kb:.1f} KB exceeds {TOTAL_MAX_KB} KB")

    # 7. data files
    projects_path = DATA / "projects.json"
    live_path = DATA / "live.json"
    config_names: list[str] = []
    if not projects_path.exists():
        err("data/projects.json is missing")
    else:
        try:
            projects_cfg = json.loads(projects_path.read_text())
            plist = projects_cfg.get("projects") if isinstance(projects_cfg, dict) else None
            if not isinstance(plist, list) or not plist:
                err("data/projects.json has no projects list")
            else:
                ok(f"data/projects.json lists {len(plist)} projects")
                for item in plist:
                    if not isinstance(item, dict) or not item.get("name"):
                        err("data/projects.json has an entry without a name")
                        continue
                    name = str(item["name"])
                    config_names.append(name)
                    slug = "".join(ch for ch in name.lower() if ch.isalnum())
                    if f"assets/work-{slug}.svg" not in REQUIRED:
                        err(f"data/projects.json project '{name}' has no work card asset")
        except (ValueError, OSError) as exc:
            err(f"data/projects.json is not valid JSON: {exc}")

    if not live_path.exists():
        err("data/live.json is missing (run scripts/update_live.py)")
    else:
        try:
            live = json.loads(live_path.read_text())
            if not isinstance(live, dict):
                raise ValueError("root is not an object")
            for key in ("generated_at", "totals", "projects", "languages", "recent_commits"):
                if key not in live:
                    err(f"data/live.json has no '{key}' field")
            live_names = [p.get("name") for p in live.get("projects", []) if isinstance(p, dict)]
            if config_names and set(live_names) != set(config_names):
                err(f"data/live.json projects {live_names} do not match data/projects.json {config_names}")
            else:
                ok("data/live.json matches the project config")
            ok(f"data/live.json generated at {live.get('generated_at')}")
        except (ValueError, OSError) as exc:
            err(f"data/live.json is not valid JSON: {exc}")

    # 9. online checks
    if online:
        for rel in REQUIRED:
            url = RAW + rel
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "profile-validator"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    if resp.status == 200:
                        ok(f"online 200: {rel}")
                    else:
                        err(f"online {resp.status}: {rel}")
            except Exception as exc:  # noqa: BLE001
                err(f"online failed: {rel}: {exc}")

    print(f"\n{checks} checks passed, {len(errors)} failed.")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
