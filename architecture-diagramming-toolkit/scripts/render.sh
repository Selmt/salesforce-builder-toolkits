#!/usr/bin/env bash
# Render a Mermaid file to PNG to check syntax and layout before sharing or importing into Lucid.
#   scripts/render.sh path/to/diagram.mmd [width]
set -euo pipefail
in="$1"; width="${2:-1800}"
npx -y @mermaid-js/mermaid-cli@11 -i "$in" -o "${in%.mmd}.png" -w "$width" -b white
echo "${in%.mmd}.png"
