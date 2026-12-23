"""The charging post from its measures: BLENDER=... python3 build.py OUT

Every number below was read off photographs that solve.py had placed and flattened (measures.json holds what it found), unless it says guess.
The post stands on y = 0, X right, front to -Z. Front and back are the same but for what hangs in the opening.
"""

import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from solids.field import bare, cut, mesh, slab
from solids.tube import cable
from vehicles import pack
from vehicles.shapes import fill

HIGH, SEAM, TOE, FOOT = 1.683, 1.643, 0.050, 0.0166
HALF, SIDE, STEEL = 0.397, 0.309, (0.3714, 0.0496)
ARCH = 1.3206
OPEN = dict(half=0.2475, top=1.383, low=0.3197, corner=0.085, lip=0.035)
LETTERS = [
    [(382, 301), (528, 303), (520, 318), (505, 327), (467, 327), (467, 421), (444, 421), (444, 326), (408, 326), (392, 318)],
    [(584, 305), (717, 306), (708, 320), (692, 330), (610, 330), (593, 320)],
    [(584, 353), (717, 352), (708, 367), (692, 376), (610, 376), (593, 367)],
    [(584, 402), (716, 402), (708, 416), (692, 424), (606, 424), (590, 414)],
    [(781, 307), (909, 308), (902, 322), (886, 330), (804, 331), (804, 353), (909, 354), (909, 425), (776, 425), (784, 410), (799, 402), (884, 402), (884, 377), (781, 377)],
    [(972, 308), (995, 308), (995, 402), (1095, 402), (1087, 417), (1070, 426), (972, 426)],
    [(1142, 305), (1276, 304), (1268, 320), (1250, 330), (1168, 330), (1151, 320)],
    [(1143, 352), (1272, 350), (1272, 422), (1249, 422), (1249, 375), (1167, 377), (1167, 424), (1144, 424)],
]  # Half millimetres on the flattened photograph, its middle at 840 and 1.7 m at 0.


def front(x):
    """How far the bulge of the front stands out."""
    return 0.1175 - 0.0395 * (x / 0.3001) ** 2


def width(y):
    return np.interp(y, [0, 1.13, 1.17, 1.20, 1.23, 1.26, 1.275, 1.30, 1.315, 3], [SIDE, SIDE, 0.3105, 0.3135, 0.322, 0.341, 0.363, 0.391, HALF, HALF])


def opening(x, y):
    middle = OPEN["low"] + OPEN["half"]
    return np.where(y < middle, np.hypot(x, y - middle), cut(abs(x) - OPEN["half"], y - OPEN["top"], OPEN["corner"]) + OPEN["half"]) - OPEN["half"]


def plan(x, z, half, r):
    return cut((abs(z) - front(x)) * 0.97, abs(x) - half, r)


def arch(y, z, r):
    """Outside the round-headed window that the steel stands in, seen from the end."""
    middle = ARCH - STEEL[1]
    return np.where(y > middle, np.hypot(z, y - middle), abs(z)) - r


def shell(x, y, z):
    # The hem of the cover rises over the steel, whose round head stands in it as in a window.
    lift = 0.034 * np.maximum(1 - (z / 0.062) ** 2, 0)
    d = plan(x, z, width(y - lift), np.interp(y, [1.1, 1.3], [0.009, 0.026]))
    d = cut(d, -cut(arch(y, z, STEEL[1] + 0.001), SIDE + 0.02 - abs(x)), 0.004)
    d = cut(cut(d, y - (SEAM - 0.0015), 0.0015), TOE - y, 0.004)
    return cut(d, -opening(x, y), 0.0025)


def cap(x, y, z):
    return cut(np.hypot(y - 1.4903, z) - 0.0105, abs(x) - HALF - 0.0012, 0.0012)


def screw(x, y, z):
    return cut(np.hypot(abs(x) - 0.215, y - 1.661) - 0.0055, abs(z) - front(x) - 0.0006, 0.0008)


def toe(x, y, z):
    d = cut(cut(plan(x, z, 0.3005, 0.006) + 0.004, y - TOE - 0.01), FOOT - y, 0.003)
    screws = np.hypot(abs(x) - 0.1756, y - 0.038) - 0.0095
    return cut(d, -cut(screws, front(x) - 0.014 - abs(z), 0), 0.001)


def lid(x, y, z):
    d = plan(x, z, HALF - 0.0015, 0.026) + 0.001
    return cut(cut(d, y - HIGH, 0.027), SEAM + 0.0015 - y, 0.0015)


def steel(x, y, z):
    d = cut(cut(abs(x) - STEEL[0], abs(z) - STEEL[1], 0.009), abs(y - 0.665) - 0.665, 0.002)
    d = cut(d, arch(y, z, STEEL[1]), 0.001)
    return cut(d, 0.004 - opening(x, y))


def liner(x, y, z):
    t = opening(x, y)
    d = cut(-(t + OPEN["lip"]), abs(z) - front(x) - 0.0012, 0.028)
    return cut(d, t - 0.0008, 0.004)


def outlet(x, y, z):
    x = x - 0.166
    grow = (y - 1.235) * 0.09
    return cut(cut(abs(x) - 0.043 - grow, abs(z) - 0.047 - grow, 0.024), abs(y - 1.297) - 0.062, 0.012)


def holster(x, y, z):
    # Seen flat it is a wedge that leans on the lining.
    return cut(abs(z) - 0.042, slab([(-0.146, 1.345), (-0.2135, 1.345), (-0.2135, 1.066), (-0.193, 1.058), (-0.150, 1.142)], x, y, 0.014), 0.014)


