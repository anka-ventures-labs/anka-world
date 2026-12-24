#!/bin/sh
# build.sh WORK: the EC Van from its measurements, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md. ASSET: where the result goes.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1" && cd "$1"
export WORK=$PWD ASSET=${ASSET:-$here/../../../assets/cars/vinfast_ecvan} PYTHONPATH=$here:$here/measure:$here/../../../tools
${PYTHON:-python3} "$here/shape.py"
${PYTHON:-python3} "$here/body.py"
${PYTHON:-python3} "$here/export.py"
# Without the dark insides and the skin under the panels daylight would show in the light copy, through arches and shut lines.
cd "$here/../../.."
${PYTHON:-python3} -m tools.vehicles.far "$ASSET" --small 70 --worst 24 --paint 5 --without silver,metal,reflector --keep body_within --loose --under 20 --cell 130
