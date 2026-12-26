"""Second half of the outside, after body.py: cladding, bumpers, mirrors, handles, wheels, underside. Writes WORK/body.pkl and WORK/body.json."""
from body import *
OUT = lambda p, d=.003: B.at(B.on(p, n=len(p)), -d)
low_to = lambda p, y, z=None: np.vstack([p, [[p[-1][0], y, p[-1][2] if z is None else z]]])
def arch(z0, outer, opening, flare):
    """Skin from under the paint's edge over a soft fold to the opening, and a lip inwards. outer, opening: places from one foot to the other."""
    n = 96; o = OUT(resample(outer, n), .0035); i = resample(opening, n); under = o - B.normal(B.on(o, n=n)) * .014; m1, m2, m3 = (lerp(o, i, k) + A([1., 0, 0]) * d for k, d in ((.14, .003), (.55, flare), (.90, flare * .55)))
    inn = i + [-.014, 0, 0]; inn[:, 1:] += nrm(A([.352, z0]) - i[:, 1:]) * .005; back = inn + [-.05, 0, 0]; tun = np.c_[np.full(n, .58), lerp(back[:, 1:], A([[.352, z0]]), .02)]
    H.put("body", "trim", face(skin([under, o], [1]), (6, 1.4, z0)), face(skin([o, m1, m2, m3, i], [3, 3, 3, 2]), (6, 1.4, z0)), face(skin([i, inn], [2]), (.95, .352, z0)), face(skin([inn, back], [2]), (.9, .352, z0))); H.put("body", "within", face(skin([back + [.004, 0, 0], tun], [3]), (.7, .352, z0)))
