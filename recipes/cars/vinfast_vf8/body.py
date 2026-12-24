"""The outside: panels cut from the surfaces along measured lines, glass, lamps, trim, wheels. Writes WORK/body.pkl and body.json."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
import shapely.ops as so
from shapely import affinity
from vehicles import panels, wheels
from vehicles import shapes
from vehicles.shapes import even, face, grid, nrm, oval, plate, skin
from vehicles.crease import Creased
import sheets

H = Heap()
D = pickle.load(open(WORK / "sheets.pkl", "rb"))
lerp = sheets.lerp


def outward(m):
    """A closed mesh with its outside out, by the sign of its volume."""
    v, n, f = m
    p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0:
        f = f[:, ::-1]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    return v, (-n if np.einsum("ij,ij->", g, n[f[:, 0]]) < 0 else n), f


tube = lambda *a, **k: outward(shapes.tube(*a, **k))


class Skin:
    """A surface, its flat map, and what is laid on it."""

    def __init__(s, sheet):
        s.S, s.F = sheet, panels.Flat(sheet)
        s.w, s.h = s.F.pu[-1], s.F.pv[-1]

    def seam(s, P, run=0.05, near=0.012):
        """A long line that runs off the surface: the part that lies on it, carried straight on past its ends."""
        u, v, d = s.S.foot(A(P))
        k = np.nonzero(d < near)[0]
        q = panels.smooth(s.F.to(u, v)[k[0] : k[-1] + 1][2:-2], 0.02)
        return np.vstack([q[0] + (q[0] - q[8]) / np.linalg.norm(q[0] - q[8]) * run, q, q[-1] + (q[-1] - q[-9]) / np.linalg.norm(q[-1] - q[-9]) * run])

    def on(s, P, ext=0.0, n=160):
        return panels.on(s.S, s.F, P, n=n, ext=ext)

    def lay(s, view, z, pts, step=9):
        """A trace read from an enlarged piece (scale, x0, y0) of a picture. A picture of the left side is looked at in the mirror."""
        k, x, y = z
        p = A([(a / k + x, b / k + y) for a, b in pts])
        c = K[view]
        if view in ("of", "ofq", "os", "cs", "g5") and FLIP[0]:
            c = Mirrored(c)
        o = panels.lay(c.place, c.sight(p), s.S, s.F)
        return A(o)

    def loop(s, view, z, pts, r=0.0, ang=38):
        q = panels.curve(s.lay(view, z, pts), ang, closed=True)
        return panels.rnd(panels.big(sg.Polygon(q).buffer(0)), r)

    def full(s, m=0.0):
        return sg.box(m, m, s.w - m, s.h - m)

    def cut(s, poly, **k):
        poly = sg.Polygon(poly.exterior, [r for r in poly.interiors if sg.Polygon(r).area > 1.5e-5]).simplify(2e-5)
        return panels.cut(s.S, s.F, poly, **k)

    def at(s, q, inset=0.0):
        u, v = s.F.back(np.atleast_2d(q))
        return s.S.eval(u, v) - s.S.frame(u, v)[2] * np.reshape(inset, (-1, 1))


FLIP = [True]
many = lambda p: [q for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 2e-5]


def panel(skin_, part, finish, poly, dark="seam", inset=0.0, back=True, **k):
    """A panel, its shut lines dark, and a black board behind it so that no daylight comes through the gaps."""
    w = []
    for p in many(poly):
        if p.buffer(-0.5 * k.get("gap", 0.0) - 0.0021 if k.get("gap") else -0.0004).area < 1e-5:
            continue  # a sliver between two lines that should have met
        H.put(part, finish, skin_.cut(p, walls=w, inset=inset, **k))
        if back and p.area > 1e-3:
            deep = (lambda q, f=inset: f(q) + 0.014) if callable(inset) else inset + 0.014
            H.put(part, dark, skin_.cut(p.buffer(0.004), gap=0, inset=deep, cell=0.05, step=0.03, radius=0.001, depth=0.002))
    for m in w:
        H.put(part, dark, m)


PAINT = dict(gap=0.0038, cell=0.022, step=0.008)
SMALL = dict(gap=0.0, cell=0.010, step=0.004, radius=0.0012, depth=0.004, back=False)
GLASS = dict(gap=0.0, cell=0.05, step=0.012, radius=0.001, depth=0.003, back=False)
line = lambda p: sg.LineString(p)
strip = lambda p, w: line(p).buffer(w / 2, cap_style="flat", join_style="round")

# ------------------------------------------------------------------ the flank
F = Skin(D["flank"])
GATE = sheets.gate()
shoulder = F.on([(0.875, 1.022, 1.93), (0.905, 1.005, 1.70), (0.915, 0.990, 1.40), (0.92, 0.975, 0.90), (0.92, 0.962, 0.30), (0.93, 0.950, -0.30), (0.93, 0.942, -0.80)], n=60)
low_door = F.lay("os", (2.3, 0, 20), [(770, 667), (900, 675), (1100, 690), (1300, 703), (1472, 716), (1560, 732), (1640, 755), (1710, 778)])
ease_ = lambda n, k, h: np.interp(np.linspace(0, 1, n), k, h)
F = Skin(Creased(D["flank"], [dict(line=shoulder, high=ease_(60, [0, 0.12, 0.45, 0.8, 1], [0.005, 0.0065, 0.005, 0.003, 0.0]), wide=(0.09, 0.15), sharp=0.004), dict(line=panels.even(low_door, 0.03, False), high=ease_(len(panels.even(low_door, 0.03, False)), [0, 0.2, 0.6, 0.85, 1], [0.0, 0.006, 0.010, 0.007, 0.0]), wide=(0.13, 0.11), sharp=0.005)]))
box = lambda s: [A(s.full().exterior.coords)]
cut = lambda n, a, b, axis=2: sheets.seg(n, a, b, axis)
af, ar = L["archf"][L["archf"][:, 1] > 0.40], L["archr"][L["archr"][:, 1] > 0.40]
arc_f, arc_r = F.on(af, 0.25), F.on(ar, 0.25)
belt = np.vstack([[(0.828, 1.098, -0.86), (0.832, 1.100, -0.70)], cut("belt", -0.5, 1.50), [(0.727, 1.247, 1.545), X["ce_r"]]])
top = np.vstack([[(0.828, 1.128, -0.905)], by(cut("top", -0.88, 1.555), 2), [X["ce_r"]]])
qb, qt = panels.smooth(F.on(belt), 0.03), panels.smooth(F.on(top), 0.03)
dlo = panels.rnd(sg.Polygon(np.vstack([qb, qt[::-1]])).buffer(0), 0.006)
clad = np.vstack([by(cut("clad", -0.90, 1.06), 2)])
clad_l = F.on(np.vstack([[(0.925, 0.412, -1.03)], clad]), 0.05)
doors = [F.on(L[n][3 if n != "door3" else 1 :], 0.05) for n in ("door1", "door2", "door3")]
sill = F.on([(0.88, 0.262, z) for z in np.linspace(-1.1, 1.1, 20)], 0.1)
band_o = sheets.BAND[sheets.BAND[:, 0] > 0.60]
lampline = F.on(np.vstack([[(0.655, 1.135, 2.30)], by(band_o, 2)[::-1][8:], X["tl_r"][None]]), 0.03)
seams = [F.on(L["seamf"], 0.04), F.on(np.vstack([X["tl_r"][None], L["seamr"][6:]]), 0.03)]
cowl = F.on([(0.826, 1.118, -0.87), (0.815, 1.124, -0.95), (0.800, 1.118, -1.05), (0.788, 1.112, -1.10)], 0.03)
clean = lambda g: shapely.set_precision(g.buffer(0), 1e-6)
inside_arch = [clean(sg.Polygon(a)) for a in (arc_f, arc_r)]
gate_f = F.seam(GATE)
FACES = panels.faces([*box(F), gate_f, arc_f, arc_r, clad_l, *doors, *seams, lampline, cowl, A(dlo.exterior.coords)])
pt = lambda x, y, z: F.on([(x, y, z), (x, y + 1e-4, z)], n=2)[0]


def pick(*p):
    return panels.face(FACES, *[pt(*q) for q in p])


ahead = np.vstack([seams[0], F.on(L["archf"][L["archf"][:, 2] < -1.79] if L["archf"][0, 2] < L["archf"][-1, 2] else L["archf"][L["archf"][:, 2] < -1.79][::-1])[::-1]])
ahead = sg.Polygon(np.vstack([[(seams[0][0, 0], F.h + 1)], seams[0], [(seams[0][-1, 0] + 0.02, -1), (-1, -1), (-1, F.h + 1)]])).buffer(0)
under = sg.Polygon(np.vstack([clad_l, [(clad_l[-1, 0], -1), (clad_l[0, 0], -1)]])).buffer(0)
door_f, door_r = pick((0.93, 0.8, -0.3)), pick((0.93, 0.8, 0.6))
fender = pick((0.93, 0.95, -1.45))
quarter = pick((0.90, 1.02, 1.62), (0.60, 1.595, 0.4))


def grip(a, b):
    """A door handle: a flat bar with round ends in a hollow that is wider above and below the middle, where fingers go. Traced in g2 and n4."""
    p, q = F.on([X[a], X[a] + 1e-4], n=2)[0], F.on([X[b], X[b] + 1e-4], n=2)[0]
    d = (q - p) / np.linalg.norm(q - p)
    c, l = (p + q) / 2, np.linalg.norm(q - p) / 2
    pill = lambda half, r: line([c - d * (half - r), c + d * (half - r)]).buffer(r, 16)
    bump = affinity.rotate(affinity.scale(sg.Point(*c).buffer(1, 24), 0.060, 0.056), np.degrees(np.arctan2(d[1], d[0])), origin=tuple(c))
    return panels.rnd(pill(l + 0.004, 0.026).union(bump), 0.006), pill(l - 0.001, 0.0205)


GRIPS = [grip("hf_r", "hF_r"), grip("hr_r", "hR_r")]
panel(F, "door-fr", "paint", door_f.difference(GRIPS[0][0]), **PAINT)
panel(F, "body", "paint", door_r.difference(GRIPS[1][0]), **PAINT)
for (hole_, bar_), part in zip(GRIPS, ("door-fr", "body")):
    sd_, bd_ = wheels.inside_by(hole_), wheels.inside_by(bar_)
    panel(F, part, "paint", hole_.buffer(0.0025), inset=lambda q, sd=sd_: 0.002 + 0.026 * np.clip(sd(np.atleast_2d(q)) / 0.022, 0, 1) ** 0.6, gap=0, cell=0.006, step=0.005, radius=0.0005, depth=0.001, back=False)
    panel(F, part, "paint", bar_, inset=lambda q, sd=bd_: 0.001 - 0.011 * np.clip(sd(np.atleast_2d(q)) / 0.017, 0, 1) ** 0.6, gap=0, cell=0.005, step=0.005, radius=0.0025, depth=0.016, back=False)
behind = sg.Polygon(np.vstack([[(seams[1][0, 0], F.h + 1)], seams[1], [(seams[1][-1, 0], -1), (F.w + 1, -1), (F.w + 1, F.h + 1)]])).buffer(0)
panel(F, "body", "paint", panels.big(clean(clean(clean(fender).difference(clean(ahead))).difference(clean(under))).difference(so.unary_union(inside_arch))), **PAINT)
panel(F, "body", "paint", panels.big(clean(clean(quarter).difference(clean(under))).difference(so.unary_union(inside_arch))), **PAINT)
for f in FACES:  # the scuttle's black corner
    c = F.at(A(f.representative_point().coords))[0]
    if -1.2 < c[2] < -0.84 and 1.09 < c[1] < 1.16 and f.area < 0.02 and not dlo.contains(f.representative_point()):
        panel(F, "body", "black", f, gap=0.002, cell=0.02)
# cladding: lips of the arches, and the lower doors with their silver strip
lip = 0.050


def proud(edge):
    """The lip of an arch swells out from the paint towards the tyre, to the car's published width."""
    return lambda q: -0.003 - 0.017 * np.clip(shapely.distance(shapely.points(np.atleast_2d(q)), edge) / lip, 0, 1) ** 0.7


