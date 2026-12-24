"""The traced lines in space: python space.py writes measured/lines.json. Import it for the cameras and for the traces in each picture's own pixels."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3] / "tools")]
from vehicles import photos
from vehicles.photos import Camera
import lines_seen
OUT = HERE.parent / "measured"
CAMS = json.loads((OUT / "cameras.json").read_text())


class View(Camera):
    """A solved camera. Drawings that somebody squeezed keep that in `wide`: pix() takes a picture's pixels to the camera's, and back."""

    def __init__(s, r):
        super().__init__(r["c"], r["size"])
        s.wide, s.photo, s.picture = r["wide"], r["photo"], r["picture"]

    def pix(s, p, back=False):
        k, m = np.exp(np.array([-1, 1]) * s.wide * (-1 if back else 1)), np.array(s.size) / 2
        return (np.asarray(p, float) - m) * k + m


VIEW = {k: View(r) for k, r in CAMS.items()}


def traces(name):
    out = {}
    for cut, p in lines_seen.L[name]:
        v, x, y, k = lines_seen.CUT[cut]
        out.setdefault(v, []).append(np.array(p, float) / k + [x, y])
    return {v: np.concatenate(p) for v, p in out.items()}


def side_of(v):
    return {"p58": -1, "p62": -1, "p63": -1, "R": -1}.get(v, 1)


def solve(name, stiff=0.1, knots=11, only=None):
    t = {v: VIEW[v].pix(p) for v, p in traces(name).items() if only is None or v in only}
    # Views of the left side are turned into views of the right one by mirroring the camera itself, so that nothing has to be guessed.
    cams = {}
    for v in t:
        c = VIEW[v]
        cams[v] = Mirrored(c) if side_of(v) < 0 else c
    # A rough line: every fifth of the way along, where the two views with the widest angle between them meet.
    mid = {v: cams[v].sight(p[len(p) // 2])[0] for v, p in t.items()}
    a, b = max(((a, b) for a in t for b in t if a < b), key=lambda q: np.linalg.norm(np.cross(mid[q[0]], mid[q[1]])))
    best = None
    for flip in (1, -1):
        pa, pb = photos.dense(t[a], 41), photos.dense(t[b][::flip], 41)
        m = [photos.meet({a: x, b: y}, {a: cams[a], b: cams[b]}) for x, y in zip(pa, pb)]
        far = sum(q[1] for q in m)
        if best is None or far < best[0]: best = (far, np.array([q[0] for q in m])[::8])
    P, miss = photos.line(t, cams, best[1], knots=knots, stiff=stiff)
    mm = {v: round(float(miss[v] / cams[v].focal * np.linalg.norm(P.mean(0) - cams[v].place) * 1000), 1) for v in t}
    return P, mm


class Mirrored(Camera):
    """What a camera on the other side of the centre plane would have seen, with x still running the same way in its picture."""

    def __init__(s, c):
        s.o, s.size, s.c = c, c.size, c.c

    @property
    def place(s): return s.o.place * [-1, 1, 1]
    @property
    def focal(s): return s.o.focal
    def project(s, X): return s.o.project(np.atleast_2d(X) * [-1, 1, 1])
    def sight(s, p): return s.o.sight(p) * [-1, 1, 1]


if __name__ == "__main__":
    out = {}
    names = sys.argv[1:] or list(lines_seen.L)
    old = json.loads((OUT / "lines.json").read_text()) if (OUT / "lines.json").exists() else {}
    for n in names:
        if len(traces(n)) < 2 or n.startswith("arch"): continue
        P, mm = solve(n, knots=17 if n in ("lamp", "blade_t", "blade_b", "bar_low", "arch_f", "arch_r", "canopy", "grille") else 11)
        old[n] = P.round(4).tolist()
        (OUT / "lines.json").write_text(json.dumps(old).replace("]],", "]],\n"))
        print(n, mm, P[[0, len(P) // 2, -1]].round(3).tolist(), flush=True)
