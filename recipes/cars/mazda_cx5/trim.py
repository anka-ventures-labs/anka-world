"""Second half of the outside, after body.py: cladding, bumpers' feet, mirrors, handles, wipers, wheels, underside. Writes WORK/body.pkl and WORK/body.json."""
from body import *
MID_ = TYRE / 2 - .001
OUT = lambda p, d=.003: B.at(B.on(p, n=len(p)), -d)
def arch(z0, outer, wide_, flare):
    """The cladding round a wheel: from under the paint's edge over a soft fold to the opening `wide_` nearer to the wheel, and a lip inwards. outer: places from foot to foot."""
    n = 96; o = OUT(resample(outer, n), .0035); mid = A([MID_, z0]); r = nrm(o[:, 1:] - mid); i = o.copy(); i[:, 1:] -= r * np.reshape(wide_, (-1, 1)) * np.ones((n, 1)); under = o - B.normal(B.on(o, n=n)) * .014
    m1, m2, m3 = (lerp(o, i, k) + A([1., 0, 0]) * d for k, d in ((.14, .004), (.55, flare), (.90, flare * .55))); inn = i + [-.014, 0, 0]; inn[:, 1:] -= r * .005; back = inn + [-.05, 0, 0]; tun = np.c_[np.full(n, .58), lerp(back[:, 1:], mid[None], .02)]
    H.put("body", "trim", face(skin([under, o], [1]), (6, 1.4, z0)), face(skin([o, m1, m2, m3, i], [3, 3, 3, 2]), (6, 1.4, z0)), face(skin([i, inn], [2]), (.95, MID_, z0)), face(skin([inn, back], [2]), (.9, MID_, z0))); H.put("body", "within", face(skin([back + [.004, 0, 0], tun], [3]), (.7, MID_, z0))); return i
of, orr = put("arch_f", 100), put("arch_r", 100)
arch(-AXLE, np.vstack([[(.872, .262, -1.868)], of, [(.890, .300, -.822)]]), .056, .004); arch(AXLE, np.vstack([[(.890, .306, .822)], orr, [(.868, .300, 1.862)]]), .056, .004)
# sill: a ledge with a thin bright line under the doors, a flat side, a round foot
z = np.linspace(-.865, .855, 74); srt = lambda n, k: np.interp(z, L[n][np.argsort(L[n][:, 2]), 2], L[n][np.argsort(L[n][:, 2]), k]); sy, ly = srt("sill_hi", 1), srt("sill_lo", 1); sx = B.at(B.on(np.c_[np.full(74, .886), sy, z], n=74))[:, 0]; so_ = sx + .020; lx = so_ - .030
rows = [np.c_[sx - .030, sy + .030, z], np.c_[sx - .010, sy + .005, z], np.c_[sx + .004, sy - .003, z], np.c_[so_ - .005, sy - .008, z], np.c_[so_, sy - .018, z], np.c_[so_ + .001, (sy + ly) / 2, z], np.c_[lerp(so_, lx, .25), ly + .020, z], np.c_[lx, ly, z], np.c_[lx - .12, ly - .006, z]]
H.put("body", "trim", face(skin(rows[:3], [1, 2]), (6, 1.6, 0)), face(skin(rows[3:7], [2, 3, 3]), (6, .4, 0)), face(skin(rows[6:], [3, 2]), (3, -2, 0))); H.put("body", "silver", face(skin(rows[2:4], 2), (6, 1.6, 0)))
# ---------------------------------------------------------------- front foot: cladding, the middle intake that lies in, a lip
foot = pt((.002, .262, -2.24), (.30, .262, -2.21), (.55, .262, -2.13), (.75, .262, -1.97), (.872, .250, -1.875))
dark_f = outline(ln["clad_f"], at("b3", (803, 697), (770, 640)), far(intake_top[1:]), [(-.02, foot[0][1])], foot, [end("arch_f", 0)]).intersection(B.box())
mouth_l = tidy(outline(at("b3", (430, 585), (640, 596), (735, 602), (770, 645), (790, 690), (760, 725), (700, 755), (560, 760), (430, 757)), [(-.02, at("b3", (430, 757))[0][1]), (-.02, at("b3", (430, 585))[0][1])]).intersection(B.box()), .004)
panel(H, B, "body", "trim", whole(dark_f.difference(mouth_l)), gap=0, radius=.004, depth=.03, cell=.016, step=.008, inset=-.004, back=0); H.put("body", "within", B.cut(mouth_l.buffer(.02).intersection(B.box()), gap=0, cell=.03, step=.015, radius=.001, depth=.002, inset=.045))
for k in np.linspace(.12, .88, 5):
    y_ = lerp(mouth_l.bounds[1], mouth_l.bounds[3], k); raised(H, B, "body", "trim", mouth_l.buffer(-.001).intersection(sg.box(-.02, y_ - .003, 9, y_ + .003)), -.014, .001, .025, cell=.03, step=.014)
