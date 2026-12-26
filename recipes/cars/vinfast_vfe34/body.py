"""The outside as finished meshes: panels cut from the large surfaces along the traced lines, glass, lamps, trim, wheels.  Writes WORK/body.pkl."""
import pickle, json
from shape import *
import shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
from scipy.interpolate import PchipInterpolator
from vehicles import panels, wheels, shapes
from vehicles.shapes import both, ease, even, face, grid, join, lerp, nrm, oval, skin, arc

S = load()
WB, TYRE, RIM = 2.6108, 0.4572 + 2 * 0.215 * 0.45, 18
HUB = dict(f=(M["hub_f"][0], TYRE / 2, -WB / 2), r=(M["hub_r"][0], TYRE / 2, WB / 2))


class Heap(dict):
    """{(part, finish): [mesh, ...]}. The right side is built, put() makes the left."""

    def put(s, part, finish, *meshes, mirror=True, far=True):
        """far=False: leave it out of the copy for the distance."""
        if far and s is not FAR: FAR.put(part, finish, *meshes, mirror=mirror)
        for m in meshes:
            v, n, f = m[:3]
            if not len(f): continue
            s.setdefault((part, finish), []).append((v, n, f))
            if mirror:
                other = lambda q: q[:-1] + "l" if q.endswith(("-fr", "-rr", "-r")) else q
                s.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))


H, FAR = Heap(), Heap()


def facing(m, way):
    """Every triangle turned towards one direction, for a skin that folds back on itself, with normals to match."""
    v, n, f = m[:3]
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where((g @ A(way, float) < 0)[:, None], f[:, ::-1], f)
    return v, shapes.smoothn(v, f), f


def outward(m):
    """A closed piece with its outside out."""
    v, n, f = m[:3]
    p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0: f = f[:, ::-1]
    if np.einsum("ij,ij->", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f[:, 0]]) < 0: n = -n
    return v, n, f


def tube(*a, **k): return outward(shapes.tube(*a, **k))


class Skin:
    """A surface with its flat map: lines in space and traces of pictures come to lie on it, panels are cut from it."""

    def __init__(s, surf):
        s.S, s.F = surf, panels.Flat(surf)

    def on(s, P, ext=0.0, n=200):
        return panels.on(s.S, s.F, A(P, float), n=n, ext=ext)

    def line(s, name, lo=0.0, hi=1.0, ext=0.0, move=(0, 0, 0)):
        return s.on(put(name, 200, lo, hi, move), ext)

    def lay(s, view, p, k=1.0, x=0.0, y=0.0, smooth=True, step=.01):
        """A trace of one picture. In a view of the front or rear the right side is meant, whichever half was traced."""
        p = A(p, float) / k + [x, y]
        o, d = rays(view, p)
        out = np.concatenate([panels.lay(a, [b], s.S, s.F) for a, b in zip(o, d)])
        return panels.curve(out, 38) if smooth and len(out) > 2 else out

    def at(s, q, off=0.0):
        u, v = s.F.back(np.atleast_2d(q))
        return s.S.eval(u, v) + s.S.frame(u, v)[2] * np.reshape(off, (-1, 1))

    def cut(s, poly, **k):
        return panels.cut(s.S, s.F, poly, **k)


