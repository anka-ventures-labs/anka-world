"""Second half of the outside, after body.py: arches, sills, mirrors, the maker's sign, the car's name, wipers, aerial, wheels, underside. Writes WORK/body.pkl and WORK/body.json."""
from body import *
# ---------------------------------------------------------------- arches, and the sill's lower edge that turns under
foot = lambda p, y, dx=0.: A([p[0] - dx, y, p[2]])
af, ar = B.at(ln["arch_f"][::3], .001), B.at(ln["arch_r"][::3], .001); k_ = np.linalg.norm(ln["arch_r"][::3] - end("qs", -1), axis=1).argmin(); ar[k_:] = Q.at(onto(ln["arch_r"][::3][k_:]), .001)      # behind its seam the arch is the bumper's
arch(H, np.vstack([[foot(af[0], .19)], af, [foot(af[-1], .18)]]), af, -AXLE, TYRE / 2, deep=.46); arch(H, np.vstack([[foot(ar[0], .18)], ar, [foot(ar[-1], .258)]]), ar, AXLE, TYRE / 2, deep=.46)
for q, way in ((B.at(ln["sill_lo"][::4], .001), (3, -3, 0)), (B.at(ln["low_f"][::3], .001), (0, -3, -.5)), (Q.at(onto(ln["low_r"][::3]), .001), (0, -3, .5))):
    inn = q + [-.035, -.004, 0] if way[0] == 3 else q + np.c_[-q[:, 0] * .04, q[:, 0] * 0 - .004, -np.sign(q[:, 2]) * .035]; H.put("body", "trim", face(skin([q, lerp(q, inn, .3) + [0, -.004, 0], inn, inn + [0, .03, 0]], [2, 2, 2]), way))
# ---------------------------------------------------------------- mirrors: painted shells on a black foot, placed by three photographs
def seen(*sights):
    """The place nearest to several sight lines, as on the car's right side."""
    M_, b = np.zeros((3, 3)), np.zeros(3)
    for v, p in sights:
        f = A([-1. if K[v].place[0] < 0 else 1., 1, 1]); d = K[v].sight(A([p], float))[0] * f; Q = np.eye(3) - np.outer(d, d) / (d @ d); M_ += Q; b += Q @ (K[v].place * f)
    return np.linalg.solve(M_, b)
c = seen(("s0", (1071, 340)), ("s1", (360, 336)), ("w0", (468, 528)), ("o4", (625, 517))); print("mirror", c.round(3))
MIRROR = mirror(H, "door-fr", c - [.030, .012, 0], wide=.196, high=.148, deep=.110, foot=B.at(px("a2", (262, 520)), -.004)[0], cap="paint", low="trim", square=2.5)
# ---------------------------------------------------------------- the maker's sign: an oval with a leaning H, and the car's name on the left of the tailgate
def normal(q): n = B.normal(q)[0] * [0, 1, 1]; return nrm(n)
def sign(at, n, wide, high):
    """at: its middle on the car's centre plane, n: away from the car."""
    x = nrm(np.cross([0, 1., 0], n)); y = np.cross(n, x); a, b = wide / 2, high / 2; w = lambda *p: np.c_[A(p)[:, 0] * a, A(p)[:, 1] * b]; round__ = lambda k, d: affinity.scale(sg.Point(0, 0).buffer(1, 40), k * a - d, k * b - d)
    lay = lambda up: lambda q, k: at + q[:, :1] * x + q[:, 1:] * y + (np.reshape(k, (-1, 1)) + up) * n
    thick = lambda p, *r: so.unary_union([sg.LineString([p[i], p[i + 1]]).buffer(r[i], 8) for i in range(len(p) - 1)])
    H.put("body", "chrome", plate(round__(1, 0).difference(round__(1, .0075)), lay(.004), .008, .002, 3), mirror=False)
    bars = so.unary_union([thick(w((-.27, .92), (-.36, .30), (-.48, -.25), (-.63, -.72)), .0072, .0082, .0072), thick(w((.63, .72), (.48, .25), (.36, -.30), (.27, -.92)), .0072, .0082, .0072), thick(w((-.52, -.36), (-.20, -.14), (.20, .14), (.52, .36)), .0080, .0102, .0080)]).intersection(round__(1, .004)).buffer(-.0015).buffer(.0015)
    for g in each(bars, 1e-6): H.put("body", "chrome", plate(g, lay(.003), .007, .002, 3), mirror=False)
    return lay, round__