# ---------------------------------------------------------------- rear foot: cladding with the reflectors in its upper corners, two exhausts
foot_r = pt((.868, .300, 1.862), (.80, .315, 1.98), (.66, .325, 2.09), (.35, .330, 2.18), (.002, .330, 2.20)); dark_r = outline(ln["clad_r"], [(U + .02, end("clad_r", -1)[1]), (U + .02, foot_r[-1][1])], foot_r[::-1], [end("arch_r", -1)]).intersection(B.box())
panel(H, B, "body", "trim", whole(dark_r.difference(refl.buffer(.002))), gap=0, radius=.004, depth=.03, cell=.014, step=.008, inset=-.004, back=0); raised(H, B, "body", "reflector", refl, .001, .002, .016); H.put("body", "black", B.cut(refl.buffer(.006), gap=0, inset=.016, cell=.03, step=.012, radius=.0005, depth=.002))
t = np.linspace(0, 2 * np.pi, 40); ex = Sh.M["ex"] + [0, -.012, .085]; ring_ = lambda r, z_: np.c_[ex[0] + r * np.cos(t), ex[1] + .010 + r * np.sin(t), np.full(40, z_)]; H.put("body", "chrome", face(grid(np.stack([ring_(.037, 2.02), ring_(.037, ex[2] + .004), ring_(.0345, ex[2] + .008), ring_(.032, ex[2] + .004)])), (ex[0], ex[1], 9)), (lambda m: (m[0], -m[1], m[2][:, ::-1]))(face(grid(np.stack([ring_(.032, ex[2] + .004), ring_(.032, 2.06)])), (ex[0] + 9, ex[1], 2.05)))); H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.033, 16), lambda p, h: np.c_[ex[0] + p[:, 0], ex[1] + .010 + p[:, 1], 2.07 + np.reshape(h, -1) * np.ones(len(p))], .002, 0, 1), (ex[0], ex[1], 9)))
# the car's name left of the plate, in plain strokes
def letters(shapes, a, b, h, wd):
    a, b = A(a), A(b); way = (b - a); n_ = nrm(way)
    for q in shapes: q = A(q); H.put("name", "chrome", B.cut(sg.LineString(a + np.outer(q[:, 0], way) + np.outer(q[:, 1] * h, [0, 1]) + np.outer(q[:, 1] * h * .30, n_)).buffer(wd, cap_style=2, join_style=2), gap=0, inset=-.0035, radius=.0007, depth=.004, cell=.02, step=.006), mirror="left")
a_, b_ = pt((.600, .930, 2.12), (.480, .930, 2.17)); letters([[(.22, .9), (.17, 1), (.04, 1), (0, .8), (0, .2), (.04, 0), (.17, 0), (.22, .1)], [(.29, 0), (.52, 1)], [(.29, 1), (.52, 0)], [(.60, .5), (.70, .5)], [(1, 1), (.78, 1), (.78, .58), (.94, .58), (1, .45), (1, .12), (.94, 0), (.78, 0)]], a_, b_, .026, .0024)
# ---------------------------------------------------------------- door handles in the car's colour, over a hollow
for part, (h0, h1) in HANDLE.items():
    t = np.linspace(0, 1, 30); c_ = lerp(h0, h1, t[:, None]); lift = .002 + .026 * np.sin(np.pi * np.clip(t * .94 + .03, 0, 1)) ** .55; P = B.at(c_, -lift); wide_ = np.interp(t, [0, .08, .3, .75, .95, 1], [.008, .014, .017, .017, .014, .008]); H.put(part, "paint", tube(P, np.stack([oval(.0090, w, 18, 3.) for w in wide_]), up=(0, 1, 0)))
