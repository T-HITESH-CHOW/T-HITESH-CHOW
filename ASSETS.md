# THE LAST CROWN — asset pipeline

This repository renders the GitHub profile README of **Hitesh Talapanani**
(`T-HITESH-CHOW`). The layout follows the reference profile
(`jahanzaibmir/jahanzaibmir`): full-width hero banner, rounded social row,
two-column project cards, tools section, technology stack strip, closing scene.
All artwork and animation are original.

> Story: a lone armoured knight rests beneath the crimson autumn trees and guards one
> promise — to return with a crown. In the profile it stands for discipline, loyalty,
> protection and the long cybersecurity path: **build, break, defend**.

## Visual identity palette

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

Type: **Cinzel** for titles, **JetBrains Mono** for technical labels, **Inter** for
descriptions (all SIL Open Font License, from Google Fonts). All SVG text is
converted to outlines, so GitHub renders it without the fonts installed.

## Asset generation workflow

```
assets/keyart/*.jpg        cinematic key art plates (generated for this profile)
tools/fonts/*.ttf          Cinzel, JetBrains Mono, Inter (OFL)
tools/icons/*              real product marks (see licences below)

scripts/build_svg.py       social pills + section headings (text → SVG paths)
scripts/render_cinematic.py hero, RECONX, HONEYTRACE, footer loops:
                              plate-locked framing + parallax fog & clouds + falling
                              leaves + embers + additive light sources (sun, lanterns,
                              crown) + sweeping watchtower beam + Cinzel/Inter overlays
scripts/render_graphics.py tools orbit (royal crest + 12 orbiting logos, 3 speeds) and
                              technology stack marquee (chips with brand logos)
scripts/generate_gifs.sh   one-command rebuild of every asset
scripts/optimize_assets.sh gifsicle `-O3 --lossy` pass over all GIFs
scripts/inspect_media.py   dimensions, frames, fps, duration, size, GIF loop-seam metric
scripts/validate_assets.py required files, README references, section order, budgets,
                              SVG safety, link formats (CI: .github/workflows/validate-profile.yml)
```

Rebuild everything:

```bash
bash scripts/generate_gifs.sh
bash scripts/optimize_assets.sh        # optional second pass with gifsicle
python3 scripts/validate_assets.py
```

Encoding rules (in `scripts/render_cinematic.py` and `scripts/render_graphics.py`):

* Key-art plates are framed with a **locked camera** in the GIFs so unchanged pixels stay
  identical between frames; this keeps GIF inter-frame compression efficient. Depth and
  movement come from the animated layers above the plate. The MP4 sources carry the same
  motion at full canvas resolution and `-crf 19`.
* Every loop is **seamless**: particle wrap counts, fog/cloud drift, light pulses and
  orbit rotations all complete whole cycles per loop.
* FFmpeg builds an optimal palette (`palettegen`, `paletteuse`, no dither, rectangle diff),
  then gifsicle `-O3 --lossy` strips redundant pixels. Colours are limited per asset
  (96–128) to keep each GIF small enough for mobile.

## Asset inventory

| Asset | Layout | Loop | Notes |
| --- | --- | --- | --- |
| `assets/hero/hero-loop.gif` | 1024×400 | 6.0 s @ 10 fps | Knight resting beneath the crimson tree, castle, sunset, falling leaves, drifting fog and clouds, gold title block |
| `assets/hero/source.mp4`, `poster.png` | 1280×500 | 6.0 s @ 10 fps | H.264 source and static poster fallback |
| `assets/projects/reconx/reconx.gif` | 590×366 | 7.0 s @ 12 fps | **RECONX — The Watchtower**: crimson scanning beam sweep, lantern pulse, valley fog, embers; card panel baked in |
| `assets/projects/honeytrace/honeytrace.gif` | 590×366 | 7.0 s @ 12 fps | **HONEYTRACE — The Forbidden Fortress**: flickering crimson lanterns, rolling mist, embers |
| `assets/projects/*/source.mp4`, `poster.png` | 1280×492 | 7.0 s @ 12 fps | Widescreen artwork source and poster |
| `assets/tools/armoury.gif` | 1200×420 | 8.0 s @ 12 fps | Royal crest medallion + 12 real logos on 3 orbits (2× clockwise inner, 1× counter-clockwise middle, 1× clockwise outer), crimson/silver/gold trails, particles |
| `assets/stack/technology-strip.gif` | 1200×78 | 14.0 s @ 10 fps | Gently scrolling technology chips with brand logos and edge fade |
| `assets/footer/final-oath.gif` | 1024×344 | 6.0 s @ 10 fps | Knight, crimson tree, distant castle, glowing crown, leaves, mist, closing text |
| `assets/footer/source.mp4`, `poster.png` | 1280×430 | 6.0 s @ 10 fps | Source and poster |
| `assets/social/icons/*.svg` | h 46 | 0.7 s fade-in | LinkedIn, Instagram, X, Gmail, GitHub pills (real marks, outlined labels) |
| `assets/headings/*.svg` | 1200×58 | 1.4 s line draw | Projects, Tools, Technology Stack headings |

## Key-art sourcing and licences

* **Key art (hero, RECONX, HONEYTRACE, footer)** was generated specifically for this
  profile from written scene prompts built on the knight reference supplied by the profile
  owner (fallen knight in battle-worn silver plate, crimson autumn tree, misty mountains,
  dark stone castles, warm sunset, red leaves). It is original, unwatermarked and not
  copied from the reference profile. No third-party stock footage was used.
* **Stock sources checked and not used:** Pexels, Pixabay, Mixkit and Videvo offer free
  stock clips, but none can keep the same knight, armour, cape and crimson-tree world
  across five scenes, so custom key art was used instead (the brief prefers
  custom-created assets when consistency matters). If stock clips are added later, record
  source URL + licence here and keep the same palette.
* **Fonts:** Cinzel, JetBrains Mono, Inter — SIL Open Font License 1.1
  (https://github.com/google/fonts).
* **Platform/tool logos:** Simple Icons (CC0 1.0, https://simpleicons.org), VS Code icon
  from Devicon (MIT, https://devicon.dev), Nmap logo from nmap.org, Nuclei mark from
  projectdiscovery/nuclei (MIT). All logos remain trademarks of their owners and are used
  only to identify the tools.
* **Knight reference image:** supplied by the profile owner for visual direction.

## GitHub rendering notes

* README uses standard `<img>` tags with GIFs (auto-loop, no JavaScript, no MP4 embedding).
* Raw URLs point to this repository with a `?v=N` cache-buster; bump it after regenerating
  an asset so GitHub's camo cache refreshes.
* Every text layer is outlined; nothing depends on web fonts or scripts at render time.
* Two project cards sit in one centred `<p>` at `width="49%"` each, matching the
  reference layout. On narrow screens they scale down together.
