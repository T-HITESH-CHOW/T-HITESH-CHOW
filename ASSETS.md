# Crimson Maple — profile assets

GitHub profile README for **Hitesh Talapanani** (`T-HITESH-CHOW`, shown as `HITESH_CHOW`).
The visual direction comes from the uploaded painting of a golden-armoured knight
resting in a crimson maple tree above a misty teal valley. The README structure
is unchanged; only the artwork and its styling changed.

## Visual identity

| Role | Hex |
| --- | --- |
| Warm ivory | `#F5EEE1` |
| Antique parchment | `#EADFCB` |
| Sandstone | `#D8C3A0` |
| Muted gold | `#B8934F` |
| Warm brown | `#7A5A44` |
| Deep espresso (text) | `#33241E` |
| Crimson maple | `#A73B43` |
| Deep crimson | `#7C2732` |
| Soft rose | `#CE6A6A` |
| Misty teal | `#4F7078` |

Type: **Shippori Mincho** (serif headings), **Zen Kaku Gothic New** (sans
descriptions), **JetBrains Mono** (technical labels). All text is converted to
outlines with fontTools, so the SVGs render the same everywhere.

## Assets

| File | Size | Purpose | Motion |
| --- | --- | --- | --- |
| `hero.svg` | 1200 × 560 | Banner: the uploaded painting in an arched gold window, name, seal and role on warm parchment with an enso ring, teal mountains, torii, maple branch and drifting red leaves | Text rise, warm glow pulse, branch sway, falling maple leaves, gold dust, mist drift, birds |
| `divider.svg` | 1200 × 48 | Ornamental separator with the crest (crimson sun, gold mountain, teal water) | Line draw, crest breathing |
| `social-*.svg` | variable × 44 | GitHub, LinkedIn, Gmail and Instagram pills in espresso on parchment with gold double rim and a crimson dot | Staggered rise |
| `h-projects.svg`, `h-tools.svg` | 1200 × 62 | Section headings with the crest and a gold rule | Rise, line draw |
| `repo-reconx.svg` | 590 × 300 | RECONX v0.3.0 — topographic contours, compass rose and connected nodes | Dashed links, node pulses, wave pattern |
| `repo-honeytrace.svg` | 590 × 300 | HONEYTRACE v1.0.0 — honeycomb cells in honey gold and one crimson cell, with a minimal bee | Cell glow, bee hover, dashed flight path |
| `repo-redfence.svg` | 590 × 300 | REDFENCE (in development) — crimson lacquer shield with gold rim, circuit traces and fence lines | Shield glow, trace flow, orbit ring |
| `tools.svg` | 1200 × 110 | Two-row tool chip marquee with monochrome marks on parchment chips | Opposite-direction loops with soft edge fade |
| `footer.svg` | 1200 × 220 | Closing landscape: crimson maple tree, low gold sun, misty teal mountains, torii and falling leaves | Mist drift, tree sway, leaves, gold dust, birds |

The banner painting is stored as `tools/hero-art.jpg` (optimized from the
uploaded PNG) and embedded in `hero.svg`. The uploaded image is used directly,
only resized and framed.

## Build and check

```bash
work/.venv/bin/python scripts/build_svg.py
work/.venv/bin/python scripts/inspect_media.py
work/.venv/bin/python scripts/validate_assets.py
```

The workflow `.github/workflows/validate-profile.yml` rebuilds the assets on push
and fails if the committed files differ from the script output.
