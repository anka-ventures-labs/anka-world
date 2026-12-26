S=${BENCH}; cd ${BENCH}/work/fresh/w5; export GODOT=${BENCH}/tools/Godot_v4.7.2-stable_linux.x86_64
t() { echo "== $(date +%T) $1"; }
t "back to what is published"; git reset -q --hard 089962cd; git log --oneline -1 | cat; (cd hanoi; env -u ENGINE -u PYTHON sh tools/try.sh build; echo "first build exit $?"); echo "dirty after it:"; git status --short
t "the owner's two lines"; git checkout -- hanoi/game/data/ground; git pull -q --update-shallow; echo "pull exit $?"; git log --oneline -1 | cat; cd hanoi
env -u ENGINE -u PYTHON sh tools/try.sh build; echo "second build exit $?"; t end; python3 engine.py | tail -n 1; echo "dirty after it:"; git status --short
