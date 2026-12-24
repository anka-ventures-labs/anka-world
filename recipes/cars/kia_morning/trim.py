"""Second half of the outside, after body.py: arches, sills, mirrors, the maker's sign, the car's name, wipers, aerial, wheels, underside. Writes WORK/body.pkl and WORK/body.json."""
from body import *
# ---------------------------------------------------------------- arches, and the sill's lower edge that turns under
foot = lambda p, y, dx=0.: A([p[0] - dx, y, p[2]])
af, ar = B.at(ln["arch_f"][::3], .001), B.at(ln["arch_r"][::3], .001)
arch(H, np.vstack([[foot(af[0], .20)], af, [foot(af[-1], .18)]]), af, -AXLE, TYRE / 2, deep=.46); arch(H, np.vstack([[foot(ar[0], .18)], ar, [foot(ar[-1], .30)]]), ar, AXLE, TYRE / 2, deep=.46)
for q, way in ((B.at(ln["sill_lo"][::4], .001), (3, -3, 0)), (B.at(ln["low_f"][::3], .001), (0, -3, -.5)), (B.at(ln["low_r"][::3], .001), (0, -3, .5))):
    inn = q + [-.035, -.004, 0] if way[0] == 3 else q + np.c_[-q[:, 0] * .04, q[:, 0] * 0 - .004, -np.sign(q[:, 2]) * .035]; H.put("body", "trim", face(skin([q, lerp(q, inn, .3) + [0, -.004, 0], inn, inn + [0, .03, 0]], [2, 2, 2]), way))
q = B.at(ln["low_f"][::3], .002); q = q[q[:, 0] < .745]; q = np.vstack([q, [0, *q[-1][1:]]]); H.put("body", "trim", face(skin([q + [0, .006, .004], q + [0, -.004, .003], q + [0, -.030, .004], q + [0, -.046, .010], q * [.97, 1, 1] + [0, -.046, .060]], [2, 2, 2, 2]), (0, .1, -9)))      # the black lip under the bumper
# ---------------------------------------------------------------- mirrors: painted shells on a black foot, placed by three photographs
def seen(*sights):
    """The place nearest to several sight lines, as on the car's right side."""
    M_, b = np.zeros((3, 3)), np.zeros(3)
    for v, p in sights:
        f = A([SIDE[v], 1., 1.]); d = K[v].sight(A([p], float))[0] * f; Q = np.eye(3) - np.outer(d, d) / (d @ d); M_ += Q; b += Q @ (K[v].place * f)
    return np.linalg.solve(M_, b)
c = seen(("k3", (1335, 555)), ("k6", (1107, 575)), ("k8", (1525, 560))); print("mirror", c.round(3))
MIRROR = mirror(H, "door-fr", c - [.020, .004, 0], wide=.185, high=.140, deep=.115, foot=B.at(px("a2", (262, 470)), -.004)[0], cap="gloss", low="gloss", square=3.0)
# ---------------------------------------------------------------- the maker's sign: a black oval in a bright rim with the three letters, and the car's name on the left of the tailgate
def normal(q): n = B.normal(q)[0] * [0, 1, 1]; return nrm(n)
def sign(at, n, wide, high):
    """at: its middle on the car's centre plane, n: away from the car."""
    x = nrm(np.cross([0, 1., 0], n)); y = np.cross(n, x); a, b = wide / 2, high / 2; ov = lambda d: affinity.scale(sg.Point(0, 0).buffer(1, 40), a - d, b - d); lay = lambda up: lambda q, k: at + q[:, :1] * x + q[:, 1:] * y + (np.reshape(k, (-1, 1)) + up) * n
    H.put("body", "chrome", plate(ov(0).difference(ov(.0036)), lay(.0035), .0055, .0015, 3), mirror=False); H.put("body", "black", plate(ov(.0034), lay(.0015), .0040, .0008, 2), mirror=False); w = lambda *p: A(p) * [a, b]; r_ = b * .125
    for line in (w((-.62, .50), (-.62, -.50)), w((-.24, .50), (-.56, .02), (-.22, -.50)), w((-.03, .50), (-.03, -.50)), w((.20, -.50), (.42, .50), (.66, -.50))):
        for g in each(sg.LineString(line * [1, 1]).buffer(r_, cap_style=2, join_style=2).intersection(sg.box(-a, -.5 * b, a, .5 * b)), 1e-7): H.put("body", "chrome", plate(g, lay(.0045), .0050, .0008, 2), mirror=False)
