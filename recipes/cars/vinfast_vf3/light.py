"""light.py FOLDER ...: far.glb.bin by tools/vehicles/far.py, without the many loose small pieces that nobody sees at 40 m."""
import sys
from kit import *
from vehicles import far
every = far.rows
# Left out: the grille's studs, badges on the wheels, the walls and boards behind the doors' shut lines.
OUT = lambda part, finish: finish == "grille" or (part.startswith("wheel") and finish == "metal") or (part.startswith("door") and finish in ("black", "within"))
far.rows = lambda path: [r for r in every(path) if not OUT(r[0], r[1])]
thin = far.thin
far.thin = lambda v, n, f, seen, off, turn, *a: thin(v, n, f, seen, off * (1 if off < .0045 else 1.2), turn * (1 if off < .0045 else .08), *a)  # plastic and rubber may lose more than paint and glass: up to 18 mm
for folder in sys.argv[1:]: far.main(folder, 6000)
