#!/bin/sh
# build.sh WORK [measure PHOTOGRAPHS]: the car from its measured lines, in the outside folder WORK; the finished files go to WORK/asset. PYTHON as in tools/vehicles/README.md.
# With `measure` first the cameras and lines, from the folder that holds the pictures of photographs.json.
set -e
here=$(cd "$(dirname "$0")" && pwd); [ -n "$1" ] || { sed -n 2,3p "$0"; exit 1; }
mkdir -p "$1"; cd "$1"; export WORK=$PWD; py=${PYTHON:-python3}
if [ "$2" = measure ]; then
  $py "$here/measure/prep.py" "$3"; $py "$here/measure/ba.py" small.json "$here/measured"; $py "$here/measure/centred.py" small big; $py "$here/measure/lines.py" big
fi
$py "$here/body.py"
# shade.py traces the shade in seconds without Blender. BLENDER=/path/to/blender uses the engine's way.
printf '#!/bin/sh\nexec "%s" "%s" "$@"\n' "$(command -v "$py")" "$here/shade.py" > shade.sh; chmod +x shade.sh
BLENDER=${BLENDER:-$WORK/shade.sh} $py "$here/export.py"
$py "$here/check.py" body.pkl
# The copy for traffic is drawn from the same outlines, not thinned from the car: thinning tore its narrow panels.
FAR=1 KEEP=1 $py "$here/body.py"; BLENDER=${BLENDER:-$WORK/shade.sh} $py "$here/export.py" far
