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
# Far away the walls of the shut lines would only stick out through the paint, and the black faces through the bright bars.
cd "$here/../../.."
${PYTHON:-python3} -m tools.vehicles.far "$ASSET" --small 45 --worst 18 --without grille,black --keep body_face,body_chrome,body_silver,body_turn-fl,body_turn-fr,body_turn-rl,body_turn-rr --loose
