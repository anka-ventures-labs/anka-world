"""Second half of the outside, after body.py: arches, mirrors, handles, wipers, wheels, underside. Writes WORK/body.pkl and WORK/body.json."""
from body import *
RADIUS = TYRE / 2
# ---------------------------------------------------------------- wheel arches
of, orr = put("arch_f", 90), put("arch_r", 90)
arch(H, np.vstack([[(.790, .200, -1.640)], of, [(.800, .200, -.925)]]), of, -AXLE, RADIUS, deep=.56, lip=.014)
arch(H, np.vstack([[(.800, .200, .955)], orr, [(.785, .335, 1.650)]]), orr, AXLE, RADIUS, deep=.56, lip=.014)
# ---------------------------------------------------------------- door handles: a bright bar with a waist over a hollow
for part, (a_, b_) in HANDLE.items():
    t = np.linspace(0, 1, 34); c_ = lerp(a_, b_, t[:, None]); lift = .002 + .024 * np.sin(np.pi * np.clip(t * .94 + .03, 0, 1)) ** .55; P = B.at(c_, -lift); wide_ = np.interp(t, [0, .06, .22, .50, .78, .94, 1], [.009, .016, .0195, .0175, .0195, .016, .009])
    H.put(part, "chrome", tube(P, np.stack([oval(.0085, w, 18, 3.) for w in wide_]), up=(0, 1, 0)))
