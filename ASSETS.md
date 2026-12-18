# Golden Earth — profile assets

GitHub profile README for **Hitesh Talapanani** (`T-HITESH-CHOW`, shown as `HITESH_CHOW`).
The design is a light Japanese editorial identity: warm ivory and antique paper,
muted gold accents, warm brown and deep espresso ink. Every asset is an original
animated SVG built by `scripts/build_svg.py`. Motion is CSS/SMIL only.

## Visual identity

| Role | Hex |
| --- | --- |
| Warm ivory | `#F5F0E6` |
| Antique paper | `#E9DFC9` |
| Muted gold | `#B89A5A` |
| Warm brown | `#80664A` |
| Deep espresso | `#332A22` |
| Soft charcoal | `#49433B` |
| Seal accent (small) | `#A35D3F` |

Type: **Shippori Mincho** (serif headings), **Zen Kaku Gothic New** (sans
descriptions), **JetBrains Mono** (technical labels). All text is converted to
outlines with fontTools, so the SVGs render the same everywhere.

## Assets

| File | Size | Purpose | Motion |
| --- | --- | --- | --- |
| `hero.svg` | 1200 × 460 | Samurai silhouette under a muted gold sun, misty mountains, torii, pine, sakura; name, seal and role | Sun glow, ring spin, mist drift, pine and sakura sway, falling petals, gold particles, birds, samurai breathing, text rise |
| `divider.svg` | 1200 × 48 | Ornamental separator with the personal crest (sun, mountain, water) | Line draw, crest breathing |
| `social-*.svg` | variable × 44 | GitHub, LinkedIn, Gmail and Instagram pills in espresso on paper with gold rim | Staggered rise |
| `h-projects.svg`, `h-tools.svg` | 1200 × 62 | Section headings with the crest and a gold rule | Rise, line draw |
| `repo-reconx.svg` | 590 × 300 | RECONX v0.3.0 — topographic contours and connected nodes | Dashed data links, node pulse rings |
| `repo-honeytrace.svg` | 590 × 300 | HONEYTRACE v1.0.0 — honeycomb cells and a minimal bee | Cell glow, bee hover, dashed flight path |
| `repo-redfence.svg` | 590 × 300 | REDFENCE (in development) — shield, circuit traces and fence lines | Shield glow, trace flow, orbit ring |
| `tools.svg` | 1200 × 110 | Two-row tool chip marquee with monochrome marks | Opposite-direction loops with soft edge fade |
| `footer.svg` | 1200 × 210 | Closing golden-earth landscape: low sun, pine, torii, small samurai | Mist drift, pine sway, petals, particles, birds |

## Build and check

```bash
work/.venv/bin/python scripts/build_svg.py
work/.venv/bin/python scripts/inspect_media.py
work/.venv/bin/python scripts/validate_assets.py
```

The workflow `.github/workflows/validate-profile.yml` rebuilds the assets on push
and fails if the committed files differ from the script output.
