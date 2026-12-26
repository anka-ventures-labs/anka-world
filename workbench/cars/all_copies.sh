#!/bin/sh
# all_copies.sh: the light copies of all vehicles again with one build of the tool, sizes before and after, outlines checked. 30 to 60 minutes.
set -e
cd "$ENGINE"
"$PYTHON" "$KEEP/sizes.py" "$OUT/sizes_before.json"
nice "$PYTHON" -m tools.vehicles.far 2>&1 | tee "$OUT/all_copies.log"
"$PYTHON" "$KEEP/sizes.py" "$OUT/sizes_after.json" "$OUT/sizes_before.json"
"$PYTHON" "$KEEP/sides.py"