def mark(way):
    out = []
    for loop in LETTERS:
        p = np.array(loop, float)
        q = np.c_[(840 - p[:, 0]) / 2000 * -way, 1.7 - p[:, 1] / 2000]
        v, f = fill(Polygon(q), 0.012)
        x, y = v[:, 0], v[:, 1]
        P = np.c_[x, y, way * (front(x) + 0.0007)]
        n = np.c_[2 * 0.0395 / 0.3001**2 * x, 0 * x, np.full(len(x), way)]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        turn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
        f = np.where(((turn * n[f].sum(1)).sum(1) < 0)[:, None], f[:, ::-1], f)
        out.append((P, n, f))
    return out


def pad(x, y, z):
    # The kerb of concrete that it is bolted to: a guess, after the ones in San Mateo.
    d = np.hypot(np.maximum(abs(x) - 0.26, 0), z) - 0.19
    return cut(d + np.maximum(-y, 0) * -0.08, abs(y + 0.11) - 0.11, 0.012)


def build(out):
    behind = lambda x, y, z: (opening(x, y) < 0.006) & (abs(z) < front(x) - 0.004)
    paint = [bare(mesh(shell, (-0.41, 0.03, -0.13), (0.41, 1.66, 0.13), 0.005, fine=[(1, SEAM, 0.006, 0.0008), (1, TOE, 0.008, 0.001)]), behind), mesh(lid, (-0.41, 1.63, -0.13), (0.41, 1.70, 0.13), 0.004, fine=[(1, SEAM, 0.005, 0.0008)]), mesh(toe, (-0.33, 0.0, -0.13), (0.33, 0.075, 0.13), 0.003, fine=[(1, FOOT, 0.005, 0.001)])]
    disc = lambda y, r: (np.array([[r * np.sin(a), y, r * np.cos(a)] for a in np.linspace(0, 2 * np.pi, 25)[:-1]] + [[0, y, 0]]), np.tile([0.0, -1, 0], (25, 1)), np.array([[(i + 1) % 24, i, 24] for i in range(24)]))
    lead = [(0.168, 1.25, 0), (0.172, 1.05, 0), (0.172, 0.80, -0.004), (0.158, 0.60, -0.010), (0.112, 0.455, -0.016), (0.030, 0.392, -0.018), (-0.050, 0.425, -0.014), (-0.096, 0.53, -0.008), (-0.113, 0.70, -0.002), (-0.112, 0.88, 0), (-0.118, 0.985, 0)]
    plug = [(-0.1165, 0.965, 0), (-0.119, 0.990, 0), (-0.126, 1.03, 0), (-0.138, 1.075, 0), (-0.152, 1.115, 0), (-0.170, 1.165, 0)]
    side = lambda rule, low, high, step: [mesh(rule, [min(s * low[0], s * high[0]), *low[1:]], [max(s * low[0], s * high[0]), *high[1:]], step) for s in (-1, 1)]
    paint += side(lambda x, y, z: cut(cap(x, y, z), 0.392 - abs(x)), (0.389, 1.475, -0.015), (0.402, 1.505, 0.015), 0.001)
    screws = [mesh(lambda x, y, z: cut(cut(screw(x, y, z), front(x) - 0.003 - w * z), -s * x), [min(s * 0.206, s * 0.224), 1.652, min(w * 0.082, w * 0.106)], [max(s * 0.206, s * 0.224), 1.670, max(w * 0.082, w * 0.106)], 0.0007) for s in (-1, 1) for w in (-1, 1)]
    groups = {
        ("post", "white"): paint,
        ("post", "steel"): [bare(mesh(steel, (-0.385, -0.01, -0.06), (0.385, 1.34, 0.06), 0.003), lambda x, y, z: abs(x) < SIDE - 0.004)] + screws,
        ("post", "red"): [mesh(liner, (-0.26, 0.30, -0.13), (0.26, 1.40, 0.13), 0.003)],
        ("post", "black"): [mesh(outlet, (0.10, 1.22, -0.07), (0.235, 1.375, 0.07), 0.0025), mesh(holster, (-0.23, 1.04, -0.055), (-0.13, 1.36, 0.055), 0.0025)],
        ("post", "lamp"): [disc(OPEN["top"] - OPEN["lip"] - 0.0008, 0.034)],
        ("post", "concrete"): [mesh(pad, (-0.52, -0.23, -0.26), (0.52, 0.02, 0.26), 0.005)],
        ("mark", "mark"): mark(-1) + mark(1),
        ("lead", "rubber"): cable(lead, 0.0125),
        ("plug", "black"): cable(plug, [0.0145, 0.017, 0.0215, 0.0235, 0.022, 0.019]),
    }
    for k, L in groups.items():
        print(k, sum(len(q[2]) for q in L), flush=True)
    # Plain white under a wide sky shows a degree of direction and a fiftieth of shading.
    close = dict(white=0.008, red=0.005, steel=0.012)
    return pack.write(groups, out, error=dict(white=0.0004, steel=0.0004, red=0.0004, black=0.0006, concrete=0.0015, rubber=0.0008), turn=close, tone=close, seams=dict(white=0.007, red=0.005, steel=0.006),
        shade=dict(reach=0.6, clear=["mark", "lamp"], alone=["lead", "plug"], samples=192), covered=0.12, kept="kept" in sys.argv, tmp="/tmp/charging_post")  # fmt: skip


if __name__ == "__main__":
    print(build(sys.argv[1]))
