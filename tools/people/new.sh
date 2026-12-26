#!/bin/sh
# A mixed person from their recipe to the packed library: new.sh NAME (NAME.json has "mix", library.json lists them).
# wardrobe.json lists them too, for the sewn clothes. PATTERNS is the Python that has GarmentCode, GARMENTCODE its checkout.
# GODOT is a Godot 4 binary, STAGE a project with addons/anka_world. About twenty minutes on four cores, most of it for the sewn clothes.
set -e
here=$(cd "$(dirname "$0")" && pwd); root=${ATUM_HUMANS:-$HOME/.local/share/atum-world/humans}; name=$1
export ATUM_ONLY=$name
step() { echo "== $*"; "$root/work/m/bin/python" -W ignore "$here/$@"; }
step mix.py "$name"
step supple.py "$name"
step fitting.py; "$PATTERNS" "$here/patterns.py"; step shoes.py
for g in $(sed -n 's/^  "\([a-z_]*\)": {$/\1/p' "$here/wardrobe.json"); do if [ -f "$root/patterns/$g.npz" ]; then step drape.py "$g" "$name"; fi; done
step refit.py; step library.py fit; step sewn.py; step wear.py
step library.py bodies garments hair skins
"$GODOT" --headless --path "$STAGE" --script "$here/godot/pack.gd" -- "$root/library" game ".$name"
