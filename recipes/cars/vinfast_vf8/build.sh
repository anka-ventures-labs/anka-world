#!/bin/sh
# build.sh WORK [quick]: the car from its measured lines, in the outside folder WORK; the files for the game land in WORK/asset, or in ASSET.
# PYTHON and BLENDER as in tools/vehicles/README.md. `quick` leaves the traced light out.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2,3p "$0"; exit 1; }
mkdir -p "$1" && cd "$1"
export WORK=$PWD PYTHONDONTWRITEBYTECODE=1
for step in sheets body; do echo "== $step"; ${PYTHON:-python3} "$here/$step.py"; done
${PYTHON:-python3} "$here/export.py" ${2:-}
if [ "${2:-}" = quick ]; then fast=fast; else fast=; fi
${PYTHON:-python3} "$here/cabin.py" $fast
cd "$here/../../.."
${PYTHON:-python3} -m tools.vehicles.far "${ASSET:-$WORK/asset}"