# ---------------------------------------------------------------- mirrors: a shell in the car's colour, black below, on a foot that stands on the door, with a thin turn signal
c = A([.935, 1.195, -.490]); MIRROR = mirror(H, "door-fr", c, wide=.225, high=.165, deep=.100, foot=(.835, 1.085, -.520), cap="paint", low="gloss", square=3.0)
out, back = nrm(A([1., 0, .16])), nrm(A([-.16, 0, 1.])); sig = [c + (s_ - .5) * .225 * out - back * d_ + [0, y_, 0] for s_, d_, y_ in ((.50, .102, -.020), (.72, .094, -.018), (.90, .068, -.014), (1.0, .024, -.008))]; H.put("door-fr", "lens", tube(even(A(sig), 20, False), oval(.004, .007, 12), up=(0, 1, 0)))
# ---------------------------------------------------------------- aerial, wipers at rest, cowl
zf = np.linspace(1.36, 1.545, 22); rise = np.interp(zf, [1.36, 1.41, 1.50, 1.535, 1.545], [0, .016, .054, .058, 0]); mid_ = S["roof"].P[S["roof"].P[:, 0] < .01]; by = np.interp(zf, mid_[:, 2], mid_[:, 1]) - .003; wf_ = .032 * np.sin(np.pi * np.clip((zf - 1.35) / .215, 0, 1)) ** .6
H.put("body", "paint", face(grid(np.stack([np.c_[wf_ * np.cos(t), by + rise * np.sin(t) ** .8, zf] for t in np.linspace(0, np.pi, 13)], 1)), (0, 9, 1.45)), mirror=False)
for x0_, x1_ in ((.64, -.02), (.05, -.50)):
    x_ = np.linspace(x0_, x1_, 16); P = np.stack([WS.at(WS.on([(abs(a), 1.158 + .010 * (1 - k / 15), -.98 + .6 * a * a), (abs(a), 1.159 + .010 * (1 - k / 15), -.98 + .6 * a * a)], n=2)[:1], -.011)[0] for k, a in enumerate(x_)]); P[:, 0] = x_; H.put("body", "trim", tube(P, oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
cw_ = Sh.COWL[Sh.COWL[:, 0] < .54] - [0, .030, 0]; H.put("body", "trim", face(skin([cw_ + [0, .010, .060], cw_ + [0, -.012, .012], cw_ + [0, -.024, -.040]], 2), (0, 9, -1)))
# ---------------------------------------------------------------- wheels, 19 inches: five pairs of black blades, each pair held by one bright line. Traced in one photograph that looks nearly square at it
RIM = .2413 + .0120
def w(*p): return ((A(p, float) - [540, 508]) / [375, 349] * RIM * [1, -1])[:, ::-1] * [1, -1]      # to (up, back), as wheels.relief lays them
LINE_ = w((512, 446), (503, 370), (508, 325), (524, 250), (537, 180), (440, 190), (350, 226), (297, 274), (375, 336), (455, 400), (494, 440))
B1 = sg.Polygon(w((512, 446), (503, 370), (508, 325), (524, 250), (537, 180), (468, 198), (476, 300), (484, 380), (494, 440))).buffer(0); B2 = sg.Polygon(w((494, 440), (455, 400), (375, 336), (297, 274), (300, 262), (345, 238), (400, 312), (440, 362), (482, 398))).buffer(0)
spin = lambda g: so.unary_union([affinity.rotate(g, k * 72, origin=(0, 0)) for k in range(5)])
def wheel(part, x, z_, side_):
    """Built as seen from the right; the left one is the same wheel turned round."""
    def put_(fin, m): v, n, f = (np.asarray(q) for q in m); H.put(part, fin, (v * [side_, 1, side_] + [x * side_, MID_, z_], n * [side_, 1, side_], f), mirror=False)
    disc = sg.Point(0, 0).buffer(RIM - .006, 72); dish = lambda q, k=0.: -.010 - .030 * np.clip(1 - np.hypot(*q.T) / .22, 0, 1) ** .9 + k; bright = spin(sg.LineString(np.vstack([LINE_])).buffer(.0036, join_style=1)).intersection(disc.buffer(.002))
    for g_ in each(whole(bright), 1e-5): put_("rim", wheels.relief(g_, lambda q: dish(q, .003), cell=.016, step=.008, wall=.008, draft=.10))
    dark = spin(B1.union(B2)).union(sg.Point(0, 0).buffer(.070, 40)).union(disc.difference(sg.Point(0, 0).buffer(RIM - .022, 72))).intersection(disc).difference(bright.buffer(-.0004))
    for g_ in each(whole(dark.buffer(-.002).buffer(.0045).buffer(-.0025)), 1e-5): put_("rimdark", wheels.relief(g_, lambda q: dish(q, -.003), cell=.018, step=.010, wall=.034, draft=.15))
    put_("rimdark", wheels.orient(wheels.lathe(wheels.sharp([(RIM + .001, -.010), (RIM, -.001), (RIM - .003, .001), (RIM - .008, -.001), (RIM - .010, -.006), (RIM - .014, -.030)], .0015), 88), lambda V_: np.c_[V_[:, 0] * 0 + .6, V_[:, 1:]])); put_("rimdark", wheels.orient(wheels.lathe([(RIM - .014, -.028), (RIM - .022, -.080), (RIM - .026, -.180)], 56), lambda V_: np.c_[V_[:, 0] * 0, -V_[:, 1:]]))
    for k in range(5): a = np.radians(8 + k * 72); put_("chrome", wheels.relief(sg.Point(np.cos(a) * .056, np.sin(a) * .056).buffer(.0100, 3), lambda q: dish(q, .002), cell=.02, step=.01, wall=.012))
    put_("black", wheels.relief(sg.Point(0, 0).buffer(.0295, 32), lambda q: dish(q, .004), cell=.02, step=.008, wall=.012)); badge = affinity.rotate(sign(A([0, 0]), .046, .040, .0040), -90, origin=(0, 0))
    for g_ in each(badge, 1e-7): put_("chrome", wheels.relief(g_, lambda q: dish(q, .0055), cell=.02, step=.006, wall=.003))
    put_("within", wheels.orient(wheels.lathe([(.001, -.095), (RIM - .022, -.095)], 32), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0])); put_("silver", wheels.orient(wheels.lathe([(.070, -.078), (.155, -.078), (.157, -.088)], 48), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0]))
    rw = .1778; W_ = .225; hw = W_ / 2; r0 = .2413; R_ = TYRE / 2; half_ = [(r0 + .004, rw / 2 - .004), (r0 + .012, rw / 2 + .005), (r0 + .022, rw / 2 + .004), (r0 + .042, hw - .008), (r0 + .062, hw), (r0 + .078, hw - .003), (r0 + .098, hw - .012), (R_ - .0055, hw - .021), (R_ - .001, hw - .038)]
    tread = [q for c_ in (.055, .019, -.019, -.055) for q in ((R_, c_ + .0055), (R_ - .007, c_ + .0045), (R_ - .007, c_ - .0045), (R_, c_ - .0055))]; prof = half_ + tread + [(r, -x_) for r, x_ in half_[::-1]]
    v, n, f = wheels.lathe(wheels.sharp(prof, .0012), 88); put_("rubber", wheels.orient((v + [-.012 - rw / 2 + .004, 0, 0], n, f), lambda V_: np.c_[V_[:, 0] * 0, V_[:, 1:]]))
