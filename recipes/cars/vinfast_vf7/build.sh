#!/bin/sh
# build.sh WORK [fast] builds the VF 7 from measured lines. Set ASSET for the output folder.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
[ -n "${1:-}" ] || { sed -n 2p "$0"; exit 1; }
mode=${2:-}
case "$mode" in ""|fast|kept) ;; *) echo "Expected fast, kept, or no argument" >&2; exit 1 ;; esac
mkdir -p "$1"
WORK=$(cd "$1" && pwd)
ATUM=$(cd "${ATUM:-$here/../../..}" && pwd)
if [ "$mode" = fast ]; then
    : "${ASSET:=$WORK/preview/vinfast_vf7}"
fi
: "${ASSET:=$ATUM/assets/cars/vinfast_vf7}"
mkdir -p "$ASSET"
ASSET=$(cd "$ASSET" && pwd)
export WORK ATUM ASSET MEASURED="$here/measured"
python=${PYTHON:-python3}

cp "$here"/*.py "$here"/ras.c "$here"/measure/*.py "$WORK"
for f in marks traces lines3 outlines cabin leans; do cp "$here/measured/$f.json" "$WORK"; done
cp "$here/measured/cameras.json" "$WORK/cam0.json"
cp "$here/measured/points.json" "$WORK/cam0_pts.json"
cd "$WORK"
for step in skins body check lines_cab; do
    echo "== $step"
    "$python" "$step.py"
done
"$python" export.py "$mode"
"$python" cabexport.py "$mode"
"$python" "$ATUM/tests/vf7.py" "$ASSET"
if [ "$mode" != fast ]; then
    cd "$ATUM"
    "$python" -m tools.vehicles.far "$ASSET" --far-limit .00065
fi