F_ = lambda y, z: pt((.002, y, z))[0]; bf, br = F_(.7125, -1.83), F_(.945, 1.77); nf, nr = normal([bf]), normal([br])
lay, round__ = sign(B.at([bf])[0] * [0, 1, 1] + nf * .006, nf, .178, .094); H.put("body", "black", plate(round__(1, -.010), lay(-.010), .012, .002, 2), mirror=False)
lay, round__ = sign(B.at([br])[0] * [0, 1, 1] + nr * .008, nr, .174, .092); base = affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 48), .106, .073), 0, -.020)
H.put("body", "paint", plate(base, lay(-.004), .010, .004, 4), mirror=False); H.put("body", "black", plate(affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 32), .060, .016), 0, -.066), lay(-.0035), .0101, .001, 2), mirror=False)
def on_left(finish, line, r, proud, depth=.004):
    """Strokes as they stand in the photograph s1, on the car's left. The picture is laid on the right half, so its mesh is turned over once."""
    q = B.lay(K["s1"], A(line, float)); v, n, f = B.cut(sg.LineString(q).buffer(r, cap_style=2, join_style=2) if len(q) > 1 else sg.Point(q[0]).buffer(r, 12), gap=0, inset=-proud, radius=.0005, depth=depth, cell=.012, step=.004); H.put("name", finish, (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]), mirror=False)
