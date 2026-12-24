#!/bin/sh
# build.sh WORK: the Minio Green from its measurements, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md. ASSET: where the result goes.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1" && cd "$1"
export WORK=$PWD ASSET=${ASSET:-$here/../../../assets/cars/vinfast_minio} PYTHONPATH=$here:$here/measure:$here/../../../tools
${PYTHON:-python3} "$here/shape.py"
${PYTHON:-python3} "$here/trim.py"
${PYTHON:-python3} "$here/export.py"
# Without the dark insides and the skin under the panels daylight would show in the light copy, through arches and shut lines.
cd "$here/../../.."
${PYTHON:-python3} -m tools.vehicles.far "$ASSET" --small 60 --worst 18 --keep body_chrome,body_within --loose --under 20 --cell 70