of, orr = L["arch_f"][::2], L["arch_r"][::2]; pf, pr = L["open_f"][6:-2:2], L["open_r"][6:-6:2]
of = np.vstack([[(.862, .235, -1.930)], of, [(.880, .225, -.935)]]); pf = np.vstack([[(.862, .235, -1.862), (.90, .36, -1.858)], pf, [(.880, .225, -.998)]])
orr = np.vstack([[(.880, .225, .930)], orr, [(.870, .300, 1.905)]]); pr = np.vstack([[(.880, .225, .985)], pr, [(.875, .300, 1.838)]])
arch(-AXLE, of, pf, .003); arch(AXLE, orr, pr, .003)
# sill: a ledge under the doors, a flat side, a round foot
z = np.linspace(-.985, .960, 74); at = lambda n, k: np.interp(z, L[n][np.argsort(L[n][:, 2]), 2], L[n][np.argsort(L[n][:, 2]), k]); sx, sy = at("sill_hi", 0), at("sill_hi", 1); lx, ly = at("sill_lo", 0), at("sill_lo", 1); out_ = np.interp(z, [-.985, -.6, .5, .96], [.905, .902, .908, .912])
rows = [np.c_[sx - .030, sy + .035, z], np.c_[sx - .012, sy + .006, z], np.c_[sx + .004, sy - .003, z], np.c_[np.maximum(out_ - .006, sx + .008), sy - .012, z], np.c_[out_, sy - .024, z], np.c_[out_ + .002, (sy + ly) / 2 + .01, z], np.c_[lerp(out_, lx, .25), ly + .022, z], np.c_[lx, ly, z], np.c_[lx - .10, ly - .006, z]]
H.put("body", "trim", face(skin(rows[:4], [1, 2, 2]), (6, 1.6, 0)), face(skin(rows[3:7], [2, 3, 3]), (6, .4, 0)), face(skin(rows[6:], [3, 2]), (3, -2, 0)))
# ---------------------------------------------------------------- front bumper, cut from the hull, with a lip that stands out and a grille that lies in
ym = lambda y, z: pt((.002, y, z))[0][1]
dark_f = outline(ln["clad_f"], [(-.02, ln["clad_f"][-1][1]), (-.02, ym(.255, -2.3))], pt((.35, .255, -2.27), (.62, .250, -2.15), (.80, .240, -1.98), (.862, .235, -1.930)), ln["arch_f"][:3][::-1]).intersection(B.box())
m_ = px("red", *(A([(270, 522), (345, 527), (440, 568), (482, 606), (560, 700), (640, 788), (641, 806), (575, 800), (480, 776), (400, 750), (300, 702), (272, 662)]) / 1.6 + [60, 380]))      # the mouth, from the photograph that looks into it
mouth = tidy(outline(m_, [(-.02, m_[-1][1]), (-.02, m_[0][1])]).intersection(B.box()), .008); lipx = np.linspace(-.02, dark_f.bounds[2] + .02, 80); lipy = lambda x: np.interp(x, [0, .5, .8, 1.1], [ym(.300, -2.3), ym(.302, -2.3), ym(.315, -2.3), ym(.33, -2.3)])
def lip(q): d = q[:, 1] - lipy(q[:, 0]); return -.005 - .030 * np.where(d > 0, np.clip(1 - d / .050, 0, 1) ** 1.3, np.clip(1 + d / .016, 0, 1)) * ease(np.clip((.98 - q[:, 0]) / .5, 0, 1)) - .010 * np.exp(-((q[:, 1] - np.interp(q[:, 0], ln["clad_f"][::-1, 0], ln["clad_f"][::-1, 1]) + .040) / .030) ** 2)
for g_ in each(dark_f.difference(mouth)): H.put("body", "trim", B.cut(g_, gap=0, cell=.014, step=.007, radius=.004, depth=.03, inset=lip, along=[np.c_[lipx, lipy(lipx)], np.c_[lipx, lipy(lipx) - .016]]))
H.put("body", "within", B.cut(mouth.buffer(.006).intersection(B.box()), gap=0, cell=.03, step=.015, radius=.001, depth=.002, inset=.040))
bridge = sg.Polygon(pt((-.002, .435, -2.3), (.085, .435, -2.3), (.125, .335, -2.3), (-.002, .335, -2.3))).intersection(B.box()); raised(H, B, "body", "trim", bridge, .006, .004, .05)
for x_ in np.arange(.045, .95, .034):                                    # slanted bars, leaning towards the middle at the top
    a_, b_ = A([x_ + .075, mouth.bounds[1] - .01]), A([x_ - .075, mouth.bounds[3] + .01]); g = sg.LineString([a_, b_]).buffer(.0035, cap_style=2).intersection(mouth.buffer(-.001)).difference(bridge.buffer(.002)); raised(H, B, "body", "grille", g, -.012, .0012, .022, cell=.02, step=.012)
