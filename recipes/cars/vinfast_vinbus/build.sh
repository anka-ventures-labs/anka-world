#!/bin/sh
# build.sh WORK: the bus from its measured numbers into assets/cars/vinfast_vinbus, or into ASSET. WORK is a folder outside the repository.
# PYTHON and BLENDER as in tools/vehicles/README.md. marks.py need not run again: what it solved lies in measured/.
set -e
here=$(cd "$(dirname "$0")" && pwd); engine=$here/../../..
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1"; WORK=$(cd "$1" && pwd); export WORK
ASSET=${ASSET:-$engine/assets/cars/vinfast_vinbus}; export ASSET; P=${PYTHON:-python3}
cd "$here"
"$P" body.py
SAMPLES=${SAMPLES:-96} "$P" export.py
cd "$engine"
"$P" -m tools.vehicles.far "$ASSET"
