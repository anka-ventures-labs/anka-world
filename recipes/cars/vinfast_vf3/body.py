"""The outside: panels cut from the large sheets, glass, lamps, dark cladding, wheels. Writes WORK/body.pkl and WORK/body.json."""
from kit import *
import pickle
import shapely, shapely.ops as so
from shapely import affinity
from vehicles import wheels
from vehicles.shapes import both, even, face, grid, join, lerp, nrm, oval, plate, skin
from sheets import BL as bl, STRIP, WS_TOP, band, bonnet, front_bumper, house, rear_bumper, roof
H = Heap(); L = LINES; T = measured("traces")
B = band(); HD, HS, RF, FB, RB = bonnet(B), house(), roof(), front_bumper(), rear_bumper()
from vehicles.crease import Creased


def panel(sk, part, finish, poly, mirror=True, dark="black", back=.020, **k):
    """A panel with dark walls in its shut lines, and black board behind them so that no daylight comes through."""
    w = []
    for p in getattr(poly, "geoms", [poly]):
        if p.area < 3e-5: continue
        H.put(part, finish, sk.cut(p, walls=w, **k), mirror=mirror)
        if back: H.put(part, "within", sk.cut(p.buffer(.004), gap=0, inset=back, cell=.05, step=.03, radius=.001, depth=.002), mirror=mirror)
    for m in w: H.put(part, dark, m, mirror=mirror)
def crop_line(n, keep): p = L[n]; return p[keep(p)]
X, Y, Z = (lambda p: p[:, 0]), (lambda p: p[:, 1]), (lambda p: p[:, 2])
half = lambda n: crop_line(n, lambda p: X(p) > -.03)
def poly(sk, *lines, r=0.):
    """A closed outline through lines, one after another."""
    return tidy(sg.Polygon(np.vstack(lines)), r)

# ---------------------------------------------------------------- the painted band
AS, RS = A([(.752, .789, -1.352)]), A([(.732, .814, 1.374)])  # where the joints in the front and the rear arch meet the paint
on = lambda *p, ext=0.: B.on(np.vstack([fair(q) if isinstance(q, list) else q for q in p]), ext=ext)
# The crease from over the rear arch down and forwards over the door, where two photographs lay it within 1 cm of each other: crisp behind the handle, gone before the door's
# middle, a steep drop below it and a long flat above. How high it stands is by eye. The bright line along the shoulder is no fold: it lies elsewhere in each photograph.
door_fold = on(A([(.777, .893, .95), (.778, .890, .80), (.778, .880, .71), (.778, .865, .643), (.776, .826, .525), (.774, .772, .408), (.773, .713, .275), (.771, .647, .128), (.767, .590, .02), (.763, .545, -.10), (.760, .520, -.20)]))
nose_line = on([(0, .640, -1.57), (.2, .640, -1.57), (.42, .640, -1.555), (.52, .642, -1.54), (.60, .655, -1.515), (.67, .69, -1.485)])
B.S = Creased(B.S, [dict(line=door_fold, high=np.interp(np.linspace(0, 1, 200), [0, .13, .25, .5, .72, 1], [0, .004, .014, .013, .006, 0]), wide=(.075, .22), sharp=.003), dict(line=nose_line, high=np.interp(np.linspace(0, 1, 200), [0, .6, .85, 1], [-.0055, -.0055, -.003, 0]), wide=(.030, .034), sharp=.007)]); B.F = panels.Flat(B.S); U, V = B.size
def past(q): q = A(q, float); q[q[:, 0] < .003, 0] = -.01; q[q[:, 0] > U - .003, 0] = U + .01; return q
box = [A([(0, 0), (U, 0)]), A([(U, 0), (U, V)]), A([(U, V), (0, V)]), A([(0, V), (0, 0)])]
belt = L["belt"][L["belt"][:, 2] < .97]
top = on([(.646, .94, -1.48), (.646, .9615, -1.478)], bl[:-1], [(.722, 1.074, -.70), (.730, 1.072, -.64), (.735, 1.071, -.56), (.735, 1.074, -.42)], belt[belt[:, 2] > -.32])
k = L["pillar"]; fin = on(belt[-6:], k[6:112], A([(.623, 1.298, 1.218), (.616, 1.299, 1.262), (.618, 1.292, 1.290), (.626, 1.268, 1.311), (.632, 1.216, 1.328), (.634, 1.176, 1.343), (.627, 1.158, 1.364), (.600, 1.151, 1.392), (.565, 1.149, 1.409)]), crop_line("glass_lo", lambda p: (X(p) < .53) & (X(p) > -.02)), [(-.02, 1.1455, 1.453)])
g_top = crop_line("grille_top", lambda p: X(p) < .665); g_lo = crop_line("grille_lo", lambda p: (X(p) < .70) & (Y(p) < .90) & (X(p) > .50))
grille = poly(B, on([(-.02, .9585, -1.53)], g_top[::-1], [(.688, .950, -1.458)], [(.7025, .925, -1.46)], g_lo[:: 1], [(-.02, .7165, -1.55)]))
t_top = crop_line("tail_top", lambda p: (X(p) < .69) & (X(p) > -.03)); t_lo = crop_line("tail_lo", lambda p: (X(p) < .725) & (X(p) > -.03))
tail = poly(B, on([(-.02, 1.0225, 1.55)], t_top[::-1], [(.755, 1.016, 1.445)], [(.768, .990, 1.428)], t_lo, [(-.02, .799, 1.57)]), r=.006)
grille, tail = (sg.Polygon(past(g.exterior.coords)).buffer(0).intersection(B.box()) for g in (grille, tail))
LINESET = [*box, top, fin, A(grille.exterior.coords), A(tail.exterior.coords),
 on(AS, L["arch_f"][2:], [(.746, .30, -.56), (.74, .25, -.56)]), on([(.74, .25, .565), (.748, .31, .567)], L["arch_r"][:-3], RS), on([(.76, 1.10, -.572), (.768, 1.065, -.578)], L["door_f"], ext=.03), on(L["door_r"][::-1], [(.735, 1.125, .60)], ext=.02), on([(.767, .374, .60)], L["door_lo"], [(.754, .352, -.60)]),
 on(AS, crop_line("clad_f", lambda p: (X(p) > -.03) & (X(p) < .715)), [(-.02, .565, -1.604)], ext=.004), on(RS, L["clad_r"][(X(L["clad_r"]) < .71) & (X(L["clad_r"]) > -.03)], [(-.02, .637, 1.609)]), 
 on([(.690, .803, -1.475), (.703, .8065, -1.472), (.735, .795, -1.40), (.7555, .789, -1.352), (.765, .784, -1.33)]),
 on([(.780, .893, 1.438), (.775, .886, 1.443), (.772, .85, 1.415), (.772, .814, 1.374), (.779, .799, 1.352)]),
 on(A([(.545, 1.157, 1.403), (.553, 1.143, 1.410), (.566, 1.10, 1.455), (.573, 1.065, 1.487), (.572, 1.028, 1.504), (.570, 1.0, 1.51)])), on([(.552, .83, 1.55)], crop_line("gate_lo", lambda p: Y(p) > .675), [(.530, .6705, 1.53)]), on([(.530, .6705, 1.53), (.40, .667, 1.535), (.2, .663, 1.55), (0, .662, 1.55), (-.02, .662, 1.55)])]
