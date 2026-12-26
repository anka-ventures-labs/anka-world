#!/bin/sh
# Render one fixed-step take per trial. Godot needs a display.
set -eu
dest="${1:?usage: tools/impact/trial_capture.sh OUTPUT_DIRECTORY}"
mkdir -p "$dest"
dest=$(cd "$dest" && pwd)
cd "$(dirname "$0")/../.."
for name in parking pillar crossing shop fuel queue; do
  "${GODOT:-godot}" --rendering-method gl_compatibility --audio-driver Dummy \
    --resolution 896x504 --fixed-fps 30 --disable-vsync --path . \
    tools/impact/crash_lab.tscn -- "$name" record "$dest" 30
done
"${GODOT:-godot}" --rendering-method gl_compatibility --audio-driver Dummy \
  --resolution 896x504 --fixed-fps 30 --disable-vsync --path . \
  tools/impact/crash_lab.tscn -- shop record "$dest" 30 inside
python3 tools/impact/trial_edit.py "$dest" "$dest/videos"