P0 = F.at(sill)
low = sg.Polygon(np.vstack([clad_l, sill[::-1]])).buffer(0)
for a in inside_arch:
    low = low.difference(a.buffer(0.001))
rise = lambda q: -0.006 * np.ones(len(q))
d2 = F.on(np.vstack([L["door2"][-20:], [(0.905, 0.38, 0.170), (0.885, 0.30, 0.14), (0.88, 0.25, 0.12)]]), 0.05)
for g in so.split(low, line(d2)).geoms:
    panel(F, "door-fr" if g.centroid.x < F.on([X["d2b_r"], X["d2b_r"] + 1e-4], n=2)[0, 0] else "body", "trim", g, inset=-0.004, gap=0.003, cell=0.03, step=0.01)
for a, l in ((arc_f, L["archf"]), (arc_r, L["archr"])):
    whole = sg.Polygon(a).buffer(0)
    ring = clean(clean(clean(whole.difference(whole.buffer(-lip)).intersection(F.full(0.004))).difference(clean(ahead))).difference(clean(behind)))
    y = F.on([(0.9, 0.264, -1.0), (0.9, 0.264, 1.0)], n=2)[:, 1].mean()
    ring = ring.intersection(sg.box(-1, y, 99, 99))
    for side in many(ring):
        panel(F, "body", "trim", side, inset=proud(whole.exterior), gap=0.0, cell=0.012, step=0.008, radius=0.004, depth=0.030)
sv = [(-0.868, 0.342), (-0.80, 0.352), (0.0, 0.385), (0.50, 0.420), (0.60, 0.424), (0.70, 0.408), (0.774, 0.386), (0.62, 0.374), (0.30, 0.363), (-0.40, 0.345), (-0.80, 0.334)]
silver = panels.rnd(sg.Polygon(F.on([(0.905, y, z) for z, y in sv + sv[:1]], n=len(sv) * 12)).buffer(0), 0.003)
silver = panels.big(sg.Polygon(np.vstack([F.on([(0.9, y, z), (0.9, y + 1e-4, z)], n=2)[:1] for z, y in sv])).buffer(0)).buffer(-0.006).buffer(0.006)
for g in so.split(silver, line(d2)).geoms:
    panel(F, "door-fr" if g.centroid.x < d2[:, 0].mean() else "body", "silver", g, inset=-0.012, gap=0.002, cell=0.02, step=0.006, radius=0.003, depth=0.010, back=False)
# rocker below the doors
P = [(0.862, 0.262), (0.868, 0.235), (0.850, 0.205), (0.78, 0.195)]
zz = np.linspace(-1.02, 1.03, 30)
H.put("body", "trim", face(grid(np.stack([np.c_[np.full(30, x), np.full(30, y), zz] for x, y in P])), (3, 0, 0)))
H.put("body", "trim", face(skin([F.at(sill[(sill[:, 0] > 0)], -0.002)[::8], np.stack([np.interp(F.at(sill)[::8][:, 2], zz, np.full(30, q)) for q in (0.862, 0.262)] + [F.at(sill)[::8][:, 2]], 1)], 2), (3, 0, 0)))