def stretch(q, a=0.0, b=0.0):
    """A line run on straight at its ends."""
    q = A(q, float)
    k = max(1, len(q) // 20)
    u, v = q[0] - q[k], q[-1] - q[-1 - k]
    return np.vstack([[q[0] + u / np.linalg.norm(u) * a]] * (a > 0) + [q] + [[q[-1] + v / np.linalg.norm(v) * b]] * (b > 0))


def poly(*lines, r=0.0):
    p = sg.Polygon(np.vstack(lines)).buffer(0)
    return panels.rnd(panels.big(p), r)


def panel(s, part, finish, p, dark="black", mirror=True, edge=None, **k):
    for q in getattr(p, "geoms", [p]):
        if q.area < 2e-5: continue
        w = []
        if s is B: SHOWN.append((finish, q))
        try: H.put(part, finish, s.cut(q, walls=w, **k), mirror=mirror, far=False)
        except Exception as e: print("not cut:", part, finish, round(q.area, 5), e); continue
        for m in w: H.put(part, edge or dark, m, mirror=mirror, far=False)
        # From 34 m a panel is its face alone, in few triangles, with the surface's own directions.
        if q.area > .0012: FAR.put(part, finish, panels.bare(s.S, s.F, q, gap=0, cell=.10 if finish in ("paint", "smoke") else .16, step=.045, inset=k.get("inset", 0.0)), mirror=mirror)


def backing(s, p, inset=.020, grow=.004, finish="within"):
    """Board behind the shut lines, so that no daylight comes through."""
    for q in getattr(p, "geoms", [p]):
        if q.area > 4e-4: H.put("body", finish, s.cut(q.buffer(grow), gap=0, inset=inset, cell=.06, step=.04, radius=.001, depth=.002), far=False)


PAINT = dict(gap=.0038, radius=.0025, depth=.016, cell=.018, step=.008)
TRIM = dict(gap=.0015, radius=.003, depth=.010, cell=.02, step=.008)
B, C, HD, WS, RF, RG = (Skin(S[k]) for k in ("side", "canopy", "bonnet", "screen", "roof", "rearglass"))
UB, VB = B.F.pu[-1], B.F.pv[-1]

# ------------------------------------------------------------------ the side's lines, in its flat map
row = lambda k, x, y, p: A(p, float) / k + [x, y]
y_ = lambda y: float(np.interp(y, S["side"].gv, B.F.pv))
seam_a, seam_b, seam_c = (B.line(n, ext=.03) for n in ("seam_a", "seam_b", "seam_c"))
seam_fb, seam_rb = stretch(B.line("seam_fb"), .05, .05), stretch(B.line("seam_rb"), .03, .05)
belt = B.line("belt", ext=.0)
gate = stretch(B.line("gate", 0, .93), .05, 0)
hoodl = B.line("hood", .04, 1, ext=.0)
drl_b = stretch(B.line("drl_b", 0, 1), .025, 0)
# Lines that only pictures from straight behind show lie where those see them on the surface.
RE = lambda p, **k: B.lay("R", p, 4.722, 50, 280, **k)
RD = lambda p, **k: B.lay("R", p, 4.634, 0, 50, **k)
tail_low, bump_t = B.line("tail_low", ext=.01), B.line("bump_t", ext=0)
bar_low = RE([(560, 137), (700, 136), (740, 125), (830, 75), (900, 35), (950, 12), (1000, 6), (1370, 6), (1420, 20), (1460, 60), (1510, 115), (1535, 124)])
bar_top = RD([(835, 965), (860, 965), (1200, 980), (1560, 995), (1640, 1020), (1680, 1060), (1725, 1120), (1762, 1178)])
gate_b = RE([(607, 765), (700, 767), (1000, 766), (1610, 766)])
tail_front = B.line("tail_front", .36, 1)
grille = B.line("grille")
sill_t = B.line("sill_t", ext=.1)
SE = lambda p: row(2.436, 1700, 480, p)
SD = lambda p: row(2.235, 0, 500, p)
SA = lambda p: row(2.235, 0, 0, p)
arch_f = B.lay("S", SE([(158, 700), (155, 640), (155, 540), (180, 420), (230, 310), (320, 190), (440, 95), (560, 45), (640, 33), (710, 31), (800, 42), (900, 75), (1000, 125), (1090, 200), (1180, 330), (1230, 440), (1262, 560), (1270, 640), (1272, 700)]))
arch_r = B.lay("S", np.vstack([SD([(546, 480), (548, 430), (560, 360), (600, 250), (680, 130), (780, 45)]), SA([(950, 1095), (1100, 1083), (1250, 1105), (1370, 1150)]), SD([(1400, 45), (1480, 110), (1560, 210), (1620, 310), (1650, 400), (1665, 500), (1668, 580)])]))
# down to the lower edge of the map, so that what lies in a wheel's arch is closed off
arch_f, arch_r = (np.vstack([[(q[0, 0], 0)], q, [(q[-1, 0], 0)]]) for q in (arch_f, arch_r))
circle = lambda cx, cy, r, a, b, n=60: np.c_[cx + r * np.cos(np.linspace(a, b, n)), cy - r * np.sin(np.linspace(a, b, n))]
hole_f, hole_r = (np.vstack([[(q[0, 0], 0)], q, [(q[-1, 0], 0)]]) for q in (B.lay("S", circle(cx, cy, r_, np.pi, 0), smooth=False) for cx, cy, r_ in ((1980, 743, 212), (487, 746, 213))))
low = B.lay("S", [(33, 739), (49, 744), (107, 754), (264, 768.5), (300, 772)])
box = lambda a, b, c, d: sg.box(a, b, c, d)
whole = box(0, 0, UB, VB)
uz = lambda z: float(B.on([[.8, .6, z], [.8, .61, z]])[0, 0])            # how far round a place on the side lies

# What lies above the paint's upper edge: bonnet, windows, canopy.
JOIN = 1.170                                                             # the height at which side and canopy change over behind the windows
q0, q1 = hoodl[0], belt[0]
kb = int(np.argmax(belt[:, 1] >= y_(JOIN)))
kt = int(np.argmin(np.abs(tail_front[:, 1] - y_(JOIN)))) if tail_front[0, 1] > y_(JOIN) else 0
FRONTJOIN = 1.098
top = np.vstack([drl_b[::-1][:-1], hoodl[::-1], [belt[0]], belt[:kb], [(tail_front[kt, 0], y_(JOIN))], [(gate[1, 0], y_(JOIN)), (UB, y_(JOIN))]])
under = sg.Polygon(np.vstack([top, [(UB, 0), (0, 0)]])).buffer(0)
seam_b = stretch(np.vstack([B.line("seam_b"), B.on([M["sBsill"], M["sBsill"] + [0, -.01, 0]])[:1]]), .03, .03)
lines = [np.array(whole.exterior.coords), top, stretch(seam_a, .03, .02), seam_b, stretch(seam_c, .03, 0), seam_fb, seam_rb, stretch(gate, 0, 0), arch_f, arch_r, sill_t, tail_low, [(uz(-.95), 0), (uz(-.95), y_(.45))], [(uz(.97), 0), (uz(.97), y_(.45))], stretch(tail_front, .08, .01)]

SHOWN = []


def map_(name="flat", k=420):
    """Every piece cut so far, laid out flat: WORK/flat.png."""
    import cv2
    im = np.full((int(VB * k) + 20, int(UB * k) + 20, 3), 255, np.uint8)
    for i, (f, q) in enumerate(SHOWN):
        px = lambda c: np.int32(np.c_[A(c)[:, 0] * k + 10, im.shape[0] - 10 - A(c)[:, 1] * k])
        o = im.copy()
        cv2.fillPoly(o, [px(q.exterior.coords), *[px(h.coords) for h in q.interiors]], tuple(int(c) for c in np.random.default_rng(i + 5).integers(60, 235, 3)))
        im = cv2.addWeighted(im, .35, o, .65, 0)
        cv2.polylines(im, [px(q.exterior.coords)], True, (0, 0, 0), 1, cv2.LINE_AA)
        c = px([q.representative_point().coords[0]])[0]
        cv2.putText(im, f"{i}{f}", (int(c[0]) - 14, int(c[1])), 0, .38, (0, 0, 160), 1, cv2.LINE_AA)
    cv2.imwrite(str(WORK / f"{name}.png"), im)


FACES = [f for f in panels.faces(lines) if f.intersection(under).area > .5 * f.area]


def pick(*pts):
    """The faces under places of the right side, given in space."""
    return panels.face(FACES, *[B.on([p, A(p) + [0, .002, 0]], n=2)[0] for p in pts])


def beyond(line, side_, far=9.0):
    """All of the flat map that lies past a line: "right", "left", "over" or "below" it."""
    a, b = line[0], line[-1]
    e = dict(right=[(far, b[1]), (far, a[1])], left=[(-far, b[1]), (-far, a[1])], over=[(b[0], far), (a[0], far)], below=[(b[0], -far), (a[0], -far)])[side_]
    return sg.Polygon(np.vstack([line, e])).buffer(0)


TAXI = os.environ.get("TAXI") == "1"
# The taxis have the door frames beside the windows in the car's colour, and black mirrors and aerial. These are parts of their own, "frames" and "caps", so that
# the taxi's folder can bring its own in their place and take the rest from the private car.
FRAME = "paint" if TAXI else "black"
well_f, well_r = sg.Polygon(hole_f), sg.Polygon(hole_r)
glass_low = B.lay("R", row(4.634, 0, 50, [(740, 905), (790, 905), (1300, 903), (1890, 902)]))
k0_ = None
gate_edge = np.vstack([[(gate[0, 0], VB)], gate, [(gate[-1, 0], gate_b[0, 1])]])
tail = beyond(np.vstack([[(tail_front[0, 0], VB)], tail_front]), "right").intersection(beyond(gate_edge, "left")).intersection(beyond(stretch(tail_low[np.argsort(tail_low[:, 0])], .3, .05), "over")).intersection(box(0, 0, UB, y_(JOIN)))
cutfb = beyond(stretch(seam_fb, .4, .5), "left")
door_f, door_r, fender, quarter = pick((.85, .8, -.4)), pick((.85, .8, .6)), pick((.85, .9, -1.2)), pick((.84, .95, 1.3))
spare = pick((.6, .60, -1.93)).intersection(cutfb)      # the corner above the bar's outer tip is the wing's, not the bumper's
overbar = beyond(drl_b[np.argsort(drl_b[:, 0])], "over")
spare = spare.intersection(overbar)
spare = [g for g in getattr(spare, "geoms", [spare]) if g.area > 1e-5]
fender, quarter = panels.big(so.unary_union([fender.difference(cutfb), *[g.buffer(.0006) for g in spare]]).buffer(1e-5)), panels.big(quarter.difference(tail.buffer(.0002)))
fuel = panels.rnd(sg.box(*(lambda a, b: (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))(B.lay("S", [(367, 449), (368, 449)], smooth=False)[0], B.lay("S", [(471, 338), (470, 338)], smooth=False)[0])), .045)
panel(B, "body", "paint", fuel, **PAINT)
backing(B, fuel)
quarter = quarter.difference(fuel)
for part, p in (("body", door_f), ("body", door_r), ("body", fender), ("body", quarter)):
    q = p.difference(well_f.union(well_r))
    # The rear pillar goes on into the canopy without a seam.
    k = dict(open=lambda e: np.abs(e[:, 1] - y_(JOIN)) < .0012) if p is quarter else {}
    if p is quarter: q = so.unary_union([q, affinity.translate(q, 0, .0039).intersection(box(uz(1.0), y_(JOIN) - .001, UB, VB))]).buffer(1e-5)
    panel(B, part, "paint", q, **PAINT, **k)
    backing(B, q)

# ------------------------------------------------------------------ front
nose = sg.Polygon(np.vstack([[(0, 0)], [(0, drl_b[0, 1])], drl_b, seam_fb, arch_f[::-1], [(arch_f[0, 0], 0)]])).buffer(0) if False else pick((.6, .60, -1.93)).intersection(cutfb)
nose = panels.big(nose.difference(overbar))
frame_top = stretch(grille, .02, .06)
nose = nose.difference(beyond(frame_top[np.argsort(frame_top[:, 0])], "below"))
FC = lambda p: B.lay("F", p, 4.25, 60, 370)
lamp = poly(B.line("lamp"), r=.004)
FB = lambda p, r=.004: panels.rnd(panels.big(sg.Polygon(FC(p)).buffer(0)), r)
blade = FB([(870, 565), (740, 550), (600, 543), (370, 535), (320, 550), (285, 585), (240, 680), (205, 770), (190, 815), (235, 815), (300, 700), (350, 625), (390, 597), (500, 592), (700, 597), (830, 600)], .002)
fog = FB([(215, 835), (190, 815), (235, 812), (300, 700), (350, 625), (390, 597), (490, 597), (515, 630), (515, 650), (430, 750), (370, 825), (345, 838)], .003)
opening = FB([(585, 940), (680, 825), (775, 715), (800, 700), (1000, 697), (1640, 697), (1640, 945), (1000, 945)], .003).union(box(0, FC([(1626, 945), (1620, 945)])[:, 1].min(), .02, FC([(1626, 697), (1620, 697)])[:, 1].min())).buffer(1e-4)
panel(B, "body", "paint", nose.difference(so.unary_union([lamp, blade, fog]).buffer(.0005)), **PAINT)
backing(B, nose.difference(lamp.buffer(-.004)), inset=.05)
panel(B, "body", "trim", blade, inset=-.004, **{**TRIM, "depth": .012})
panel(B, "body", "trim", fog, inset=lambda q: .010 + .010 * (np.sin(B.at(q)[:, 1] * 2 * np.pi / .020) > .55), **{**TRIM, "cell": .006, "step": .005, "gap": 0})
clad_f = beyond(frame_top[np.argsort(frame_top[:, 0])], "below").intersection(box(0, y_(.225), arch_f[0, 0] + .02, VB)).difference(opening).difference(sg.Polygon(arch_f))
panel(B, "body", "trim", clad_f, **TRIM)
# the mouth: slats and uprights over the dark, with a row of bright dashes on each slat, the radar's cover in the middle
MO = opening
backing(B, MO, inset=.055, grow=.02)
yo, y1 = MO.bounds[1], MO.bounds[3]


def bar_(a, b, wide, inset, thick=.012, finish="trim"):
    p = sg.LineString([a, b]).buffer(wide / 2, cap_style="flat").intersection(MO.buffer(.012))
    for q in getattr(p, "geoms", [p]):
        if q.area > 1e-5: H.put("body", finish, B.cut(q, gap=0, inset=inset, cell=.03, step=.02, radius=.0012, depth=thick))


rowsy = [y_(v) for v in (plane_at("F", row(4.25, 60, 370, [(1300, y)]), 2, -2.08)[0, 1] for y in (787, 853, 910))]
for i, y in enumerate(rowsy):
    bar_((0, y), (MO.bounds[2], y), .009, .016, .022)
    for j in range(12):
        x0 = .118 + j * .052 + (i % 2) * .018
        d = box(x0, y - .0052, x0 + .024, y + .0052)
        if MO.buffer(-.012).contains(d): H.put("body", "satin", B.cut(d, gap=0, inset=.012, cell=.05, step=.02, radius=.0012, depth=.004))
for px in (780, 1000, 1230):
    p = FC(A([(px, 742), (px + 48, 945)])) if px > 0 else None
    bar_(p[0], p[-1], .006, .020, .022)
cover = FC([(1626, 752), (1450, 752), (1437, 765), (1490, 935), (1500, 950), (1626, 952)])
cover = panels.big(sg.Polygon(np.vstack([cover, [(0, cover[-1, 1]), (0, cover[0, 1])]])).buffer(0))
panel(B, "body", "black", cover, inset=-.004, gap=.002, radius=.004, depth=.03, cell=.02, step=.01)

# lip under the mouth: its upper edge, its bright front, the way back underneath
sp, sb = put("splitter", 60), put("splitter_b", 60)
ce = plane_at("F", row(4.25, 60, 370, [(1626, 958), (1626, 1028)]), 0, 0.0)
sp[:, 2], sb[:, 2] = np.maximum(sp[:, 2], -2.158), np.maximum(sb[:, 2], -2.179)
sp = resample(np.vstack([sp, [[0, sp[-1, 1], sp[-1, 2]]]]), 80)
sb = resample(np.vstack([sb, [[0, sb[-1, 1], sb[-1, 2]]]]), 80)
smooth_ = lambda P, w=9: np.stack([np.convolve(np.pad(P[:, i], w, "reflect", reflect_type="odd"), np.hanning(2 * w + 3)[1:-1] / np.hanning(2 * w + 3).sum(), "valid") for i in range(3)], 1)
sp, sb = smooth_(sp), smooth_(sb)
sp[-1, 0] = sb[-1, 0] = 0
bx = np.clip(sp[:, 0], 0, .60)
back_ = resample(np.vstack([B.at(FC([(218, 945), (590, 945), (800, 946), (1200, 947), (1626, 948)]), .0)]), 80)
back_ = smooth_(back_); back_[-1, 0] = 0
way = lambda P: nrm(np.c_[P[:, 0] * 0, P[:, 0] * 0, np.ones(len(P))])
SILVER = "satin"
H.put("body", "trim", face(skin([back_ + [0, .004, .012], lerp(back_, sp, .5) + [0, .002, 0], sp + [0, .001, .002]], [2, 2]), (0, 3, -3)))
H.put("body", SILVER, face(skin([sp + [0, .001, .002], sp + [0, 0, -.002], lerp(sp, sb, .5) + [0, .001, -.004], sb + [0, .001, 0], sb + [0, -.002, .001]], [1, 3, 3, 1]), (0, .8, -6)))
H.put("body", "trim", face(skin([back_ + [0, .004, .012], back_ * [.96, 1, 1] + [0, .010, .085]], [2]), (0, 3, -3)))
un = [sb + [0, -.002, .001], sb + [0, -.008, .004], np.c_[sb[:, 0] * .985, np.full(len(sb), .262), sb[:, 2] + .035], np.c_[sb[:, 0] * .97, np.full(len(sb), .236), sb[:, 2] + .18]]
H.put("body", "trim", face(skin(un, [1, 3, 3]), (0, -2, -5)))
corner = np.stack([un[-1][0], un[-1][0] + [.02, 0, .10], [.80, .235, -1.62]])

# DRL bar between bonnet and bumper
dt, db = put("drl_t", 120), put("drl_b", 120)
hc, tip_t, tip_o = M["hood_c"], M["drl_t"], M["drl_o"]
dt = resample(np.vstack([[tip_t], dt[2:]]), 140); db = resample(db, 140)
dt[-1, 0] = db[-1, 0] = 0
_dt = dt.copy()
out_ = nrm(np.c_[dt[:, 0] * .9, np.full(len(dt), .15), dt[:, 2] + 1.2])
bar3 = [dt - out_ * .012, dt - out_ * .001, dt + out_ * .0025 + (db - dt) * .12, lerp(dt, db, .5) + out_ * .004, db + out_ * .0025 + (dt - db) * .12, db - out_ * .001, db - out_ * .012]
kE = 118                                                              # from here inwards the bar runs down round the badge
H.put("body", "drl", face(skin([q[:kE] for q in bar3[2:5]], [3, 3]), (0, .9, -9)))
H.put("body", "chrome", face(skin([q[kE - 1:] for q in bar3[2:5]], [3, 3]), (0, .9, -9)))
for a, b in ((bar3[0:3], (0, 6, -6)), (bar3[4:7], (0, -5, -6))):
    H.put("body", "chrome" if a[0][0, 1] == bar3[0][0, 1] else "black", face(skin(a, [1, 1]), b))

# headlamp: a clear cover, a bright bowl behind it, projector and indicator
panel(B, "body", "lens", lamp, gap=.002, radius=.002, depth=.004, cell=.02, step=.008, inset=.001)
H.put("body", "bowl", B.cut(lamp.buffer(.004), gap=0, inset=lambda q: .005 + .040 * ease(np.clip(shapely.distance(shapely.points(q), lamp.exterior) / .035, 0, 1)), cell=.010, step=.008, radius=.0005, depth=.001))
lc = A(B.at(FC([(395, 262), (396, 262)]))[0])                          # middle of the projector
ln = nrm(A([.28, 0, -1.0]))
lx = nrm(np.cross([0, 1, 0], ln)); ly = np.cross(ln, lx)


def turned(c, n, x, y, prof, seg=40):
    """A profile of (radius, forward) turned round an axis."""
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    P = np.stack([[c + n * f + (x * np.cos(a) + y * np.sin(a)) * r for a in t] for r, f in prof])
    return grid(P, closed=True)


H.put("body", "black", face(turned(lc, ln, lx, ly, [(.040, -.050), (.040, -.020), (.037, -.016), (.030, -.016), (.029, -.024)]), lc + ln * 3))
H.put("body", "beam", face(turned(lc, ln, lx, ly, [(.029, -.024), (.024, -.013), (.014, -.007), (.0005, -.005)]), lc + ln * 3))
ind = FB([(520, 408), (600, 408), (690, 385), (735, 350), (700, 345), (560, 372)], .003)
H.put("body", "turn-fr", B.cut(ind, gap=0, inset=.022, cell=.02, step=.01, radius=.001, depth=.004))
for y in (285, 305, 325, 345):
    p = FC(A([(500, y + 6), (600, y), (735 if y < 330 else 700, y + 2)]))
    H.put("body", "chrome", B.cut(sg.LineString(p).buffer(.0022), gap=0, inset=.026, cell=.03, step=.02, radius=.0008, depth=.006))

# ------------------------------------------------------------------ claddings of the arches and the sill
EDGE = dict(gap=.001, radius=.006, depth=.03, inset=-.008, cell=.02, step=.010)
aout_f, aout_r = sg.Polygon(arch_f), sg.Polygon(arch_r)
ybot = y_(.205)
sillband = beyond(sill_t, "below").intersection(box(uz(-.98), ybot, uz(.98), VB))
for ao, w, end in ((aout_f, well_f, 0), (aout_r, well_r, 1)):
    p = ao.difference(w).intersection(box(0, y_(.225), UB, VB)).difference(sillband.buffer(.001)).difference(beyond(stretch(low[np.argsort(low[:, 0])], .1, .1), "below"))
    for q in getattr(p, "geoms", [p]):
        if q.area > 1e-3: panel(B, "body", "trim", q, **EDGE)
panel(B, "body", "trim", sillband.difference(well_f.union(well_r)), **{**EDGE, "inset": -.010, "depth": .06})

# ------------------------------------------------------------------ rear
gate_region = beyond(gate_edge, "right").intersection(beyond(stretch(gate_b[np.argsort(gate_b[:, 0])], .2, .02), "over")).intersection(beyond(stretch(glass_low, .4, .05), "below")).intersection(whole)
k0 = int(np.argmin(np.hypot(*(bar_top - bar_top[np.argmin(np.where(bar_top[:, 0] > UB - .10, bar_top[:, 1], 9))]).T)))
bt, bl = bar_top, bar_low
bar = panels.big(sg.Polygon(np.vstack([bt, bl[::-1]])).buffer(0)).intersection(gate_region.buffer(-.001))
plate = B.lay("R", row(4.722, 50, 280, [(725, 868), (770, 850), (830, 765), (1640, 765), (1640, 1115), (1010, 1115), (950, 1080), (870, 1000)]), smooth=False)
bump_line = stretch(bump_t[np.argsort(bump_t[:, 0])], .02, 0)
rear_paint = pick((.79, .78, 1.72)).difference(beyond(np.vstack([bump_line, [(bump_line[-1, 0] + .02, gate_b[0, 1])], [(UB, gate_b[-1, 1])]]), "below")).difference(gate_region.buffer(.0001)).difference(tail.buffer(.0002))
panel(B, "body", "paint", panels.big(gate_region.difference(bar.buffer(.0005))), **PAINT)
backing(B, gate_region)
for q in getattr(rear_paint, "geoms", [rear_paint]):
    if q.area > .01: panel(B, "body", "paint", q, **PAINT); backing(B, q)
# lamps: glossy dark covers, what lights behind them set just into the face
PB = lambda p: B.lay("p63", p, 2.4675, 130, 480, smooth=False)
LAMP = dict(gap=.003, radius=.002, depth=.012, cell=.018, step=.008)
red = [PB([(545, 115), (900, 137), (1400, 173), (1640, 195), (1720, 215), (1790, 245), (1880, 318)]), PB([(1895, 400), (1800, 300), (1740, 247), (1650, 224), (1400, 217), (900, 186), (545, 165)])]
redp = panels.big(sg.Polygon(np.vstack(red)).buffer(0)).intersection(bar.buffer(-.004))
rev = panels.rnd(panels.big(sg.Polygon(PB([(528, 205), (640, 207), (625, 330), (512, 335)])).buffer(0)), .004)
sq1 = panels.rnd(panels.big(sg.Polygon(PB([(195, 175), (292, 180), (275, 325), (165, 305)])).buffer(0)), .004)
sq2 = panels.rnd(panels.big(sg.Polygon(PB([(318, 183), (440, 188), (430, 335), (292, 330)])).buffer(0)), .004)
panel(B, "body", "smoke", bar.difference(so.unary_union([redp, rev])), **LAMP)
panel(B, "body", "tail", redp, gap=0, radius=.0015, depth=.004, cell=.02, step=.008)
panel(B, "body", "reverse", rev, gap=0, radius=.0015, depth=.004, cell=.02, step=.008)
PA = lambda p: B.lay("p64", p, 2.317, 100, 370, smooth=False)
hook = panels.rnd(panels.big(sg.Polygon(PA([(470, 742), (560, 742), (615, 760), (640, 800), (650, 895), (565, 893), (545, 830), (520, 790)])).buffer(0)), .004)
edgeopen = lambda e: np.abs(e[:, 1] - y_(JOIN)) < .0012
tail = so.unary_union([tail, affinity.translate(tail, 0, .0031).intersection(box(0, y_(JOIN) - .001, UB, VB))]).buffer(1e-5)
inner = [q for q in (hook, sq1, sq2) if tail.buffer(.002).contains(q.centroid)]
panel(B, "body", "smoke", tail.difference(so.unary_union(inner)), **LAMP, open=edgeopen)
for q, f in zip((hook, sq1, sq2), ("tail", "turn-rr", "brake")):
    panel(B, "body", f, q.intersection(tail.buffer(-.004)), gap=0, radius=.0015, depth=.004, cell=.015, step=.006)
# black bumper with the plate's bay, reflectors, bright lower band
low = low[np.argsort(low[:, 0])]
low_line = np.vstack([low, [(UB, low[-1, 1])]])
bay = panels.big(sg.Polygon(plate).buffer(0)).union(box(plate[3, 0] - .02, plate[4, 1], UB + .3, plate[3, 1])).buffer(0)
bump = beyond(np.vstack([bump_line, [(gate_b[0, 0], gate_b[0, 1])], [(UB, gate_b[-1, 1])]]), "below").intersection(box(arch_r[-1, 0] - .03, 0, UB, VB)).difference(aout_r).intersection(beyond(stretch(low_line, .1, .1), "over")).intersection(whole)
dtp, dbt = RE([(272, 1245), (300, 1150), (330, 1090), (370, 1072), (480, 1065), (640, 1078), (700, 1100), (760, 1150), (820, 1195), (860, 1202), (1590, 1192)]), RE([(274, 1250), (290, 1255), (600, 1245), (1000, 1235), (1590, 1230)])
diff = panels.big(sg.Polygon(np.vstack([dtp, [(UB, dtp[-1, 1])], [(UB, dbt[-1, 1])], dbt[::-1]])).buffer(0)).intersection(whole)
refl = panels.rnd(panels.big(sg.Polygon(RE([(370, 975), (380, 935), (430, 912), (720, 905), (715, 945), (690, 960), (400, 972)], smooth=False)).buffer(0)), .003)
bx0, by0, by1 = bay.bounds[0], bay.bounds[1], gate_b[-1, 1]


def deep(q):
    """The plate's bay: sunk 30 mm, with a slanted side and a floor that rises gently, each one easy curve so that nothing creases."""
    slant = bx0 + .035 + .55 * np.clip(by0 + .16 - q[:, 1], 0, .16)
    return .030 * ease(np.clip((q[:, 0] - slant) / .075, 0, 1)) * ease(np.clip((q[:, 1] - by0) / .070, 0, 1)) * ease(np.clip((by1 + .015 - q[:, 1]) / .035, 0, 1))
panel(B, "body", "trim", bump.difference(so.unary_union([diff, refl])), inset=deep, **{**TRIM, "cell": .010})
panel(B, "body", SILVER, diff, inset=-.003, **{**TRIM, "gap": .003})
panel(B, "body", "reflector", refl, inset=.004, **TRIM)
backing(B, bump, inset=.06)
# the rear bumper's lower edge turns in under the car
q = low_line[np.linspace(0, len(low_line) - 1, 60).astype(int)]
P, n_ = B.at(q), B.S.frame(*B.F.back(q))[2] * [1, 0, 1]
P[-1, 0] = n_[-1, 0] = 0
H.put("body", "trim", face(skin([P, P + [0, -.006, 0] - n_ * .005, P - n_ * .11 + [0, -.022, 0]], [1, 3]), (0, -9, 1.5)))

# ------------------------------------------------------------------ canopy: pillars, frames, glass, chrome
yc = lambda y: float(np.interp(y, S["canopy"].gv, C.F.pv))
UC, VC = C.F.pu[-1], C.F.pv[-1]
uc = lambda z: float(np.interp(z, S["canopy"].gu, C.F.pu))
lo, hi = C.line("belt"), C.line("canopy")
hi = hi[hi[:, 0] > lo[0, 0] - .02]
chrome_out = panels.rnd(panels.big(sg.Polygon(np.vstack([lo, hi[::-1]])).buffer(0)), .004)
chrome_in = chrome_out.buffer(-.013)
panel(C, "body", "chrome", chrome_out.difference(chrome_in), gap=0, radius=.003, depth=.010, inset=-.0035, cell=.012, step=.007)
SC = lambda p, k=2.111, x=800, y=0: C.lay("S", p, k, x, y, smooth=False)
gsb = stretch(SC([(716, 160), (755, 700)]), .06, .06)                    # the seam between the doors goes on up through the pillar
gsc = stretch(SC([(648, 95), (585, 262)], 1, 0, 0), .06, .06)
pane = lambda p, r=.012: panels.rnd(panels.big(sg.Polygon(SC(p, 1, 0, 0)).buffer(0)), r).intersection(chrome_in.buffer(-.006))
g_front = pane([(1173, 91), (1201, 330), (1640, 350), (1648, 230), (1600, 205), (1500, 161), (1400, 121), (1300, 99), (1250, 92)])
g_rear = pane([(713, 101), (1108, 87), (1113, 330), (717, 300)], .008)
g_fix = pane([(671, 104), (704, 102), (706, 300), (612, 290)], .008)
g_quart = pane([(634, 90), (571, 290), (440, 270), (430, 60)], .006)
sail = panels.big(sg.Polygon(SC([(1655, 200), (1655, 350), (1840, 350), (1840, 200)], 1, 0, 0)).buffer(0)).intersection(chrome_in.buffer(-.001))
frame_ = chrome_in.difference(so.unary_union([q.buffer(.002) for q in (g_front, g_rear, g_fix, g_quart, sail)]))
fr = [q for q in panels.faces([*[A(r.coords) for g in getattr(frame_, "geoms", [frame_]) for r in (g.exterior, *g.interiors)], gsb, gsc]) if frame_.buffer(1e-4).contains(q.representative_point())]
for q in fr:
    # behind the seam at the quarter window stands the body's own dark frame
    mine = q.representative_point().x < float(np.interp(q.representative_point().y, *gsc[np.argsort(gsc[:, 1])].T[::-1]))
    panel(C, "frames" if mine else "body", FRAME if mine else "black", q, gap=.003, radius=.002, depth=.012, inset=.004, cell=.02, step=.01)
for q in (g_front, g_rear, g_fix, g_quart):
    panel(C, "body", "tint", q, gap=0, radius=.001, depth=.003, inset=.008, cell=.05, step=.02)
panel(C, "body", "black", sail, gap=.002, radius=.002, depth=.01, inset=.002, cell=.02, step=.01)
rail = C.line("rail_o")
roofside = np.vstack([rail, C.on([M["roofgate"], M["spC"]])])
scr = stretch(C.line("screen_side", .10, 1), 0, .03)
tf = C.line("tail_front", 0, .60)
# where the side's own edge lies on the canopy; the cut sets an edge back, so this one starts that much lower
jl = np.array([(u, y_(JOIN)) for u in np.linspace(uz(.98), gate[1, 0] + .02, 60)])
jl = C.on(B.at(jl), n=60); jl = jl[np.argsort(jl[:, 0])]
JL = sg.LineString(stretch(jl, .1, .1))
jopen = lambda e: shapely.distance(shapely.points(e), JL) < .0016
jd = jl - [0, .003]
frontl = C.on(np.linspace(B.at(hoodl[:1])[0], B.at(belt[:1])[0], 12), n=12)      # the shut line between wing and windscreen pillar
sgl = C.line("glass_r", 0, .95)
tcut = lambda q: q[q[:, 1] > np.interp(q[:, 0], jd[:, 0], jd[:, 1])]
tfj = tcut(tf); jt = jd[jd[:, 0] < tfj[-1, 0]][::-1]
ring_ = np.vstack([scr, roofside[2:], [tf[0]], tfj, jt, [(jt[-1, 0], yc(.96))], [(uc(-.98), yc(.98))], frontl[::-1]])
canopy_paint = panels.big(sg.Polygon(ring_).buffer(0)).difference(chrome_out.buffer(-.002))
canopy_paint = canopy_paint.difference(sg.Polygon(np.vstack([lo + [0, .001], [(lo[-1, 0], yc(.9)), (lo[0, 0], yc(.9))]])).buffer(0).difference(box(jt[-1, 0] + .001, 0, UC, VC)))
for q in getattr(canopy_paint, "geoms", [canopy_paint]):
    if q.area < 1e-3: continue
    panel(C, "body", "paint", q, **{**PAINT, "gap": .002}, open=jopen)
sgj = tcut(sgl); js = jd[(jd[:, 0] > tfj[-1, 0]) & (jd[:, 0] < sgj[-1, 0])]
dark = panels.big(sg.Polygon(np.vstack([tfj, js, sgj[::-1]])).buffer(0))
panel(C, "body", "smoke", dark, gap=.003, radius=.002, depth=.012, cell=.02, step=.008, open=jopen)
backing(C, dark)

# ------------------------------------------------------------------ bonnet, windscreen, roof, rear glass
hl, dl = HD.line("hood"), HD.line("drl_t", 0, 1)
dl = dl[np.argsort(-dl[:, 0])]
hbk = HD.on(np.c_[(b := plane_at("T", A([(1270, 440), (1230, 460), (1170, 520), (1090, 700), (1030, 950), (1010, 1100), (1000, 1277)]) / 2.969, 1, 1.09))[:, 0], b[:, 1], b[:, 2]])
hbk = np.vstack([hbk[:-1], [(0, hbk[-1, 1])]])
bon = panels.big(sg.Polygon(np.vstack([hl[4:], dl[2:-3], [(0, dl[-3:, 1].min())], hbk[::-1]])).buffer(0)).intersection(box(0, 0, HD.F.pu[-1], HD.F.pv[-1]))
panel(HD, "body", "paint", bon, **PAINT)
he = resample(HD.at(dl[2:]), 140); he[-1, 0] = 0; de = _dt + [0, .0005, .002]
H.put("body", "paint", facing(skin([he + [0, -.0005, .0005], de], [2]), (0, .5, -1)))
H.put("body", "within", HD.cut(bon.buffer(-.012), gap=0, inset=.03, cell=.08, step=.05, radius=.001, depth=.002))
ss, st = WS.line("screen_side", 0, 1, .01), WS.line("screen_top")
cw = plane_at("S", [(1893, 288)], 0, 0.0)[0]
wsl = WS.on(resample(A([ss_ := M["wtip"] * [.93, 1, 1] + [0, .012, -.06], [.45, 1.150, -1.165], [0, cw[1], cw[2]]]), 40))
scrn = panels.big(sg.Polygon(np.vstack([ss, st[np.argsort(-st[:, 0])], [(0, st[:, 1].max())], [(0, wsl[-1, 1])], wsl[::-1]])).buffer(0)).intersection(box(0, 0, WS.F.pu[-1], WS.F.pv[-1]))
panel(WS, "body", "black", scrn.difference(scrn.buffer(-.035).union(box(-1, scrn.bounds[1] + .06, .3, scrn.bounds[3] - .05))), gap=0, radius=.001, depth=.003, inset=.0008, cell=.03, step=.012)
panel(WS, "body", "tint", scrn, gap=0, radius=.001, depth=.004, cell=.05, step=.02)
# cowl under the wipers
cb, cf = resample(HD.at(hbk[::-1]), 30), resample(WS.at(wsl)[::-1], 30)
cb[:, 0], cf[:, 0] = np.minimum(cb[:, 0], .655), np.minimum(cf[:, 0], .665)
H.put("body", "trim", face(skin([cb + [0, -.012, .004], lerp(cb, cf, .4) + [0, -.022, 0], cf + [0, -.004, 0]], [3, 3]), (0, 5, -2)))
rl, rt = RF.line("rail_o"), RF.line("screen_top", move=(0, 0, .006))
rt = rt[np.argsort(rt[:, 0])]
se = RF.line("spoil_edge", 0, .97)
rf = panels.big(sg.Polygon(np.vstack([[(0, rt[0, 1])], rt, rl, RF.on([M["roofgate"], M["spC"]]), se, [(0, se[-1, 1])]])).buffer(0)).intersection(box(0, 0, RF.F.pu[-1], RF.F.pv[-1]))
gz = float(RF.on([[0, 1.55, 1.36], [.01, 1.55, 1.36]])[0, 1])
rg = RF.on(plane_at("T", A([(865, 720), (852, 850), (845, 1000), (840, 1300)]) / 2.983 + [1230, 0], 1, 1.54))
rgl = stretch(rg, .10, .0); rgl[-1, 0] = -.01
for q in panels.faces([A(rf.exterior.coords), rgl]): panel(RF, "body", "paint", q, **PAINT)
H.put("body", "within", RF.cut(rf.buffer(-.01), gap=0, inset=.03, cell=.1, step=.06, radius=.001, depth=.002))
# spoiler: its thickness and its dark underside, forward to the glass
e3 = resample(RF.at(se), 60); e3[-1, 0] = 0
gt = RG.on(resample(A([M["spC"] + [-.004, -.002, .012], [.47, 1.442, 1.567], [0, 1.448, 1.600]]), 30)); g3 = resample(RG.at(gt), 60); g3[-1, 0] = 0
g3 = np.stack([np.interp(e3[:, 0], g3[::-1, 0], g3[::-1, k]) for k in range(3)], 1)
g3[:, 0] = e3[:, 0]
thick = .030 * ease(np.clip(np.linspace(0, 1, 60) / .30, 0, 1))[:, None] + .0005
floor = np.maximum(e3[:, 1:2] - thick, g3[:, 1:2])
down = lambda k, dz: np.c_[e3[:, 0], lerp(e3[:, 1:2], floor, k), e3[:, 2:] + dz * thick]
H.put("body", "paint", face(skin([e3, down(.35, .22), down(.75, .12)], [2, 2]), (0, 1.2, 6)))
q_ = down(1.0, -.3)
H.put("body", "black", face(skin([down(.75, .12), q_, np.c_[e3[:, 0], np.maximum(lerp(q_[:, 1:2], g3[:, 1:2], .6), g3[:, 1:2]), lerp(q_[:, 2:], g3[:, 2:], .6)], g3 - [0, .004, 0]], [1, 3, 2]), (0, -3, 2.5)))
s3 = down(.98, -.18)[34:] + [0, -.0008, 0]; H.put("body", "tail", face(skin([s3, s3 + [0, -.003, -.026]], [1]), (0, -2, 3)))
sr = RG.line("glass_r", 0, .84)
glb = B.at(glass_low[np.linspace(0, len(glass_low) - 1, 24).astype(int)]) + [0, -.003, .003]; glb = RG.on(glb[np.argsort(-glb[:, 0])], n=24)
rgp = panels.big(sg.Polygon(np.vstack([[(0, RG.on([[0, 1.45, 1.60], [0.01, 1.45, 1.60]])[0, 1])], gt[::-1], sr, glb, [(0, glb[-1, 1])]])).buffer(0)).intersection(box(0, 0, RG.F.pu[-1], RG.F.pv[-1]))
panel(RG, "body", "black", rgp.difference(rgp.buffer(-.04).union(box(-1, rgp.bounds[1] + .04, .3, rgp.bounds[3] - .03))), gap=0, radius=.001, depth=.003, inset=.0048, cell=.03, step=.012)
panel(RG, "body", "tint", rgp, gap=.002, radius=.001, depth=.004, cell=.05, step=.02, inset=.004)

# ------------------------------------------------------------------ what stands on the skin
strip = panels.rnd(panels.big(sg.Polygon(np.vstack([B.line("strip_t"), B.line("strip_b")[::-1]])).buffer(0)), .004)
div = B.lay("S2", [(870, 1212), (930, 1207), (1000, 1195), (1060, 1189), (1100, 1187), (1300, 1199), (1500, 1214), (1730, 1229)])
gapb = sg.LineString(seam_b).buffer(.003)
for q, f in ((strip.intersection(beyond(div, "over")), "satin"), (strip.intersection(beyond(div, "below")), "trim")):
    for z in getattr(q.difference(gapb), "geoms", [q.difference(gapb)]):
        panel(B, "body", f, z, gap=.0006, radius=.004, depth=.012, inset=-.007, cell=.02, step=.008, edge="trim")


if TAXI:
    P6 = lambda p: B.lay("p64", p, 2.262, 860, 380, smooth=False)
    stick = dict(gap=0, inset=-.0016, radius=.0003, depth=.0014, cell=.016, step=.010)
    disc_ = P6([(429 + 50 * np.cos(a), 919 + 58 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 28)[:-1]])
    for f, q in (("signal", [(372, 992), (425, 888), (772, 884), (745, 930), (715, 962)]), ("decal", [(368, 998), (373, 990), (716, 961), (748, 930), (774, 884), (787, 883), (758, 938), (722, 969)]), ("decal", [(1268, 826), (1430, 820), (1427, 866), (1266, 878)]), ("signal", [(1266, 896), (1336, 893), (1334, 928), (1264, 932)])):
        q = sg.Polygon(P6(q)).buffer(0)
        H.put("body", f, B.cut(q.difference(sg.Polygon(disc_)) if f == "signal" and q.area > .01 else q, **stick))
    H.put("body", "decal", B.cut(sg.Polygon(disc_), **{**stick, "inset": -.0020}))


def handle(a, b, off):
    """A door's pull: a bar on two feet, standing off the skin over a shallow cup. a, b: its ends in the side drawing."""
    p = np.linspace(0, 1, 26)
    base = B.at(B.lay("S", [lerp(A(a, float), A(b, float), q) for q in p], smooth=False))
    n = B.S.frame(*B.F.back(B.on(base, n=26)))[2] * [1, .3, 1]; n = nrm(n)
    lift = .006 + (off - .006) * np.clip(np.sin(np.pi * p) * 2.1, 0, 1) ** .8
    P = base + n * lift[:, None]
    full = np.clip(np.sin(np.pi * np.clip(p * .98 + .01, 0, 1)) * 3.2, 0, 1) ** .55
    H.put("body", "paint", tube(P, np.stack([oval(max(.024 * f, .001), max(.0085 * f, .0008), 18, 2.6) for f in full]), up=n[13]))
    c = B.on(base[12:14], n=2)[0]
    cup = affinity.scale(sg.Point(*c).buffer(1, 24), .058, .040)
    H.put("body", "paint", B.cut(cup, gap=0, inset=lambda q: -.0012 + .012 * ease(np.clip((1 - np.hypot((q[:, 0] - c[0]) / .058, (q[:, 1] - c[1]) / .040)) * 1.8, 0, 1)), cell=.010, step=.008, radius=.0002, depth=.0004))


handle((1190, 422), (1337, 428), .026)
handle((615, 380), (761, 386), .024)

# roof rails
ro = put("rail_o", 90)
Ti = plane_at("T", np.vstack([row(2.656, 620, 0, [(325, 550), (500, 580), (800, 605), (1200, 612), (1690, 628)]), row(2.983, 1230, 0, [(300, 706), (865, 715)])]), 1, 1.56)
ri = np.c_[np.interp(ro[:, 2], Ti[:, 2], Ti[:, 0]), np.zeros(90), ro[:, 2]]
ri = RF.at(RF.on(np.c_[ri[:, 0], np.full(90, 1.56), ri[:, 2]], n=90)); ro2 = RF.at(RF.on(ro, n=90))
t = np.linspace(0, 1, 90)
hgt = (.020 * ease(np.clip(t / .16, 0, 1)) * ease(np.clip((1 - t) / .22, 0, 1)) + .003)[:, None]
up = A([0, 1, 0])
mid_ = lambda k: lerp(ro2, ri, k)
R_ = [ro2 - [0, .003, 0], ro2 + up * hgt * .55, mid_(.14) + up * hgt * .92, mid_(.35) + up * hgt * 1.04, mid_(.65) + up * hgt, mid_(.88) + up * hgt * .85, ri + up * hgt * .4, ri - [0, .003, 0]]
H.put("body", "black", face(skin(R_, [1, 2, 2, 2, 2, 1, 1]), (.52, 9, .4)))

# aerial fin
f0 = plane_at("S", [(572, 48), (480, 20), (478, 40), (470, 62)], 0, 0.0)
zf = np.linspace(0, 1, 24)
base_y = lambda z: RF.at(RF.on(np.c_[np.zeros(len(z)), np.full(len(z), 1.56), z], n=len(z)))[:, 1]
zz = lerp(f0[0, 2], f0[3, 2] - .002, zf)
topy = np.interp(zz, [f0[0, 2], f0[1, 2] - .05, f0[1, 2], f0[2, 2], f0[3, 2]], [f0[0, 1] - .004, f0[1, 1] - .010, f0[1, 1], f0[2, 1] + .004, f0[3, 1] - .003])
by = base_y(zz) - .004
wide = .031 * np.sin(np.pi * np.clip(zf * .62 + .04, 0, 1)) ** .7
F_ = np.stack([np.c_[wide * (1 - k**1.6) , lerp(by, topy, k), zz + 0 * k] for k in np.linspace(0, 1, 9)], 1)
F_[:, -1, 0] = 0
H.put("caps", "paint" if not TAXI else "black", face(grid(F_), (4, 1.7, f0[2, 2] + .3)))


# ------------------------------------------------------------------ door mirror, from its outlines ahead, beside and above
def mirror_():
    fx = lambda p: plane_at("F", A(p, float), 2, -.72)
    topl = fx([(14, 229), (20, 221), (30, 215), (45, 209), (60, 206), (80, 205), (95, 206), (104, 209), (110, 215), (113, 226)])
    botl = fx([(14, 230), (17, 252), (22, 266), (30, 273), (45, 275), (70, 277), (95, 278), (113, 277)])
    tx = lambda p: plane_at("T", row(2.969, 0, 0, p), 1, 1.15)
    frontl, backl = tx([(1888, 5), (1840, 12), (1790, 40), (1750, 85), (1720, 130), (1700, 180), (1688, 240), (1695, 280)]), tx([(1892, 5), (1890, 60), (1870, 130), (1850, 200), (1820, 270)])
    n = 40
    x = lerp(topl[-1, 0], topl[0, 0], ease(np.linspace(0, 1, n)) * .5 + np.linspace(0, 1, n) * .5)
    f = lambda q, k: np.interp(x, q[np.argsort(q[:, 0]), 0], q[np.argsort(q[:, 0]), k])
    y1, y0, z0, z1 = f(topl, 1), f(botl, 1), f(frontl, 2), f(backl, 2)
    a = np.linspace(0, 2 * np.pi, 44, endpoint=False)
    c, s_ = np.cos(a), np.sin(a)
    # Blunt towards the glass, round ahead.
    pw = lambda v, p: np.sign(v) * np.abs(v) ** (2 / p)
    P = np.stack([np.c_[np.full(44, xx), (b + t) / 2 + (t - b) / 2 * pw(s_, 2.5), np.where(c > 0, (q + 2 * r) / 3 + (r - q) / 3 * pw(c, 6) , (q + 2 * r) / 3 + (r - q) * 2 / 3 * pw(c, 2.1))] for xx, b, t, q, r in zip(x, y0, y1, z0, z1)])
    P = np.concatenate([[P[0].mean(0) + (P[0] - P[0].mean(0)) * .2], P, [P[-1].mean(0) + (P[-1] - P[-1].mean(0)) * .15]])
    v, nn, ff = grid(P, closed=True)
    m = v.mean(0)
    if ((v - m) * nn).sum() < 0: nn, ff = -nn, ff[:, ::-1]
    cy = v[ff].mean(1)
    split = plane_at("F", [(60, 234)], 2, -.72)[0, 1]
    H.put("caps", "black" if TAXI else "paint", (v, nn, ff[cy[:, 1] >= split])); H.put("body", "black", (v, nn, ff[cy[:, 1] < split]))
    # the glass, set into the back
    g = plane_at("R", row(4.634, 0, 50, [(150, 815), (270, 745), (430, 715), (440, 800), (445, 960), (440, 1040), (300, 1010), (195, 960), (150, 880)]), 2, -.66)
    g[:, 0] = np.abs(g[:, 0])
    gp = panels.rnd(sg.Polygon(g[:, :2]).buffer(0), .012)
    zb = lambda p: np.interp(p[:, 0], x[np.argsort(x)], z1[np.argsort(x)])
    q, tr = shapes.fill(gp, .03)
    V = np.c_[q, zb(q) + .0015]
    H.put("body", "mirror", face((V, np.tile(nrm(A([-.25, 0, 1.0])), (len(V), 1)), tr), (.6, 1.2, 3)))
    # foot
    a0, a1 = A([topl[-1, 0] + .015, 1.105, -.755]), A([.755, 1.082, -.80])
    H.put("body", "black", tube(np.stack([lerp(a0, a1, k) for k in np.linspace(0, 1, 6)]), np.stack([oval(lerp(.040, .055, k), lerp(.020, .026, k), 20, 3) for k in np.linspace(0, 1, 6)]), up=(0, 1, 0)))
    H.put("body", "turn-fr", face(tube(np.c_[x[14:36:3], np.full(8, split - .010), np.interp(x[14:36:3], x[np.argsort(x)], (z0 + .010)[np.argsort(x)])], oval(.004, .004, 8)), (.9, 1.1, -5)) if False else tube(np.c_[x[14:36:3], np.full(8, split - .012), np.interp(x[14:36:3], x[np.argsort(x)], (z0 + .006)[np.argsort(x)])], oval(.008, .0035, 10)))


mirror_()


# ------------------------------------------------------------------ badges: two strokes that meet, as a plain shape
def badge(c, ex, ey, n_, wide, high, thick):
    o = A([(-1, 1), (-.72, .96), (0, -.36), (.72, .96), (1, 1), (.14, -1), (-.14, -1)], float) * [wide / 2, high / 2]
    p = sg.Polygon(o).buffer(-.0015).buffer(.0015)
    place = lambda q, h: c + q[:, :1] * ex + q[:, 1:] * ey + np.reshape(h, (-1, 1)) * n_
    v, nn, f_ = shapes.plate(p, place, thick, .002, 2)
    H.put("body", "chrome", outward((v, nn, f_)), mirror=False)


vt, vb = (M["vft"] * [0, 1, 1]), M["vfC"]
ey = nrm(vt - vb); badge((vt + vb) / 2 + [0, -.002, -.032], A([-1., 0, 0]), ey, nrm(np.cross(A([-1., 0, 0]), ey)) * (1 if np.cross(A([-1., 0, 0]), ey)[2] < 0 else -1), .105, float(np.linalg.norm(vt - vb)) * 1.02, .010)
vt, vb = (M["vrt"] * [0, 1, 1]), M["vrC"]
ey = nrm(vt - vb); tz_ = [B.at(B.on([[0, y, 2.06], [.01, y, 2.06]], n=2)[:1])[0, 2] for y in (vt[1], vb[1])]
vt, vb = A([0, vt[1], tz_[0]]), A([0, vb[1], tz_[1]]); ey = nrm(vt - vb)
badge((vt + vb) / 2 + [0, 0, .012], A([1., 0, 0]), ey, nrm(np.cross(A([1., 0, 0]), ey)), .100, float(np.linalg.norm(vt - vb)) * 1.02, .010)


# ------------------------------------------------------------------ wheels: a pair of arms traced on p64 laid flat, five times round
def spokes():
    hub, rim = A([403, 1233.]), A([426, 1251.])
    def loc(p):
        p = A(p, float)
        r = np.linalg.norm(p - rim, axis=1) / 1200
        c = hub + (rim - hub) * np.clip(r / .235, 0, 1)[:, None]
        return (p - c) / 1200 * [1, -1]
    left = [(327, 1318), (350, 1332), (366, 1352), (377, 1385), (382, 1450), (380, 1556)]
    slotl = [(408, 1556), (410, 1450), (404, 1370), (394, 1310), (396, 1297), (403, 1293)]
    slotr = [(410, 1297), (418, 1325), (428, 1370), (446, 1450), (467, 1556)]
    right = [(521, 1552), (480, 1450), (457, 1388), (451, 1360), (456, 1340), (474, 1326), (500, 1318)]
    pair = sg.Polygon(np.vstack([panels.curve(loc(q), 60) for q in (left, slotl + slotr, right)] + [[[0, 0]]])).buffer(0)
    return so.unary_union([affinity.rotate(pair, 72 * k, origin=(0, 0)) for k in range(5)] + [sg.Point(0, 0).buffer(.062, 48)]).buffer(.0015).buffer(-.0015)


ARMS = spokes().intersection(sg.Point(0, 0).buffer(.2395, 128))
LIP = .2286 + .0125


def wheel(part, x, z, way):
    """Local x outboard, then forward, then up, as traced on the right side; the left has the same wheel, turned about."""
    disc_ = sg.Point(0, 0).buffer(LIP, 128)
    ringp = disc_.difference(sg.Point(0, 0).buffer(LIP - .0075, 128))
    f = so.unary_union([ARMS, ringp]).buffer(.0015).buffer(-.003).buffer(.0015)
    sd = wheels.inside_by(f)
    dish = lambda r: -np.interp(r, [0, .05, .09, .15, .20, .236], [.026, .025, .021, .010, .003, .0])
    face_ = lambda q: dish(np.hypot(*q.T)) + .0022 * (1 - np.exp(-np.maximum(sd(q), -.001) / .003))
    holes = so.unary_union([sg.Point(.050 * np.cos(a), .050 * np.sin(a)).buffer(.0125, 16) for a in np.radians(np.arange(5) * 72 + 90 - 18 + 8)])
    f = f.difference(sg.Point(0, 0).buffer(.0285, 32)).difference(holes)
    def put_(finish, m):
        v, n, t = m
        # (outboard, a, b) -> the car: a runs forward (-z) on the right side
        q = lambda w: np.c_[w[:, 0] * way, w[:, 2], -w[:, 1] * way]
        H.put(part, finish, (q(v) + [x, TYRE / 2, z], q(n), t if way * 1 > 0 else t), mirror=False)
    front = wheels.relief(f, face_, wall=.034, cell=.007, step=.005)
    v, n, t = front
    fc = n[t].mean(1)[:, 0] > .75
    ws = .9 if not DARK else 0
    put_("rim" if DARK else "cutrim", (v, n, t[fc])); put_("rim", (v, n, t[~fc]))
    put_("rim", wheels.orient(wheels.barrel(LIP - .001, .1905 + .012), lambda V: -np.c_[V[:, 0] * 0, V[:, 1:]]))
    put_("rubber", wheels.orient(wheels.tyre(215, 45, 18, .1778, -.0889 - .006, OD=TYRE, pitches=46), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]]))
    put_("metal", wheels.orient(wheels.disc(.150, a=-.085), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]]))
    put_("within", wheels.orient(wheels.lathe(np.array([(.0005, -.160), (.12, -.160), (.225, -.165)]), 40), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:] * 0]))      # nobody sees through to the other side
    cap = wheels.orient(wheels.lathe(np.array([(.0005, -.022), (.022, -.0222), (.027, -.024), (.0285, -.034)]), 32), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:] * .1])
    put_("black", cap)
    for a in np.radians(np.arange(5) * 72 + 90 - 18 + 8):
        m = wheels.orient(wheels.lathe(np.array([(.0004, -.030), (.006, -.031), (.0092, -.034), (.0095, -.050)]), 10), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:] * .1])
        put_("metal", (m[0] + [0, .050 * np.cos(a), .050 * np.sin(a)], m[1], m[2]))