# ---------------------------------------------------------------- mirrors: a shell in the car's colour with a turn signal along its outer edge, on a black foot that stands on the door
c = A([.875, 1.048, -.705]); MIRROR = mirror(H, "door-fr", c, wide=.215, high=.140, deep=.085, foot=(.755, .985, -.775), cap="paint", low="gloss", square=2.9)
out, back = nrm(A([1., 0, .16])), nrm(A([-.16, 0, 1.])); sig = [c + (s_ - .5) * .215 * out - back * d_ + [0, y_, 0] for s_, d_, y_ in ((.52, .087, -.026), (.72, .080, -.022), (.90, .058, -.014), (1.0, .020, -.006))]
H.put("door-fr", "lens", tube(even(A(sig), 20, False), oval(.004, .010, 12), up=(0, 1, 0)))
# ---------------------------------------------------------------- aerial, wipers at rest, the strip of black under them
zf = np.linspace(1.000, 1.175, 22); rise = np.interp(zf, [1.0, 1.05, 1.13, 1.165, 1.175], [0, .014, .046, .050, 0]); mid_ = S["roof"].P[S["roof"].P[:, 0] < .01]; by = np.interp(zf, mid_[:, 2], mid_[:, 1]) - .003; wf_ = .030 * np.sin(np.pi * np.clip((zf - .99) / .205, 0, 1)) ** .6
H.put("body", "paint", face(grid(np.stack([np.c_[wf_ * np.cos(t), by + rise * np.sin(t) ** .8, zf] for t in np.linspace(0, np.pi, 13)], 1)), (0, 9, 1.08)), mirror=False)
for x0_, x1_, y0_ in ((.60, -.02, 1.050), (.05, -.42, 1.052)):
    x_ = np.linspace(x0_, x1_, 16); P = WS.at(A([WS.on([(abs(a), y0_ + .010 * (1 - k), -1.15 + .2 * a * a), (abs(a), y0_ + .010 * (1 - k) + 1e-4, -1.15 + .2 * a * a)], n=2)[0] for k, a in enumerate(x_ * 0 + x_) for k in [k / 15]]), -.011); P[:, 0] = x_; H.put("body", "trim", tube(P, oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
cw = Sh.COWL; H.put("body", "trim", face(skin([cw + [0, .010, .060], cw + [0, -.012, .010], cw + [0, -.022, -.040]], 2), (0, 9, -1)))
# ---------------------------------------------------------------- wheels, 15 inches: four bright arms and four blades that branch off beside them, over dark spokes. Traced in one photograph turned square to the wheel
RIM = .2030; SC = 460.
def w(*p):
    """Places in that picture to (up, back), as wheels.relief lays them. The hub lies deeper than the rim, so there it stands 2 and 6 percent of the wheel aside."""
    q = A(p, float) - [500, 500]; q = q - A([20, 58]) * (1 - np.clip(np.hypot(*q.T) / SC, 0, 1))[:, None]; q = q / SC * RIM; return np.c_[-q[:, 1], -q[:, 0]]
ARM = sg.Polygon(w((452, 44), (475, 62), (472, 130), (470, 200), (466, 300), (463, 380), (468, 440), (482, 500), (500, 520), (530, 500), (527, 440), (530, 400), (545, 330), (562, 260), (580, 180), (596, 110), (606, 72), (632, 60), (606, 48), (530, 40))).buffer(0)
BLADE = sg.Polygon(w((604, 402), (625, 345), (660, 270), (705, 200), (750, 134), (770, 125), (840, 190), (905, 280), (948, 380), (944, 420), (925, 360), (893, 292), (858, 256), (820, 242), (785, 240), (745, 258), (705, 300), (665, 358), (640, 393), (620, 404))).buffer(0)
spin = lambda g: so.unary_union([affinity.rotate(g, k * 90, origin=(0, 0)) for k in range(4)])
def wheel(part, x, z, side_):
    """Built as seen from the right; the left one is the same wheel turned round."""
    def put_(fin, m):
        v, n, f = (np.asarray(q) for q in m); H.put(part, fin, (v * [side_, 1, side_] + [x * side_, RADIUS, z], n * [side_, 1, side_], f), mirror=False)
    disc = sg.Point(0, 0).buffer(RIM - .006, 72); hub = sg.Point(0, 0).buffer(.046, 40); dish = lambda q, k=0.: -.006 - .020 * np.clip(1 - np.hypot(*q.T) / .19, 0, 1) ** .9 + k
    arms = spin(ARM.buffer(.0006)).union(spin(BLADE.buffer(.0006))).intersection(disc.buffer(.003)).difference(sg.Point(0, 0).buffer(.0295, 32))
    for g_ in each(whole(arms), 1e-5): put_("rim", wheels.relief(g_, lambda q: dish(q), cell=.012, step=.006, wall=.012, draft=.10))
    dark = spin(ARM.buffer(.011).union(BLADE.buffer(.010))).union(sg.Point(0, 0).buffer(.066, 40)).union(disc.difference(sg.Point(0, 0).buffer(RIM - .020, 72))).intersection(disc)
    for g_ in each(whole(dark.buffer(-.005).buffer(.010).buffer(-.005)), 1e-5): put_("rimdark", wheels.relief(g_, lambda q: dish(q, -.008), cell=.018, step=.010, wall=.030, draft=.18))
    put_("rim", wheels.orient(wheels.lathe(wheels.sharp([(RIM + .001, -.010), (RIM, -.001), (RIM - .003, .001), (RIM - .007, -.001), (RIM - .009, -.006), (RIM - .012, -.030)], .0015), 88), lambda V_: np.c_[V_[:, 0] * 0 + .6, V_[:, 1:]]))
    put_("rimdark", wheels.orient(wheels.lathe([(RIM - .012, -.028), (RIM - .020, -.075), (RIM - .024, -.150)], 56), lambda V_: np.c_[V_[:, 0] * 0, -V_[:, 1:]]))
    for k in range(4):                                             # nuts in their wells
        a = np.radians(45 + 14 + k * 90); m = A([np.cos(a), np.sin(a)]) * .050; put_("chrome", wheels.relief(sg.Point(m).buffer(.0095, 3), lambda q: dish(q, -.004), cell=.02, step=.01, wall=.012))
    put_("black", wheels.relief(sg.Point(0, 0).buffer(.0285, 32), lambda q: dish(q, .003), cell=.02, step=.008, wall=.010)); el = lambda cx, a, b, t: affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 20), b, a), cx, 0).difference(affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 20), b - t, a - t), cx, 0))
    for g_ in each(so.unary_union([el(0, .021, .015, .003), el(.006, .0155, .0065, .0024), el(0, .0058, .014, .0022)]), 1e-7): put_("chrome", wheels.relief(g_, lambda q: dish(q, .0045), cell=.02, step=.005, wall=.003))
    put_("within", wheels.orient(wheels.lathe([(.001, -.085), (RIM - .020, -.085)], 32), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0]))
    put_("silver", wheels.orient(wheels.lathe([(.060, -.070), (.128, -.070), (.130, -.078)], 48), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0]))
    rw = .1524; W_ = .185; hw = W_ / 2; r0 = .1905; half_ = [(r0 + .004, rw / 2 - .004), (r0 + .012, rw / 2 + .004), (r0 + .022, rw / 2 + .004), (r0 + .040, hw - .006), (r0 + .058, hw), (r0 + .074, hw - .003), (r0 + .090, hw - .011), (RADIUS - .0055, hw - .019), (RADIUS - .001, hw - .034)]
    tread = [q for c_ in (.042, .014, -.014, -.042) for q in ((RADIUS, c_ + .005), (RADIUS - .007, c_ + .004), (RADIUS - .007, c_ - .004), (RADIUS, c_ - .005))]; prof = half_ + tread + [(r, -x_) for r, x_ in half_[::-1]]
    v, n, f = wheels.lathe(wheels.sharp(prof, .0012), 88); put_("rubber", wheels.orient((v + [-.010 - rw / 2 + .004, 0, 0], n, f), lambda V_: np.c_[V_[:, 0] * 0, V_[:, 1:]]))
