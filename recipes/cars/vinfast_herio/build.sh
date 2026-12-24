#!/bin/sh
# build.sh WORK: the Herio's folder, which holds only what differs from the VF 5 and builds on the installed one. Run it again whenever that has been built anew.
# The Herio is first built whole in the outside folder WORK by the VF 5's recipe, for its traced shade. PYTHON and BLENDER as in tools/vehicles/README.md.
# BASE and ASSET name the two folders if they are not those in assets/cars. They must lie side by side.
set -e
here=$(cd "$(dirname "$0")" && pwd); engine=$here/../../..
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1"; WORK=$(cd "$1" && pwd); export WORK CAR=vinfast_herio
out=${ASSET:-$engine/assets/cars/vinfast_herio}; base=${BASE:-$engine/assets/cars/vinfast_vf5}; P=${PYTHON:-python3}
cd "$here/../vinfast_vf5"
"$P" body.py
ASSET=$WORK/whole "$P" export.py
cd "$engine"
"$P" -m tools.vehicles.far "$WORK/whole" 6000 --small 50 --paint 5 --without gap,metal
"$P" -m tools.vehicles.variant "$WORK/whole" "$base" "$out" name_chrome 'post_*' 'sign_*' 'wheel-*_cover' 'wheel-*_black' 'wheel-*_rubber' --without 'wheel-*_rim,wheel-*_metal,wheel-*_chrome'
