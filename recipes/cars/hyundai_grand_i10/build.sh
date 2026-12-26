#!/bin/sh
# build.sh WORK: the Hyundai Grand i10 from its measurements, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md. ASSET: where the result goes.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1" && cd "$1"
export WORK=$PWD ASSET=${ASSET:-$here/../../../assets/cars/hyundai_grand_i10} PYTHONPATH=$here:$here/measure:$here/../../../tools
${PYTHON:-python3} "$here/shape.py"
${PYTHON:-python3} "$here/trim.py"
${PYTHON:-python3} "$here/export.py"
# The two light copies for traffic farther off.
cd "$here/../../.."
${PYTHON:-python3} -m tools.vehicles.far "$ASSET"
