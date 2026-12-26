#!/bin/bash
# Renders wait for one of two slots. RENDER_FIRST=1 has a lane of its own and goes before the others: only for what the lead says.
# RENDER_BIG=1 for a large place such as Ocean Park (5 to 6 GB): one of those at a time for everybody, and not before 7 GB are free. Others wait for 3.
# RENDER_ALONE=1: nobody else draws meanwhile. Only for what the lead says.
S=${BENCH}/tools
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
slot=$(( $$ % 2 )); calm=10; need=3
# While the file `hold` stands here, nothing new begins but what draws alone.
while [ -e $S/hold ] && [ -z "${RENDER_ALONE:-}" ]; do sleep 5; done
[ -n "${RENDER_FIRST:-}" ] && { slot=first; calm=0; }
case " $* " in *hgame*|*"/hanoi/"*|*"work/next/"*|*"/ocean"*) RENDER_BIG=1;; esac
if [ -n "${RENDER_ALONE:-}" ]; then RENDER_BIG=1; slot=alone; calm=0; fi
if [ -n "${RENDER_BIG:-}" ]; then need=7; exec 9>$S/render.big; flock 9; fi
free() { awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo; }
for i in $(seq 240); do [ "$(free)" -ge $need ] && break; sleep 10; done
flock -o $S/render.$slot xvfb-run -a -s "-screen 0 1280x720x24" nice -n $calm timeout -k 10 ${RENDER_LIMIT:-2700} $S/watched.sh $S/Godot_v4.7.2-stable_linux.x86_64 "$@" 6>&- 7>&- 8>&- 9>&-
