#!/bin/sh
# trial_build.sh COMMIT KIND/NAME ...: can these vehicles be built from the repository alone? Unpacks recipes, tools and assets of COMMIT into OUT/trial and runs each build.sh there, but the writer hands out the shipped body
# instead of tracing its shade (hours otherwise). So this proves that nothing is missing, not that the result is the same. A variant (Herio, taxis) stops
# after the writer, for there is no whole body to hand out. Says which files outside the trial a build opened, and where it stopped.
# KIND/NAME as cars/vinfast_vf7 or bikes/honda_vision.
set -e
at=$OUT/trial; rm -rf "$at"; mkdir -p "$at/engine" "$at/hook" "$at/home"
git -C "$ENGINE" archive "$1" recipes tools assets/cars assets/bikes | tar x -C "$at/engine"; shift
cat > "$at/hook/sitecustomize.py" <<'P'
import os, sys
_ok = (os.environ["CLEAN"], sys.prefix, sys.base_prefix, "/usr", "/lib", "/etc", "/proc", "/dev", "/sys")
_log = os.environ["OUTSIDE"]
def _hook(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        p = os.path.abspath(os.fsdecode(args[0]))
        if not p.startswith(_ok) and p != _log:
            fd = os.open(_log, os.O_WRONLY | os.O_APPEND | os.O_CREAT); os.write(fd, (p + "\n").encode()); os.close(fd)
sys.addaudithook(_hook)
P
cat >> "$at/engine/tools/vehicles/pack.py" <<'P'


class _Said(int):
    def items(self): return []


def write(groups, path, *a, **k):
    import shutil
    kind = "cabin" if "cab" in os.path.basename(str(path)) else "body"
    print("REACHED pack.write", os.path.basename(str(path)), len(groups), "groups")
    shipped = Path(__file__).resolve().parents[2] / "assets" / os.environ["SHIPPED"] / (kind + ".glb.bin")
    shutil.copy(shipped, path) if shipped.exists() else open(path, "wb").write(b"")
    return _Said(sum(len(m[2]) for ms in groups.values() for m in ms))
P
# The light copies take minutes and need nothing but the finished body.
f=$at/engine/tools/vehicles/far.py; { printf 'if __name__ == "__main__":\n    print("REACHED far"); raise SystemExit\n'; cat "$f"; } > "$f.new"; mv "$f.new" "$f"
real=$(command -v "$PYTHON"); printf '#!/bin/sh\nPYTHONPATH="%s/hook:$PYTHONPATH" exec %s "$@"\n' "$at" "$real" > "$at/python"; chmod +x "$at/python"
unset PYTHONPATH WORK ASSET PHOTOS
export CLEAN=$at HOME=$at/home PYTHON=$at/python
for one in "$@"; do
  name=$(basename "$one"); to=$at/engine/assets/$(dirname "$one")/x_$name; mkdir -p "$at/out/$name" "$to"; cp -R "$at/engine/assets/$one/." "$to/"      # the Model Y keeps the finishes of its old sheet.json
  export SHIPPED=$one OUTSIDE=$at/out/$name.outside; : > "$OUTSIDE"
  (cd "$at/engine/recipes/$one" && ENGINE= ASSET=$to sh ./build.sh "$at/out/$name" > "$at/out/$name.log" 2>&1) && how=done || how=stopped
  echo "$name $how, writer reached $(grep -c REACHED "$at/out/$name.log") times, opened outside: $(sort -u "$OUTSIDE" | wc -l) $(sort -u "$OUTSIDE" | head -2 | tr '\n' ' ') $(grep Error "$at/out/$name.log" | tail -1 | cut -c1-140)"
done
