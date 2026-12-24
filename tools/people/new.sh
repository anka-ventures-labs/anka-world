#!/bin/sh
# A mixed person from their recipe to the packed library: new.sh NAME (NAME.json has "mix", library.json lists them).
# GODOT is a Godot 4 binary, STAGE a project with addons/anka_world. About four minutes on four cores.
set -e
here=$(cd "$(dirname "$0")" && pwd); root=${ATUM_HUMANS:-$HOME/.local/share/atum-world/humans}; name=$1
export ATUM_ONLY=$name
step() { echo "== $*"; "$root/work/m/bin/python" -W ignore "$here/$@"; }
step mix.py "$name"
step supple.py "$name"
step refit.py; step library.py fit; step sewn.py; step wear.py
step library.py bodies garments hair skins
"$GODOT" --headless --path "$STAGE" --script "$here/godot/pack.gd" -- "$root/library" game ".$name"