plate_f = sg.box(-.01, ym(.440, -2.3), .275, ym(.575, -2.3)); raised(H, B, "body", "trim", plate_f.intersection(B.box()), .012, .006, .03)
# ---------------------------------------------------------------- rear bumper
xm = lambda y: pt((.002, y, 2.4))[0][1]
dark_r = outline(ln["clad_r"], ln["arch_r"][-3:], pt((.870, .300, 1.905), (.86, .305, 2.05), (.74, .325, 2.22), (.55, .332, 2.33), (.30, .335, 2.38)), [(U + .02, xm(.335)), (U + .02, ln["gate_foot"][-1][1])], ln["gate_foot"][::-1]).intersection(B.box())
well = tidy(sg.Polygon(pt((-.002, .568, 2.4), (.245, .562, 2.38), (.300, .400, 2.36), (.340, .345, 2.35), (-.002, .345, 2.4))).union(sg.box(U - .001, xm(.345), U + .02, xm(.568)))); wd = bowl(well.union(sg.box(U - .001, xm(.300), U + .3, xm(.568))), .016, .030)
def tailin(q): return -.005 + wd(q) * (q[:, 1] < xm(.575))
H.put("body", "trim", B.cut(dark_r, gap=0, cell=.010, step=.007, radius=.004, depth=.03, inset=tailin, along=[A(q.exterior.coords) for q in (well, well.buffer(-.015), well.buffer(-.030))])); raised(H, B, "body", "reflector", rr, .0075, .0015, .010)
panel(H, B, "body", "black", rv, gap=.002, radius=.002, depth=.01, inset=lambda q: sink(q) + .006, cell=.010, step=.006, back=0); H.put("body", "within", B.cut(rv.buffer(.012), gap=0, inset=.075, cell=.05, step=.03, radius=.001, depth=.002))
# the vent's pattern: small pyramids in staggered rows
net = rv.buffer(-.006); shapely.prepare(net); x0, y0, x1, y1 = net.bounds; s_ = .019; P_ = A([(x + (j % 2) * s_ / 2, y) for j, y in enumerate(np.arange(y0, y1, s_ * .62)) for x in np.arange(x0, x1, s_)]); P_ = P_[shapely.contains_xy(net, P_[:, 0], P_[:, 1])]
c4 = [B.at(P_ + A(o) * s_ * .46, sink(P_ + A(o) * s_ * .46) + .005) for o in ((-1, -.55), (1, -.55), (1, .55), (-1, .55))]; tip = B.at(P_, sink(P_) - .004); tri = np.concatenate([np.stack([c4[i], c4[(i + 1) % 4], tip], 1) for i in range(4)]); nn = nrm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])); up_ = np.tile(B.normal(P_), (4, 1)); bad = (nn * up_).sum(1) < 0; tri[bad] = tri[bad][:, ::-1]; nn[bad] *= -1
H.put("body", "black", (tri.reshape(-1, 3), np.repeat(nn, 3, 0), np.arange(len(tri) * 3).reshape(-1, 3)))
# the car's name, right of the middle
a_, b_ = px("s2", (257, 573))[0], px("s2", (363, 588))[0]; word(H, B, "name", "chrome", "LIMO GREEN", a_ - [0, .0045], b_ - [0, .0045], .025)
# ---------------------------------------------------------------- door handles: a bar over a shallow cup
for part, (a_, b_) in HANDLE.items():
    t = np.linspace(0, 1, 30); c_ = lerp(a_, b_, t[:, None]); lift = .003 + .021 * np.sin(np.pi * np.clip(t * .94 + .03, 0, 1)) ** .55; P = B.at(c_, -lift); wide_ = np.interp(t, [0, .08, .3, .75, .95, 1], [.008, .016, .019, .019, .016, .008])
    H.put(part, "paint", tube(P, np.stack([oval(.0085, w, 18, 3.) for w in wide_]), up=(0, 1, 0)))
# ---------------------------------------------------------------- mirrors: a shell in the car's colour over a black foot
def mirror():
    c = A([.905, 1.188, -.655]); out, back = nrm(A([1., .0, .16])), nrm(A([-.16, 0, 1.])); s = np.r_[0, .03, .08, .18, .35, .55, .72, .86, .95, 1.]; W = .205
    hi = np.interp(s, [0, .08, .35, .7, .9, 1], [.052, .072, .084, .078, .058, .030]); lo = np.interp(s, [0, .3, .7, 1], [.050, .054, .050, .022]); dp = np.interp(s, [0, .1, .4, .8, 1], [.050, .072, .080, .066, .034]); P = c + (s[:, None] - .5) * W * out + np.c_[s * 0, (hi - lo) / 2, s * 0]
    a = np.linspace(0, 2 * np.pi, 56, endpoint=False); ca, sa = np.cos(a), np.sin(a); pw = lambda v, p: np.sign(v) * np.abs(v) ** (2 / p); ring = np.stack([p + np.outer(np.where(ca > 0, .018 * pw(ca, 7), d * pw(ca, 2.3)), back) + np.outer((h + l) / 2 * pw(sa, 2.7), [0, 1, 0]) for p, h, l, d in zip(P, hi, lo, dp)])
    ring = np.concatenate([[ring[0].mean(0) + (ring[0] - ring[0].mean(0)) * .3], ring, [ring[-1].mean(0) + (ring[-1] - ring[-1].mean(0)) * .2]]); v, n, f = grid(ring, closed=True); m = v.mean(0)
    if ((v - m) * n).sum() < 0: n, f = -n, f[:, ::-1]
    cy = v[f].mean(1); dark = cy[:, 1] < c[1] - .024 - .10 * (cy[:, 0] - c[0]); H.put("door-fr", "paint", (v, n, f[~dark])); H.put("door-fr", "gloss", (v, n, f[dark]))
    g = sg.Polygon([(-.088, -.030), (.060, -.040), (.082, -.020), (.084, .030), (.055, .058), (-.045, .062), (-.088, .045)]).buffer(-.012).buffer(.012); gc = c + back * .0195 + [0, .010, 0]; H.put("door-fr", "mirror", plate(g, lambda p, h: gc + p[:, :1] * out + p[:, 1:] * A([[0, 1., 0]]) + np.reshape(h, (-1, 1)) * back, .004, .0015, 2))
    H.put("door-fr", "gloss", tube(A([(.785, 1.098, -.800), (.820, 1.102, -.765), (.86, 1.112, -.715), (.90, 1.128, -.675)]), np.stack([oval(a_, b_, 20, 4) for a_, b_ in ((.075, .017), (.062, .016), (.050, .015), (.040, .013))]), up=(0, 1, 0)))
    sig = [c + (s_ - .5) * W * out - back * d_ + [0, y_, 0] for s_, d_, y_ in ((.30, .081, -.004), (.55, .079, .001), (.80, .068, .006), (.93, .046, .010))]; H.put("door-fr", "gloss", tube(even(A(sig), 20, False), oval(.0035, .005, 10), up=(0, 1, 0)))
    return dict(part="door-fr", center=gc.round(4).tolist())