# track: 1.475 and 1.460 m, remembered figures that no source at hand confirms. The cameras were solved with wheels held near them, so the photographs are no check. Half a rim further out is the rim's edge
PIV = {}
for e, z_, track in (("f", -AXLE, 1.475), ("r", AXLE, 1.460)):
    x_ = track / 2 + .0762 + .008
    for s_, n_ in ((1, "r"), (-1, "l")): wheel(f"wheel-{e}{n_}", x_, z_, s_)
    PIV[e] = (round(float(track / 2), 4), RADIUS, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, exhaust, seats and dash behind dark glass
Pf = [(.765, -.92), (.765, .95), (.56, .97), (.56, 1.68), (.60, 1.98), (0, 2.14), (0, -2.02), (.52, -1.94), (.56, -1.70), (.56, -.95)]; H.put("body", "within", face(plate(sg.Polygon(Pf), lambda p, h: np.c_[p[:, 0], np.interp(p[:, 1], [-2.0, -1.1, 1.1, 1.7, 2.14], [.24, .250, .250, .30, .345]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -9, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.42, 24).intersection(sg.box(-.36, -.10, .36, .5).union(sg.box(-.5, .02, .5, .5))), lambda p, h: np.c_[.564 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + RADIUS, p[:, 0] + z_], .004, 0, 1), (9, .3, z_)))
from vehicles.outside import block
for z_ in (-.90, .885): H.put("body", "within", block((.655, .300, z_), (.250, .140, .130), .02))      # behind the ends of the sills
H.put("body", "within", block((0, .90, -.86), (1.30, .20, .30), .05), mirror=False)
for z_, x_, wd_, hi_ in ((.42, .36, .48, .60), (1.18, .30, .52, .50)): H.put("body", "within", block((x_, .86, z_), (wd_, hi_, .14), .05))
for z_, x_, y_ in ((.47, .36, 1.22), (1.24, .33, 1.13)): H.put("body", "within", block((x_, y_, z_), (.25, .16, .09), .04))
H.put("body", "silver", tube(A([(.44, .315, 1.85), (.44, .310, 2.00), (.445, .300, 2.075)]), oval(.024, .024, 18), up=(0, 1, 0)), mirror=False)
mid = lambda y, z: float(B.at(pt((.002, y, z)))[0][2]); info = dict(pivots=PIV, mirror=MIRROR, front=round(mid(.44, -2.2) - .014, 4), rear=round(mid(.80, 2.2) - .006, 4)); (WORK / "body.json").write_text(json.dumps(info)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
V_ = np.concatenate([m[0] for (p, f), ms in H.items() for m in ms if f == "paint" and p == "body"]); print(sum(c.values()), "triangles before thinning", c); print("paint reaches", V_.min(0).round(3), V_.max(0).round(3))