def through(q, u, v):
    """A line that ends on the sheet's edge runs on over it, so that it surely cuts."""
    q = A(q, float)
    for i in (0, -1):
        for k, m in ((0, u), (1, v)):
            if q[i, k] < .002: q[i, k] = -.01
            if q[i, k] > m - .002: q[i, k] = m + .01
    return q
LINESET[6], LINESET[7] = past(LINESET[6]), past(LINESET[7])  # grille and tail: closed loops that reach over the middle
LINESET = LINESET[:4] + [through(q, U, V) for q in LINESET[4:]]
FACES = panels.faces(LINESET)
if "flat" in sys.argv:  # a drawing of the cuts, to find a line that does not close
    import cv2
    im = np.full((900, 3000, 3), 255, np.uint8); rng = np.random.default_rng(3); px = lambda q: np.int32(A(q) * 680 + 30) * [1, -1] + [0, 880]
    for f in FACES: cv2.fillPoly(im, [px(f.exterior.coords)], rng.integers(120, 250, 3).tolist())
    for q in LINESET: cv2.polylines(im, [px(q)], False, (0, 0, 0), 1)
    cv2.imwrite(str(WORK / "flat.png"), im)
def pick(*pts): return panels.face(FACES, *[B.on([p, tuple(A(p) + [0, 1e-4, 0])], n=2)[0] for p in pts])
PAINT = dict(gap=.0038, cell=.014)
wing, nose = pick((.79, .92, -1.0)), pick((.3, .62, -1.57))
door, quarter = pick((.80, .7, 0.)), pick((.81, .98, 1.0))
gate_up, gate_dn, lip = pick((.3, 1.08, 1.51)), pick((.3, .73, 1.565)), pick((.65, .72, 1.52))
panel(B, "body", "paint", wing, **PAINT); panel(B, "body", "paint", nose, gap=.0038, cell=.005, step=.005); dc = B.on([(.80, .944, .468), (.80, .9441, .468)], n=2)[0]; dish = affinity.scale(sg.Point(dc).buffer(1., 24), .056, .046)
bowl = lambda q: .016 * np.clip(1 - ((q[:, 0] - dc[0]) / .056) ** 2 - ((q[:, 1] - dc[1]) / .046) ** 2, 0, 1) ** .8
panel(B, "door-fr", "paint", door.difference(dish), gap=.0038, cell=.008); H.put("door-fr", "paint", B.cut(dish, gap=0, inset=bowl, radius=.0005, depth=.001, cell=.006, step=.006))
flap = [(.800, 1.058, .948), (.800, 1.058, 1.128), (.808, .884, 1.128), (.808, .884, .948)]  # charging flap, on the right alone
fp = tidy(sg.Polygon(B.on(flap, n=4)).buffer(0), .016)
panel(B, "body", "paint", quarter, mirror="left", gap=.0038, cell=.009); panel(B, "body", "paint", quarter.difference(fp), mirror=False, gap=.0038, cell=.009); panel(B, "body", "paint", fp, mirror=False, **PAINT)
for q in (gate_up, gate_dn, lip): panel(B, "body", "paint", q, gap=.0038, cell=.009)
# the bonnet runs from its own line to the middle
panel(HD, "body", "paint", HD.box(), **PAINT)

# ---------------------------------------------------------------- front face
gi = B.shrunk(grille, .004)
def head(p):
    """Places in the enlarged piece n1 of the head-on photograph, on the band."""
    q = A(p, float) / 2.8 + [410, 110]; return B.lay("front", q, flip=True)
def tailward(cut, p, view="rear"):
    x, y, s = dict(r1=(80, 120, 1.65), r2=(80, 560, 1.65), g2=(610, 120, 2.5))[cut]; return B.lay(view, A(p, float) / s + [x, y], flip=view == "studr")
def raised(sk, part, finish, p, high, r=.002, depth=.012, r2=0., **k):
    q = tidy(sg.Polygon(p), r2) if not hasattr(p, "area") else p
    H.put(part, finish, sk.cut(q, gap=0, inset=-high, radius=r, depth=depth, cell=.010, step=.004, **k))
lamp_up = tidy(sg.Polygon(head([(1090, 630), (1108, 606), (1124, 599), (1319, 592), (1327, 600), (1328, 629)])), .001)
lamp_lo = tidy(sg.Polygon(head([(1083, 657), (1200, 654), (1324, 650), (1326, 690), (1308, 716), (1270, 738), (1190, 742), (1112, 742), (1102, 730)])), .002)
def bowl(p, deep, rim=.012, more=None):
    """How far in a lamp's reflector lies: slanting from its outline down to a floor, with whatever pattern the floor has."""
    b = p.boundary; shapely.prepare(p)
    def f(q):
        d = shapely.distance(shapely.points(q), b) * np.where(shapely.contains_xy(p, q[:, 0], q[:, 1]), 1, -1); t = np.clip(d / rim, 0, 1); return deep * t * t * (3 - 2 * t) + (0 if more is None else more(q) * t)
    return f