MIRROR = mirror()
# aerial, wipers at rest
zf = np.linspace(1.665, 1.860, 20); topf = np.interp(zf, [1.665, 1.72, 1.80, 1.840, 1.860], [0, .012, .046, .052, 0]); by = np.interp(zf, S["roof"].P[S["roof"].P[:, 0] < .01][:, 2], S["roof"].P[S["roof"].P[:, 0] < .01][:, 1]) - .002; wf_ = .030 * np.sin(np.pi * np.clip((zf - 1.655) / .22, 0, 1)) ** .6
H.put("body", "gloss", face(grid(np.stack([np.c_[wf_ * np.cos(t), by + topf * np.sin(t) ** .8, zf] for t in np.linspace(0, np.pi, 13)], 1)), (0, 9, 1.75)), mirror=False)
for x0_, x1_ in ((.58, -.02), (.02, -.60)):
    x_ = np.linspace(x0_, x1_, 16); y_ = np.linspace(1.148, 1.166, 16); P = WS.at(A([WS.on([(abs(a), y, -1.2 + .2 * a * a), (abs(a), y + 1e-4, -1.2 + .2 * a * a)], n=2)[0] for a, y in zip(x_, y_)]), -.010); P[:, 0] = x_; H.put("body", "trim", tube(P, oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
# the rear one, lying to the left of the middle as one looks at the tail, over the black foot of the glass
q_ = lambda x, y, d: HA.at(HA.on([(abs(x), y, 2.2), (abs(x), y + 1e-4, 2.2)], n=2)[:1], d)[0] * [np.sign(x) if x else 1, 1, 1]
arm = A([q_(x, y, -d) for x, y, d in ((-.165, 1.262, .020), (-.08, 1.262, .024), (.02, 1.258, .020), (.15, 1.250, .012))]); H.put("body", "trim", tube(even(arm, 24, False), np.stack([oval(a, b, 12, 3) for a, b in zip(np.linspace(.009, .005, len(even(arm, 24, False))), np.linspace(.017, .008, len(even(arm, 24, False))))]), up=(0, 1, 0)), mirror=False)
ws_ = put("ws_low", 40); ws_[:, 0] = np.clip(ws_[:, 0], 0, 9); H.put("body", "trim", face(skin([ws_ + [0, .006, .035], ws_ + [0, -.022, .010], ws_ + [0, -.030, -.03]], 2), (0, 9, -1)))
# ---------------------------------------------------------------- wheels: five bright blades and five stubs on a dark dished disc, 18 in; the same sense of rotation on both sides
# Outlines are (up, back), as wheels.relief lays them: what is right in the picture is forward.
sc = 889.; w2 = lambda *p: ((A(p, float) - [960, 320]) / sc * [1, -1])[:, ::-1] * [1, -1]; RIM = .2286 + .0125
w1 = lambda *p: w2(*[(x + 640, y) for x, y in p]); under = [(474, 160), (424, 164), (384, 180), (349, 205), (331, 227), (302, 264), (284, 294)]; blade = sg.Polygon(w1((276, 290), (281, 262), (299, 215), (316, 187), (343, 167), (390, 131), (408, 122), (444, 134), *under))
ribs = so.unary_union([sg.LineString(w1(*under)).offset_curve(d).buffer(.0014, cap_style=2) for d in np.arange(.011, .058, .0085)])      # they follow the blade's lower edge
stub = sg.Polygon(w2((946, 104), (968, 98), (989, 150), (984, 164), (961, 126)))
def wheel(part, x, z, side):
    """Built as seen from the right; the left one is the same wheel turned round."""
    def put_(fin, m):
        v, n, f = (np.asarray(q) for q in m); H.put(part, fin, (v * [side, 1, side] + [x * side, TYRE / 2, z], n * [side, 1, side], f), mirror=False)
    disc = sg.Point(0, 0).buffer(RIM - .008, 72); dish = lambda q, k=0.: -.010 - .030 * np.clip(1 - np.hypot(*q.T) / .20, 0, 1) ** .8 + k; arms = so.unary_union([affinity.rotate(g, k * 72, origin=(0, 0)) for k in range(5) for g in (blade.buffer(.002), stub)]).intersection(disc.buffer(.002))
    for g_ in each(arms, 1e-5): put_("rim", (wheels.relief(g_, lambda q: dish(q, .010) + .004 * np.clip((np.hypot(*q.T) - .10) / .12, 0, 1), cell=.010, step=.006, wall=.012, draft=.10)))
    hole = affinity.rotate(sg.Polygon(w2((935, 128), (985, 165), (1000, 180), (965, 210), (925, 190), (918, 150))).buffer(-.004).buffer(.004), 0, origin=(0, 0)); holes = so.unary_union([affinity.rotate(hole, k * 72, origin=(0, 0)) for k in range(5)]).difference(arms.buffer(.003))
    for g_ in each(disc.difference(holes), 1e-5): put_("rimdark", (wheels.relief(g_, lambda q: dish(q, -.004), cell=.014, step=.009, wall=.02, draft=.05)))
    fins = so.unary_union([affinity.rotate(ribs, k * 72, origin=(0, 0)) for k in range(5)]).intersection(sg.Point(0, 0).buffer(RIM - .012, 60)).difference(arms.buffer(.004)).difference(holes.buffer(.002)).difference(sg.Point(0, 0).buffer(.052, 40))
    for g_ in each(fins, 5e-6): put_("rimdark", wheels.relief(g_, lambda q: dish(q, -.0005), cell=.02, step=.008, wall=.0035, draft=.05))
    put_("rim", wheels.orient(wheels.lathe(wheels.sharp([(RIM + .001, -.010), (RIM, -.001), (RIM - .003, .001), (RIM - .008, -.001), (RIM - .010, -.006), (RIM - .014, -.030)], .0015), 96), lambda V_: np.c_[V_[:, 0] * 0 + .6, V_[:, 1:]]))
    v2 = so.unary_union([sg.LineString(w2((948, 312), (986, 311))).buffer(.0042, cap_style=2), sg.LineString(w2((984, 311), (965, 345))).buffer(.0042, cap_style=2)]); put_("chrome", (wheels.relief(tidy(v2), lambda q: q[:, 0] * 0 - .022, cell=.01, step=.006, wall=.004)))
    put_("within", wheels.orient(wheels.lathe([(.001, -.075), (.215, -.075)], 32), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0])); rw = .1905; W_ = .235; hw = W_ / 2; r0 = .2286; half_ = [(r0 + .004, rw / 2 - .004), (r0 + .012, rw / 2 + .005), (r0 + .022, rw / 2 + .004), (r0 + .042, hw - .008), (r0 + .064, hw), (r0 + .072, hw - .0015), (r0 + .092, hw - .007), (TYRE / 2 - .016, hw - .012), (TYRE / 2 - .008, hw - .018), (TYRE / 2 - .003, hw - .030)]
    tread = [q for c in (.058, .020, -.020, -.058) for q in ((TYRE / 2, c + .0055), (TYRE / 2 - .007, c + .0045), (TYRE / 2 - .007, c - .0045), (TYRE / 2, c - .0055))]; prof = half_ + tread + [(r, -x_) for r, x_ in half_[::-1]]
    v, n, f = wheels.lathe(wheels.sharp(prof, .0012), 96); put_("rubber", wheels.orient((v + [-.012 - rw / 2 + .004, 0, 0], n, f), lambda V_: np.c_[V_[:, 0] * 0, V_[:, 1:]]))
PIV = {}
for e, z_, x_ in (("f", -AXLE, Sh.M["wf"][0]), ("r", AXLE, Sh.M["wr"][0])):
    for s_, n_ in ((1, "r"), (-1, "l")): wheel(f"wheel-{e}{n_}", x_, z_, s_)
    PIV[e] = (round(float(x_ - .10), 4), TYRE / 2, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, seats and dash behind dark glass
Pf = [(.80, -.93), (.80, .93), (.58, .95), (.58, 1.90), (.62, 2.18), (0, 2.25), (0, -2.10), (.60, -2.05), (.58, -1.92), (.58, -.95)]; H.put("body", "within", face(plate(sg.Polygon(Pf), lambda p, h: np.c_[p[:, 0], np.interp(p[:, 1], [-2.1, -1.2, 1.2, 1.9, 2.25], [.29, .205, .205, .345, .37]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.56, 24).intersection(sg.box(-.48, -.13, .48, .6).union(sg.box(-.6, .02, .6, .6))), lambda p, h: np.c_[.584 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + .352, p[:, 0] + z_], .004, 0, 1), (9, .35, z_)))
H.put("body", "within", block((0, .98, -.93), (1.36, .22, .34), .05), mirror=False)
for z_, x_, wd_ in ((.98, .36, .50), (1.78, .30, .46)): H.put("body", "within", block((x_, 1.02, z_), (wd_, .52, .14), .05))
# ---------------------------------------------------------------- the taxi of recipes/cars/vinfast_limo_taxi: plain shapes where its doors carry the company's sign and telephone number. Places from two photographs of taxis in Manila, 3 cm apart at most
if os.environ.get("CAR") == "vinfast_limo_taxi":
    def sticker(part, finish, y, z, w, h):
        """A bar with round ends, w long and h high, laid on the side with its middle at (y, z)."""
        c = pt((.9, y, z))[0]; d = nrm(pt((.9, y, z + .1))[0] - c); g = affinity.rotate(sg.box(-w / 2 + h * .3, -h / 2 + h * .3, w / 2 - h * .3, h / 2 - h * .3).buffer(h * .3), np.degrees(np.arctan2(d[1], d[0])), origin=(0, 0)); H.put(part, finish, B.cut(affinity.translate(g, *c), gap=0, inset=-.0009, radius=.0003, depth=.0006, cell=.03, step=.012))
    for finish, part, y, z, w, h in (("decal", "door-fr", .800, -.19, .15, .115), ("decal", "door-fr", .765, -.375, .27, .050), ("signal", "door-fr", .765, -.585, .125, .050), ("decal", "door-rr", .816, .675, .47, .060), ("decal", "door-rr", .890, .675, .40, .028)): sticker(part, finish, y, z, w, h)
B_mid = lambda y, z: float(B.at(pt((.002, y, z)))[0][2]); info = dict(pivots=PIV, mirror=MIRROR, front=round(B_mid(.507, -2.3) - .016, 4), rear=round(B_mid(.455, 2.4) - .006, 4)); (WORK / "body.json").write_text(json.dumps(info)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
print(sum(c.values()), "triangles before thinning", c)