DARK = os.environ.get("DARKRIMS") == "1"
for e in "fr":
    X, Y, Z = HUB[e]
    lipx = X + .030                                         # the badge was marked: it lies sunk behind the rim
    wheel(f"wheel-{e}r", lipx, Z, 1); wheel(f"wheel-{e}l", -lipx, Z, -1)
m = wheels.caliper(r0=.100, r1=.160, ang=.42, a=-.052, t=.075, mid=0.0)
H.put("hub-fr", "caliper", (m[0] @ A([[1, 0, 0], [0, 0, 1], [0, 1, 0]]).T + [HUB["f"][0] - .01, TYRE / 2, HUB["f"][2]], m[1] @ A([[1, 0, 0], [0, 0, 1], [0, 1, 0]]).T, m[2][:, ::-1]))

# ------------------------------------------------------------------ wells, floor, wipers, a dark cabin
for z, r in ((-WB / 2 - .006, .372), (WB / 2 + .010, .374)):
    t = np.linspace(-.22, np.pi + .22, 40)
    G = np.stack([np.c_[np.full(40, px), .335 + rr * np.sin(t), z + rr * np.cos(t)] for rr, px in ((r + .010, .80), (r + .012, .58), (r - .02, .555), (.08, .55))])
    H.put("body", "within", face(grid(G), (.72, .33, z)))