PIV = {}
for e, z_, x_ in (("f", -AXLE, Sh.M["wf"][0] + .028), ("r", AXLE, Sh.M["wr"][0] + .028)):       # the cap lies in, behind the rim's edge
    for s_, n_ in ((1, "r"), (-1, "l")): wheel(f"wheel-{e}{n_}", x_, z_, s_)
    PIV[e] = (round(float(x_ - .10), 4), TYRE / 2, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, seats and dash behind dark glass
Pf = [(.80, -.86), (.80, .86), (.58, .90), (.58, 1.83), (.62, 2.0), (0, 2.12), (0, -2.10), (.60, -2.00), (.58, -1.83), (.58, -.90)]; H.put("body", "within", face(plate(sg.Polygon(Pf), lambda p, h: np.c_[p[:, 0], np.interp(p[:, 1], [-2.1, -1.2, 1.2, 1.9, 2.12], [.27, .285, .285, .32, .345]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -9, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.53, 24).intersection(sg.box(-.46, -.13, .46, .6).union(sg.box(-.6, .02, .6, .6))), lambda p, h: np.c_[.584 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + MID_, p[:, 0] + z_], .004, 0, 1), (9, .35, z_)))
H.put("body", "within", block((0, 1.00, -.55), (1.34, .18, .28), .05), mirror=False)
for z_, x_, wd_, hi_ in ((.42, .37, .50, .60), (1.25, .32, .54, .52)): H.put("body", "within", block((x_, .98, z_), (wd_, hi_, .14), .05)); H.put("body", "within", block((x_, .98 + hi_ / 2 + .07, z_ + .04), (.26, .16, .09), .04))
B_mid = lambda y, z: float(B.at(pt((.002, y, z)))[0][2]); info = dict(pivots=PIV, mirror=MIRROR, front=round(B_mid(.455, -2.3) - .012, 4), rear=round(B_mid(.88, 2.2) + .018, 4)); (WORK / "body.json").write_text(json.dumps(info)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
V_ = np.concatenate([m[0] for (p, f), ms in H.items() for m in ms if f in ("paint", "trim", "roof") and p == "body"]); print(sum(c.values()), "triangles before thinning", c); print("body reaches", V_.min(0).round(3), V_.max(0).round(3))
