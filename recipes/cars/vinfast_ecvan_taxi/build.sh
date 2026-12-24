#!/bin/sh
# build.sh WORK: the delivery van's folder, which holds only what differs from the EC Van and builds on the installed one. Run it again whenever that has been built anew.
# It is first built whole in the outside folder WORK by the van's recipe, for its traced shade. PYTHON and BLENDER as in tools/vehicles/README.md.
# BASE and ASSET name the two folders if they are not those in assets/cars. They must lie side by side.
set -e
here=$(cd "$(dirname "$0")" && pwd); engine=$here/../../..; car=$here/../vinfast_ecvan
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1"; WORK=$(cd "$1" && pwd); export WORK CAR=vinfast_ecvan_taxi PYTHONPATH=$car:$car/measure:$engine/tools
out=${ASSET:-$engine/assets/cars/vinfast_ecvan_taxi}; base=${BASE:-$engine/assets/cars/vinfast_ecvan}; P=${PYTHON:-python3}
[ -f "$WORK/shape.npz" ] || "$P" "$car/shape.py"
"$P" "$car/body.py"
ASSET=$WORK/whole "$P" "$car/export.py"
cd "$engine"
"$P" -m tools.vehicles.far "$WORK/whole" --small 70 --worst 24 --paint 5 --without silver,metal,reflector --keep body_within,body_band,body_lime,body_dark,body_decal,door-fl_band,door-fl_lime,door-fl_decal,door-fr_band,door-fr_lime,door-fr_decal --loose --under 20 --cell 130
"$P" -m tools.vehicles.variant "$WORK/whole" "$base" "$out" '*_decal' '*_dark' '*_band' '*_lime'