# windows: chrome round the top, a dark moulding along the belt, dark glass between
ce = pt(*X["ce_r"])
rim = dlo.difference(dlo.buffer(-0.021))
bz = strip(np.vstack([qb[2:]]), 0.044)
mould = rim.intersection(bz)
bright = rim.difference(bz.buffer(0.0008))
c2, c3 = pt(*X["c2_r"]), pt(*X["c3_r"])
b2, b3 = pt(*X["d2t_r"]), pt(*X["d3t_r"])
gap2, gap3 = line([lerp(b2, c2, -0.1), lerp(b2, c2, 1.1)]), line([lerp(b3, c3, -0.1), lerp(b3, c3, 1.1)])
panel(F, "body", "chrome", bright.difference(gap2.buffer(0.0012)).difference(gap3.buffer(0.0012)), inset=-0.002, gap=0, cell=0.007, step=0.005, radius=0.004, depth=0.006, back=False)
panel(F, "body", "trim", mould, inset=-0.001, gap=0, cell=0.012, step=0.006, radius=0.002, depth=0.006, back=False)
pane = dlo.buffer(-0.021)
FLIP[0] = True
off = lambda g, a, b: sg.Polygon([lerp(A(g.coords[0]), A(g.coords[1]), t) + [d, 0] for t, d in ((-0.2, a), (1.2, a), (1.2, b), (-0.2, b))])
pil2, pil3 = off(gap2, -0.075, 0.085), off(gap3, -0.050, 0.012)
sail = sg.Polygon([pt(0.84, 1.05, -1.0), pt(0.834, 1.10, -0.63), pt(0.775, 1.33, -0.60), pt(0.76, 1.30, -1.0)])
for part, cutter in (("body", pil2.union(pil3)), ("door-fr", sail)):
    for g in many(pane.intersection(cutter)):
        for h in many(g.difference(gap2.buffer(0.002)).difference(gap3.buffer(0.002))):
            panel(F, part, "black", h, inset=0.001, gap=0, cell=0.03, step=0.01, radius=0.001, depth=0.006, back=False)
H.put("body", "black", F.cut(pane.intersection(pil2.union(pil3)).geoms[0] if hasattr(pane.intersection(pil2.union(pil3)), "geoms") else pane.intersection(pil2), gap=0, inset=0.012, cell=0.05, step=0.03, radius=0.001, depth=0.002))
for g in many(pane.difference(pil2).difference(pil3).difference(sail)):
    x = g.representative_point().x
    panel(F, "door-fr" if x < c2[0] else "body", "tint", g, inset=0.003, **GLASS)

# ------------------------------------------------------------------ bonnet, roof, windscreen, rear window
B = Skin(D["bonnet"])
n1b, n1c, of1, n3b, g3b = (1.7, 520, 380), (1.8, 1100, 380), (3.4, 0, 70), (1.4, 800, 330), (1.5, 780, 260)
n4a, n4b, or_, g7a, os2 = (1.6, 40, 80), (1.5, 880, 140), (2.6, 40, 30), (1.4, 80, 0), (2.3, 600, 20)
FLIP[0] = False
front = B.lay("n1", n1b, [(1428, 338), (1200, 357), (1000, 380), (880, 405), (820, 420), (785, 440)])
FLIP[0] = False
f1 = B.lay("n1", n1b, [(905, 118), (1040, 145), (1200, 200), (1320, 260), (1420, 330)])
f2 = B.lay("n1", n1b, [(420, 112), (560, 140), (760, 215), (900, 290), (985, 360)])
FLIP[0] = True
B = Skin(Creased(D["bonnet"], [dict(line=f1, high=[0.010, 0.010, 0.008, 0.005, 0.0], wide=(0.10, 0.05), sharp=0.004), dict(line=f2, high=[0.004, 0.006, 0.006, 0.004, 0.0], wide=(0.12, 0.10), sharp=0.012)]))
front = np.vstack([[(-0.05, front[0, 1])], front, [(front[-1, 0] + 0.012, 0.0 - 0.01) if B.S.eval(*B.F.back(front[-1:]))[0, 2] < -1.9 else (B.w, 0)]])
for g in so.split(B.full(), line(front)).geoms:
    panel(B, "body", "paint", g, **PAINT)
W = Skin(D["screen"])
panel(W, "body", "windscreen", W.full(), **GLASS)
G = Skin(D["window"])
gate_g = G.seam(GATE, 0.2)
frame_g = max(so.split(G.full(), line(gate_g)).geoms, key=lambda g: g.area)
glass = G.lay("n4", n4a, [(503, 428), (800, 433), (1000, 431), (1120, 424), (1185, 375), (1226, 305), (1238, 252), (1216, 204), (1180, 174), (1100, 156), (503, 156)])
glass = panels.rnd(sg.Polygon(panels.curve(glass, 50, closed=True)).buffer(0).union(sg.box(-0.02, glass[-1, 1] if glass[-1, 1] < glass[0, 1] else glass[0, 1], glass[0, 0] + 0.01, max(glass[0, 1], glass[-1, 1]))), 0.035).intersection(frame_g.buffer(-0.004))
glass = glass.union(sg.box(0, glass.bounds[1] + 0.0, 0.05, glass.bounds[3])).intersection(G.full())
panel(G, "body", "rearscreen", glass, **GLASS)
panel(G, "body", "black", frame_g.difference(glass.buffer(0.0008)), inset=-0.002, gap=0.0038, cell=0.012, step=0.006, radius=0.002, depth=0.012, back=False)
DK = Skin(D["deck"])
deck_ = so.split(DK.full(), line(DK.seam(GATE, 0.1, 0.006))).geoms
panel(DK, "body", "paint", max(deck_, key=lambda g: g.area), **PAINT)
RF = Skin(D["roof"])
seam = RF.on([(0, 1.585, 1.575), (0.3, 1.578, 1.572), (0.53, 1.56, 1.56)], 0.05)
pieces = sorted(so.split(RF.full(), line(seam)).geoms, key=lambda g: RF.at(A(g.representative_point().coords))[0, 2])
sun = RF.on([(0, 1.6, -0.30), (0.40, 1.6, -0.27), (0.43, 1.6, -0.22), (0.43, 1.62, 0.95), (0.40, 1.6, 1.0), (0, 1.6, 1.0)], n=120)
sun = panels.rnd(sg.Polygon(np.vstack([sun, [(0, sun[-1, 1]), (0, sun[0, 1])]])).buffer(0), 0.0)
panel(RF, "body", "paint", pieces[0].difference(sun), **PAINT)
panel(RF, "body", "roof", sun, inset=0.002, gap=0.004, cell=0.05, step=0.012, radius=0.001, depth=0.006)
panel(RF, "body", "paint", pieces[1], **PAINT)

