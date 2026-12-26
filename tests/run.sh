#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Six parts that share nothing run beside each other, each in a folder of its own. `tests/run.sh streets` runs one.
parts='picture things streets country light copies'
if [ -z "${ANKA_PART:-}" ]; then
  for p in "$@"; do
    case " $parts " in *" $p "*) ;; *) echo "No part called $p. There are: $parts"; exit 1;; esac
  done
  [ $# = 0 ] || parts=$*
  logs=$(mktemp -d)
  ids=
  # Each part leads a group of processes, so that whatever it has started ends with it.
  halt() { for id in $ids; do kill -s "$1" -- "-$id" 2>/dev/null || kill -s "$1" "$id" 2>/dev/null || :; done; }
  trap 'halt TERM; wait; rm -rf "$logs"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM HUP
  for p in $parts; do
    ANKA_PART=$p python3 -c 'import os, sys; os.setpgrp(); os.execvp(sys.argv[1], sys.argv[1:])' sh tests/run.sh >"$logs/$p" 2>&1 & ids="$ids $!"
  done
  bad=0
  set -- $parts
  for id in $ids; do
    said=
    wait "$id" || said=failed
    # Whatever printed an error has not passed, whoever printed it and however it ended.
    if grep -q 'ERROR:' "$logs/$1"; then said=failed; fi
    cat "$logs/$1"
    [ -z "$said" ] || { bad=1; echo "FAILED: $1"; }
    shift
  done
  ids=
  exit $bad
fi
part() { [ "$1" = "$only" ]; }
only=$ANKA_PART
began=$(date +%s)
work=$(mktemp -d)
log="$work/smoke.log"
# A Godot that hangs is ended after four minutes, and says where it was.
printf '#!/bin/sh\nexec python3 "%s/tests/limited.py" 240 "%s" "$@"\n' "$PWD" "${GODOT:-godot}" >"$work/godot"
chmod +x "$work/godot"
export GODOT="$work/godot"
light=
# An early end stops the test beside it before its folder goes.
drive=
ride=
ruins=
trap 'for id in $light $drive $ride $ruins; do kill "$id" 2>/dev/null || :; wait "$id" 2>/dev/null || :; done; rm -rf "$work"; echo "-- $only: $(($(date +%s) - began)) s"' EXIT
trap 'exit 143' INT TERM HUP
# The longest test needs no Godot, so it runs beside the others.
if part light && python3 -c 'import numpy, PIL, embreex' 2>/dev/null; then
  mkdir "$work/light"
  python3 tests/roomlight.py "$work/light" >"$work/light.log" 2>&1 & light=$!
fi
if part copies; then
if python3 -c 'import numpy, scipy, shapely, meshoptimizer' 2>/dev/null; then
  python3 tests/light_copies.py
else
  echo 'SKIP light copies: numpy, scipy, shapely or meshoptimizer is not installed'
fi
fi
if part picture; then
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
python3 - "$work" <<'PYTHON'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
sample = dict(hour=14, rain=0, calls=1, tier="test", lab=dict(
    eye_m=[0, 1, 2], forward=[0, 0, -1], up=[0, 1, 0], fov_degrees=60,
    pixels=[20, 10], display=json.loads((root / "report.json").read_text())["chart.png"]))
for key in ("original", "repeat", "eye_m", "hour", "rain", "tier", "blank"):
    view = json.loads(json.dumps(sample))
    if key == "eye_m":
        view["lab"]["eye_m"][0] += 0.01
    elif key == "blank":
        view["lab"]["display"]["black_fraction"] = 1
    elif key == "repeat":
        view["calls"] = 2
    elif key != "original":
        view[key] = 99
    (root / (key + ".json")).write_text(json.dumps({"view": view}))
PYTHON
compare() {
  "${GODOT:-godot}" --headless --no-header --path . --script tests/compare.gd -- "$work/original.json" "$work/$1.json"
}
compare repeat >"$work/delta.json"
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["view"]["calls"] == 1' "$work/delta.json"
for field in eye_m hour rain tier blank; do
  if compare "$field" >"$log" 2>&1; then cat "$log"; exit 1; fi
  if grep 'ERROR:' "$log"; then exit 1; fi
  grep -q "Rejected view / $field" "$log"
done
echo 'PASS camera registration and invalid frame rejection'
"${GODOT:-godot}" --headless --path . --quit-after 6 --script tests/viewport.gd >"$log" 2>&1
cat "$log"
grep -q '^PASS viewport configuration' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_environment.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^anka environment passed' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_vegetation.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA VEGETATION OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_shore.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA SHORE OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 30 --script tests/shelter.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^PASS rotated roof' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script res://tests/anka_architecture.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^Anka architecture passed' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --script res://tests/anka_dusk.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^anka_dusk passed' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_room.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA ROOM OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_people.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA PEOPLE OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --script tests/anka_visitors.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA VISITORS OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --script tests/anka_gathering.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA GATHERING OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
fi
if part things; then
if command -v node >/dev/null; then
  node tests/stream.mjs
fi
"${GODOT:-godot}" --headless --path . --script tests/anka_scripts.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA SCRIPTS OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 100 --script tests/anka_display.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA DISPLAY OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_craft.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA CRAFT OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_vehicle.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^anka vehicle passed' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/ground_shade.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^GROUND SHADE OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_car.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA CAR OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_bike.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA BIKE OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 3000 --script tests/anka_everyday.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA EVERYDAY OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_cable.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA CABLE OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_contact.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^anka contact passed' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_audio.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
cat "$log"
grep -q '^ANKA AUDIO OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
if python3 -c 'import numpy' 2>/dev/null; then
  python3 tests/sound_bank.py
else
  echo 'SKIP sound bank: numpy is not installed'
fi
if python3 -c 'import numpy, scipy, shapely, mapbox_earcut, meshoptimizer' 2>/dev/null; then
  python3 tests/vehicle_tools.py
  python3 tests/vehicle_meshes.py
  python3 tests/body_panels.py
  python3 tests/vf7.py
  python3 tests/two_wheels.py "$work"
  python3 tests/adopt_car.py
  python3 tests/plates.py
  python3 tests/seat_person.py
  python3 tests/stand_person.py
  python3 tests/measured.py
else
  echo 'SKIP vehicle tools: numpy, scipy, shapely, mapbox_earcut or meshoptimizer is not installed'
fi
if python3 -c 'import numpy, PIL' 2>/dev/null; then
  python3 tests/person_maps.py "$work"
  python3 tests/look.py "$work"
  python3 tests/light_parts.py "$work"
else
  echo 'SKIP character maps and the look of photographs: numpy and Pillow are not installed'
fi
if python3 -c 'import numpy, PIL, meshoptimizer' 2>/dev/null; then
  python3 tests/crowd.py "$work" | grep '^PASS crowd'
else
  echo 'SKIP crowd: numpy, Pillow or meshoptimizer is not installed'
fi
if python3 -c 'import numpy, shapely, mapbox_earcut, PIL' 2>/dev/null; then
  python3 tests/fronts.py "$work" | grep '^PASS'
  "${GODOT:-godot}" --headless --path . --quit-after 3000 --script tests/anka_fronts.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA FRONTS OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
  if python3 -c 'import cv2, scipy' 2>/dev/null; then python3 tests/fronts_read.py "$work" | grep '^PASS'; else echo 'SKIP fronts from a photograph: cv2 or scipy is not installed'; fi
else
  echo 'SKIP fronts: numpy, shapely, mapbox_earcut or Pillow is not installed'
fi
python3 tests/polyhaven.py
if python3 -c 'import numpy, scipy, PIL' 2>/dev/null; then
  python3 tests/relief.py
  python3 tests/sprigs.py
else
  echo 'SKIP relief and sprigs: numpy, scipy or Pillow is not installed'
fi
if python3 -c 'import numpy, scipy, shapely, mapbox_earcut, PIL' 2>/dev/null; then
  python3 tests/lot.py
else
  echo 'SKIP car parks: numpy, scipy, shapely, mapbox_earcut or Pillow is not installed'
fi
"${GODOT:-godot}" --headless --path . --quit-after 100 --script tests/vf7.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^VF 7 RIG OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_lot.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA LOT OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_pictures.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA PICTURES OK' "$log"
python3 tests/packed.py
python3 tests/try_place.py
if grep -q 'ERROR:' "$log"; then exit 1; fi
if python3 -c 'import numpy, scipy' 2>/dev/null; then
  python3 tests/stones.py
  python3 tests/crowns.py
  python3 tests/ground.py
else
  echo 'SKIP stones and ground: numpy or scipy is not installed'
fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_stones.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA STONES OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/assets.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ASSETS OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 3000 --script res://tests/anka_handling.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA HANDLING OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 3000 --script res://tests/anka_weapons.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA WEAPONS OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 3000 --script res://tests/anka_blades.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA BLADES OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --quit-after 3000 --script res://tests/anka_thrown.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA THROWN OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
"${GODOT:-godot}" --headless --path . --fixed-fps 60 --quit-after 90000 --script res://tests/anka_reacting.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA REACTING OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
# Faster than the clock, or two minutes of falling bricks would take two minutes.
"${GODOT:-godot}" --headless --path . --fixed-fps 60 --quit-after 90000 --script res://tests/anka_breaking.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA BREAKING OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
for one in aim scope impact report jolt belt flip hands; do
  "${GODOT:-godot}" --headless --path . --quit-after 6000 --script "res://tests/anka_$one.gd" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep "^ANKA $(echo "$one" | tr a-z A-Z) OK" "$log"
  if grep 'ERROR:' "$log"; then exit 1; fi
done
python3 tests/weapon_roster.py
if python3 -c 'import numpy, PIL, scipy' 2>/dev/null; then
  python3 tests/hand_poses.py >"$log" 2>&1 || { cat "$log"; exit 1; }
  tail -1 "$log"
  python3 tests/weapon_dress.py "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  if grep 'ERROR:' "$log"; then exit 1; fi
  grep -E '^(PASS|SKIP) ' "$log"
else
  echo 'SKIP weapon model: numpy, Pillow or scipy is not installed'
fi
if python3 -c 'import numpy' 2>/dev/null; then
  python3 tests/solids.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/solids.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA SOLIDS OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
else
  echo 'SKIP solids: numpy is not installed'
fi
if python3 -c 'import numpy' 2>/dev/null; then
  python3 tests/walking.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_walking.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA WALKING OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
else
  echo 'SKIP walking: numpy is not installed'
fi
if python3 -c 'import numpy' 2>/dev/null; then
  python3 tests/measuring.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_measuring.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA MEASURING OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
else
  echo 'SKIP measuring: numpy is not installed'
fi
if python3 -c 'import numpy, shapely, mapbox_earcut, PIL' 2>/dev/null; then
  python3 tests/fronts.py "$work" | grep '^PASS'
  "${GODOT:-godot}" --headless --path . --quit-after 3000 --script tests/anka_fronts.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA FRONTS OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
  if python3 -c 'import cv2, scipy' 2>/dev/null; then python3 tests/fronts_read.py "$work" | grep '^PASS'; else echo 'SKIP fronts from a photograph: cv2 or scipy is not installed'; fi
else
  echo 'SKIP fronts: numpy, shapely, mapbox_earcut or Pillow is not installed'
fi
if python3 -c 'import numpy, scipy, shapely, mapbox_earcut, PIL' 2>/dev/null; then
  python3 tests/houses.py "$work" | grep '^PASS'
  python3 tests/lone_houses.py "$work" | grep '^PASS'
  "${GODOT:-godot}" --headless --path . --quit-after 3000 --script tests/anka_houses.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA HOUSES OK' "$log"
  if grep 'ERROR:' "$log" | grep -v 'are not whole'; then exit 1; fi
else
  echo 'SKIP houses: numpy, scipy, shapely, mapbox_earcut or Pillow is not installed'
fi
"${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_pictures.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
grep '^ANKA PICTURES OK' "$log"
if grep -q 'ERROR:' "$log"; then exit 1; fi
if python3 -c 'import numpy, PIL' 2>/dev/null; then
  python3 tests/outlook.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_outlook.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA OUTLOOK OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
else
  echo 'SKIP outlook: numpy or Pillow is not installed'
fi
fi
if part streets; then
if python3 -c 'import numpy, shapely, mapbox_earcut, PIL' 2>/dev/null && [ -d tools/streets/node_modules ]; then
  python3 tests/streets.py "$work"
  python3 tests/streets_sources.py build
  python3 tests/grounds.py
  python3 tests/finish.py "$work"
  python3 tests/town_checks.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 3000 --script tests/anka_finish.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA FINISH OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
  "${GODOT:-godot}" --headless --path . --script tests/anka_driver.gd -- "$work" 2 town_right >"$work/right.log" 2>&1 & drive=$!
  "${GODOT:-godot}" --headless --path . --script tests/anka_ride.gd -- "$work" >"$work/ride.log" 2>&1 & ride=$!
  "${GODOT:-godot}" --headless --fixed-fps 60 --path . --script tests/anka_blows.gd -- "$work/town_right" "$work/town_left" "$work/town_high" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA BLOWS OK' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  "${GODOT:-godot}" --headless --fixed-fps 60 --path . --script tests/anka_wrecks.gd -- "$work/town_right" "$work/town_left" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA WRECKS OK' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  python3 tests/fronts.py "$work" town_right town_left town_close
  "${GODOT:-godot}" --headless --fixed-fps 60 --path . --script tests/anka_ruins.gd -- "$work/dressed" "$work/town_close" "$work/town_high" >"$work/ruins.log" 2>&1 & ruins=$!
  "${GODOT:-godot}" --headless --fixed-fps 60 --path . --script tests/anka_ruins.gd -- "$work/dressed" "$work/town_right" "$work/town_left" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA RUINS OK' "$log"
  wait "$ruins" || { ruins=; cat "$work/ruins.log"; exit 1; }
  ruins=
  grep '^ANKA RUINS OK' "$work/ruins.log"
  if grep 'ERROR:' "$work/ruins.log"; then exit 1; fi
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_underfoot.gd -- "$work/town_right" "$work/town_left" "$work/town_high" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA UNDERFOOT OK' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  "${GODOT:-godot}" --headless --path . --quit-after 3000 --script tests/anka_streets.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA STREETS OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
  wait "$ride" || { ride=; cat "$work/ride.log"; exit 1; }
  ride=
  grep '^ANKA RIDE OK' "$work/ride.log"
  if grep 'ERROR:' "$work/ride.log"; then exit 1; fi
  # The starter in a town, with the shared car and sounds.
  play="$work/play"
  mkdir -p "$play/addons" "$play/assets/cars" "$play/assets/sounds"
  cp -R starter/place/game/. starter/place/tests/start.gd "$play"
  cp -R "$work/town_left" "$play/data/town"
  echo '[{"at": [40, 12], "yaw": 0.3, "car": "vw_t1"}]' >"$play/data/parked.json"
  echo '[{"at": [42, 16], "yaw": 0.3, "who": "f17"}]' >"$play/data/people.json"
  echo '{"people": [{"at": [44, 16], "yaw": 0.3, "who": "lookout/m16"}], "things": [{"what": "parasol", "at": [44, 17]}]}' >"$play/data/gathering.json"
  ln -s "$PWD/addons/anka_world" "$play/addons/anka_world"
  ln -s "$PWD/assets/cars/model_y" "$play/assets/cars/model_y"
  ln -s "$PWD/assets/cars/vw_t1" "$play/assets/cars/vw_t1"
  ln -s "$PWD/assets/sounds/everyday" "$play/assets/sounds/everyday"
  # Dressed, with people and scooters in its streets.
  mkdir -p "$play/assets/people" "$play/assets/bikes"
  python3 -m tools.finish.dress "$play/data/town" "$play/data/finish" tropical_city >"$log"
  ln -s "$PWD/assets/finish" "$play/assets/finish"
  ln -s "$PWD/assets/people/walkers" "$play/assets/people/walkers"
  ln -s "$PWD/assets/bikes/vinfast_evo200" "$play/assets/bikes/vinfast_evo200"
  ln -s "$PWD/assets/people/lookout" "$play/assets/people/lookout"
  "${GODOT:-godot}" --headless --path "$play" --quit-after 3000 --script start.gd >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^START OK, on foot and at the wheel' "$log"
  if grep -A3 'ERROR:' "$log"; then exit 1; fi
  # The same town measured at the wheel and on foot.
  echo '[{"id": "a", "car": [40, 12], "way": [0, -1], "hour": 10}, {"id": "b", "at": [42, 1.6, 16], "look": [42, 1.6, 0], "hour": 20}]' >"$play/data/drive.json"
  for t in numbers cpu; do
    [ -e /proc/self/stat ] || [ "$t" = numbers ] || continue
    "${GODOT:-godot}" --headless --path "$play" --script "$PWD/tools/play/$t.gd" -- --settle 2 --seconds 0.1 --frames 5 >"$log" 2>&1 || { cat "$log"; exit 1; }
    grep -E '^(NUMBERS|CPU) DONE' "$log"
    if grep -A3 -E 'ERROR:|left out' "$log"; then exit 1; fi
  done
  "${GODOT:-godot}" --headless --path . --script tests/anka_street_life.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA STREET LIFE OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
  wait "$drive" || { drive=; cat "$work/right.log"; exit 1; }
  drive=
  "${GODOT:-godot}" --headless --path . --script tests/anka_driver.gd -- "$work" 2 town_left,town_high >"$log" 2>&1 || { cat "$log"; exit 1; }
  for l in "$log" "$work/right.log"; do
    grep '^ANKA DRIVER OK' "$l"
    if grep -q 'ERROR:' "$l"; then exit 1; fi
  done
else
  echo 'SKIP streets: numpy, shapely, mapbox_earcut or Pillow is not installed, or npm ci --prefix tools/streets was not run'
fi
fi
if part country; then
python3 tests/shader_names.py
python3 tests/shader_places.py
python3 tests/circles.py
if python3 -c 'import numpy, scipy, shapely, mapbox_earcut, PIL, cv2' 2>/dev/null && [ -d tools/streets/node_modules ]; then
  python3 tests/planting.py "$work" >"$work/plants.log" 2>&1 & light=$!
  python3 tests/scanned_plants.py "$work" >"$work/scanned.log" 2>&1 || { cat "$work/scanned.log"; exit 1; }
  grep '^PASS' "$work/scanned.log"
  python3 tests/along.py "$work/along"
  python3 tests/scattered.py
  python3 tests/falls.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_falls.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA FALLS OK' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  python3 tests/swell.py "$work"
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_swell.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA SWELL OK' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  python3 tests/kerbside.py
  python3 tests/road.py "$work" >"$work/roads.log" 2>&1 & drive=$!
  python3 tests/country.py "$work"
  wait "$drive" || { drive=; cat "$work/roads.log"; exit 1; }
  drive=
  grep '^PASS' "$work/roads.log"
  wait "$light" || { light=; cat "$work/plants.log"; exit 1; }
  light=
  grep '^PASS' "$work/plants.log"
  for t in planting country; do
    "${GODOT:-godot}" --headless --path . --quit-after 600 --script "tests/anka_$t.gd" -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
    if grep -q 'ERROR:' "$log" || ! grep -E '^ANKA (PLANTING|COUNTRY) OK' "$log"; then cat "$log"; exit 1; fi
  done
  "${GODOT:-godot}" --headless --path . --script tests/anka_onward.gd -- "$work" road_south road_east >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep -E '^(PASS|ANKA ONWARD OK)' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  # A stretch that cannot be read says so, and that is all that goes wrong.
  "${GODOT:-godot}" --headless --path . --script tests/anka_onward.gd -- "$work" broken road_south >"$log" 2>&1 || { sed 's/ERROR:/error/' "$log"; exit 1; }
  grep -E '^ANKA ROAD ENDS OK' "$log"
  if grep -q 'SCRIPT ERROR' "$log"; then cat "$log"; exit 1; fi
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_underfoot.gd -- "$work/coast_right/town" "$work/coast_left/town" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA UNDERFOOT OK' "$log"
  if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_coast_sound.gd -- "$work" "$work/coast_right" "$work/coast_left" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep -E '^ANKA COAST SOUND OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
  for t in land thicket; do
    "${GODOT:-godot}" --headless --path . --script tests/anka_quit.gd -- $t >"$log" 2>&1 || { cat "$log"; exit 1; }
    grep -q '^ANKA QUIT OK' "$log"
    if grep -q 'ERROR:' "$log"; then cat "$log"; exit 1; fi
  done
  echo 'PASS quitting while others work'
else
  echo 'SKIP country: numpy, scipy, shapely, mapbox_earcut, Pillow or opencv is not installed, or npm ci --prefix tools/streets was not run'
fi
fi
if part light; then
python3 tests/store.py
python3 tests/starter.py
if [ -n "$light" ]; then
  wait "$light" || { light=; cat "$work/light.log"; exit 1; }
  light=
  cat "$work/light.log"
  "${GODOT:-godot}" --headless --path . --quit-after 300 --script tests/anka_roomlight.gd -- "$work/light" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA ROOM LIGHT OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
else
  echo 'SKIP room light: numpy, Pillow or embreex is not installed'
fi
if python3 -c 'import numpy, PIL' 2>/dev/null; then
  python3 tests/interior.py "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep -E '^(PASS|SKIP) ' "$log"
  "${GODOT:-godot}" --headless --path . --quit-after 600 --script tests/anka_interior.gd -- "$work" >"$log" 2>&1 || { cat "$log"; exit 1; }
  grep '^ANKA INTERIOR OK' "$log"
  if grep -q 'ERROR:' "$log"; then exit 1; fi
else
  echo 'SKIP interiors: numpy or Pillow is not installed'
fi
fi