saw = lambda x, step: np.abs((x / step) % 1 * 2 - 1)  # 0 to 1 and back
def lamp(p, f, finish="silver", cell=.005): H.put("body", finish, B.cut(p, gap=0, inset=f, radius=.0006, depth=.002, cell=cell, step=.004))
def cover(p, high=.0015): H.put("body", "lens", B.cut(p.buffer(.0015), gap=0, inset=-high, radius=.0015, depth=.004, cell=.03, step=.008))
prism = lambda q: .0035 * saw(q[:, 0], .009) + .0015 * saw(q[:, 1], .012)
low_, high_ = bowl(lamp_lo, .032, .016), bowl(lamp_up, .013, .008, prism); lamp(lamp_lo, low_); lamp(lamp_up, high_, cell=.003); cover(lamp_lo); cover(lamp_up)
patch = lambda *p: tidy(sg.Polygon(head(p)), .001)
for p_, fin_ in ((patch((1202, 602), (1262, 599), (1262, 627), (1206, 628)), "turn-fr"), (patch((1126, 606), (1196, 603), (1200, 625), (1110, 627)), "drl"), (patch((1268, 600), (1316, 598), (1320, 624), (1268, 625)), "drl")): lamp(p_, lambda q: high_(q) - .0045, fin_, .003)
raised(B, "body", "silver", patch((1263, 598), (1267, 598), (1267, 627), (1263, 627)), -.003, .0008, .012)
c = head([(1240, 684)])[0]; pod = sg.Point(c).buffer(.031, 32).intersection(sg.box(c[0] - 1, c[1] - .0225, c[0] + 1, c[1] + .0225)).buffer(-.004).buffer(.004)  # the projector: a barrel cut off above and below
raised(B, "body", "silver", pod.buffer(.006).difference(pod), -.006, .002, .026)
dome = lambda top, r: lambda q: top + .010 * np.clip((q - c) ** 2 @ A([1, 1]) / r ** 2, 0, 1.2)
lamp(pod.buffer(.0005), dome(.0075, .031), "black"); lamp(sg.Point(c).buffer(.0195, 24), dome(.0066, .031), "beam")
for y_ in (676, 694, 712): raised(B, "body", "silver", patch((1106, y_), (1196, y_ - 2), (1196, y_ + 4), (1108, y_ + 6)), -.019, .0015, .012)
panel(B, "body", "face", gi.difference(lamp_lo).difference(lamp_up), gap=.002, radius=.006, inset=.002, depth=.02, back=.045)
bar = tidy(sg.Polygon(head([(1327, 629), (1326, 645), (1200, 650), (1000, 656), (884, 658), (862, 664), (846, 680), (818, 717), (793, 717), (836, 652), (848, 643), (866, 640), (1000, 638), (1200, 632)])), .0012)
raised(B, "body", "chrome", bar, .015, .005, .016)
vee = sg.Polygon(head([(749, 727), (770, 688), (793, 639), (787, 640), (762, 684), (749, 703)])); vee = tidy(vee.union(sg.box(-.01, vee.bounds[1], .0, vee.bounds[1] + .001)), 0)
H.put("body", "chrome", B.cut(vee, gap=0, inset=-.016, radius=.003, depth=.016, cell=.006, step=.004))
# the mesh: small raised Vs in staggered rows
net = gi.union(affinity.scale(gi, -1, 1, origin=(0, 0))).buffer(1e-5).buffer(-.012).difference(so.unary_union([lamp_up, lamp_lo]).buffer(.010)).difference(bar.buffer(.005)).difference(vee.buffer(.005)); shapely.prepare(net)
x0, y0, x1, y1 = net.bounds; pts = [(x + (j % 2) * .0115, y) for j, y in enumerate(np.arange(y0, y1, .0135)) for x in np.arange(0, x1, .023)]
pts = A([p for p in pts if net.contains(sg.Point(p).buffer(.007))]); a = .0072
tri = lambda s: pts + A(s)
c0, c1, c2, c3 = B.at(tri((-a, .0055)), -.0022), B.at(tri((0, .0015)), -.0040), B.at(tri((a, .0055)), -.0022), B.at(tri((0, -.0062)), -.0008); n = len(pts); i = np.arange(n)
v = np.stack([c0, c1, c3, c1, c2, c3], 1).reshape(-1, 3); f = i[:, None, None] * 6 + A([[0, 2, 1], [3, 5, 4]])[None]; f = f.reshape(-1, 3); nn = np.repeat(nrm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])), 3, 0)
v = v[f].reshape(-1, 3); f = np.arange(len(v)).reshape(-1, 3); s_ = (nn * np.repeat(B.normal(pts), 6, 0)).sum() ; H.put("body", "grille", (v, nn if s_ > 0 else -nn, f if s_ > 0 else f[:, ::-1]))

