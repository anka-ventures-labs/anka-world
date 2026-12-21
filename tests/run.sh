#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
log="$work/smoke.log"
trap 'rm -rf "$work"' EXIT
if ! "${GODOT:-godot}" --headless --path . --quit-after 30 --script res://tests/smoke.gd -- "$work" >"$log" 2>&1; then
  cat "$log"; exit 1
fi
cat "$log"
! grep -q 'ERROR:' "$log" || exit 1
grep -q '^PASS ' "$log"
"${GODOT:-godot}" --headless --no-header --path . --script res://tests/measure.gd -- "$work" >"$work/report.json"
python3 - "$work/report.json" <<'PYTHON'
import json, sys
chart = json.load(open(sys.argv[1]))["chart.png"]
assert chart["samples"] == 15 and chart["mean_y"] == 102
assert chart["p5_y"] == 0 and chart["p95_y"] == 255
print("PASS capture folder and chart measurements")
PYTHON
"${GODOT:-godot}" --headless --path . --quit-after 300 --script res://tests/anka_lighting.gd >"$work/lighting.log" 2>&1 || { cat "$work/lighting.log"; exit 1; }
cat "$work/lighting.log"
grep -q '^anka lighting ok' "$work/lighting.log"
if grep -q 'ERROR:' "$work/lighting.log"; then exit 1; fi
