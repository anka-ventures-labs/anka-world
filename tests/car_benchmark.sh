#!/bin/sh
# Compare the same three solved views on one machine in A B B A order.
set -eu
cd "$(dirname "$0")/.."
: "${GODOT:=/Applications/Godot.app/Contents/MacOS/Godot}"
: "${FRAMES:=90}" "${SIZE:=1200x960}" "${RENDERER:=mobile}"
: "${BASE:=ea00cb9ab76209689ade460d715bc5963946662e}"
case "$FRAMES" in *[!0-9]*|''|0) echo "FRAMES must be positive" >&2; exit 1;; esac
command -v "$GODOT" >/dev/null || { echo "Set GODOT to the Godot 4.7 executable" >&2; exit 1; }
out=$(mktemp -d "${TMPDIR:-/tmp}/atum-cars.XXXXXXXX")
out=$(cd "$out" && pwd)
echo "Saving frames and timing reports under $out"
mkdir "$out/before"
git archive "$BASE" project.godot addons/anka_world assets/cars/model_y recipes/cars/model_y/measured/joint.json > "$out/before.tar"
tar -xf "$out/before.tar" -C "$out/before"
printf 'A %s\nB working tree at %s\n' "$(git rev-parse "$BASE")" "$(git rev-parse HEAD)" > "$out/revisions.txt"
git status --short -- addons/anka_world assets/cars/model_y >> "$out/revisions.txt"
for run in A1 B1 B2 A2; do
    case "$run" in A*) project="$out/before";; B*) project="$PWD";; esac
    echo "$run"
    "$GODOT" --path "$project" --disable-vsync --audio-driver Dummy --rendering-method "$RENDERER" \
        --resolution "$SIZE" --script "$PWD/tests/anka_car_reference.gd" -- "$out/$run" "$FRAMES" > "$out/$run.log" 2>&1 \
        || { cat "$out/$run.log"; exit 1; }
    if grep -q 'ERROR:' "$out/$run.log"; then cat "$out/$run.log"; exit 1; fi
    test -s "$out/$run/results.json"
done
python3 - "$out" <<'PY'
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1])
runs = {key: json.loads((folder / key / "results.json").read_text()) for key in ("A1", "B1", "B2", "A2")}
for name in ("os", "cpu", "gpu", "godot", "renderer", "size", "frames_per_view"):
    values = [r[name] for r in runs.values()]
    if any(v != values[0] for v in values):
        raise SystemExit(f"{name} changed between runs")
    print(name, values[0])
print("View   A range (ms/frame)   B range (ms/frame)")
for view in runs["A1"]["views"]:
    def span(label):
        values = [r["views"][view]["ms_per_frame"] for k, r in runs.items() if k.startswith(label)]
        return f"{min(values):7.2f} to {max(values):7.2f}"
    print(view, span("A"), span("B"))
print("Output", folder)
PY
