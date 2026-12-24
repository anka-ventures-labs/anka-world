#!/bin/sh
# build.sh WORK: the taxi's folder, which holds only what differs from the Limo Green and builds on the installed one. Run it again whenever that has been built anew.
# The taxi is first built whole in the outside folder WORK by the Limo's recipe, for its traced shade. PYTHON and BLENDER as in tools/vehicles/README.md.
# BASE and ASSET name the two folders if they are not those in assets/cars. They must lie side by side.
set -e
here=$(cd "$(dirname "$0")" && pwd); engine=$here/../../..; car=$here/../vinfast_limo
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1"; WORK=$(cd "$1" && pwd); export WORK CAR=vinfast_limo_taxi PYTHONPATH=$car:$car/measure:$engine/tools
out=${ASSET:-$engine/assets/cars/vinfast_limo_taxi}; base=${BASE:-$engine/assets/cars/vinfast_limo}; P=${PYTHON:-python3}
[ -f "$WORK/shape.npz" ] || "$P" "$car/shape.py"
"$P" "$car/trim.py"
ASSET=$WORK/whole "$P" "$car/export.py"
cd "$engine"
"$P" -m tools.vehicles.variant "$WORK/whole" "$base" "$out" '*_decal' '*_signal'
"$P" -m tools.vehicles.far "$out"
