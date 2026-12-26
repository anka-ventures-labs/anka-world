"""What every step of this car shares: where things are, the list of finished meshes, cameras and measured lines."""
import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
HERE = Path(__file__).resolve().parent
ATUM = HERE.parent.parent.parent
sys.path.insert(0, str(ATUM / "tools"))
import numpy as np
from scipy.interpolate import PchipInterpolator
from vehicles.photos import Camera
from vehicles.sheet import Sheet, resample

A = np.array
WORK = Path(os.environ.get("WORK", "."))
ASSET = Path(os.environ.get("ASSET", WORK / "asset"))
MEASURED = HERE / "measured"
AXLE = 2.950 / 2
TYRE = 0.5080 + 2 * 0.245 * 0.45
L = {k: A(v) for k, v in json.loads((MEASURED / "lines.json").read_text()).items()}
X = {k: A(v) for k, v in json.loads((MEASURED / "points.json").read_text()).items()}


class Cam(Camera):
    """A camera whose axis may lie off the middle of a cropped picture."""

    def __init__(s, c, size, mid=(0, 0)):
        super().__init__(c, size)
        s.mid = A(mid, float)

    def project(s, p):
        q, z = super().project(p)
        return q + s.mid, z

    def sight(s, p):
        return super().sight(np.atleast_2d(p) - s.mid)


K = {k: Cam(r["c"], r["size"], r["mid"]) for k, r in json.loads((MEASURED / "cameras.json").read_text()).items()}


class Mirrored:
    """The same camera on the other side of the car, for a picture that shows its left."""

    def __init__(s, c):
        s.c, s.place, s.size, s.focal = c, c.place * [-1, 1, 1], c.size, c.focal

    def sight(s, p):
        return s.c.sight(p) * [-1, 1, 1]

    def project(s, p):
        return s.c.project(A(p) * [-1, 1, 1])


class Heap(dict):
    """{(part, finish): [mesh, ...]}. Build the right side, `put` makes the left."""

    def put(self, part, finish, mesh, mirror=True):
        v, n, f = mesh[:3]
        self.setdefault((part, finish), []).append((v, n, f))
        if mirror:
            other = lambda s: s[:-1] + "l" if s.endswith(("-fr", "-rr", "-r")) else s
            self.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))


def lofted(rows, bu, bv, nu=260, nv=90, soft=None):
    """A sheet through a table of places [row][station]; bu, bv: knots as shares of the way along and across."""
    T = A(rows, float)
    step = lambda a: np.r_[0, np.cumsum(a)] / a.sum()
    s = step(np.linalg.norm(np.diff(T, axis=1), axis=2).mean(0))
    t = step(np.linalg.norm(np.diff(T, axis=0), axis=2).mean(1))
    along = PchipInterpolator(s, T, axis=1)

    def init(u, v):
        P, out = along(u), np.empty((len(u), 3))
        for i in range(0, len(u), 1000):
            j = np.arange(i, min(i + 1000, len(u)))
            out[j] = PchipInterpolator(t, P[:, j], axis=0)(v[j])[np.arange(len(j)), np.arange(len(j))]
        return out

    return Sheet(bu, bv, init, nu, nv, soft)


def outside(S, inner):
    """Normals away from a place inside the car."""
    if ((S.P - inner) * S.N).sum(1).mean() < 0:
        S.sign = -S.sign
        S.grid()
    return S


def by(line, axis):
    """A line in the order of one coordinate, each value once."""
    p = line[np.argsort(line[:, axis])]
    return p[np.r_[True, np.diff(p[:, axis]) > 1e-5]]


def at(line, axis, q):
    p = by(line, axis)
    return np.stack([np.interp(q, p[:, axis], p[:, k]) for k in range(3)], -1)


def write_json(path, what):
    """Whole or not at all: the game may be reading it."""
    t = str(path) + ".new"
    Path(t).write_text(json.dumps(what, indent=1))
    os.replace(t, path)