# ------------------------------------------------------------------ the tail
T = Skin(D["tail"])
hatch_l = T.on(np.vstack([[(0.668, 1.16, 2.27)], L["hatch"][30:]]), 0.0)
hatch_l = np.vstack([[(hatch_l[0, 0], T.h + 0.02)], hatch_l, [(-0.02, hatch_l[-1, 1])]])
bandl = T.on(L["bandl"], 0.0)
bandl = np.vstack([[(-0.02, bandl[0, 1])], bandl[2:], [(T.w + 0.1, bandl[-1, 1] + 0.004)]])
rclad = T.on(np.vstack([L["rclad"][6:]]), 0.0)
bs = hatch_l[np.argmin(np.hypot(*(hatch_l - T.on([X["bs_r"], X["bs_r"] + 1e-4], n=2)[0]).T))]
rclad = np.vstack([bs + [-0.02, 0.012], bs, rclad[4:], rclad[-1] + [0.25, 0.0]])
end_l = T.on(np.vstack([X["tl_r"][None] + [0, 0.03, 0], L["seamr"][4:], ar[:14][::-1] if ar[0, 2] > ar[-1, 2] else ar[-14:]]), 0.0)
endx = lambda y: np.interp(y, end_l[np.argsort(end_l[:, 1])][:, 1], end_l[np.argsort(end_l[:, 1])][:, 0])
arch_t = T.on(np.vstack([L["seamr"][-3:], L["archr"][L["archr"][:, 2] > 1.725][::-1] if L["archr"][0, 2] > L["archr"][-1, 2] else L["archr"][L["archr"][:, 2] > 1.725], [(0.893, 0.36, 1.955), (0.88, 0.25, 1.965)]]), 0.0)
arch_t = np.vstack([arch_t, [(arch_t[-1, 0], -0.05)]])
seam_t = T.on(np.vstack([X["tl_r"][None], L["seamr"][6:]]), 0.02)
TF = panels.faces([*box(T), hatch_l, bandl, rclad, arch_t, seam_t])
inband = sg.Polygon(np.vstack([bandl, [(bandl[-1, 0], T.h + 1), (-0.02, T.h + 1)]])).buffer(0)
band_top = T.on(np.vstack([sheets.BAND[3:]]), 0.0)
over = sg.Polygon(np.vstack([band_top, [(9, band_top[-1, 1]), (9, 9), (-1, 9), (-1, band_top[0, 1])]])).buffer(0)
END = PAINT | dict(cell=0.007, step=0.006)
lens = []
for f in TF:
    c = f.representative_point()
    x = T.at(A(c.coords))[0]
    if x[2] < 1.72 or f.area < 1e-4:
        continue
    beyond = c.x > np.interp(c.y, *arch_t[np.argsort(arch_t[:, 1])][:, ::-1].T) if x[1] < 0.80 else c.x > np.interp(c.y, *seam_t[np.argsort(seam_t[:, 1])][:, ::-1].T)
    if beyond:
        continue
    if inband.contains(c):
        lens.append(f.difference(over))
    elif c.y < np.interp(c.x, rclad[:, 0], rclad[:, 1]) and not (c.x < bs[0]) or (c.x <= bs[0] and c.y < np.interp(c.x, hatch_l[::-1][:, 0], hatch_l[::-1][:, 1])):
        dif = T.lay("n4", n4a, [(503, 1142), (700, 1155), (800, 1163), (840, 1185), (880, 1240), (930, 1300), (965, 1352)])
        dif = sg.Polygon(np.vstack([[(-0.02, dif[0, 1])], dif, [(dif[-1, 0], -0.05), (-0.02, -0.05)]])).buffer(0)
        lo_, hi_ = [np.interp(T.S.rail[k], T.S.gv, T.F.pv) for k in (1, 2)]  # the strip lies between two of the lines the skin runs over
        tip = T.on([X["rb_r"], X["rb_r"] + 1e-4], n=2)[0]
        slv = sg.Polygon([(-0.02, lo_ + 0.003), (tip[0] - 0.10, lo_ + 0.003), (tip[0], lo_ + 0.008), (tip[0] - 0.035, lerp(lo_, hi_, 0.72)), (tip[0] - 0.07, hi_ - 0.004), (tip[0] - 0.12, hi_), (-0.02, hi_)]).buffer(-0.004).buffer(0.004)
        plain = f.difference(dif).difference(slv)
        panel(T, "body", "trim", plain, gap=0.002, cell=0.007, step=0.007)
        panel(T, "body", "black", f.intersection(dif).difference(slv), inset=0.004, gap=0.002, cell=0.009, step=0.008)
        panel(T, "body", "silver", slv.intersection(f), inset=-0.004, gap=0.002, cell=0.006, step=0.005, radius=0.003, depth=0.010)
    else:
        rf = T.loop("n4", n4a, [(948, 1016), (1130, 1028), (1192, 1044), (1228, 1074), (1000, 1071), (984, 1063)], 0.002)
        panel(T, "body", "paint", f.difference(rf), **END)
        panel(T, "body", "reflector", rf.intersection(f), inset=0.004, gap=0.001, cell=0.012, step=0.005, radius=0.0015, depth=0.008)
def rest_of_lip(Q, edge):
    """The front half of a front arch's lip, or the rear half of a rear one, on the bumper."""
    q = edge[:-1]
    q = q[Q.at(q)[:, 1] > 0.262]
    g = line(q).buffer(lip, cap_style="flat").intersection(sg.Polygon(np.vstack([q, [(q[-1, 0] + 9, q[-1, 1]), (q[0, 0] + 9, q[0, 1])]])).buffer(0)).intersection(Q.full())
    panel(Q, "body", "trim", g, inset=proud(line(q)), gap=0, cell=0.012, step=0.008, radius=0.004, depth=0.030, back=False)


rest_of_lip(T, arch_t)
# lamps: a dark cover with the light bar, four blocks and a white strip in it
bar = T.loop("n4", n4a, [(556, 634), (592, 588), (612, 560), (645, 538), (700, 531), (1060, 536), (1180, 530), (1216, 545), (1262, 590), (1298, 596), (1262, 560), (1225, 530), (1180, 519), (1080, 522), (880, 523), (700, 519), (640, 526), (600, 548), (572, 585), (540, 632)], 0.0, 60)
blocks = [T.loop("n4", n4a, q, 0.002) for q in ([(978, 547), (1006, 549), (1014, 603), (984, 602)], [(1035, 547), (1062, 549), (1069, 604), (1040, 603)], [(1093, 548), (1122, 550), (1130, 604), (1100, 603)], [(1156, 551), (1184, 553), (1192, 604), (1163, 604)])]
white = T.loop("n4", n4a, [(1086, 617), (1150, 616), (1212, 616), (1222, 585), (1282, 586), (1292, 612), (1290, 634), (1200, 634), (1088, 632)], 0.002)
turn = T.loop("n4", n4a, [(1300, 596), (1345, 582), (1380, 610), (1360, 625), (1302, 632)], 0.003)
lit = bar.union(so.unary_union(blocks)).union(white).union(turn)
for f in lens:
    panel(T, "body", "black", f.difference(lit), inset=0.003, gap=0.003, cell=0.014, step=0.006)
    for finish, shape, deep in (("tail", bar, 0.004), ("brake", so.unary_union(blocks), 0.008), ("reverse", white, 0.007), ("turn-rr", turn, 0.006)):
        panel(T, "body", finish, shape.intersection(f), inset=deep, **SMALL)
# badge: a V of two bars, and the name in seven plain letters
def bars(skin_, polys, finish="chrome", lift=0.008):
    for p in polys:
        panel(skin_, "body", finish, p, inset=-lift, gap=0, cell=0.006, step=0.003, radius=0.0025, depth=lift + 0.004, back=False)


