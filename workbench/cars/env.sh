# Source this first: . keep_cars/env.sh
# ENGINE  a checkout of Atum World          KEEP    this folder
# OUT     where pictures and trials go      PHOTOS  the folder with the photographs of the car at hand (see its photographs.json)
# PYTHON  with numpy, scipy, opencv, shapely, meshoptimizer        GODOT   the engine's binary, for headless runs
# GAME    a game's folder that shows a street, only for street.sh  RENDER  the command that draws, if Godot itself must not be called (a queue)
: "${ENGINE:?set ENGINE to a checkout of Atum World}"
export ENGINE KEEP=${KEEP:-$(cd "$(dirname "${BASH_SOURCE:-$0}")" && pwd)} OUT=${OUT:-/tmp/cars} PYTHON=${PYTHON:-python3} GODOT=${GODOT:-godot}
export PYTHONPATH=$ENGINE:$ENGINE/tools:$KEEP PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=${OMP_NUM_THREADS:-2}
mkdir -p "$OUT"
