"""The creases of measured/leans.json measured again: leans.py BODY.pkl [PHOTOGRAPHS...] prints what was taken, what all photographs say together and what each says alone.
Needs the photographs beside WORK as crop.py wants them. The lines are flat metres on the sheets of skins.pkl: `shoulder` runs from the front door round the car to the middle of
the tail and was traced in g7, g8, g9 and rear, which lay it within 5 mm of each other; `handle line` in g7; `corner`, between the clear lamp and the plate's bowl, in g9 and g8;
`bonnet` in g4 and high."""
import json, pickle, sys

import numpy as np

import flatmap as F
from band import K, Mir
from crop import photo
from vehicles import lean, panels

SEEN = {"shoulder": "g7 g6 rear g8 g9 g5", "handle line": "g7 g6 rear g8 g5", "corner": "g8 g9 rear", "bonnet": "g4 g2 g3 g1 high far red"}
H = {k: [m for m in v if len(m[2])] for k, v in pickle.load(open(sys.argv[1], "rb")).items() if k[1] != "x"}
views = {}
for name, q in json.load(open("leans.json")).items():
    for n in SEEN[name].split():
        if n not in views and (len(sys.argv) < 3 or n in sys.argv[2:]):
            views[n] = lean.View(Mir(K[n]) if K[n].place[0] < 0 else K[n], photo(n), H, name=n, wide=1600)
    S = F.SK[q["sheet"]]
    s = lean.Strip(S, panels.Flat(S), q["line"], q["up"], q["down"], **{a: q[a] for a in ("axis", "keep", "sharp", "crest") if a in q})
    print(name, "taken", q["above"], q["below"])
    print("   found", lean.measure([views[n] for n in SEEN[name].split() if n in views], [s], knots=len(q["above"]), place=1 if name == "bonnet" else 0.004)[0], flush=True)
