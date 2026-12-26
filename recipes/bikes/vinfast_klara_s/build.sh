#!/bin/sh
# build.sh WORK [fast]: the scooter from its measured lines, in the outside folder WORK. PYTHON and BLENDER as in tools/vehicles/README.md, ASSET for another
# place than assets/bikes/vinfast_klara_s. The pictures are needed only to measure again (marks.py, lines.py, cover.py) and to look (check.py): PHOTOS names their folder.
set -e
here=$(cd "$(dirname "$0")" && pwd)
[ -n "$1" ] || { sed -n 2,3p "$0"; exit 1; }
mkdir -p "$1"
export WORK=$(cd "$1" && pwd)
cd "$here"
for step in head body rest; do echo "== $step"; ${PYTHON:-python3} $step.py none; done
${PYTHON:-python3} export.py $2
