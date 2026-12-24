#!/bin/sh
# build.sh WORK: the VF 3 from its measurements, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md. ASSET: where the result goes.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1" && cd "$1"
export WORK=$PWD ASSET=${ASSET:-$here/../../../assets/cars/vinfast_vf3}
${PYTHON:-python3} "$here/body.py"
${PYTHON:-python3} "$here/export.py"
${PYTHON:-python3} "$here/cabexport.py"
cd "$here/../../.."
${PYTHON:-python3} -m tools.vehicles.far "$ASSET"