# ---------------------------------------------------------------- tail face
ti = B.shrunk(tail, .0025)
up_ = tidy(sg.Polygon(tailward("r1", [(787, 836), (900, 842), (1028, 849), (1028, 898), (900, 895), (786, 892)])), .001)
dn_ = tidy(sg.Polygon(tailward("r2", [(790, 214), (900, 217), (1026, 217), (1020, 264), (1002, 292), (968, 330), (930, 352), (850, 361), (792, 361)])), .003)
panel(B, "body", "face", ti.difference(up_).difference(dn_), gap=.001, radius=.005, inset=-.001, depth=.02, back=.03)
bx = dn_.bounds; third = (bx[2] - bx[0]) / 3; x3 = lambda k: bx[0] + k * third
red = bowl(dn_, .012, .006, lambda q: .008 * saw(q[:, 0] - bx[0], third) + .0012 * saw(q[:, 1], .009)); lamp(dn_, red, "tail", .004)   # three upright troughs, the brake lamp in the middle one
lamp(dn_.intersection(sg.box(x3(1.08), bx[1], x3(1.92), bx[3])).buffer(-.006), lambda q: red(q) - .0045, "brake", .004)
ux = up_.bounds; w_ = ux[2] - ux[0]; clear_ = bowl(up_, .012, .006, prism); lamp(up_, clear_, cell=.003)
for a_, b_, fin_ in ((.03, .42, "turn-rr"), (.50, .97, "reverse")): lamp(up_.intersection(sg.box(ux[0] + a_ * w_, ux[1], ux[0] + b_ * w_, ux[3])).buffer(-.004), lambda q: clear_(q) - .0045, fin_, .003)
cover(up_, .004); cover(dn_, .004)
tbar = tidy(sg.Polygon(np.vstack([tailward("r1", [(1018, 908), (1016, 936), (900, 929), (770, 918), (600, 908), (500, 902), (474, 903), (458, 916), (434, 958), (402, 958), (430, 884), (440, 871), (456, 867), (600, 879), (780, 895), (900, 902)])])), .0012)
raised(B, "body", "chrome", tbar, .016, .005, .016)
vb = A([B.on([p, A(p) + [0, 1e-4, 0]], n=2)[0] for p in [(0, .869, 1.57), (.0, .892, 1.57), (.016, .922, 1.57), (.035, .973, 1.565), (.045, .972, 1.565), (.028, .915, 1.57)]])
vb = tidy(sg.Polygon(vb).union(sg.box(U - .0005, min(vb[:, 1]), U + .01, min(vb[:, 1]) + .001)), 0); H.put("body", "chrome", B.cut(vb, gap=0, inset=-.017, radius=.003, depth=.016, cell=.006, step=.004))
raised(B, "body", "within", tidy(sg.Polygon([B.on([p, A(p) + [0, 1e-4, 0]], n=2)[0] for p in [(-.01, .802, 1.57), (.046, .802, 1.57), (.036, .840, 1.57), (-.01, .840, 1.57)]])).intersection(B.box()), .0015, .001, .002)
def stroke(pts, w): return sg.LineString(pts).buffer(w, cap_style=2, join_style=2)
o = tailward("r2", [(664, 322)])[0]; s = .026  # the car's name, right of the badge
for g in (stroke([(0, 1), (.38, 0), (.62, 0), (1.0, 1)], .08), stroke([(1.35, 0), (1.45, 1), (2.15, 1)], .08).union(stroke([(1.4, .52), (2.0, .52)], .08)), stroke([(2.5, 1), (3.25, 1), (2.85, .55), (3.2, .5), (3.1, 0), (2.4, 0)], .08)):
    q = affinity.translate(affinity.scale(g, -s, s, origin=(0, 0)), o[0], o[1]); H.put("body", "chrome", B.cut(q, gap=0, inset=-.004, radius=.0008, depth=.004, cell=.02, step=.01), mirror=False)

# ---------------------------------------------------------------- cladding: wheel arches, sills, bumpers
def by_angle(p, z0, n, a0, a1, r=None):
    """An arch line at even angles round its wheel: 0 points to the rear, 90 up."""
    a = np.degrees(np.arctan2(p[:, 1] - .325, p[:, 2] - z0)); a = np.where(a < -90, a + 360, a); o = np.argsort(a); q = np.linspace(a0, a1, n); return np.stack([np.interp(q, a[o], p[o, k]) for k in range(3)], 1)
OUT = lambda p: B.at(B.on(p, n=len(p)), -.003)
def arch(z0, outer, fold, open_, front):
    """Skins over the paint's edge, the fold and the opening, then a lip inwards."""
    n = 90; o_ = resample(outer, n); f_, i_ = resample(fold, n), resample(open_, n); o_ = OUT(o_)
    under = o_ - B.normal(B.on(o_, n=n)) * .014
    e = nrm(np.gradient(i_, axis=0)); inn = i_ * [1, 1, 1] + [-.012, 0, 0]; inn[:, 1:] += nrm(A([.325, z0]) - i_[:, 1:]) * -.004; back = inn + [-.06, 0, 0]
    tun = np.c_[np.full(n, .55), lerp(back[:, 1:], A([[.325, z0]]), .02)]; H.put("body", "within", face(skin([back + [.004, 0, 0], tun], [3]), (.7, .33, z0)))
    H.put("body", "trim", face(skin([under, o_ + [.0, 0, 0]], [1]), (5, 1.2, z0)), face(skin([o_, lerp(o_, f_, .12) + nrm(f_ - o_)[:, [0, 1, 2]] * 0 + [.006, 0, 0], lerp(o_, f_, .55) + [.005, 0, 0], lerp(o_, f_, .93) + [.0015, 0, 0]], [2, 3, 3]), (6, 1.6, z0)),
          face(skin([lerp(o_, f_, .93) + [.0015, 0, 0], f_, lerp(f_, i_, .12)], [2, 2]), (6, 1.2, z0)), face(skin([lerp(f_, i_, .12), i_, inn, back], [3, 2, 2]), (6, .5, z0)))
