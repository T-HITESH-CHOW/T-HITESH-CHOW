# Profile assets and live data

GitHub profile README for **Hitesh Talapanani** (`T-HITESH-CHOW`).

The uploaded `assets/hero.svg` is the design source. It is never modified.
Every other asset follows the banner: matte black `#060607`, off-white
`#EDE7DE`, crimson `#D3122C`, muted grey `#8A8B8F`, Helvetica/Arial bold
uppercase headings and monospace labels, thin lines, sharp clipped-corner
panels and slow SMIL motion.

## Assets

| File | Size | Purpose |
| --- | --- | --- |
| `hero.svg` | 1600 x 460 | Uploaded banner, unchanged |
| `quotes.svg` | 1600 x 626 | Uploaded closing statement, unchanged |
| `h-socials.svg`, `h-work.svg`, `h-stack.svg`, `h-live.svg` | 1600 x 92 | Section headings |
| `about.svg` | 1600 x 360 | One banner-style About block with heading, intro, paragraphs and current focus |
| `divider.svg` | 1600 x 30 | Divider with a slow crimson light pass |
| `social-*.svg` | variable x 46 | Horizontal graphite pills: 3D metal icon on the left and label on the right |
| `stack.svg` | 1200 x 300 | Compact stack board: five category labels with scrolling tool-chip rows |
| `work-*.svg` | 590 x 248 | Project cards in a two-column grid: art band, name, description, footer stats and live status |
| `live-stats.svg` | 1200 x 680 | Live statistics, contribution heatmap, languages and recent commits |

All motion uses SMIL inside local SVG files. When an animation is not
supported, the static frame is shown. No scripts, external fonts or
third-party image services are used.

Monochrome brand marks come from Simple Icons (CC0) and Iconify (MDI, Remix,
Octicons). Tools without an open monochrome mark (Nmap, SQLmap, Nuclei,
Subfinder, FFUF, Gobuster) use original geometric monograms. Icon data lives
in `scripts/icons.json`.

## Live updates

- `data/projects.json` holds project order, descriptions and optional
  `manual_status` for projects without a public repository. The generated
  `data/live.json` stores repo language, stars, forks and push date for the cards.
- `scripts/update_live.py` fetches the public GitHub profile, repositories,
  repository languages, recent commits and the contribution calendar
  (GraphQL). It writes `data/live.json` and rebuilds all SVGs.
- Status is derived from repository data: archived, pushed today, updated
  within 30 days, last update date, or no public repository. No invented
  status or numbers.
- On API errors or rate limits, each failed part reuses the last good data in
  `data/live.json`. If no data exists, the SVG shows an unavailable message.
- `.github/workflows/update-profile.yml` runs on every push to `main`, on a
  15-minute schedule (for commits in other repositories) and on manual
  dispatch. It commits changed `data/live.json` and `assets/*.svg` only; when
  the data is the same it keeps the old sync time and makes no commit.
- `.github/workflows/validate-profile.yml` checks the README, asset set,
  fixed banner hashes, SVG safety, size budgets and data files.

## Build and check

```bash
GITHUB_TOKEN=$(gh auth token) python3 scripts/update_live.py
python3 scripts/generate_assets.py   # rebuild SVGs from cached data only
python3 scripts/validate_assets.py
python3 scripts/inspect_media.py
```
