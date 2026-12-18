# THE LAST CROWN — profile assets

GitHub profile README for **Hitesh Talapanani** (`T-HITESH-CHOW`).
The layout follows the reference profile (`jahanzaibmir/jahanzaibmir`): full-width
animated banner, rounded social pills, two-column project cards, animated tools
marquee and a panoramic closing scene. Every asset is an original animated SVG in
the same minimal flat-vector style, drawn with the medieval knight identity.

## Visual identity

| Role | Hex |
| --- | --- |
| Background | `#0B0A0A` |
| Surface | `#151313` |
| Dark stone | `#211C1B` |
| Crimson | `#982B38` |
| Deep crimson | `#5D1723` |
| Antique gold | `#C9A45C` |
| Silver | `#C4C6CA` |
| Muted text | `#A8A09A` |
| Primary text | `#F2EDE7` |

Type: **Cinzel Regular** for titles, **JetBrains Mono Medium** for technical labels,
**Inter Regular** for descriptions. Only regular weights are used — the banner has no
bold text, no tagline and no quote; the footer has no text at all. All type is converted
to outlines with fontTools, so GitHub shows the exact lettering without the fonts installed.

## Asset manifest

| Asset | ViewBox | Motion |
| --- | --- | --- |
| `assets/banner.svg` | 1200×440 | drifting cloud, two parallax mist layers, twinkling stars, pulsing sun glow, 26 falling leaves, fading name block |
| `assets/social-{linkedin,instagram,x,gmail,github}.svg` | h 44 | fade-in pill, brand icon, outlined label |
| `assets/h-projects.svg`, `assets/h-tools.svg` | 1200×56 | line draw + fade-in (dark theme) |
| `assets/h-projects-light.svg`, `assets/h-tools-light.svg` | 1200×56 | same headings in ink for light theme, selected with `<picture>` |
| `assets/repo-reconx.svg` | 590×248 | **RECONX — The Watchtower**: rotating crimson scanning beam, pulsing signal rings, drifting mist, stars |
| `assets/repo-honeytrace.svg` | 590×248 | **HONEYTRACE — The Forbidden Fortress**: flickering crimson lanterns and gate glow, two drifting mist layers, stars |
| `assets/tools.svg` | 1200×118 | two counter-scrolling rows of tool chips (CSS marquee, edge fade) |
| `assets/footer.svg` | 1200×190 | twinkling stars, two drifting mist layers, 16 falling leaves, pulsing crown glow |

All loops are seamless: SMIL translate/rotate values return to their start, CSS
keyframes repeat, and falling leaves start and end outside the frame.

## Pipeline

```
tools/fonts/         Cinzel-Regular, Inter-Regular, JetBrainsMono-Medium (SIL OFL)
tools/icons/         Simple Icons SVG paths (CC0) used for platform + tool marks
tools/icons_b64/     96 px raster marks (Nmap, Nuclei, VS Code) embedded as data URIs
scripts/build_svg.py builds every SVG in assets/
scripts/inspect_media.py   lists each asset with viewBox, animation count and size
scripts/validate_assets.py checks files, README refs/order, SVG safety, motion and budgets
.github/workflows/validate-profile.yml  rebuilds and validates on every push
```

Rebuild and verify:

```bash
python3 -m venv work/.venv
work/.venv/bin/pip install fonttools
work/.venv/bin/python scripts/build_svg.py
work/.venv/bin/python scripts/inspect_media.py
python3 scripts/validate_assets.py
```

## Sourcing and licences

* All scenes (banner, watchtower card, fortress card, footer) are original vector artwork
  drawn in `scripts/build_svg.py`, based on the knight reference image supplied by the
  profile owner (resting knight in silver plate beneath a crimson autumn tree).
* No stock footage or third-party art was used.
* Fonts: Cinzel, JetBrains Mono, Inter — SIL Open Font License 1.1 (Google Fonts).
* Tool and platform logos: Simple Icons (CC0 1.0), VS Code mark from Devicon (MIT),
  Nmap mark from nmap.org, Nuclei mark from projectdiscovery/nuclei (MIT). All logos stay
  the property of their owners and are used only to identify the tools.
* The previous GIF/MP4 artwork and its scripts were removed in this rebuild and remain in
  git history.

## GitHub notes

* README uses standard `<img>` tags with SVG sources (no JavaScript, no MP4, no GIF).
* Motion is CSS/SMIL inside the SVG, matching the reference implementation, and renders in
  GitHub's image proxy as an animated image.
* Elements that fade or draw in are visible by default, so they still render if animation
  is disabled.
* `?v=N` cache-busters on the raw URLs refresh GitHub's image cache after a rebuild.