def rail(P, xs, last): P = A(P, float); P[:, 0] = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(xs)), xs); return np.vstack([P[:-1], [last]])
def rail_(P, xs): P = A(P, float); P[:, 0] = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(xs)), xs); return P
lf = lambda n: L[n]
of = np.vstack([[(.728, .245, -.565), (.732, .30, -.565)], lf("arch_f")[::-1][2:-3], AS])
ff = np.vstack([[(0, .245, -.600), (0, .33, -.603), (0, .45, -.613)], by_angle(lf("fold_f"), -1.0375, 60, 38, 119)]); f2 = np.vstack([[(0, .24, -.655), (0, .32, -.658)], by_angle(np.vstack([lf("open_f")[:-4]]), -1.0375, 60, 10, 119)])
arch(-1.0375, of, rail(ff, [.800, .812, .825, .834, .838, .839, .838, .834, .820], (.818, .737, -1.302)), rail(f2, [.802, .814, .826, .835, .8395, .8395, .8395, .837, .828], (.827, .713, -1.279)), True)
orr = np.vstack([[(.712, .245, .565), (.718, .30, .566)], lf("arch_r")[2:-3], RS])
fr = np.vstack([[(0, .245, .600), (0, .33, .602), (0, .45, .612), (0, .60, .652)], by_angle(np.vstack([lf("fold_r")[20:], [(.83, .705, 1.365)]]), 1.0375, 60, 121, 53)[:: 1]]); f3 = np.vstack([[(0, .24, .655), (0, .32, .657)], by_angle(lf("open_r"), 1.0375, 60, 166, 53)])
arch(1.0375, orr, rail(fr, [.782, .795, .808, .817, .821, .822, .8215, .815, .800], (.786, .744, 1.314)), rail(f3, [.785, .797, .809, .818, .8225, .8225, .822, .815, .803], (.799, .713, 1.288)), False)
# sill: two facets between the arches
z = np.linspace(-.600, .604, 40); y_ = lambda n, z_: np.interp(z_, L[n][np.argsort(L[n][:, 2]), 2], L[n][np.argsort(L[n][:, 2]), 1])
sl = [np.c_[np.interp(z, [-.6, .6], [.725, .722]), y_("door_lo", z) + .012, z], np.c_[np.full(40, .738), y_("door_lo", z) - .001, z], np.c_[np.full(40, .743), y_("door_lo", z) - .006, z], np.c_[np.full(40, .776), y_("sill_mid", z) + .006, z], np.c_[np.full(40, .779), y_("sill_mid", z) - .001, z], np.c_[np.full(40, .777), y_("sill_mid", z) - .008, z], np.c_[np.full(40, .762), y_("sill_low", z) + .004, z], np.c_[np.full(40, .754), y_("sill_low", z) - .001, z], np.c_[np.full(40, .62), y_("sill_low", z) + .004, z]]
for a_, b_, s_ in ((0, 3, 2), (2, 4, 2), (3, 6, 2), (5, 9, 1)): H.put("body", "trim", face(skin(sl[a_:b_], s_), (6, .8 if a_ < 5 else -1, 0)))
# bumpers: cut along the paint's edge, the arch's joint and the wheel opening; panels sunk where the photographs show them
def cutter(S, edge, joint, opening, low):
    u, v_ = S.size
    lines = [*[through(S.on(q, ext=.02), u, v_) for q in (edge, joint, opening)], *[A(q) for q in ([(0, 0), (u, 0)], [(u, 0), (u, v_)], [(u, v_), (0, v_)], [(0, v_), (0, 0)])]]
    return panels.face(panels.faces(lines), S.on([(.3, low, 9 * np.sign(edge[0][2])), (.3, low + 1e-4, 9 * np.sign(edge[0][2]))], n=2)[0])
fe = np.vstack([[(-.01, .565, -1.604)], crop_line("clad_f", lambda p: (X(p) > 0) & (X(p) < .715))[::-1], AS, L["arch_f"][3:6]]); fj = A([(.745, .800, -1.362), (.757, .790, -1.352), (.818, .737, -1.302), (.827, .713, -1.279), (.835, .70, -1.268)])
fo = np.vstack([[(.83, .72, -1.262)], L["open_f2"][4:-1], [(.815, .23, -1.432)]])
re_ = np.vstack([[(-.01, .637, 1.609)], L["clad_r"][(X(L["clad_r"]) < .71) & (X(L["clad_r"]) > 0)][::-1], RS, L["arch_r"][-6:-3][::-1]]); rj = A([(.722, .826, 1.384), (.732, .814, 1.374), (.786, .744, 1.314), (.799, .713, 1.288), (.801, .70, 1.277)])
ro = np.vstack([[(.80, .72, 1.265)], L["open_r"][(L["open_r"][:, 2] > 1.27)], [(.795, .40, 1.408), (.785, .25, 1.405)]])
def pts(S, P): return A([S.on([p, A(p) + [0, 1e-4, 0]], n=2)[0] for p in P])
fc = cutter(FB, fe, fj, fo, .4); rc = cutter(RB, re_, rj, ro, .4)
mouth = tidy(sg.Polygon(pts(FB, [(-.01, .342, -1.6), (.36, .342, -1.6), (.385, .332, -1.6), (.408, .300, -1.6), (.395, .294, -1.6), (-.01, .292, -1.6)])).intersection(FB.box()), 0)
rec = sg.Polygon(pts(FB, [(-.01, .523, -1.6), (.5, .523, -1.58), (.700, .530, -1.525), (.722, .520, -1.515), (.716, .41, -1.515), (.66, .385, -1.54), (.50, .355, -1.59), (-.01, .355, -1.6)])).intersection(FB.box())
rec = tidy(rec, .004) if False else rec
H.put("body", "trim", FB.cut(fc.difference(mouth).difference(rec), gap=.002, cell=.016, step=.008, radius=.003, depth=.02)); H.put("body", "trim", FB.cut(rec.buffer(.003).difference(mouth).intersection(FB.box()), gap=0, cell=.02, step=.01, inset=.009, radius=.001, depth=.003))
raised(FB, "body", "within", mouth.buffer(.004), -.035, .001, .002)
for y0_ in (.306, .322): raised(FB, "body", "trim", sg.Polygon(pts(FB, [(-.01, y0_, -1.6), (.385, y0_, -1.6), (.385, y0_ + .006, -1.6), (-.01, y0_ + .006, -1.6)])).intersection(FB.box()), -.014, .001, .012)
for x_ in (.06, .16, .26, .355): raised(FB, "body", "trim", sg.Polygon(pts(FB, [(x_, .292, -1.6), (x_ + .007, .292, -1.6), (x_ + .007, .342, -1.6), (x_, .342, -1.6)])), -.016, .001, .012)
rrec = sg.Polygon(pts(RB, [(.31, .598, 1.6), (.60, .598, 1.57), (.742, .605, 1.51), (.735, .455, 1.52), (.62, .405, 1.57), (.33, .405, 1.6)])); mid_ = sg.Polygon(pts(RB, [(-.01, .600, 1.6), (.205, .600, 1.6), (.255, .590, 1.6), (.235, .392, 1.6), (.20, .385, 1.6), (-.01, .385, 1.6)])).intersection(RB.box())
for S_, c_, j_ in ((FB, fc, fj), (RB, rc, rj)): H.put("body", "trim", S_.cut(sg.LineString(S_.on(j_)).buffer(.018).intersection(c_.buffer(.014)).intersection(S_.box()), gap=0, inset=.005, cell=.03, step=.02, radius=.001, depth=.002))  # behind their joints
def ribs(S, corners, n, high):
    a_, b_, c_, d_ = pts(S, corners)
    for t in (np.arange(n) + .5) / n:
        p, q = lerp(a_, d_, t), lerp(b_, c_, t); raised(S, "body", "trim", sg.LineString([p, q]).buffer(.0022, cap_style=2), high, .0015, .008)
