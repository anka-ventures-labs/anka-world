"""The steering wheel in its own frame: x across, y up its face, height towards the driver."""
from kit import *
import shapely
import shapely.geometry as sg
from shapely import affinity
from vehicles.shapes import even, face, grid, join, lerp, nrm, oval


def badge(high=0.045):
    """The maker's sign as a plain outline: one V, its arms cut at a slant, traced from the bonnet's."""
    k = high / 0.098
    q = [(-0.050, 0.049), (-0.041, 0.049), (-0.004, -0.017), (0, -0.025), (0.004, -0.017), (0.041, 0.049), (0.050, 0.049), (0.043, 0.033), (0.010, -0.037), (0, -0.049), (-0.010, -0.037), (-0.043, 0.033)]
    return [sg.Polygon([(x * k, y * k) for x, y in q])]


def wheel(H, centre, normal, up, R=0.178, flat=0.133, grip=0.0165, mark=badge):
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
    thumb = np.exp(-(((t - 38) / 10) ** 2)) + np.exp(-(((t - 142) / 10) ** 2))
    bottom = np.clip((-L[:, 1] - flat + 0.03) / 0.03, 0, 1)
    sec = np.stack([oval(grip + 0.0078 * q - 0.002 * b, grip - 0.0018 + 0.0022 * q - 0.002 * b, 30, 2.3) - A([0.0, 0]) for q, b in zip(thumb, bottom)])  # thumb rests at ten and two, as photographed
    rim = tube(at(L, np.zeros(len(L))), sec, up=w, closed=True)
    # Two tones: the lower part of the rim, between the lower spokes' ends, is the light hide.
    put("in-rimhide", rim)
    for k in (np.argmin(np.abs(t - 58)), np.argmin(np.abs(t - 122)), np.argmin(np.abs(t + 38)), np.argmin(np.abs(t + 142))):
        q = np.linspace(0, 2 * np.pi, 40)
        d = nrm(np.roll(L, -1, 0)[k] - L[k - 1])
        n = A([d[1], -d[0]])
        s0 = sec[k][:, 0].max() + 0.0002
        s1 = sec[k][:, 1].max() + 0.0002
        put("in-dark", tube(at(np.repeat(L[k : k + 1], 40, 0) + n * (s0 * np.cos(q))[:, None], s1 * np.sin(q)), oval(0.0011, 0.0005, 6), up=x * d[0] + y * d[1]))
    # The hide is laced along the inside of the rim, all the way but for the spokes.
    from vehicles.shapes import stitches
    d_ = nrm(np.roll(L, -1, 0) - np.roll(L, 1, 0))
    inn = L + np.c_[-d_[:, 1], d_[:, 0]] * (sec[:, :, 0].max(1) * 0.93)[:, None]
    for lo, hi in ((22, 158), (-62, -12), (-168, -118)):
        k_ = np.nonzero((t > lo) & (t < hi))[0]
        k_ = k_[np.argsort(t[k_])]
        P_ = even(at(inn[k_], sec[k_, :, 1].max(1) * 0.42), 260)
        N_ = nrm(np.repeat(w[None], 260, 0) * 0.5 + nrm(c - P_) * 0.87)
        put("in-thread", stitches(P_, N_, pitch=0.0062, length=0.0060, r=0.0007, slant=0.55))
    sym = lambda P: [(p, q) for p, q in P] + [(-p, q) for p, q in P[::-1] if p]
    mm = lambda P: [(p / 1000, q / 1000) for p, q in P]
    facet = lambda p: 0.0045 * np.clip((np.abs(p[:, 0]) * 0.75 + p[:, 1] - 0.058) / 0.030, 0, 1)
    dome = lambda p: 0.004 - facet(p) - 0.010 * (np.abs(p[:, 0]) / 0.09) ** 2.6 - 0.008 * np.clip(np.abs(p[:, 1]) / 0.08, 0, 2) ** 3
    hub = sg.Polygon(sym(mm([(0, -77), (26, -75), (44, -64), (62, -34), (78, 4), (84, 34), (76, 56), (58, 69), (28, 74), (0, 75)]))).buffer(-0.006).buffer(0.006, quad_segs=8)
    pad = hub.buffer(-0.0012)
    put("in-dark", plate(hub.buffer(0.001), lambda p, h: at(p, dome(p) - 0.004 + h), 0.030, 0.001, 2, h=0.010))
    put("in-hub", plate(pad, lambda p, h: at(p, dome(p) + h), 0.014, 0.0045, 5, h=0.005))
    for m in mark():
        put("in-chrome", plate(affinity.translate(m, 0, 0.002), lambda p, h: at(p, dome(p) + 0.0050 + h), 0.006, 0.0022, 5, h=0.003))
    # Side spokes with their keys, and the lower one, which forks.
    spoke = sg.Polygon(mm([(70, 44), (100, 47), (132, 46), (168, 48), (170, 4), (152, -6), (120, -10), (90, -12), (62, -12)])).buffer(-0.004).buffer(0.004)
    fw = lambda p: -0.017 + 0.010 * np.clip((np.abs(p[:, 0]) - 0.10) / 0.06, 0, 1) ** 2
    keys = sg.Polygon(mm([(90, 42), (132, 42), (146, 34), (149, 14), (140, -1), (118, -6), (84, -6), (86, 20)])).buffer(-0.004).buffer(0.004)
    flip = lambda P: affinity.scale(P, -1, 1, origin=(0, 0))
    for side in (spoke, flip(spoke)):
        put("in-rimhide", plate(side, lambda p, h: at(p, fw(p) + h), 0.022, 0.004, 4, h=0.010))
    for side in (keys, flip(keys)):
        put("in-gloss", plate(side, lambda p, h: at(p, fw(p) + 0.0018 + h), 0.004, 0.0009, 2, h=0.010))
        g = np.sign(side.centroid.x)
        put("in-satin", plate(side.buffer(0.0022).difference(side.buffer(-0.0004)), lambda p, h: at(p, fw(p) + 0.0022 + h), 0.004, 0.0008, 2, h=0.010))
        for cx, cy, w_, h_ in ((0.116, 0.024, 0.030, 0.026), (0.098, -0.001, 0.0155, 0.0085), (0.1155, -0.001, 0.0155, 0.0085), (0.133, 0.001, 0.0145, 0.0085)):
            k_ = affinity.translate(sg.box(-w_ / 2 + 0.002, -h_ / 2 + 0.002, w_ / 2 - 0.002, h_ / 2 - 0.002).buffer(0.002), g * cx, cy)
            put("in-low", plate(k_, lambda p, h: at(p, fw(p) + 0.0036 + h), 0.003, 0.0010, 2))
            pass
        icon = lambda q, cx, cy, up=0.0039: [put("in-icon", plate(affinity.translate(g_, g * cx, cy), lambda p, h: at(p, fw(p) + up + h), 0.0002, 0, 1)) for g_ in getattr(q, "geoms", [q])]
        bar = lambda *q: sg.LineString(q).buffer(0.00035, cap_style=2)
        ok = affinity.translate(sg.box(-0.0050, -0.0040, 0.0050, 0.0040).buffer(0.0008), g * 0.116, 0.024)
        put("in-gloss", plate(ok, lambda p, h: at(p, fw(p) + 0.0048 + h), 0.003, 0.0008, 2))
        icon(sg.Point(-0.0014, 0).buffer(0.0011).difference(sg.Point(-0.0014, 0).buffer(0.0007)).union(bar((0.0007, 0.0011), (0.0007, -0.0011))).union(bar((0.0022, 0.0011), (0.0009, 0), (0.0022, -0.0011))), 0.116, 0.024, 0.0050)
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):  # an arrow each way, plus and minus above and below
            icon(bar((-0.0008 * ax - 0.0012 * ay, -0.0012 * ax - 0.0008 * ay), (0.0006 * ax, 0.0006 * ay), (-0.0008 * ax + 0.0012 * ay, 0.0012 * ax - 0.0008 * ay)), 0.116 + g * ax * 0.0105, 0.024 + ay * 0.0092)
        if g < 0:  # telephone, voice, source
            icon(sg.Point(0, 0).buffer(0.0022).difference(sg.Point(0.0009, 0.0009).buffer(0.0021)), 0.098, -0.001), icon(sg.box(-0.0007, -0.0004, 0.0007, 0.0022).union(bar((-0.0014, 0.0002), (0, -0.0013), (0.0014, 0.0002))).union(bar((0, -0.0013), (0, -0.0022))), 0.1155, -0.001), icon(bar((-0.0022, 0), (0.0022, 0)).union(bar((-0.0022, 0.0012), (0.0010, 0.0012))), 0.133, 0.001)
        else:  # lane, wheel, distance
            icon(bar((-0.0018, -0.0020), (-0.0006, 0.0020)).union(bar((0.0018, -0.0020), (0.0006, 0.0020))), 0.098, -0.001), icon(sg.Point(0, 0).buffer(0.0021).difference(sg.Point(0, 0).buffer(0.0015)).union(bar((-0.0018, 0), (0.0018, 0))), 0.1155, -0.001), icon(sg.box(-0.0018, -0.0004, 0.0018, 0.0010).union(sg.Point(-0.001, -0.0008).buffer(0.0006)).union(sg.Point(0.001, -0.0008).buffer(0.0006)), 0.133, 0.001)
    leg = sg.Polygon(mm([(16, -70), (44, -62), (60, -92), (76, -118), (74, -128), (20, -128), (22, -104), (14, -84)])).buffer(-0.003).buffer(0.003)
    fl = lambda p: np.interp(-p[:, 1], [0.05, 0.085, 0.112, 0.130], [-0.020, -0.012, 0.006, 0.0165])
    bar = sg.Polygon(sym(mm([(0, -128), (30, -128), (30, -112), (0, -112)])))
    for part in (leg, flip(leg), bar):
        put("in-satin2", plate(part, lambda p, h: at(p, fl(p) + h), 0.012, 0.0024, 3, h=0.009))
    # Column cover and the stalk behind the wheel.
    k = np.linspace(0, 1, 9)
    col = c - w * (0.036 + k[:, None] * 0.24) - A([0, 1, 0]) * k[:, None] * 0.010
    H.put("cabin", "in-low", tube(col, np.stack([oval(lerp(0.044, 0.070, q), lerp(0.044, 0.056, q), 32, 2.8) for q in k]), up=(0, 1, 0)), mirror=False)
    for g in (-1, 1):
        q = np.linspace(0, 1, 26)
        s_ = np.c_[g * lerp(0.045, 0.228, q), 0.012 + 0.010 * q]
        big = np.interp(q, [0, 0.55, 0.68, 0.95, 1], [0.55, 0.55, 1.0, 1.0, 0.90])
        H.put("cabin", "in-low", tube(at(s_, -0.066 + 0.018 * q), np.stack([oval(0.0165 * z, 0.0115 * z, 28, 5.0) for z in big]), up=w), mirror=False)
        e = at(A([[g * 0.200, 0.0205]]), -0.066 + 0.018 * 0.85 + 0.0120)[0]
        H.put("cabin", "in-icon", plate(sg.Polygon([(-0.010, 0.0016), (-0.0072, 0), (-0.010, -0.0016)]).union(sg.box(-0.0050, -0.0011, 0.0060, 0.0011)), lambda p, h: e + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * w, 0.0003, 0, 1), mirror=False)
    return dict(pivot=c.round(4).tolist(), axis=w.round(4).tolist(), radius=R, section=grip, tilt=round(float(-np.arctan2(w[1], w[2])), 4))


if __name__ == "__main__":
    H = Heap()
    print(wheel(H, (0, 1, 0), (0, 0.38, 0.92), (0, 1, 0)), {k: sum(len(m[2]) for m in v) for k, v in H.items()})
