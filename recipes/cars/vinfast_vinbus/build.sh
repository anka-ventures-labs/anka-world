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
# The far copy comes from a plainer bus, whose large panels are drawn in few triangles from the start.
"$P" body.py plain
ASSET=$WORK/plain SAMPLES=${SAMPLES:-64} "$P" export.py plain
cd "$engine"
"$P" -m tools.vehicles.far "$WORK/plain" 6000 --small 120 --worst 48 --paint 3 --without rail,bowl,seat,within,lining,floor,saloon,metal,hub --keep body_paint,body_black,body_skirt,body_stripe,body_matrix
cp "$WORK/plain/far.glb.bin" "$ASSET/far.glb.bin"