vb, vc = T.on([X["vb"], X["vb"] + 1e-4], n=2)[0] * [0, 1], T.on([X["vc_r"], X["vc_r"] + 1e-4], n=2)[0]
vv = lambda b, t, w: sg.Polygon([(0, b[1] - 0.012), (t[0] + 0.007, t[1]), (t[0] + 0.004, t[1] + 0.008), (t[0] - w, t[1] + 0.004), (0, b[1] + 0.022)])
bars(T, [vv(vb, vc, 0.010)])
word = {"V": [[(0, 1), (0.5, 0), (1, 1)]], "I": [[(0.5, 0), (0.5, 1)]], "N": [[(0, 0), (0, 1), (1, 0), (1, 1)]], "F": [[(0, 0), (0, 1), (1, 1)], [(0, 0.5), (0.8, 0.5)]], "A": [[(0, 0), (0.5, 1), (1, 0)], [(0.2, 0.32), (0.8, 0.32)]], "S": [[(1, 0.9), (0.6, 1), (0.1, 0.9), (0.1, 0.6), (0.9, 0.4), (0.9, 0.1), (0.4, 0), (0, 0.1)]], "T": [[(0.5, 0), (0.5, 1)], [(0, 1), (1, 1)]], "8": [[(0.2, 0.5), (0, 0.75), (0.2, 1), (0.8, 1), (1, 0.75), (0.8, 0.5), (1, 0.25), (0.8, 0), (0.2, 0), (0, 0.25), (0.2, 0.5), (0.8, 0.5)]]}


def letters(text, x0, dx, wide, high, y, thick, slant=0.0):
    """On the tail, read from behind: the car's right is the reader's right."""
    for i, ch in enumerate(text):
        g = so.unary_union([line([(x0 + i * dx + a * wide + slant * b * high, y + b * high) for a, b in s]).buffer(thick / 2, cap_style="flat", join_style="mitre") for s in word[ch]])
        for left in (False, True):
            q = affinity.scale(g, -1, 1, origin=(0, 0)) if left else g
            q = q.intersection(sg.box(0.0, -9, 9, 9))
            for p in many(q):
                m = T.cut(p, inset=-0.004, gap=0, cell=0.006, step=0.003, radius=0.001, depth=0.007)
                if left:
                    m = (m[0] * [-1, 1, 1], m[1] * [-1, 1, 1], m[2][:, ::-1])
                H.put("body", "chrome", m, mirror=False)


y1 = T.on([(0.2, 0.895, 2.40), (0.2, 0.8951, 2.40)], n=2)[0, 1]
letters("VINFAST", -0.2776, 0.0875, 0.031, 0.034, y1, 0.0075)
y2 = T.on([(0.45, 0.728, 2.40), (0.45, 0.7281, 2.40)], n=2)[0, 1]
letters("VF8", 0.418, 0.052, 0.040, 0.036, y2, 0.008, 0.25)

# ------------------------------------------------------------------ the wing on the hatch, its lamp, the fin
xx = np.linspace(0, 0.505, 24)
rr_ = D["roof"].P.reshape(*D["roof"].shape, 3)
back_edge = rr_[:, -1] if rr_[:, -1, 2].min() > 1.8 else rr_[-1]
rear_u = at(back_edge, 0, xx)
under = rear_u + [0, -0.045, -0.025]
deep = np.c_[xx * 1.02, 1.462 - 0.01 * (xx / 0.5) ** 2, 1.845 - 0.075 * (xx / 0.5) ** 2]
H.put("body", "paint", face(skin([rear_u, rear_u + [0, -0.006, 0.004], rear_u + [0, -0.018, 0.002]], 3), (0, 1.6, 9)))
H.put("body", "black", face(skin([rear_u + [0, -0.018, 0.002], under, deep], [3, 5]), (0, -3, 6)))
bx = at(back_edge, 0, np.linspace(0, 0.215, 14))
tb = skin([bx + [0, -0.012, 0.008], bx + [0, -0.036, 0.002]], 2)
H.put("body", "brake", face(tb, (0, 1.4, 9)))
# from the wing's end to the seam in the flank: the hatch's painted shoulder
side_edge = rr_[-1] if np.ptp(rr_[-1][:, 2]) > 1 else rr_[:, -1]
edge_ = resample(side_edge[side_edge[:, 2] > 1.565], 24)
hu = by(L["hatchu"], 1)
P_ = at(GATE, 1, 1.487)
low_ = resample(np.vstack([hu[hu[:, 1] > 1.487][::-1][3:], P_[None], [(0.560, 1.495, 1.74), (0.527, 1.508, 1.85), (0.505, 1.519, 1.90)]]), 24)
mid_ = lerp(edge_, low_, 0.5) + [0.010, 0.008, 0]
sh = face(skin([edge_ + [-0.004, 0.0015, 0], mid_, low_], [5, 5]), (6, 5, 2))
H.put("body", "paint", sh)
# below it the black fin beside the window: from the seam to its own free edge, which two photographs show
tip_ = low_[-1]
up_ = GATE[(GATE[:, 1] < 1.485) & (GATE[:, 1] > 1.226)][::-1]
up_ = resample(np.vstack([up_, P_[None]]), 40)
free = L["rgout"][(L["rgout"][:, 1] > 1.235) & (L["rgout"][:, 1] < 1.455) & (L["rgout"][:, 0] > 0.5)]
free = resample(np.vstack([at(GATE, 1, 1.226)[None] + [-0.004, 0, 0.004], free[np.argsort(free[:, 1])], [(0.548, 1.482, 1.912)], tip_[None]]), 40)
start = up_ + nrm(free - up_ + 1e-9) * 0.004 * np.linspace(0.3, 1, 40)[:, None]
H.put("body", "black", face(skin([start + [-0.004, 0, -0.004], start, lerp(start, free, 0.5) + A([0.007, 0.003, 0.004]) * np.sin(np.linspace(0, np.pi / 2, 40))[:, None], free, free + [-0.004, 0, -0.003]], [1, 6, 6, 1]), (5, 2.2, 4)))
H.put("body", "black", face(skin([free + [-0.004, 0, -0.003], free + [-0.014, -0.006, -0.03], free + [-0.02, -0.012, -0.10]], [2, 3]), (-1, 1.2, 4)))
f0, base = X["fin"], 1.585
fx = lambda s, h: 0.024 * (1 - h) ** 0.7 * np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1))
rows = []
for h in np.linspace(0, 1, 9):
    z0, z1 = lerp(1.36, 1.545, h**0.8), lerp(1.575, 1.560, h)
    s = np.linspace(0, 1, 12)
    rows.append(np.c_[fx(s, h), np.full(12, lerp(base, f0[1], h)), lerp(z0, z1, s)])
H.put("body", "paint", face(grid(A(rows)), (9, 1.6, 1.5)))

