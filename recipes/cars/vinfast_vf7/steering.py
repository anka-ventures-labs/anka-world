"""The steering wheel in its own frame: x across, y up its face, height towards the driver."""
from kit import *
import shapely
import shapely.geometry as sg
from shapely import affinity
from vehicles.shapes import face, grid, join, lerp, nrm, oval


def badge(high=0.030):
    """The maker's sign as a plain outline: a V whose arms are cut level at the top, with a smaller V inside."""
    k = high
    outer = sg.Polygon([(-0.95 * k, 0.5 * k), (-0.62 * k, 0.5 * k), (0, -0.22 * k), (0.62 * k, 0.5 * k), (0.95 * k, 0.5 * k), (0.12 * k, -0.5 * k), (-0.12 * k, -0.5 * k)])
    inner = sg.Polygon([(-0.44 * k, 0.5 * k), (-0.20 * k, 0.5 * k), (0, 0.24 * k), (0.20 * k, 0.5 * k), (0.44 * k, 0.5 * k), (0, -0.06 * k)])
    return [outer, inner]


def wheel(H, centre, normal, up, R=0.178, flat=0.140, grip=0.0165, mark=badge):
    """Adds the wheel to the heap as part `steer`. flat: how far below the middle the rim runs level."""
    c, w = A(centre, float), nrm(A(normal, float))
    y = nrm(A(up, float) - w * (A(up, float) @ w))
    x = np.cross(y, w)
    at = lambda p, h: c + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * w
    put = lambda f, *m: H.put("steer", f, *m, mirror=False)
    a = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    ring = sg.Polygon(np.c_[R * np.cos(a), R * np.sin(a) * 0.985]).intersection(sg.box(-1, -flat, 1, 1)).buffer(-0.045).buffer(0.045, quad_segs=24)
    L = np.array([ring.exterior.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, 220, endpoint=False)])
    L = L if sg.LinearRing(L).is_ccw else L[::-1]
    t = np.degrees(np.arctan2(L[:, 1], L[:, 0]))
    thumb = np.exp(-(((np.abs(t) - 28) / 13) ** 2)) + np.exp(-(((np.abs(t) - 152) / 13) ** 2))
    bottom = np.clip((-L[:, 1] - flat + 0.03) / 0.03, 0, 1)
    sec = np.stack([oval(grip + 0.0022 * q - 0.002 * b, grip - 0.0018 - 0.002 * b, 26, 2.3) for q, b in zip(thumb, bottom)])
    rim = tube(at(L, np.zeros(len(L))), sec, up=w, closed=True)
    # Two tones: the lower part of the rim, between the lower spokes' ends, is the light hide.
    put("in-rimhide", rim)
    for k in (np.argmin(np.abs(t - 14)), np.argmin(np.abs(t - 166)), np.argmin(np.abs(t + 52)), np.argmin(np.abs(t + 128))):
        q = np.linspace(0, 2 * np.pi, 40)
        d = nrm(np.roll(L, -1, 0)[k] - L[k - 1])
        n = A([d[1], -d[0]])
        s0 = sec[k][:, 0].max() + 0.0002
        s1 = sec[k][:, 1].max() + 0.0002
        put("in-dark", tube(at(np.repeat(L[k : k + 1], 40, 0) + n * (s0 * np.cos(q))[:, None], s1 * np.sin(q)), oval(0.0007, 0.0004, 6), up=x * d[0] + y * d[1]))
    sym = lambda P: [(p, q) for p, q in P] + [(-p, q) for p, q in P[::-1] if p]
    mm = lambda P: [(p / 1000, q / 1000) for p, q in P]
    dome = lambda p: -0.006 - 0.010 * (np.abs(p[:, 0]) / 0.07) ** 2.6 - 0.008 * np.clip(np.abs(p[:, 1] + 0.008) / 0.06, 0, 2) ** 3
    hub = sg.Polygon(sym(mm([(0, -66), (22, -65), (38, -58), (52, -30), (62, 4), (64, 26), (56, 38), (36, 43), (0, 45)]))).buffer(-0.006).buffer(0.006, quad_segs=8)
    pad = hub.buffer(-0.0012)
    put("in-dark", plate(hub.buffer(0.001), lambda p, h: at(p, dome(p) - 0.004 + h), 0.018, 0.001, 2, h=0.010))
    put("in-hub", plate(pad, lambda p, h: at(p, dome(p) + h), 0.010, 0.0022, 4, h=0.007))
    for m in mark(0.026):
        put("in-satin", plate(affinity.translate(m, 0, -0.004), lambda p, h: at(p, dome(p) + 0.0012 + h), 0.002, 0.0004, 2, h=0.004))
    # Side spokes with their keys, and the lower one, which forks.
    spoke = sg.Polygon(mm([(58, 32), (90, 26), (128, 25), (166, 30), (168, 2), (150, -14), (118, -22), (84, -28), (54, -26)])).buffer(-0.004).buffer(0.004)
    fw = lambda p: -0.017 + 0.010 * np.clip((np.abs(p[:, 0]) - 0.10) / 0.06, 0, 1) ** 2
    keys = sg.Polygon(mm([(70, 24), (104, 20), (128, 19), (134, 8), (126, -8), (100, -16), (72, -20)])).buffer(-0.004).buffer(0.004)
    flip = lambda P: affinity.scale(P, -1, 1, origin=(0, 0))
    for side in (spoke, flip(spoke)):
        put("in-rimhide", plate(side, lambda p, h: at(p, fw(p) + h), 0.022, 0.004, 4, h=0.010))
    for side in (keys, flip(keys)):
        put("in-gloss", plate(side, lambda p, h: at(p, fw(p) + 0.0018 + h), 0.004, 0.0009, 2, h=0.010))
        g = np.sign(side.centroid.x)
        for px, py, r in ((0.088, 0.002, 0.0), (0.088, 0.013, 0), (0.088, -0.009, 0), (0.077, 0.002, 0), (0.099, 0.002, 0), (0.118, 0.008, 0), (0.116, -0.005, 0)):
            put("in-icon", plate(sg.Point(g * px, py).buffer(0.0018, quad_segs=4), lambda p, h: at(p, fw(p) + 0.0021 + h), 0.0002, 0, 1))
    leg = sg.Polygon(mm([(12, -58), (40, -52), (64, -136), (58, -146), (44, -146), (36, -140), (20, -84), (12, -80)])).buffer(-0.003).buffer(0.003)
    fl = lambda p: np.interp(-p[:, 1], [0.05, 0.09, 0.125, 0.146], [-0.017, -0.012, -0.002, 0.002])
    bar = sg.Polygon(sym(mm([(0, -78), (16, -78), (19, -60), (0, -56)])))
    for part in (leg, flip(leg), bar):
        put("in-satin2", plate(part, lambda p, h: at(p, fl(p) + h), 0.012, 0.0024, 3, h=0.009))
    # Column cover and the stalk behind the wheel.
    k = np.linspace(0, 1, 9)
    col = c - w * (0.036 + k[:, None] * 0.24) - A([0, 1, 0]) * k[:, None] * 0.010
    H.put("cabin", "in-low", tube(col, np.stack([oval(lerp(0.044, 0.070, q), lerp(0.044, 0.056, q), 32, 2.8) for q in k]), up=(0, 1, 0)), mirror=False)
    for g in (-1, 1):
        q = np.linspace(0, 1, 20)
        s = np.c_[g * lerp(0.045, 0.185, q), lerp(0.004, 0.030, q**1.3)]
        r = np.interp(q, [0, 0.3, 0.75, 0.97, 1], [1, 0.85, 1.0, 0.92, 0.5])
        H.put("cabin", "in-low", tube(at(s, -0.070 + 0.014 * q), np.stack([oval(0.0095 * z, 0.0055 * z, 20, 2.6) for z in r]), up=w), mirror=False)
    return dict(pivot=c.round(4).tolist(), axis=w.round(4).tolist(), radius=R, section=grip, tilt=round(float(-np.arctan2(w[1], w[2])), 4))


if __name__ == "__main__":
    H = Heap()
    print(wheel(H, (0, 1, 0), (0, 0.38, 0.92), (0, 1, 0)), {k: sum(len(m[2]) for m in v) for k, v in H.items()})
