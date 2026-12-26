#!/bin/sh
# overlay.sh CAR WORK VIEW VIEW ...: outlines of a built car (WORK/body.pkl) on its photographs, for the relief cars whose recipe has measure/look.py (Limo, Minio, Morning, i10, Vios, CX-5, EC Van).
# PHOTOS is the folder of the pictures; VIEW is a name in measured/cameras.json. Writes WORK/o_VIEW.jpg: photograph, model, model's edges in red on the photograph, half and half. Not for git.
set -e
car=$1; WORK=$(cd "$2" && pwd); shift 2; export WORK; here=$ENGINE/recipes/cars/$car
cd "$WORK"
for view in "$@"; do PYTHONPATH=$here:$here/measure:$PYTHONPATH "$PYTHON" "$here/measure/look.py" "o_$view.jpg" "$view" body; done