# ------------------------------------------------------------------ the nose
N = Skin(D["nose"])
FLIP[0] = False
wingl = N.lay("n1", (1.8, 1100, 380), [(505, 690), (545, 705), (590, 740), (640, 785)])
FLIP[0] = True
N = Skin(Creased(D["nose"], [dict(line=wingl, high=[0.0, 0.007, 0.007, 0.0], wide=(0.045, 0.06), sharp=0.004)]))
seam_n = N.on(np.vstack([L["seamf"][4:]]), 0.0)
arch_n = N.on(np.vstack([L["archf"][L["archf"][:, 2] < -1.80], [(0.905, 0.33, -1.965), (0.89, 0.22, -1.955)]] if L["archf"][0, 2] > L["archf"][-1, 2] else [L["archf"][L["archf"][:, 2] < -1.785][::-1], [(0.905, 0.33, -1.965), (0.89, 0.22, -1.955)]]), 0.0)
arch_n = np.vstack([arch_n, [(arch_n[-1, 0], -0.05)]])
seam_n = np.vstack([seam_n[0] + [-0.02, 0.05], seam_n, arch_n[0]])
fasc = N.on(L["fasc"][3:], 0.0)
fasc = np.vstack([[(-0.02, fasc[0, 1])], fasc, fasc[-1] + (fasc[-1] - fasc[-12]) * 0.6])
paintb = N.on(L["paintb"][4:], 0.0)
paintb = np.vstack([[(-0.02, paintb[0, 1])], paintb, paintb[-1] + [0.2, 0]])
fband = N.on(L["fband"][5:], 0.0)
end_b = N.lay("n1", n1c, [(210, 640)])[0]
fband = np.vstack([[(-0.02, fband[0, 1])], fband])
lipu, lipl = N.on(L["lipu"][14:]), N.on(L["lipl"][6:])
FLIP[0] = False
lamp = N.loop("n1", n1b, [(530, 405), (600, 425), (760, 450), (1000, 472), (1080, 482), (1130, 540), (1192, 606), (1165, 655), (1125, 692), (1050, 748), (980, 738), (860, 714), (770, 686), (725, 662), (700, 625), (672, 575), (640, 530), (590, 500), (556, 470)], 0.0, 30)
FLIP[0] = True
edge_n = sg.Polygon(np.vstack([[(-1, -1)], [(arch_n[-1, 0], -1)], arch_n[::-1], seam_n[::-1][1:], [(seam_n[0, 0], 9), (-1, 9)]])).buffer(0)
whole = N.full().intersection(edge_n)
upper = sg.Polygon(np.vstack([fband, [end_b, (end_b[0], 9), (-0.02, 9)]])).buffer(0).difference(lamp.buffer(0.001))
lower = sg.Polygon(np.vstack([paintb, [(9, paintb[-1, 1]), (9, -1), (-0.02, -1)]])).buffer(0)
slot = N.loop("n1", n1c, [(215, 690), (236, 666), (506, 689), (488, 707), (350, 699)], 0.002)
vent = N.loop("n1", n1b, [(648, 810), (697, 882), (692, 960), (676, 1062), (655, 1086), (603, 1052), (590, 1022), (615, 905)], 0.003)
body_n = whole.difference(upper).difference(lower).difference(lamp).difference(slot).difference(vent)
for g in panels.faces([*[A(r.coords) for q in many(body_n) for r in (q.exterior, *q.interiors)], fasc]):
    if body_n.contains(g.representative_point()):
        panel(N, "body", "paint", g, **END)
panel(N, "body", "black", slot, inset=0.014, gap=0, cell=0.012, step=0.006, radius=0.001, depth=0.004)
hollow = lambda poly, deep, wide=0.02: (lambda sd: lambda q: deep * np.clip(sd(np.atleast_2d(q)) / wide, 0, 1))(wheels.inside_by(poly))
panel(N, "body", "trim", vent, inset=hollow(vent, 0.022, 0.022), gap=0.0, cell=0.008, step=0.006, radius=0.001, depth=0.004)
rest_of_lip(N, arch_n)
# under the paint: the dark frame, the grille set back in it, fog lamps, the silver lip
grille = N.loop("n1", n1c, [(735, 1010), (520, 1025), (300, 1052), (215, 1068), (180, 1095), (110, 1240), (60, 1290), (300, 1305), (520, 1285), (735, 1255)], 0.0)
grille = panels.big(grille.union(sg.box(-0.02, grille.bounds[1] + 0.012, 0.03, grille.bounds[3] - 0.004)).buffer(0.02).buffer(-0.02))
fog = N.loop("n1", n1b, [(655, 1178), (712, 1158), (860, 1166), (1048, 1185), (1030, 1217), (850, 1214), (720, 1217)], 0.001)
slv = sg.Polygon(np.vstack([[(-0.02, lipu[0, 1])], lipu, lipl[::-1], [(-0.02, lipl[0, 1])]])).buffer(0).buffer(-0.0015).buffer(0.0015)
low_n = whole.intersection(lower)
panel(N, "body", "trim", low_n.difference(grille).difference(fog).difference(slv), gap=0.002, cell=0.007, step=0.006)
panel(N, "body", "silver", slv.intersection(whole), inset=-0.004, gap=0.001, cell=0.006, step=0.005, radius=0.003, depth=0.010)
panel(N, "body", "black", grille.intersection(whole), inset=0.055, gap=0, cell=0.03, step=0.01, radius=0.001, depth=0.002, back=False)
gb = grille.bounds
for t in (0.33, 0.66):
    y = lerp(gb[1], gb[3], t)
    panel(N, "body", "trim", grille.intersection(sg.box(-0.02, y - 0.006, 9, y + 0.006)), inset=0.018, gap=0, cell=0.02, step=0.01, radius=0.003, depth=0.035, back=False)
for x in (0.24, 0.42):
    panel(N, "body", "trim", grille.intersection(affinity.skew(sg.box(x, gb[1], x + 0.006, gb[3]), -10)), inset=0.026, gap=0, cell=0.02, step=0.01, radius=0.002, depth=0.03, back=False)
