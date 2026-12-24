"""far.glb.bin within its limit of triangles: loose pieces that nobody finds from 34 m (nuts, dashes of the grille, seats, brakes) are left out
tyres have no tread, and body.py's plain panels (WORK/far.pkl) stand for the finished ones, before tools/vehicles/far.py thins the rest. Shade is read off the finished car.   python farther.py ASSET [TRIANGLES]"""
import json, os, pickle, sys
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from vehicles import far
from vehicles.pack import glb, join
from vehicles.wheels import lathe, orient

asset, most = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 6000


def tyre(v, seen):
    """A tyre of 192 triangles, as wide and high as the real one."""
    lo, hi = v.min(0), v.max(0)
    mid, R = (lo + hi) / 2, (hi[1] - lo[1]) / 2
    r, w = np.hypot(v[:, 1] - mid[1], v[:, 2] - mid[2]).min(), (hi[0] - lo[0]) / 2
    a, n, f = orient(lathe([(r, -w * .93), (R - .012, -w), (R, -w * .8), (R, w * .8), (R - .012, w), (r, w * .93)][::1], 20), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]])
    return (a + mid).astype(np.float32), n.astype(np.float32), f.astype(np.uint32), np.full(len(a), float(np.median(seen)), np.float32)


SMALL = dict(paint=.12, tail=.05, drl=.05, beam=.03, brake=.03, reverse=.03, cutrim=.05)          # what a piece must measure to stay; others .16
def plain():
    """The plain copy with the finished car's shade."""
    near = {(p, f): (cKDTree(v), seen) for p, f, v, _, _, seen in far.rows(asset / "body.glb.bin")}
    for (part, finish), L in sorted(pickle.load(open(Path(os.environ.get("WORK", ".")) / "far.pkl", "rb")).items()):
        v, n, f, _ = join(L)
        tree, seen = near[part, finish]
        yield part, finish, v, n, f, seen[tree.query(v)[1]].astype(np.float32)


ALL = list(plain())
sheet, rows = json.loads((asset / "sheet.json").read_text()), []
for part, finish, v, n, f, seen in ALL:
    # Behind the bright spokes stands one dark disc, in place of their sides and of the rim.
    if part.startswith("hub") or finish in ("metal", "caliper", "mirror", "rim"): continue
    if part.startswith("wheel") and finish == "within": v = v + np.float32([.105 * np.sign(v[0, 0]), 0, 0])
    if finish in ("decal", "signal"): v = v + n * np.float32(.006)          # out of reach of the paint's own 4 mm
    if finish == "rubber":
        v, n, f, seen = tyre(v, seen); rows.append((part, finish, v, n, f, seen)); continue
    _, back = np.unique(np.round(v / 1e-4), axis=0, return_inverse=True)
    g = back.ravel()[f]
    k = g.max() + 1
    of = connected_components(sp.csr_matrix((np.ones(2 * len(g)), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (k, k)), False)[1][g[:, 0]]
    keep = np.zeros(len(f), bool)
    for c in np.unique(of):
        t = of == c
        p = v[f[t].ravel()]
        keep[t] = np.linalg.norm(p.max(0) - p.min(0)) > SMALL.get(finish, .16)
    if keep.any(): rows.append((part, finish, v, n, f[keep], seen))
outside = far.seen_outside(rows, sheet)
# What lies on or in the paint is held as tightly as the paint, or it sinks into it.
fine = {"paint", "tint", "smoke", "trim", "satin", "black", "decal", "signal", "tail", "drl", "bowl"}
low, high = .0005, .015
for _ in range(9):
    middle = (low * high) ** .5
    if sum(len(r[4]) for r in far.slim(outside, middle, fine)) > most: low = middle
    else: high = middle
made = far.slim(outside, high, fine)
size = glb(made, str(asset / "far.glb.bin"))
print("far copy", sum(len(r[4]) for r in made), "triangles, %.1f mm off, outside finishes at most 4," % (high * 1000), size // 1024, "KB")
