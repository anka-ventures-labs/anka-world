#!/bin/sh
# Godot needs a display for the OpenGL capture.
set -eu
dest=${1:?usage: tools/impact/proof_capture.sh FRESH_OUTPUT_DIRECTORY}
mkdir "$dest"
dest=$(cd "$dest" && pwd)
cd "$(dirname "$0")/../.."
baseline="$dest/baseline"
mkdir "$baseline"
# The archived engine gets the same initial conditions and recorder, with
# no changes to its solver, controller or scene scripts.
git archive 1e2d342 project.godot addons/anka_world tools/impact assets/cars/model_y \
    assets/walls/coast/bitumen assets/walkers/rocketbox > "$dest/source.tar"
tar -xf "$dest/source.tar" -C "$baseline"
cp tools/impact/proof.gd tools/impact/return_drive.gd "$baseline/tools/impact/"
for version in four five; do
    project=.
    trials="return pillar shop inside fuel belt"
    if [ "$version" = four ]; then
        project="$baseline"
        trials="return pillar shop inside fuel"
    fi
    for trial in $trials; do
        size=768x432
        if [ "$version" = four ] && [ "$trial" != return ]; then size=896x504; fi
        "${GODOT:-godot}" --rendering-method gl_compatibility --audio-driver Dummy \
            --resolution "$size" --disable-vsync --fixed-fps 30 --path "$project" \
            --quit-after 730 --script tools/impact/proof.gd -- "$trial" "$version" record "$dest/$version"
        test -s "$dest/$version/$trial/data.json"
    done
done
python3 tools/impact/proof_edit.py "$dest" "$dest/videos"
