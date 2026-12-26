#!/bin/sh
# The whole suite in $1, two parts at a time; "things" without anka_everyday, which fails as root. Logs in $2.
S=${BENCH}; export PATH=$S/work/lead/ve/bin:$PATH GODOT=$S/tools/Godot_v4.7.2-stable_linux.x86_64
R=$1; O=$2; mkdir -p "$O"; cd "$R" || exit 1
l() { grep -n "$1" tests/run.sh | head -1 | cut -d: -f1; }
b=$(l "^if part things"); v=$(l "anka_everyday.gd"); a=$(l "anka_cable.gd"); m=$(l "^python3 tests/polyhaven.py"); e=$(($(l "^if part streets")-2))
for k in 1 2; do w=$(mktemp -d "$O/w.XXXX"); { echo "set -eu; cd $R; work=$w; log=\$work/smoke.log"; if [ $k = 1 ]; then sed -n "$((b+1)),$((v-1))p;$a,$((m-1))p" tests/run.sh; else sed -n "$m,${e}p" tests/run.sh; fi; } > "$O/things$k.sh"; done
one() { case $1 in things*) timeout 1500 sh "$O/$1.sh";; *) sed "s#^cd \"\$(dirname \"\$0\")/..\"#cd $R#; s#limited.py\([^0-9]*\)240#limited.py\11200#" tests/run.sh > "$O/run_$1.sh"; ANKA_PART=$1 timeout 2400 sh "$O/run_$1.sh";; esac > "$O/$1.log" 2>&1; echo "exit $?" >> "$O/$1.log"; }
for pair in "streets things1 copies" "country things2" "picture light"; do for p in $pair; do one $p & done; wait; done
for p in streets things1 country things2 picture light copies; do echo "$p $(tail -n 1 "$O/$p.log") $(grep -E 'FAIL|ERROR:|Error' "$O/$p.log" | head -3 | cut -c1-250 | tr '\n' '|')"; done > "$O/done"