for P, y in (([(.80, -.95), (.80, .93), (0, .93), (0, -.95)], .195), ([(.55, .92), (.55, 1.80), (.45, 1.90), (0, 1.94), (0, .92)], .30), ([(.55, -.94), (0, -.94), (0, -1.98), (.5, -1.88), (.60, -1.76)], .25)):
    v, t = shapes.fill(sg.Polygon(P), .3)
    V = np.c_[v[:, 0], np.full(len(v), y), v[:, 1]]
    if np.cross(V[t[0, 1]] - V[t[0, 0]], V[t[0, 2]] - V[t[0, 0]])[1] > 0: t = t[:, ::-1]
    H.put("body", "within", (V, np.tile(A([0, -1., 0]), (len(v), 1)), t))
def wiper(a, b, S_, lift=.010, part="body"):
    p = resample(A([a, b]), 24); p[:, 1] = S_.at(S_.on(p, n=24))[:, 1] + lift
    H.put(part, "black", tube(p, oval(.007, .006, 8), up=(0, 1, 0)), mirror=False)
wiper((.60, 1.12, -1.09), (.02, 1.17, -1.155), WS, .012); wiper((-.02, 1.17, -1.150), (-.63, 1.12, -1.08), WS, .012)
wp = M["wipC"]
wiper((0, wp[1], wp[2] - .01), (.36, 1.18, 1.93), RG, .022)
wn = nrm(A([0, .55, 1.0])); H.put("body", "black", face(turned(wp - wn * .004, wn, A([1., 0, 0]), np.cross(wn, [1., 0, 0]), [(.024, -.02), (.022, .012), (.014, .022), (.0005, .024)], 20), wp + wn * 3), mirror=False)
# seats and dash as dark shapes, so that the windows are not empty
def lump(c, half, tilt=0.0):
    q = sg.box(-half[0] + .05, -half[1] + .05, half[0] - .05, half[1] - .05).buffer(.05, 4)
    n_ = nrm(A([0, np.sin(tilt), -np.cos(tilt)])); u_ = np.cross([1., 0, 0], n_)
    H.put("body", "within", shapes.plate(q, lambda p, h: A(c) + p[:, :1] * [-1., 0, 0] + p[:, 1:] * (u_ if u_[1] > 0 else -u_) + np.reshape(h, (-1, 1)) * n_, half[2] * 2, .02, 2), mirror=True)