F_ = lambda y, z: pt((.002, y, z))[0]; bf, br = F_(.786, -1.77), F_(.955, 1.66); nf, nr = normal([bf]), normal([br]); sign(B.at([bf])[0] * [0, 1, 1] + nf * .001, nf, .116, .060); sign(B.at([br])[0] * [0, 1, 1] + nr * .001, nr, .122, .064)
# the panel round the rear sign, with the grip under it
pan = tidy(sg.Polygon([*px("d2", (110, 537), (170, 543), (200, 560), (210, 590), (195, 640), (170, 685), (140, 708), (110, 713)), (U + .02, px("d2", (110, 713))[0][1]), (U + .02, px("d2", (110, 537))[0][1])]), .004).intersection(B.box()); ring_ = pan.boundary.intersection(B.box(-.002)); H.put("body", "black", *[B.cut(g, gap=0, inset=-.0010, radius=.0004, depth=.002, cell=.02, step=.006) for g in each(ring_.buffer(.0018), 1e-7)])
grip = tidy(sg.Polygon([*px("d2", (110, 652), (170, 652), (178, 662), (165, 690), (140, 700), (110, 702)), (U + .02, px("d2", (110, 702))[0][1]), (U + .02, px("d2", (110, 652))[0][1])]), .003).intersection(B.box()); H.put("body", "within", *[B.cut(g, gap=0, inset=-.0008, radius=.0004, depth=.001, cell=.02, step=.006) for g in each(grip)])
def on_left(finish, line, r, proud, depth=.004):
    """Strokes as they stand in the photograph from behind, on the car's left. They are laid on the right half, so their mesh is turned over once."""
    q = px("d1", *line); v, n, f = B.cut(sg.LineString(q).buffer(r, join_style=1), gap=0, inset=-proud, radius=.0006, depth=depth, cell=.012, step=.003); H.put("name", finish, (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]), mirror=False)