q = B.lay(K["s1"], A([(1457.5, 400.5), (1516, 401.5), (1513.5, 411.8), (1455.5, 410.8)])); v, n, f = B.cut(sg.Polygon(q), gap=0, inset=-.002, radius=.0005, depth=.004, cell=.02, step=.008); H.put("name", "black", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]), mirror=False)
GR = dict(G=[(1, .85), (.75, 1), (.25, 1), (0, .75), (0, .25), (.25, 0), (1, 0), (1, .48), (.6, .48)], R=[(0, 0), (0, 1), (.85, 1), (1, .8), (.85, .5), (0, .5), (.5, .5), (1, 0)], A=[(0, 0), (.42, 1), (.62, 1), (1, 0)], N=[(0, 0), (0, 1), (1, 0), (1, 1)], D=[(0, 0), (0, 1), (.7, 1), (1, .7), (1, .3), (.7, 0), (0, 0)])
for i, k in enumerate("GRAND"): on_left("chrome", [(1461.2 + i * 10.7 + 7.4 * x + 1.6 * y, 409.0 + i * .22 - 6.0 * y) for x, y in GR[k]], .0011, .0032)
on_left("chrome", [(1461.2 + 21.4 + 7.4 * .25, 409.4 - 2.2), (1461.2 + 21.4 + 7.4 * .85, 409.4 - 2.2)], .0011, .0032)
on_left("chrome", [(1523.6, 396.2)], .0042, .0050); on_left("chrome", [(1519.0, 402.8), (1523.6, 402.6), (1521.2, 417.4), (1526.0, 417.4)], .0030, .0050); on_left("chrome", [(1532.6, 404.2), (1538.6, 401.6), (1536.0, 418.0)], .0032, .0050)
t = np.linspace(0, 2 * np.pi, 41); on_left("chrome", np.c_[1550.8 + 7.0 * np.cos(t) + 1.0 * np.sin(t), 409.2 - 8.0 * np.sin(t)], .0030, .0050)
# ---------------------------------------------------------------- wipers and the dark tray under them, aerial
sf = lambda sk, p, d: sk.at(A(p), -d); on_ws = lambda *p: A([WS.at(WS.on([L["cowl"][np.abs(L["cowl"][:, 0] - abs(x)).argmin()], L["cowl"][np.abs(L["cowl"][:, 0] - abs(x)).argmin()] + [0, 1e-4, 0]], n=2)[:1] + [[up, 0]], -d)[0] * [np.sign(x) if x else 1, 1, 1] for x, up, d in p])      # up: metres above the foot of the glass
for q in (((-.10, .010, .010), (.10, .040, .018), (.34, .055, .018), (.52, .050, .012)), ((-.58, .015, .010), (-.40, .035, .016), (-.22, .035, .016), (-.12, .025, .012))): H.put("body", "trim", tube(even(on_ws(*q), 24, False), oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
w_ = L["cowl"][L["cowl"][:, 0] > .001][::5]; H.put("body", "trim", face(skin([w_ + [0, .012, .035], w_ + [0, -.010, .004], w_ + [0, -.020, -.03]], 2), (0, 9, -1)))
top_z = lambda z: float(np.interp(z, S["roof"].P[S["roof"].P[:, 0] < .006][:, 2], S["roof"].P[S["roof"].P[:, 0] < .006][:, 1])); az = float(M["ant"][2]) if "ant" in M else 1.13; ay = top_z(az)
H.put("body", "trim", wheels.orient(tuple(A(m)[:, [1, 0, 2]] * [1, 1, 1] + ([0, ay - .004, az] if i == 0 else 0) if i < 2 else m for i, m in enumerate(wheels.lathe(wheels.sharp([(.026, .0), (.022, .012), (.010, .030), (.004, .036), (.0005, .036)], .002), 20))), lambda v: v - [0, ay - .05, az]), mirror=False)
H.put("body", "trim", tube(even(A([(0, ay + .025, az + .004), (0, ay + .10, az + .075), (0, ay + .165, az + .135)]), 14, False), oval(.0032, .0032, 8), up=(1, 0, 0)), mirror=False)
wz = [(.02, 1.075), (.09, 1.092), (.23, 1.098), (.34, 1.088)]; wr = A([B.at(pt((abs(x), y, 1.68)), -.016)[0] * [np.sign(x), 1, 1] for x, y in wz]); H.put("body", "trim", tube(even(wr, 20, False), np.stack([oval(a_, .011, 10) for a_ in np.linspace(.017, .007, 20)]), up=(0, 1, 0)), mirror=False)
# ---------------------------------------------------------------- wheels: 14 in alloy, eight openings, every second one with a bright turned border, read from the side view
def wheel(part, x, z, side):
    def put_(fin, m): v, n, f = (np.asarray(q) for q in m); H.put(part, fin, (v * [side, 1, side] + [x * side, TYRE / 2, z], n * [side, 1, side], f), mirror=False)
    R0 = .1778; dirn = lambda a: A([np.cos(np.radians(a)), np.sin(np.radians(a))]); r_ = lambda q: np.hypot(*q.T)
    def hole(a, r0, w0, half, r1=.171): return sg.MultiPoint([*(dirn(a) * (r0 + w0) + w0 * dirn(k) for k in range(0, 360, 20)), *(dirn(a + k) * r1 for k in np.linspace(-half, half, 9))]).convex_hull.buffer(-.006).buffer(.006)
    turned = [hole(k * 90 + 70, .052, .011, 12.) for k in range(4)]; plain = [hole(k * 90 + 25, .076, .010, 10.) for k in range(4)]; holes = so.unary_union(turned + plain); disc_ = sg.Point(0, 0).buffer(.1735, 80)
    bright = so.unary_union([g.buffer(.0085, 6) for g in turned] + [sg.Point(0, 0).buffer(.18, 80).difference(sg.Point(0, 0).buffer(.1665, 80))]).intersection(disc_).difference(holes).buffer(-.0006).buffer(.0006); dull = disc_.difference(holes).difference(bright.buffer(.0002))
    dish = lambda q: np.interp(r_(q), [0, .045, .070, .110, .150, .170], [-.016, -.017, -.013, -.010, -.008, -.006]); near_ = so.unary_union(plain); slope = lambda q: dish(q) - .0045 - .010 * np.clip(1 - shapely.distance(near_, shapely.points(q)) / .016, 0, 1) ** 1.3
    for g in each(bright, 1e-6): put_("rim", wheels.relief(g, dish, cell=.010, step=.005, wall=.014, draft=.10))
    for g in each(dull, 1e-6): put_("rimgrey", wheels.relief(g, slope, cell=.007, step=.005, wall=.030, draft=.08))
    put_("rim", wheels.orient(wheels.lathe(wheels.sharp([(R0 + .011, -.007), (R0 + .010, .002), (R0 + .003, .003), (R0 - .003, -.004), (.1725, -.006), (.1700, -.030), (.1680, -.060)], .0012), 72), lambda v: np.c_[v[:, 0] * 0 + .6, -v[:, 1:]]))
    put_("rimgrey", wheels.orient(wheels.lathe(wheels.sharp([(.0005, -.0085), (.020, -.009), (.0245, -.011), (.0255, -.018)], .001), 28), lambda v: np.c_[v[:, 0] * 0 + 1, v[:, 1:] * 0]))
    for k in range(4): put_("metal", wheels.relief(sg.Point(dirn(k * 90 + 25) * .050).buffer(.0085, 3), lambda q: q[:, 0] * 0 - .010, cell=.01, step=.006, wall=.012))
    put_("metal", wheels.orient(wheels.lathe([(.060, -.062), (.120, -.062), (.121, -.074)], 32), lambda v: np.c_[v[:, 0] * 0 + 1, v[:, 1:] * 0])); put_("within", wheels.orient(wheels.lathe([(.001, -.095), (.172, -.095)], 32), lambda v: np.c_[v[:, 0] * 0 + 1, v[:, 1:] * 0]))
    rw, hw = .127, .168 / 2; T2 = TYRE / 2; half_ = [(R0 + .004, rw / 2 - .003), (R0 + .012, rw / 2 + .005), (R0 + .022, rw / 2 + .006), (R0 + .042, hw - .006), (R0 + .060, hw), (R0 + .067, hw - .0015), (R0 + .080, hw - .005), (T2 - .014, hw - .009), (T2 - .007, hw - .014), (T2 - .002, hw - .024)]
    tread = [q for c_ in (.038, .013, -.013, -.038) for q in ((T2, c_ + .0045), (T2 - .006, c_ + .0036), (T2 - .006, c_ - .0036), (T2, c_ - .0045))]; v, n, f = wheels.lathe(wheels.sharp(half_ + tread + [(r, -x_) for r, x_ in half_[::-1]], .0012), 84); put_("rubber", wheels.orient((v + [-rw / 2 - .002, 0, 0], n, f), lambda v: np.c_[v[:, 0] * 0, v[:, 1:]]))
PIV = {}
for e, z_, x_ in (("f", -AXLE, .8045), ("r", AXLE, .8100)):
    for s_, n_ in ((1, "r"), (-1, "l")): wheel(f"wheel-{e}{n_}", x_, z_, s_)
    PIV[e] = (round(x_ - .065, 4), TYRE / 2, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, seats and dash behind the glass
Pf = [(.74, -.84), (.74, .84), (.47, .86), (.47, 1.54), (.60, 1.60), (.50, 1.70), (0, 1.76), (0, -1.84), (.45, -1.80), (.62, -1.68), (.47, -1.56), (.47, -.86)]; H.put("body", "within", face(plate(sg.Polygon(Pf), lambda p, h: np.c_[p[:, 0], np.interp(p[:, 1], [-1.8, -.9, .9, 1.76], [.215, .20, .21, .30]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.42, 24).intersection(sg.box(-.36, -.08 if z_ < 0 else -.005, .36, .5)), lambda p, h: np.c_[.462 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + .285, p[:, 0] + z_], .004, 0, 1), (9, .27, z_)))
H.put("body", "within", block((0, .87, -.86), (1.30, .20, .34), .05), mirror=False); H.put("body", "within", block((.33, .92, .28), (.46, .62, .14), .06)); H.put("body", "within", block((.33, .84, 1.06), (.56, .54, .13), .05)); H.put("body", "within", block((.33, 1.20, .30), (.24, .15, .09), .04)); H.put("body", "within", block((0, .70, .0), (1.36, .05, 2.1), .02), mirror=False)
def face_z(y0, y1, x1, z):
    """How far the bumper stands out behind a number plate, so that nothing pierces it."""
    q = pt(*[(x, y, z) for x in (.002, x1 * .5, x1) for y in np.linspace(y0, y1, 6)]); return (Q.at(onto(q), sunk(onto(q))) if z > 0 else B.at(q))[:, 2]
info = dict(pivots=PIV, mirror=MIRROR, front=round(float(face_z(.433, .543, .26, -1.87).min()) + .004, 4), rear=round(float(face_z(.36, .52, .165, 1.86).max()) + .004, 4)); (WORK / "body.json").write_text(json.dumps(info)); np.save(WORK / "held.npy", np.concatenate(HELD)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
print(sum(c.values()), "triangles before thinning", c, info)
