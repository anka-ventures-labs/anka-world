#!/bin/sh
# build.sh WORK: the car from its lines, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2p "$0"; exit 1; }
mkdir -p "$1" && cd "$1"
export WORK=$PWD
[ -f "$here/measured/lines.json" ] && cp "$here/measured/lines.json" . || ${PYTHON:-python3} "$here/draft.py"
for step in body export cabexport; do echo "== $step"; ${PYTHON:-python3} "$here/$step.py"; done
