#!/bin/sh
# build.sh WORK [fast]: the car from what was measured, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md, ASSET for where it goes.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1"
cp "$here"/*.py "$here"/ras.c "$here"/measure/*.py "$1"
for f in marks traces lines3 outlines cabin leans; do cp "$here/measured/$f.json" "$1"; done
cp "$here/measured/cameras.json" "$1/cam0.json"; cp "$here/measured/points.json" "$1/cam0_pts.json"
export ATUM="${ATUM:-$here/../../..}" MEASURED="$here/measured" WORK="$1"
cd "$1"
for step in skins body lines_cab "export $2" "cabexport $2"; do echo "== $step"; ${PYTHON:-python3} ${step%% *}.py $(case $step in *\ *) echo ${step#* };; esac); done
