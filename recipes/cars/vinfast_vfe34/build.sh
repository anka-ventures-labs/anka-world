#!/bin/sh
# Builds the VF e34 in a folder of your choice:  PYTHON=... BLENDER=... sh recipes/cars/vinfast_vfe34/build.sh ~/vfe34-build
# Leaves asset/ (private) and asset_taxi/ (Hanoi's cyan taxi). SAMPLES sets how fine the shade is traced. Needs no photograph.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); export WORK=$(mkdir -p "$1" && cd "$1" && pwd)
export PYTHONPATH="$HERE:$HERE/measure"
P=${PYTHON:-python3}
"$P" "$HERE/shape.py"
for KIND in "" taxi; do
  if [ -n "$KIND" ]; then export TAXI=1 ASSET="$WORK/asset_taxi"; else export TAXI=0 ASSET="$WORK/asset"; fi
  "$P" "$HERE/body.py"
  "$P" "$HERE/export.py"
  "$P" "$HERE/farther.py" "$ASSET"
done