ribs(FB, [(.668, .518, -1.54), (.713, .518, -1.52), (.708, .415, -1.52), (.664, .415, -1.54)], 13, -.005)
H.put("body", "trim", RB.cut(rc.difference(rrec).difference(mid_), gap=.002, cell=.016, step=.008, radius=.003, depth=.03)); H.put("body", "trim", RB.cut(rrec.buffer(.003), gap=0, cell=.02, step=.01, inset=.009, radius=.001, depth=.003), RB.cut(mid_.buffer(.003).intersection(RB.box()), gap=0, cell=.02, step=.01, inset=.024, radius=.001, depth=.003))
ribs(RB, [(.690, .592, 1.54), (.735, .592, 1.51), (.728, .47, 1.52), (.684, .47, 1.54)], 15, -.004)

# ---------------------------------------------------------------- glasshouse
def side_view(p, view="side", cut=(160, 290, 1.75)): return HS.lay(view, A(p, float) / cut[2] + cut[:2], flip=view != "mint" and view != "rear")
s1 = lambda *p: side_view(p); s2 = lambda *p: side_view(p, cut=(940, 290, 1.75))
UH, VH = HS.size
finp = np.vstack([L["pillar"][2:112], A([(.623, 1.298, 1.218), (.616, 1.299, 1.262), (.618, 1.292, 1.290), (.626, 1.268, 1.311), (.632, 1.216, 1.328), (.634, 1.176, 1.343)])]); finH = tidy(sg.Polygon(np.vstack([HS.on(finp), HS.on([(.70, 1.10, 1.36), (.74, 1.06, 1.2), (.74, 1.06, 1.0)], n=6)]))).buffer(-.006)
hon = lambda *p: A([HS.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
# windscreen: to 3 cm from the pillars' trim. Its black rim is the same dark glass
ahead = lambda *p: HS.beam(A([(x, y, -9) for x, y in p]), np.tile([0., 0, 1], (len(p), 1)))
wsp = ahead((1e-4, 1.09), (.30, 1.089), (.52, 1.087), (.592, 1.090), (.617, 1.115), (.570, 1.40), (.545, 1.476), (.505, 1.492), (.28, 1.500), (1e-4, 1.503)); wsp = sg.Polygon(np.vstack([[(-.05, wsp[0, 1])], wsp, [(-.05, wsp[-1, 1])]]))
panel(HS, "body", "windscreen", tidy(wsp, .012).intersection(HS.box()), gap=0, radius=.001, depth=.002, cell=.03, step=.012, inset=.0005, back=0)
glass_f = tidy(sg.Polygon(np.vstack([s1((903, 478), (1141, 139), (1487, 139)), s2((180, 141), (492, 144), (484, 470), (200, 472))])), .008)
panel(HS, "door-fr", "tint", glass_f, gap=0, radius=.001, depth=.003, cell=.04, step=.015, inset=.0015, back=0)
glass_q = tidy(sg.Polygon(s2((632, 168), (700, 160), (775, 162), (860, 200), (905, 238), (900, 330), (865, 420), (845, 440), (640, 440), (628, 420))), .012)
panel(HS, "body", "tint", glass_q, gap=0, radius=.001, depth=.003, cell=.04, step=.015, inset=.0025, back=0)
rs_ = tidy(sg.Polygon(np.vstack([hon((.0, 1.158, 1.452), (.40, 1.16, 1.436), (.49, 1.165, 1.427), (.505, 1.19, 1.42), (.458, 1.452, 1.347), (.44, 1.465, 1.345), (.30, 1.472, 1.37), (0, 1.478, 1.388))])).union(sg.box(UH - .02, hon((0, 1.158, 1.452))[0][1], UH + .05, hon((0, 1.478, 1.388))[0][1])), .008)
panel(HS, "body", "tint", rs_.intersection(HS.box()), gap=0, radius=.001, depth=.003, cell=.04, step=.015, inset=.0015, back=0)
# the black rim and pillars, open behind every pane, so that whoever drives is seen
PANES = so.unary_union([HS.shrunk(p, .008) for p in (tidy(wsp, .012).intersection(HS.box()), glass_f, glass_q, rs_.intersection(HS.box()))])
rim_ = HS.box().difference(finH).difference(PANES)
panel(HS, "body", "gloss", rim_, gap=0, radius=.001, depth=.003, cell=.03, step=.02, inset=.004, back=0)
def strip_(sk, part, fin, line, wide, high, **k): raised(sk, part, fin, sg.LineString(line).buffer(wide / 2, cap_style=2, join_style=2), high, .0015, .006, **k)
strip_(HS, "door-fr", "trim", np.vstack([s1((872, 482), (1118, 131), (1487, 131)), s2((180, 133), (560, 137))]), .012, .003)           # door frame
strip_(HS, "body", "within", np.vstack([s1((848, 482), (1100, 126))]), .006, .0012)                                            # gap before it
strip_(HS, "body", "gloss", s1((822, 484), (1080, 125)), .018, .004)   # raised trim of the pillar
strip_(HS, "body", "within", s2((570, 126), (562, 486)), .006, .0012); strip_(HS, "door-fr", "trim", s2((495, 140), (486, 474)), .010, .002)   # behind the door
strip_(HS, "door-fr", "trim", np.vstack([s1((1110, 483), (1487, 484)), s2((180, 482), (556, 477))]), .016, .003); strip_(HS, "body", "trim", s2((572, 477), (700, 475), (830, 472)), .016, .003)   # below the glass
raised(HS, "body", "trim", tidy(sg.Polygon(s2((720, 474), (755, 457), (905, 455), (898, 466), (860, 476)))), .004, .002, .006)
strip_(HS, "body", "within", s2((1118, 224), (1130, 314)), .005, .0008)
raised(HS, "body", "gloss", tidy(sg.Polygon(hon((.632, 1.42, 1.262), (.655, 1.31, 1.29), (.672, 1.19, 1.345), (.655, 1.155, 1.383), (.62, 1.155, 1.402), (.600, 1.30, 1.36), (.585, 1.46, 1.31))), .012), .005, .003, .008)

# ---------------------------------------------------------------- roof: the outer rail, the middle and the tail piece, with the black strip between
UR, VR = RF.size; ron = lambda p, **k: RF.on(p, **k)
low = ron(np.vstack([[(.60, 1.508, -.40)], L["roof_lo"][3:]]), ext=.01); st = ron(STRIP, ext=.02)
sp = A([(-.02, 1.585, 1.245), (.2, 1.580, 1.243), (.38, 1.575, 1.237), tuple(STRIP[-1])]); tailcut = ron(sp, ext=.012); drop = through(panels.smooth(ron(np.vstack([STRIP[-1:], fair([(.474, 1.528, 1.30), (.50, 1.517, 1.36), (.525, 1.49, 1.385)])])), .05), UR, VR); drop = np.vstack([drop[drop[:, 0] < UR - .03], [(UR + .01, .06)]])
wsl = ron(np.vstack([[(-.02, 1.521, -.479)], WS_TOP + [0, .003, 0], [(.575, 1.509, -.378), (.61, 1.503, -.335), (.635, 1.495, -.285)]]), ext=.02)
rl = [A([(0, 0), (UR, 0)]), A([(UR, 0), (UR, VR)]), A([(UR, VR), (0, VR)]), A([(0, VR), (0, 0)])]
wsl = panels.smooth(wsl[::4], .05); k_ = int(np.argmin(np.abs(RF.at(wsl)[:, 0] - .556))); st = panels.smooth(np.vstack([wsl[k_:k_ + 1] + [-.02, 0], wsl[k_:k_ + 1], st[8:]]), .03)  # the strip runs on to the windscreen's edge
RFACES = panels.faces([*rl, *[through(q, UR, VR) for q in (st, tailcut, drop, wsl)]])
if "flat" in sys.argv:
    im = np.full((900, 1700, 3), 255, np.uint8); px = lambda q: np.int32(A(q) * 680 + 30) * [1, -1] + [0, 880]
    for f in RFACES: cv2.fillPoly(im, [px(f.exterior.coords)], rng.integers(120, 250, 3).tolist())
    for q in (st, tailcut, drop, wsl): cv2.polylines(im, [px(q)], False, (0, 0, 0), 1)
    cv2.imwrite(str(WORK / "roof.png"), im)
rp = lambda *p: panels.face(RFACES, *[RF.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
for q in ((.63, 1.56, .4), (.2, 1.62, .3), (.2, 1.55, 1.33)):
    g = rp(q); g = g.buffer(-.0075, join_style=2).buffer(.0075, join_style=2)
    panel(RF, "body", "roof", g, gap=.004 if q[1] < 1.6 else .010, cell=.016, dark="black", back=0, depth=.007)
v_ = RF.on([(.2, 1.44, 1.38), (.2, 1.4401, 1.38)], n=2)

# ---------------------------------------------------------------- mirrors, handles, aerial, wipers
def box_(part, fin, c, size, r, yaw=0., taper=0., mirror=True):
    """A rounded block: size across, up, deep; r the rounding of its outline."""
    w, h_, d = size; P = sg.box(-w / 2 + r, -h_ / 2 + r, w / 2 - r, h_ / 2 - r).buffer(r, quad_segs=6); a = np.radians(yaw); R_ = A([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    def place(p, k): q = np.c_[p * (1 - taper * np.clip(-np.reshape(k, (-1, 1)) / d, 0, 1)), np.broadcast_to(np.reshape(k, -1), len(p)) + d / 2]; return q * [1, 1, -1] @ R_.T + A(c)
    m = plate(sg.polygon.orient(affinity.scale(P, -1, 1, origin=(0, 0))), lambda p, k: place(p * [-1, 1], k), d, min(r, .022), 4); H.put(part, fin, outward(m) if False else m, mirror=mirror)
from mirror import mirror_at
MIRROR = mirror_at(H)
def handle():
    p = A([(.780, .941, .335), (.802, .941, .372), (.808, .942, .47), (.804, .943, .560), (.781, .944, .600)]); q = even(p, 26); w = np.interp(np.linspace(0, 1, 26), [0, .1, .85, 1], [.008, .013, .015, .010])
    H.put("door-fr", "gloss", tube(q, np.stack([oval(.008, b, 14, 2.6) for b in w]), up=(0, 1, 0)))
handle()
fin_ = [(1.045, 1.600), (1.10, 1.626), (1.150, 1.656), (1.172, 1.661), (1.180, 1.646), (1.186, 1.590)]
z_ = np.linspace(1.045, 1.188, 18); top_ = np.interp(z_, [q[0] for q in fin_], [q[1] for q in fin_]); w_ = .024 * np.sin(np.pi * np.clip((z_ - 1.04) / .20, 0, 1)) ** .6
R_ = np.stack([np.c_[w_ * np.cos(t), 1.578 + (top_ - 1.578) * np.sin(t) ** .8, z_] for t in np.linspace(0, np.pi, 13)], 1); H.put("body", "gloss", face(grid(R_), (0, 9, 1.1)), mirror=False)
for x0_, x1_ in ((.34, -.16), (-.06, -.55)):  # wipers at rest, on the glass itself
    x_ = np.linspace(x0_, x1_, 14); s_ = np.where(x_ < 0, -1, 1); y__ = np.linspace(1.104, 1.122, 14); P = HS.at(HS.on(A([(abs(a), y, -.88 + .25 * a * a) for a, y in zip(x_, y__)]), n=14), -.009); P[:, 0] = x_; H.put("body", "trim", tube(P, oval(.005, .008, 8), up=(0, 1, 0)), mirror=False)
sc = [np.c_[np.linspace(0, .70, 30), np.full(30, y), z0_ + .16 * np.linspace(0, 1, 30) ** 2.4] for y, z0_ in ((1.098, -.80), (1.072, -.85), (1.062, -.93))]; H.put("body", "trim", face(skin(sc, 2), (0, 9, -2)))   # scuttle

# ---------------------------------------------------------------- wheels: a steel disc with 16 holes round a plain cap, 5.5 in wide
RIM = .2032 + .0125
def wheel(part, x, z):
    put = lambda f, m: H.put(part, f, (m[0] + [x, TYRE / 2, z], m[1], m[2]))
    out = lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:] * 0]
    holes = so.unary_union([sg.Point(.150 * np.cos(a), .150 * np.sin(a)).buffer(.0175, 10) for a in np.arange(16) * np.pi / 8 + .2])
    disc_ = sg.Point(0, 0).buffer(.186, 48).difference(sg.Point(0, 0).buffer(.095, 32)).difference(holes); hgt = lambda q: np.interp(np.hypot(*q.T), [.09, .104, .112, .124, .140, .165, .186], [-.004, -.004, -.010, -.026, -.031, -.032, -.044])
    put("rim", wheels.relief(disc_, hgt, cell=.011, step=.007, wall=.006, draft=.02))
    lip = [(RIM + .001, -.006), (RIM, .0), (RIM - .004, .0015), (RIM - .008, -.002), (.2000, -.012), (.1975, -.020), (.1955, -.034), (.187, -.043), (.181, -.047), (.178, -.12)]
    put("rim", wheels.orient(wheels.lathe(wheels.sharp(lip, .002), 72), lambda V: np.c_[V[:, 0] * 0 + .6, -V[:, 1:]]))
    cap = [(.0001, .011), (.060, .0105), (.082, .008), (.094, .001), (.0975, -.008), (.0985, -.02)]
    put("cap", wheels.orient(wheels.lathe(wheels.sharp(cap, .003), 48), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]]))
    v2 = sg.Polygon([(.014, -.0145), (.014, -.0105), (-.010, 0), (.014, .0105), (.014, .0145), (-.018, 0)]); put("metal", wheels.relief(v2, lambda q: q[:, 0] * 0 + .0122, cell=.01, step=.006, wall=.002))
    tw = .1397; put("rubber", wheels.orient(tyre_(175, 75, 16, tw, -.012 - tw / 2 + .004), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]]))
    put("within", wheels.orient(wheels.lathe([(.001, -.060), (.178, -.060)], 24), out))
