#!/bin/sh
# A person out of pictures to the packed library: picture.sh NAME [from STEP]
# Somebody with glasses in face.png: unworn.py NAME before this. quick.py NAME draws head and hair in ten seconds.
# Before it: the sheets in pictures/NAME (README, "A person out of pictures"), the targets in pictures/cast.json, NAME.json
# with "picture", "hair", "groom" and "parting", and NAME in library.json. GODOT and STAGE as for new.sh.
# Steps: fit shell strands hairline grow skin supple library. About fifteen minutes on four cores, without clothes.
# Look at work/picture_body.png, picture_face.png, picture_hair.png and hairline.png after the step that wrote them.
set -e
here=$(cd "$(dirname "$0")" && pwd); root=${ATUM_HUMANS:-$HOME/.local/share/atum-world/humans}; name=$1; from=${3:-fit}; on=
export ATUM_ONLY=$name OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
[ "${2:-from}" = from ] || { echo "picture.sh NAME [from STEP]"; exit 2; }
step() { [ "$from" = "$1" ] && on=1; [ -z "$on" ] || { shift; echo "== $*"; "$root/work/m/bin/python" -W ignore "$here/$@"; }; }
step fit picture.py "$name" fit
step shell picture.py "$name" shell
step strands hair.py "$name"
step hairline groom.py "$name" hairline
step grow groom.py "$name" grow
step skin picture.py "$name" skin trunk
step supple supple.py "$name"
step library library.py bodies hair skins
[ -n "$on" ] || { echo "No step called $from"; exit 2; }
[ -z "$GODOT" ] || "$GODOT" --headless --path "$STAGE" --script "$here/godot/pack.gd" -- "$root/library" game ".$name"
