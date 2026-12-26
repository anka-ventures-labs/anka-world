#!/bin/sh
# A display is required for Godot's two viewports.
set -eu
dest="${1:?usage: tools/impact/block_capture.sh OUTPUT_DIRECTORY}"
mkdir -p "$dest"
dest=$(cd "$dest" && pwd)
cd "$(dirname "$0")/../.."
capture() {
  clip=$1
  shift
  "${GODOT:-godot}" --rendering-method gl_compatibility --audio-driver Dummy \
     --resolution 896x504 --fixed-fps 30 --disable-vsync --script tools/impact/block.gd \
     -- capture "$dest/$clip" 30 "$@"
}
capture final
capture approach slow short
python3 tools/impact/block_edit.py "$dest" "$dest/videos"
