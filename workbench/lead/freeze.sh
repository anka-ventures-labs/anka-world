#!/bin/bash
# Freeze hanoi/ of the main folder as a commit with the message in $1, lay it out in $S/wl and run its six checks there. Commit id in $L/snap, log in $2.
S=${BENCH}; L=$S/work/lead; W=${WANDERLUST}; cd $W
export GIT_INDEX_FILE=$L/snap.index; rm -f $GIT_INDEX_FILE; git read-tree HEAD; git add -A hanoi; T=$(git write-tree); unset GIT_INDEX_FILE; H=$(git rev-parse HEAD)
C=$(git commit-tree $T -p $H -F "$1"); echo $C > $L/snap; git diff --shortstat $H $C
git diff $H $C -- hanoi | grep '^+' | grep -E "$BENCH" | cut -c1-140 | head -3; git diff --name-only --diff-filter=A $H $C | grep -iE "\.(jpe?g|png|webp)$"
cd $S/wl; [ -z "$(git status --short)" ] || { echo "wl not clean"; git status --short | head; exit 1; }
git checkout -q --detach $C; cd hanoi
(cd $W/hanoi && git ls-files -o -i --exclude-standard game/assets game/data | grep -v "\.import$") > $L/ign
git ls-files -o -i --exclude-standard game/assets game/data | grep -v "\.import$" | tr '\n' '\0' | xargs -0 -r rm -f --
tar -C $W/hanoi -cf - -T $L/ign | tar -xf -
python3 engine.py | tail -n 1 | cut -c1-300
(GODOT=$S/tools/Godot_v4.7.2-stable_linux.x86_64 timeout 3400 $L/ve/bin/python atum/tools/play/check.py tests/checks.json --together 2 > $2 2>&1; echo "exit $?" >> $2) >/dev/null 2>&1 &
