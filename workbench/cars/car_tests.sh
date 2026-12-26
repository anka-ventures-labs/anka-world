#!/bin/sh
# car_tests.sh TOWNS: the tests a changed car has to pass, one after the other. TOWNS holds town_right and town_left, which tests/run.sh of the engine makes. Without it only the first three run.
cd "$ENGINE"; bad=0
t() { name=$1; shift; "$GODOT" --headless "$@" > "$OUT/$name.log" 2>&1 && echo "$name OK" || { echo "$name FAILED, see $OUT/$name.log"; bad=1; }; }
t assets --path . --script tests/assets.gd
t anka_lot --path . --quit-after 600 --script tests/anka_lot.gd
"$PYTHON" tests/vehicle_tools.py > "$OUT/vehicle_tools.log" 2>&1 && echo "vehicle_tools OK" || { echo "vehicle_tools FAILED"; bad=1; }
[ -n "$1" ] || exit $bad
t anka_wrecks --fixed-fps 60 --path . --script tests/anka_wrecks.gd -- "$1/town_right" "$1/town_left"
t anka_street_life --path . --script tests/anka_street_life.gd -- "$1"
exit $bad