def tyre_(section, aspect, rim, w, a0):
    """A plain tyre of few triangles: three grooves, a stepped shoulder."""
    W = section / 1000; r0 = rim * .0254 / 2; R_ = r0 + W * aspect / 100; hw = W / 2
    half_ = [(r0 + .004, w / 2 - .004), (r0 + .012, w / 2 + .005), (r0 + .022, w / 2 + .004), (r0 + .045, hw - .006), (r0 + .070, hw), (r0 + .078, hw - .0015), (r0 + .098, hw - .007), (R_ - .014, hw - .014), (R_ - .008, hw - .018), (R_ - .003, hw - .026)]
    tread = []
    for c in (.042, 0, -.042): tread += [(R_, c + .0055), (R_ - .007, c + .0045), (R_ - .007, c - .0045), (R_, c - .0055)]
    prof = half_ + tread + [(r, -x) for r, x in half_[::-1]]; v, n, f = wheels.lathe(wheels.sharp(prof, .0012), 88); return v + [a0, 0, 0], n, f
FACE = {"f": .801, "r": .793}  # how far out the hub caps are, less what they stand out
PIV = {}
for n_, z in (("f", -AXLE), ("r", AXLE)):
    x = FACE[n_]; wheel(f"wheel-{n_}r", x, z); PIV[n_] = (x - .066, TYRE / 2, z)