radar = sg.Polygon([(-0.02, gb[1] + 0.004), (0.062, gb[1] + 0.004), (0.098, gb[3] - 0.035), (0.092, gb[3] - 0.004), (-0.02, gb[3] - 0.004)])
panel(N, "body", "black", radar, inset=0.006, gap=0, cell=0.03, step=0.008, radius=0.004, depth=0.05, back=False)
panel(N, "body", "black", fog, inset=0.012, gap=0, cell=0.012, step=0.005, radius=0.001, depth=0.003)
fb = fog.bounds
panel(N, "body", "drl", fog.buffer(-0.006).intersection(sg.box(fb[0], fb[1], lerp(fb[0], fb[2], 0.72), lerp(fb[1], fb[3], 0.55))), inset=0.008, **SMALL)
panel(N, "body", "chrome", fog.difference(fog.buffer(-0.0035)), inset=0.002, **SMALL)
# the strip across the nose, the badge on its dark shield
FLIP[0] = False
stripe = N.loop("n1", n1c, [(133, 510), (270, 520), (420, 531), (545, 533), (585, 545), (625, 590), (668, 640), (665, 652), (640, 652), (612, 612), (582, 574), (545, 556), (420, 553), (200, 544), (150, 540)], 0.0, 40)
FLIP[0] = True
panel(N, "body", "black", upper.intersection(whole).difference(stripe), inset=0.004, gap=0.002, cell=0.014, step=0.006)
core = stripe.buffer(-0.0045)
panel(N, "body", "chrome", stripe.difference(core).intersection(whole), inset=-0.003, gap=0, cell=0.008, step=0.005, radius=0.002, depth=0.008, back=False)
panel(N, "body", "drl", core.intersection(whole), inset=0.0, **SMALL)
vf, va = N.on([X["vf"], X["vf"] + 1e-4], n=2)[0] * [0, 1], N.on([X["va_r"], X["va_r"] + 1e-4], n=2)[0]
bars(N, [vv(vf + [0, 0.008], va, 0.011)], lift=0.010)
# head lamps
FLIP[0] = False
day = N.loop("n1", n1b, [(575, 432), (760, 455), (1000, 480), (1068, 488), (1085, 500), (1060, 503), (900, 486), (700, 463), (580, 446)], 0.001)
gem = N.loop("n1", n1b, [(562, 430), (700, 447), (900, 470), (1060, 488), (1100, 505), (1120, 520), (1075, 536), (1040, 545), (960, 540), (890, 512), (845, 491), (800, 491), (745, 507), (650, 491), (600, 478), (574, 458)], 0.001)
spear = N.loop("n1", n1b, [(560, 480), (660, 500), (760, 520), (900, 543), (1030, 556), (1122, 556), (1186, 605), (1172, 619), (1000, 588), (800, 556), (690, 540), (610, 524)], 0.0005, 30)
eyes = [N.loop("n1", n1b, [(x + rx * np.cos(a), y + ry * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]) for x, y, rx, ry in ((795, 612, 42, 34), (962, 641, 46, 36))]
hook = [N.loop("n1", n1b, q, 0.0005) for q in ([(850, 582), (866, 584), (878, 612), (858, 640), (820, 664), (745, 652), (738, 643), (818, 648), (848, 628), (862, 606)], [(1010, 612), (1030, 616), (1048, 642), (1020, 672), (985, 694), (905, 680), (898, 670), (980, 680), (1010, 660), (1030, 640)])]
FLIP[0] = True
gx = gem.bounds
gem = gem.difference(so.unary_union([affinity.skew(sg.box(x, gx[1], x + 0.0035, gx[3]), 25) for x in np.arange(gx[0] + 0.012, gx[2], 0.017)]))
light = [day, gem, *eyes, *hook]
used = so.unary_union([spear, *light])
panel(N, "body", "black", lamp.intersection(whole).difference(used), inset=0.005, gap=0.003, cell=0.012, step=0.005)
panel(N, "body", "silver", spear.intersection(whole), inset=-0.004, gap=0.001, cell=0.010, step=0.005, radius=0.003, depth=0.012, back=False)
panel(N, "body", "drl", day.union(so.unary_union(hook)).intersection(whole), inset=0.004, **SMALL)
panel(N, "body", "turn-fr", gem.difference(day).intersection(whole), inset=0.008, **SMALL)
for q in eyes:
    ring = q.difference(q.buffer(-0.006))
    panel(N, "body", "chrome", ring, inset=0.008, **SMALL)
    sd = wheels.inside_by(q)
    panel(N, "body", "beam", q.buffer(-0.006), inset=lambda p, sd=sd: 0.014 - 0.010 * np.sqrt(np.clip(1 - (1 - np.clip(sd(np.atleast_2d(p)) / 0.022, 0, 1)) ** 2, 0, 1)), **SMALL)

holder = lambda w, h, y, z, back: outward(plate(sg.box(-w, -h, w, h).buffer(0.006), lambda p, q: np.c_[p[:, 0] * (1 if back else -1), y + p[:, 1], np.full(len(p), z) + (1 if back else -1) * np.reshape(q, -1)], 0.045, 0.003, 2))
H.put("body", "trim", holder(0.255, 0.050, 0.572, -2.338, False), mirror=False)

# ------------------------------------------------------------------ mirrors
def mirror():
    """The door mirror as outlines from the front, the side and above give it: a painted cap, a dark foot, a lamp strip, the glass."""
    c, wide, high, deep = A([0.990, 1.222, -0.645]), 0.215, 0.145, 0.125
    n = np.linspace(0, 1, 30)
    full = np.clip(1 - np.abs(2 * n - 1) ** np.where(n < 0.5, 7, 4.2), 0, 1) ** 0.5
    path = np.c_[c[0] + wide * (n - 0.5), c[1] - 0.006 * n, c[2] + 0.110 * (n - 0.5)]
    sec = A([oval(max(deep * 0.5 * (1 - 0.22 * a) * f, 0.002), max(high * 0.5 * (1 - 0.10 * a) * f, 0.002), 40, 3.6) for a, f in zip(n, full)])
    v, nn, f = tube(path, sec, up=(0, 1, 0))
    mid = v[f].mean(1)
    low, rear = mid[:, 1] < c[1] - high * 0.27, mid[:, 2] > np.interp(mid[:, 0], path[:, 0], path[:, 2]) + deep * 0.36
    H.put("door-fr", "paint", (v, nn, f[~low & ~rear])), H.put("door-fr", "black", (v, nn, f[low | rear]))
    w = nrm(A([-0.28, -0.05, 0.95]))
    x = nrm(np.cross([0, 1.0, 0], w))
    y = np.cross(w, x)
    m = c + w * (deep * 0.40)
    place = lambda p, h: m + p[:, :1] * x + p[:, 1:2] * y + np.reshape(h, (-1, 1)) * w
    g = sg.box(-0.055, -0.026, 0.055, 0.026).buffer(0.034, quad_segs=8)
    H.put("door-fr", "black", plate(g.buffer(0.006), place, 0.02, 0.002, 2)), H.put("door-fr", "mirror", plate(g, lambda p, h: place(p, h + 0.002), 0.002, 0.0004, 1))
    H.put("door-fr", "black", tube([c + [-0.03, -0.062, 0.0], c + [-0.10, -0.075, -0.005], c + [-0.175, -0.085, -0.03], c + [-0.205, -0.088, -0.05]], oval(0.045, 0.016, 20, 3), up=(0, 0, 1)))
    k = n[(n > 0.25) & (n < 0.97)]
    s = np.c_[c[0] + wide * (k - 0.5), np.full(len(k), c[1] - high * 0.235), c[2] + 0.110 * (k - 0.5) - deep * 0.5 * (1 - 0.22 * k) * np.interp(k, n, full) * 0.985]
    H.put("door-fr", "turn-fr", tube(s, oval(0.0035, 0.005, 10), up=(0, 1, 0)))


mirror()
# the charging door on the left wing and the fuel-flap-like seam round it
port = [(0.930, 0.970, -1.09), (0.930, 0.975, -1.16), (0.930, 0.968, -1.255), (0.930, 0.95, -1.27), (0.935, 0.86, -1.265), (0.935, 0.835, -1.235), (0.935, 0.785, -1.13), (0.935, 0.780, -1.08), (0.935, 0.80, -1.045), (0.930, 0.95, -1.04)]
q = panels.rnd(sg.Polygon([pt(*p) for p in port]).buffer(0), 0.012)
m = F.cut(q.boundary.buffer(0.0016), inset=-0.0006, gap=0, cell=0.01, step=0.004, radius=0.0002, depth=0.001)
H.put("body", "black", (m[0] * [-1, 1, 1], m[1] * [-1, 1, 1], m[2][:, ::-1]), mirror=False)

# ------------------------------------------------------------------ wheels, wells, floor
R = 0.254 + 0.0065
polar = lambda q: A([(r * R * np.cos(np.radians(a)), r * R * np.sin(np.radians(a))) for a, r in q])
BLADE = polar([(-9.8, 0.945), (-1.2, 0.960), (9.0, 0.935), (13.9, 0.85), (14.4, 0.55), (8.6, 0.30), (-5.4, 0.362), (-10.1, 0.60)])
OPEN = polar([(24.0, 0.70), (23.2, 0.90), (27.0, 0.938), (37, 0.945), (51, 0.890), (60, 0.785), (58.6, 0.60), (57.9, 0.45), (58.5, 0.33), (50, 0.19), (30, 0.19), (22.5, 0.28), (23.4, 0.50)])


def wheel(part, side, z, front):
    turn_ = lambda p, k: affinity.rotate(sg.Polygon(p), 72 * k, origin=(0, 0))
    ring = lambda a, b: sg.Point(0, 0).buffer(b, 96).difference(sg.Point(0, 0).buffer(a, 96))
    blade, open_ = [turn_(BLADE, k).buffer(0.002).buffer(-0.002) for k in range(5)], [turn_(OPEN, k).buffer(-0.004).buffer(0.004) for k in range(5)]
    disc_ = sg.Point(0, 0).buffer(R, 128)
    silver_ = disc_.difference(so.unary_union(blade + open_)).difference(sg.Point(0, 0).buffer(R * 0.19, 48)).buffer(-0.0008).buffer(0.0008)
    dish = lambda q: -np.interp(np.hypot(*q.T), [0, 0.06, 0.12, 0.20, R], [0.034, 0.030, 0.016, 0.005, 0.0])
    lip_ = 0.2032 / 2 + 0.0085
    x = TRACK / 2 + lip_
    # the pattern is the same seen from either side of the car, so the left wheel is not a mirror image of the right
    flip = affinity.scale if side > 0 else (lambda g, *a, **k: g)
    way = lambda g: flip(g, 1, -1, origin=(0, 0)) if side > 0 else g

    def put(finish, m):
        v, n, f = m[0] + [x, TYRE / 2 - 0.004, z], m[1], m[2]
        if side < 0:
            v, n, f = v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]
        H.put(part, finish, (v, n, f), mirror=False)

    for g in many(way(silver_)):
        sd = wheels.inside_by(g)
        put("rim", wheels.relief(g, lambda q, sd=sd: dish(q) + 0.002 * (1 - np.exp(-np.maximum(sd(q), -0.001) / 0.002)), wall=0.004, cell=0.008, step=0.006))
    dark = way(disc_.buffer(-0.003).difference(so.unary_union([o.buffer(-0.005) for o in open_])))
    for g in many(dark):
        put("black", wheels.relief(g, lambda q: dish(q) - 0.0035, wall=0.045, cell=0.012, step=0.007, draft=0.25))
    put("black", wheels.relief(sg.Point(0, 0).buffer(0.033, 40), lambda q: dish(q) + 0.004, wall=0.012, cell=0.01, step=0.005))
    vee = lambda s: sg.Polygon([(-0.016, 0), (0.017, s * 0.016), (0.018, s * 0.022), (-0.005, s * 0.006)])
    for s in (1, -1):
        put("chrome", wheels.relief(vee(s), lambda q: dish(q) + 0.0055, wall=0.003, cell=0.004, step=0.003))
    for k in range(5):
        a = np.radians(72 * k + 36)
        put("metal", wheels.relief(sg.Point(0.054 * np.cos(a), 0.054 * np.sin(a)).buffer(0.010, 12), lambda q: dish(q) - 0.001, wall=0.015, cell=0.02, step=0.005))
    put("trim", wheels.orient(wheels.barrel(R, 0.2032 + 0.017), lambda V: -np.c_[V[:, 0] * 0, V[:, 1:]]))
    v, n, f = wheels.tyre(245, 45, 20, 0.2032, -lip_, pitches=44)
    r = np.hypot(v[:, 1], v[:, 2])
    v[:, 1] = np.where((v[:, 1] < 0) & (r > 0.33), np.maximum(v[:, 1], -TYRE / 2 + 0.004), v[:, 1])  # the weight on the ground
    put("rubber", wheels.orient((v, n, f), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]]))
    put("metal", wheels.orient(wheels.disc(0.168), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]]))
    if front:
        m = wheels.caliper(mid=np.pi)
        v, n, f = m[0] + [x, TYRE / 2 - 0.004, z], m[1], m[2]
        H.put("hub-fr" if side > 0 else "hub-fl", "caliper", (v, n, f) if side > 0 else (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]), mirror=False)