for z in (.36, 1.16):
    lump((.37, .93, z), (.24, .27, .05), .22); lump((.37, 1.27, z + .09), (.13, .09, .04), .1)
H.put("body", "within", face(skin([np.c_[np.linspace(0, .70, 12), np.full(12, y), np.full(12, z)] for y, z in ((1.10, -1.02), (1.115, -.80), (1.06, -.66), (.90, -.62))], [2, 2, 2]), (0, 3, 1)))
map_()
def plate_at(way, y, half, sunk):
    """How far out a flat plate must lie to touch nothing: the outermost place of the surface behind it."""
    q = B.on([[x, v, way * 2.1] for x in np.linspace(0, half, 6) for v in np.linspace(y - .086, y + .086, 7)], n=42)
    return float(way * ((B.at(q, -sunk(q))[:, 2] * way).max() + .005))


INFO = dict(front=plate_at(-1, .545, .20, lambda q: np.zeros(len(q))), bay=plate_at(1, .575, .20, deep), hub={k: [float(x) for x in v] for k, v in HUB.items()}, tyre=TYRE)
json.dump(INFO, open(WORK / "body.json", "w"))
pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
pickle.dump(dict(FAR), open(WORK / "far.pkl", "wb"))
print(sum(len(m[2]) for q in H.values() for m in q), "triangles before thinning")
