#!/bin/sh
# fit_car.sh CAR WORK: the hull of a relief car alone (a minute), then how far its traced seams lie from where they were traced in each photograph, as WORK/seen.json for seams_compare.py.
set -e
car=$1; mkdir -p "$2"; WORK=$(cd "$2" && pwd); export WORK; here=$ENGINE/recipes/cars/$car
cd "$WORK"; export PYTHONPATH=$here:$here/measure:$PYTHONPATH
"$PYTHON" "$here/shape.py" > shape.log 2>&1; grep "^hull without" shape.log | cut -c1-100
"$PYTHON" "$KEEP/seams_seen.py" "$car" shape.npz seen.json
