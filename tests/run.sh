#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
log=$(mktemp)
trap 'rm -f "$log"' EXIT
if ! "${GODOT:-godot}" --headless --path . --quit-after 30 --script res://tests/smoke.gd >"$log" 2>&1; then
  cat "$log"; exit 1
fi
cat "$log"
! grep -q 'ERROR:' "$log" || exit 1
grep -q '^PASS ' "$log"
