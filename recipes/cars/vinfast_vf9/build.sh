#!/bin/sh
# From the measured lines to the files the game reads. ASSET names the folder; the traced shade needs Blender (BLENDER).
set -e
cd "$(dirname "$0")"
export ENGINE="$(cd ../../.. && pwd)"
export ASSET="${ASSET:-$ENGINE/assets/cars/vinfast_vf9}"
export TMP_BAKE="${TMP_BAKE:-$(mktemp -d)/bake}"
"${PYTHON:-python3}" export.py "$@"
cd "$ENGINE"
"${PYTHON:-python3}" -m tools.vehicles.far "$ASSET"
