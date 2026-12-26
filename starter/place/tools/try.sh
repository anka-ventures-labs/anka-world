#!/bin/sh
# Plays this place on a computer that has only a clone of it: sh tools/try.sh [full | middle | cheap | numbers | pictures | browser | build]
# What each does stands at the head of atum/tools/play/try.py, and what is different here in try.json.
cd "$(dirname "$0")/.." || exit 1
for one in python3.13 python3.12 python3.14 python3; do
  if command -v "$one" >/dev/null; then exec "$one" atum/tools/play/try.py "$@"; fi
done
echo "Python is missing: brew install python@3.13"
exit 1