# ---------------------------------------------------------------- what nobody looks at: wells, floor, flaps, a dark cabin
for z in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.44, 24).intersection(sg.box(-.5, -.12, .5, .5)), lambda p, h: np.c_[.552 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + .325, p[:, 0] + z], .004, 0, 1), (9, .33, z)))
tun = np.vstack([L["open_f2"], [(.815, .235, -1.432)]]); H.put("body", "within", face(skin([tun * [0, 1, 1] + [.812, 0, 0], tun * [0, 1, 1] + [.55, 0, 0]], [3]), (.7, .33, -AXLE)))
tun = np.vstack([L["open_r"][L["open_r"][:, 2] > 1.25], [(.82, .40, 1.408), (.81, .235, 1.405)]]); H.put("body", "within", face(skin([tun * [0, 1, 1] + [.812 if tun[0, 2] < 0 else .79, 0, 0], tun * [0, 1, 1] + [.55, 0, 0]], [3]), (.7, .33, AXLE)))
Pf = [(.735, -.62), (.735, .62), (.54, .64), (.54, 1.40), (.50, 1.50), (0, 1.53), (0, -1.53), (.50, -1.51), (.54, -1.42), (.54, -.64)]
H.put("body", "within", face(plate(sg.polygon.orient(sg.Polygon(Pf)), lambda p, h: np.c_[p[:, 0], np.interp(np.abs(p[:, 1]), [.8, 1.4], [.232, .275]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))
m = grid(A([[(.62, .29, -1.44), (.79, .29, -1.44)], [(.60, .195, -1.43), (.785, .195, -1.43)]])); H.put("body", "trim", face(m, (.7, .3, -9)), face((m[0] + [0, 0, .003], m[1], m[2]), (.7, .3, 9)))
def block(c, s, r=.03, mirror=True): 
    P = sg.box(-s[0] / 2 + r, -s[1] / 2 + r, s[0] / 2 - r, s[1] / 2 - r).buffer(r, quad_segs=3)
    for way in (1, -1): H.put("body", "within", face(plate(sg.polygon.orient(P), lambda p, h: np.c_[p[:, 0] * way, p[:, 1], (np.broadcast_to(np.reshape(h, -1), len(p)) + s[2] / 2) * way] + A(c), s[2] / 2 + .001, .01, 2), A(c) + [0, 0, 9 * way]), mirror=mirror)
block((0, .90, -.60), (1.36, .36, .30), .05, False)          # dash
block((.36, .92, .98), (.50, .44, .12))                      # rear bench
json.dump(dict(pivots=PIV, mirror=MIRROR, front=float(FB.at(FB.on([(0, .468, -1.6), (0, .4681, -1.6)], n=2)[:1], .009)[0, 2]), rear=float(RB.at(RB.on([(0, .507, 1.6), (0, .5071, 1.6)], n=2)[:1], .024)[0, 2])), open(WORK / "body.json", "w")); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
print(sum(c.values()), "triangles before thinning", c)
