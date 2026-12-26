#!/usr/bin/env bash
# Pass a clean reference checkout and a new output directory.
set -euo pipefail
if [[ $# -ne 2 || ! -f "$1/project.godot" ]]; then
    echo "usage: $0 REFERENCE_PROJECT CAPTURE_DIRECTORY" >&2
    exit 2
fi
base=$(cd "$1" && pwd)
mkdir -p "$2"/{old,new,audio,videos}
work=$(cd "$2" && pwd)
cd "$(dirname "$0")/../.."
engine=${GODOT:-godot}
"$engine" --headless --path "$base" --script "$PWD/tools/impact/trace.gd" -- "$work/old"
"$engine" --headless --path "$PWD" --script "$PWD/tools/impact/trace.gd" -- "$work/new"
render_impact() {
    "$engine" --rendering-method gl_compatibility --audio-driver Dummy --resolution 896x504 \
        --fixed-fps 30 --disable-vsync --script "tools/impact/$1.gd" -- "$2" "$3" "$work"
}
for mode in rear offset side; do
    for version in old new; do
        render_impact film "$mode" "$version"
    done
done
for mode in blast wall roll; do
    render_impact stunts "$mode" new
done
for mode in house window timber freight; do
    render_impact district "$mode" new
done
for mode in stop convoy flight; do
    render_impact road "$mode" new
done
python3 tools/impact_audio.py "$work/audio"
python3 tools/impact/edit.py "$work" "$work/audio" "$work/videos"