arc_ = lambda x, y, rx, ry, a, b, n=14: [(x + rx * np.cos(t), y - ry * np.sin(t)) for t in np.radians(np.linspace(a, b, n))]; hump = lambda x, w=26: [(x, 567), (x, 545), *arc_(x + w / 2, 549, w / 2, 10, 180, 0), (x + w, 567)]
for stroke in (hump(380, 23), hump(403, 23), arc_(449, 554, 15, 13, 0, 360, 28), [(476, 567), (476, 545), *arc_(488, 549, 12, 9, 180, 70, 8)], hump(498, 22), [(530, 541), (530, 567)], [(530, 531), (530, 532.5)], hump(541, 22), arc_(580, 554, 13, 12, 0, 360, 28), [(593, 541), (593, 565), *arc_(580, 566, 13, 9, 0, -150, 12)]): on_left("chrome", stroke, .0021, .0035)
# ---------------------------------------------------------------- wipers and the dark tray under them, aerial
sf = lambda sk, p, d: sk.at(A(p), -d); on_ws = lambda *p: A([WS.at(WS.on([L["cowl"][np.abs(L["cowl"][:, 0] - abs(x)).argmin()], L["cowl"][np.abs(L["cowl"][:, 0] - abs(x)).argmin()] + [0, 1e-4, 0]], n=2)[:1] + [[up, 0]], -d)[0] * [np.sign(x) if x else 1, 1, 1] for x, up, d in p])      # up: metres above the foot of the glass
for q in (((-.12, .010, .010), (.10, .038, .018), (.32, .050, .018), (.48, .045, .012)), ((-.55, .018, .010), (-.40, .036, .016), (-.24, .036, .016), (-.14, .025, .012))): H.put("body", "trim", tube(even(on_ws(*q), 24, False), oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
w_ = L["cowl"][L["cowl"][:, 0] > .001][::5]; H.put("body", "trim", face(skin([w_ + [0, .012, .035], w_ + [0, -.010, .004], w_ + [0, -.020, -.03]], 2), (0, 9, -1)))
tip = []      # the aerial's fin stands on the centre plane
for v, p in (("k3", (1393, 228)), ("k12", (763, 239))): d = K[v].sight(A([p], float))[0]; tip.append(K[v].place - d * K[v].place[0] / d[0])
print("aerial's tip", A(tip).round(3)); fin = np.mean(tip, 0); r_ = S["roof"].P[S["roof"].P[:, 0] < .006]; zf = np.linspace(fin[2] - .115, fin[2] + .030, 20); by = np.interp(zf, r_[:, 2], r_[:, 1]) - .002; hf_ = max(.045, fin[1] - float(np.interp(fin[2], r_[:, 2], r_[:, 1]))); topf = np.interp(zf, [zf[0], zf[0] + .04, fin[2] - .012, fin[2] + .008, zf[-1]], [0, hf_ * .3, hf_ * .97, hf_, 0]); wf_ = .026 * np.sin(np.pi * np.clip((zf - zf[0] + .008) / .165, 0, 1)) ** .6
H.put("body", "gloss", face(grid(np.stack([np.c_[wf_ * np.cos(t), by + topf * np.sin(t) ** .8, zf] for t in np.linspace(0, np.pi, 13)], 1)), (0, 9, fin[2])), mirror=False)
wz = [(.03, 1.075), (-.06, 1.090), (-.20, 1.082), (-.32, 1.070)]; wr = A([B.at(pt((abs(x), y, 1.60)), -.016)[0] * [np.sign(-x), 1, 1] for x, y in wz]); H.put("body", "trim", tube(even(wr, 20, False), np.stack([oval(a_, .011, 10) for a_ in np.linspace(.019, .007, 20)]), up=(0, 1, 0)), mirror=False)
# ---------------------------------------------------------------- wheels: 16 in alloy, read from the side view: four dark wedges at the nuts, each with a rib, in bright borders; four wide openings between them
def wheel(part, x, z, side):
    def put_(fin, m): v, n, f = (np.asarray(q) for q in m); H.put(part, fin, (v * [side, 1, side] + [x * side, TYRE / 2, z], n * [side, 1, side], f), mirror=False)
    R0 = .2032; dirn = lambda a: A([np.cos(np.radians(a)), np.sin(np.radians(a))]); r_ = lambda q: np.hypot(*q.T); disc_ = sg.Point(0, 0).buffer(.1985, 80); fan = lambda a, r0, w0, h, r1: sg.MultiPoint([*(dirn(a) * (r0 + w0) + w0 * dirn(k) for k in range(0, 360, 20)), *(dirn(a + k) * r1 for k in np.linspace(-h, h, 11))]).convex_hull
    wide = [fan(k * 90 + 57, .064, .012, 22., .196).buffer(-.006).buffer(.006) for k in range(4)]; wedge = [fan(k * 90 + 12, .040, .010, 19.5, .1965) for k in range(4)]; slots = [affinity.rotate(sg.Polygon([(.085, .0045), (.188, .0075), (.183, .042), (.120, .021)]).buffer(-.002).buffer(.002), k * 90 + 12 + m, origin=(0, 0)) if m == 0 else affinity.rotate(affinity.scale(sg.Polygon([(.085, .0045), (.188, .0075), (.183, .042), (.120, .021)]).buffer(-.002).buffer(.002), 1, -1, origin=(0, 0)), k * 90 + 12, origin=(0, 0)) for k in range(4) for m in (0, 1)]
    holes = so.unary_union(wide + slots); fork = so.unary_union([w.boundary.buffer(.0052) for w in wedge] + [w.buffer(.0050).difference(w) for w in wide] + [sg.Point(0, 0).buffer(.2, 80).difference(sg.Point(0, 0).buffer(.1935, 80))]); web_ = disc_.difference(so.unary_union(wide + wedge)).difference(sg.Point(0, 0).buffer(.105, 60)); bright = so.unary_union([fork, web_]).intersection(disc_).difference(holes).difference(sg.Point(0, 0).buffer(.052)).buffer(-.0006).buffer(.0006); dull = disc_.difference(holes).difference(bright.buffer(.0002))
    dish = lambda q: np.interp(r_(q), [0, .045, .070, .120, .170, .200], [-.022, -.022, -.016, -.010, -.006, -.004]); deep = lambda q: dish(q) - .012
    for g in each(bright, 1e-6): put_("rim", wheels.relief(g, dish, cell=.010, step=.005, wall=.016, draft=.10))
    for g in each(dull, 1e-6): put_("rimdark", wheels.relief(g, deep, cell=.010, step=.006, wall=.028, draft=.08))
    put_("rim", wheels.orient(wheels.lathe(wheels.sharp([(R0 + .010, -.007), (R0 + .009, .002), (R0 + .002, .003), (R0 - .003, -.003), (.1975, -.005), (.1950, -.030), (.1930, -.060)], .0012), 72), lambda v: np.c_[v[:, 0] * 0 + .6, -v[:, 1:]])); put_("black", wheels.orient(wheels.lathe(wheels.sharp([(.0005, -.020), (.023, -.0205), (.0275, -.023), (.0285, -.036)], .001), 28), lambda v: np.c_[v[:, 0] * 0 + 1, v[:, 1:] * 0]))
    for k in range(4): put_("metal", wheels.relief(sg.Point(dirn(k * 90 + 12) * .050).buffer(.0085, 3), lambda q: q[:, 0] * 0 - .020, cell=.01, step=.006, wall=.014))
    put_("metal", wheels.orient(wheels.lathe([(.060, -.066), (.120, -.066), (.121, -.078)], 32), lambda v: np.c_[v[:, 0] * 0 + 1, v[:, 1:] * 0])); put_("within", wheels.orient(wheels.lathe([(.001, -.100), (.196, -.100)], 32), lambda v: np.c_[v[:, 0] * 0 + 1, v[:, 1:] * 0]))
    rw, hw = .165, .195 / 2; T2 = TYRE / 2; half_ = [(R0 + .003, rw / 2 - .003), (R0 + .010, rw / 2 + .006), (R0 + .020, rw / 2 + .010), (R0 + .036, hw - .002), (R0 + .046, hw), (R0 + .052, hw - .0015), (R0 + .064, hw - .005), (T2 - .012, hw - .009), (T2 - .006, hw - .014), (T2 - .002, hw - .024)]
    tread = [q for c_ in (.046, .016, -.016, -.046) for q in ((T2, c_ + .0045), (T2 - .006, c_ + .0036), (T2 - .006, c_ - .0036), (T2, c_ - .0045))]; v, n, f = wheels.lathe(wheels.sharp(half_ + tread + [(r, -x_) for r, x_ in half_[::-1]], .0012), 84); put_("rubber", wheels.orient((v + [-rw / 2 - .002, 0, 0], n, f), lambda v: np.c_[v[:, 0] * 0, v[:, 1:]]))
PIV = {}
for e, z_, x_ in (("f", -AXLE, .770), ("r", AXLE, .776)):
    for s_, n_ in ((1, "r"), (-1, "l")): wheel(f"wheel-{e}{n_}", x_, z_, s_)
    PIV[e] = (round(x_ - .083, 4), TYRE / 2, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, seats and dash behind the glass
Pf = [(.72, -.83), (.72, .83), (.47, .85), (.47, 1.52), (.58, 1.55), (.46, 1.60), (0, 1.62), (0, -1.80), (.45, -1.74), (.60, -1.64), (.47, -1.54), (.47, -.85)]; H.put("body", "within", face(plate(sg.Polygon(Pf), lambda p, h: np.c_[p[:, 0], np.interp(p[:, 1], [-1.8, -.9, .9, 1.62], [.200, .20, .21, .24]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.42, 24).intersection(sg.box(-.36, -.08, .36, .5)), lambda p, h: np.c_[.462 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + .291, p[:, 0] + z_], .004, 0, 1), (9, .27, z_)))
H.put("body", "within", block((0, .87, -.86), (1.30, .20, .34), .05), mirror=False); H.put("body", "within", block((.33, .92, .28), (.46, .62, .14), .06)); H.put("body", "within", block((.33, .84, 1.06), (.56, .54, .13), .05)); H.put("body", "within", block((.33, 1.20, .30), (.24, .15, .09), .04)); H.put("body", "within", block((0, .70, .0), (1.36, .05, 2.1), .02), mirror=False)
# ---------------------------------------------------------------- the published size. As solved the body is 39 mm too wide and 28 mm too long: the plates in the photographs, which gave the scale across, sit in
# frames that cover their edges. So all but the wheels is drawn in evenly to the published width, and before and behind the axles to the published length.
ACROSS, NOSE, TAIL = 1.595 / 1.634, .675 / .693, .520 / .5265
def fitted(v): v = A(v, float).copy(); z = v[..., 2]; v[..., 0] *= ACROSS; v[..., 2] = np.where(z < -AXLE, -AXLE + (z + AXLE) * NOSE, np.where(z > AXLE, AXLE + (z - AXLE) * TAIL, z)); return v
for (p, f), ms in H.items():
    if p.startswith("wheel"): continue
    for i, m in enumerate(ms): v, n, t = m[:3]; z = v[:, 2]; k = np.where(z < -AXLE, NOSE, np.where(z > AXLE, TAIL, 1.)); n = nrm(n / np.c_[np.full(len(n), ACROSS), np.ones(len(n)), k]); ms[i] = (fitted(v), n, t, *m[3:])
MIRROR["center"] = fitted(MIRROR["center"]).round(4).tolist()
def face_z(y0, y1, x1, z):
    """How far the bumper stands out behind a number plate, so that nothing pierces it."""
    q = pt(*[(x, y, z) for x in (.002, x1 * .5, x1) for y in np.linspace(y0, y1, 6)]); return B.at(q, sunk(q) if z > 0 else .0)[:, 2]
info = dict(pivots=PIV, mirror=MIRROR, front=round(float(fitted([0, 0, face_z(.393, .503, .26, -1.86).min()])[2]) + .004, 4), rear=round(float(fitted([0, 0, face_z(.43, .59, .165, 1.68).max()])[2]) + .004, 4)); (WORK / "body.json").write_text(json.dumps(info)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
print(sum(c.values()), "triangles before thinning", c, info)