TRACK = 1.660
for Q in (T, N):  # the bumpers turn under the car instead of ending in an edge
    k = np.linspace(0, 1, 90) * (arch_t if Q is T else arch_n)[-1, 0]
    p0 = Q.at(np.c_[k, np.full(90, 0.004)], 0.001)
    c0 = A([0, 0, 1.2 if Q is T else -1.2])
    way_ = nrm((c0 - p0) * [1, 0, 1])
    H.put("body", "trim", face(skin([p0, p0 + way_ * 0.012 + [0, -0.010, 0], p0 + way_ * 0.05 + [0, -0.013, 0], p0 + way_ * 0.20 + [0, 0.0, 0]], [2, 3, 3]), (0, -9, 0)))
for end, z in (("f", -AXLE), ("r", AXLE)):
    for s, k in ((1, "r"), (-1, "l")):
        wheel(f"wheel-{end}{k}", s, z, end == "f")
for z in (-AXLE, AXLE):
    t = np.linspace(-0.40, np.pi + 0.40, 44)
    G_ = np.stack([np.c_[np.full(44, px), np.maximum(0.36 + r * np.sin(t), 0.235), z + r * np.cos(t)] for r, px in ((0.445, 0.915), (0.445, 0.88), (0.435, 0.60), (0.41, 0.58), (0.10, 0.575))])
    H.put("body", "trim", face(grid(G_), (0.78, 0.36, z)))
P = [(0.80, -1.02), (0.80, 1.02), (0.58, 1.03), (0.58, 1.93), (0.80, 1.94), (0.68, 2.16), (0.45, 2.27), (0, 2.31), (0, -2.28), (0.40, -2.24), (0.62, -2.15), (0.78, -2.02), (0.80, -1.93), (0.58, -1.92), (0.58, -1.02)]
H.put("body", "trim", face(plate(sg.Polygon(P), lambda p, h: np.c_[p[:, 0], 0.200 - np.reshape(h, -1) + 0.09 * (np.abs(p[:, 1]) > 1.5), p[:, 1]], 0.002, 0, 1), (0, -300, 0)))
# a dark lining, floor, dash and seats: enough for whoever looks in through dark glass
def lining(Q, poly, deep):
    """The inner side of a panel, seen from within."""
    for p in many(poly):
        v, n, f = Q.cut(p, gap=0, inset=deep, cell=0.05, step=0.02, radius=0.0005, depth=0.001)
        H.put("body", "trim", (v, -n, f[:, ::-1]))


frame_ = F.on([(0.9, 0.32, -0.98), (0.9, 0.32, 1.95)], n=2)
hull = sg.box(frame_[0, 0], frame_[:, 1].min(), frame_[1, 0], F.h - 0.002)
lining(F, clean(hull).difference(clean(clean(dlo.buffer(-0.018)).difference(clean(pil2.union(pil3))))), 0.040)
lining(RF, pieces[0].difference(sun), 0.022)
top_ = lambda pts: H.put("body", "trim", face(grid(A(pts)), (0, 9, 0)))
top_([[(x, 0.42, z) for x in np.linspace(0, 0.88, 5)] for z in (-1.0, 0.0, 1.0, 2.2)])
top_([[(x, y, z) for x in (0, 0.4, 0.74)] for z, y in ((-1.12, 1.085), (-0.80, 1.075), (-0.62, 1.035), (-0.60, 0.90), (-0.66, 0.42))])
top_([[(x, y, z) for x in (0, 0.4, 0.72)] for z, y in ((1.02, 0.62), (1.18, 1.10), (1.24, 1.12), (1.30, 1.0), (2.2, 0.98))])
for x0, z0 in ((0.38, 0.24), (0.36, 1.10)):
    back_ = sg.box(-0.20, 0, 0.20, 0.56).buffer(0.05)
    H.put("body", "trim", outward(plate(back_, lambda p, h, x0=x0, z0=z0: np.c_[x0 + p[:, 0], 0.62 + p[:, 1] * 0.97, z0 + 0.24 * p[:, 1] + np.reshape(h, -1)], 0.12, 0.03, 3)))
    H.put("body", "trim", outward(plate(sg.box(-0.09, 0, 0.09, 0.12).buffer(0.04), lambda p, h, x0=x0, z0=z0: np.c_[x0 + p[:, 0], 1.22 + p[:, 1] * 0.97, z0 + 0.145 + 0.2 * p[:, 1] + np.reshape(h, -1)], 0.08, 0.02, 3)))
if __name__ == "__main__":
    INFO = dict(pivots={"f": [TRACK / 2, TYRE / 2 - 0.004, -AXLE], "r": [TRACK / 2, TYRE / 2 - 0.004, AXLE]})
    write_json(WORK / "body.json", INFO)
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
    v = np.vstack([m[0] for M in H.values() for m in M])
    print("reaches", v.min(0).round(3), v.max(0).round(3), "triangles", sum(len(m[2]) for M in H.values() for m in M))
