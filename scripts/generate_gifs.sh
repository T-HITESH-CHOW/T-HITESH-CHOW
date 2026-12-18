#!/usr/bin/env bash
# Regenerate every THE LAST CROWN profile asset from the key-art plates.
#
#   bash scripts/generate_gifs.sh
#
# Requirements: ffmpeg, python3, gifsicle (optional, strongly recommended for GIF size).
# The script creates work/.venv on first run and installs Pillow, NumPy, fontTools, CairoSVG.
# Inputs:  assets/keyart/*.jpg (generated key art), tools/fonts/*.ttf (OFL), tools/icons/*
# Outputs: assets/** (GIF loops, MP4 sources, PNG posters, SVG buttons and headings)
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-work/.venv/bin/python}"
if [ ! -x "$PY" ]; then
  python3 -m venv work/.venv
  work/.venv/bin/pip install --quiet pillow numpy fonttools cairosvg
  PY=work/.venv/bin/python
fi

command -v ffmpeg >/dev/null || { echo "ffmpeg is required"; exit 1; }
if ! command -v gifsicle >/dev/null && [ ! -x /tmp/gifsicle_pkg/usr/bin/gifsicle ]; then
  echo "note: gifsicle not found; GIFs will be larger. Install gifsicle or set GIFSICLE=/path/to/gifsicle."
fi

echo "== 1/4 vector parts (social buttons + section headings) =="
"$PY" scripts/build_svg.py

echo "== 2/4 animated graphics (tools orbit + technology stack) =="
"$PY" scripts/render_graphics.py all

echo "== 3/4 cinematic scenes (hero, projects, footer) =="
"$PY" scripts/render_cinematic.py all

echo "== 4/4 inspect + validate =="
"$PY" scripts/inspect_media.py
"$PY" scripts/validate_assets.py
