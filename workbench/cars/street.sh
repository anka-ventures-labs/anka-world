#!/bin/sh
# street.sh CAR OLD_FOLDER NEW_FOLDER [#colour]: the car on a street of the game, old beside new, as OUT/street_CAR.jpg. GAME is a copy of the game that may be written to. Ten minutes a body without a graphics card.
set -e
car=$1; colour=${4:-#7a1218}
for turn in "old $2" "new $3"; do
  set -- $turn; to=$OUT/street_$1; mkdir -p "$to"
  "$PYTHON" "$KEEP/stage.py" "$GAME" "$car" "$2" "$colour" "$OUT/views.json"
  ${RENDER:-$GODOT} --path "$GAME" --audio-driver Dummy -- --parts ground,finish,facades,furniture,life --capture "$to" --views "$OUT/views.json" > "$to.log" 2>&1
done
"$PYTHON" - "$car" <<'P'
import os, sys
import cv2, numpy as np
rows = []
for v in ("side", "rear", "behind"):
    row = []
    for tag in ("old", "new"):
        i = cv2.imread(f"{os.environ['OUT']}/street_{tag}/{v}.png"); cv2.putText(i, tag, (14, 40), 0, 1.2, (255, 255, 255), 3); row.append(i)
    rows.append(np.hstack(row))
cv2.imwrite(f"{os.environ['OUT']}/street_{sys.argv[1]}.jpg", np.vstack(rows), [1, 92])
P
