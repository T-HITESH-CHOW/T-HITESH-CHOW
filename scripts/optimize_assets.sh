#!/usr/bin/env bash
# Re-optimise every GIF in assets/ in place with gifsicle (-O3 + lossy).
#
#   bash scripts/optimize_assets.sh [lossy]
#
# Default lossy level is 80. Pass 0 for a lossless -O3 pass.
# If gifsicle is not installed the script explains how to get it and exits without changes.
set -euo pipefail
cd "$(dirname "$0")/.."

LOSSY="${1:-80}"
GS="$(command -v gifsicle || true)"
[ -z "$GS" ] && [ -x /tmp/gifsicle_pkg/usr/bin/gifsicle ] && GS=/tmp/gifsicle_pkg/usr/bin/gifsicle
if [ -z "$GS" ]; then
  echo "gifsicle not found."
  echo "  Debian/Ubuntu/Kali: download the package without root and extract it:"
  echo "    cd /tmp && apt-get download gifsicle && dpkg-deb -x gifsicle_*.deb /tmp/gifsicle_pkg"
  echo "  Then re-run this script (it picks up /tmp/gifsicle_pkg/usr/bin/gifsicle)."
  exit 1
fi

shopt -s globstar nullglob
for f in assets/**/*.gif; do
  before=$(stat -c%s "$f")
  tmp="${f%.gif}.opt.gif"
  if [ "$LOSSY" = "0" ]; then
    "$GS" -O3 -o "$tmp" "$f"
  else
    "$GS" -O3 --lossy="$LOSSY" -o "$tmp" "$f"
  fi
  after=$(stat -c%s "$tmp")
  if [ "$after" -lt "$before" ]; then
    mv "$tmp" "$f"
    echo "$f: $((before/1024)) KB -> $((after/1024)) KB"
  else
    rm -f "$tmp"
    echo "$f: $((before/1024)) KB (already optimal)"
  fi
done
