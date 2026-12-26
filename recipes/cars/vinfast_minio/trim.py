"""Second half of the outside, after body.py: the front's black band with lamps, bumpers, sills, arches, mirrors, wheels, underside. Writes WORK/body.pkl and WORK/body.json."""
from body import *
# ---------------------------------------------------------------- the front's black band, a bright bar and the V on it, round lamps under the bonnet's lip
panel(H, B, "body", "gloss", band, gap=.003, radius=.003, depth=.012, cell=.012, step=.006, inset=.002, back=0)
bar_f = tidy(sg.Polygon(px("z", (632, 186), (520, 196), (400, 203), (260, 208), (192, 210), (165, 222), (62, 340), (88, 344), (175, 264), (215, 248), (330, 245), (520, 238), (632, 230)))); ridged(H, B, "body", "chrome", bar_f, px("z", (630, 204), (520, 213), (400, 221), (260, 225), (200, 227), (172, 240), (80, 336)), .007, .017)
vt, vb, vn = px("m", (1490, 712), (1388, 905), (1388, 850)); ridged(H, B, "body", "chrome", *badge(vt, vn[1], vb[1], .044), .007, .015)
deep = bowl(hl, .045, .020); lamp(H, B, "body", "black", hl.buffer(.0015), lambda q: .003 + deep(q), .005); eye = px("n", (1108, 668))[0]; disc = lambda r, r0=0.: sg.Point(eye).buffer(r, 40).difference(sg.Point(eye).buffer(r0, 40)) if r0 else sg.Point(eye).buffer(r, 40)
inside = hl.buffer(-.004); raised(H, B, "body", "silver", disc(.060, .056).intersection(inside), -.012, .002, .02); lamp(H, B, "body", "drl", disc(.056, .043).intersection(inside), .016, .004); raised(H, B, "body", "silver", disc(.043, .031).intersection(inside), -.024, .002, .02)
lamp(H, B, "body", "beam", disc(.0305).intersection(inside), lambda q: .022 + .012 * ((q - eye) ** 2).sum(1) / .0305 ** 2, .004); lamp(H, B, "body", "turn-fr", disc(.075, .069).intersection(inside).intersection(sg.box(-9, -9, 99, eye[1] - .03)), .014, .005); cover(H, B, "body", inside, .0005)
# ---------------------------------------------------------------- arches: the paint turns in, and a dark tunnel behind it
def arch(z0, edge, own):
    """edge: the opening down to the floor; own: the painted part of it, which alone turns in."""
    n = 96; o = resample(own, n); inn = o + [-.012, 0, 0]; inn[:, 1:] += nrm(A([.266, z0]) - o[:, 1:]) * .010; H.put("body", "paint", face(skin([o - [.002, 0, 0], inn], 2), (.74, .266, z0))); o = resample(edge, n); inn = o + [-.012, 0, 0]; inn[:, 1:] += nrm(A([.266, z0]) - o[:, 1:]) * .010; back = inn + [-.05, 0, 0]; tun = np.c_[np.full(n, .44), lerp(back[:, 1:], A([[.266, z0]]), .02)]
    H.put("body", "within", face(skin([inn, back, tun], [2, 3]), (.6, .266, z0)))
foot = lambda p, y: p + [0, 0, 0] if abs(p[1] - y) < .01 else A([p[0], y, p[2]])
af_, ar_ = B.at(ln["arch_f"][::3], .001), B.at(ln["arch_r"][::3], .001)
arch(-AXLE, np.vstack([[foot(af_[0], .24) - [.02, 0, 0]], af_, [foot(af_[-1], .22)]]), af_); arch(AXLE, np.vstack([[foot(ar_[0], .22)], ar_, [foot(ar_[-1], .27) - [.02, 0, 0]]]), ar_)
# sill: a dark ledge under the door that draws in to the floor
z = np.linspace(L["arch_f"][-1][2] - .004, L["arch_r"][0][2] + .004, 60); at = lambda n, k: np.interp(z, L[n][np.argsort(L[n][:, 2]), 2], L[n][np.argsort(L[n][:, 2]), k]); sx, sy, lx, ly = at("sill_hi", 0), at("sill_hi", 1), at("sill_lo", 0), at("sill_lo", 1)
rows = [np.c_[sx - .012, sy + .008, z], np.c_[sx - .001, sy + .001, z], np.c_[sx + .001, sy - .010, z], np.c_[lerp(sx, lx, .35), (sy + ly) / 2, z], np.c_[lx, ly + .010, z], np.c_[lx - .012, ly, z], np.c_[lx - .10, ly - .004, z]]
H.put("body", "trim", face(skin(rows[:3], [2, 2]), (6, 1.2, 0)), face(skin(rows[2:6], [3, 3, 2]), (6, .2, 0)), face(skin(rows[5:], [2]), (3, -2, 0)))
# ---------------------------------------------------------------- bumpers
ym = lambda y, z: pt((.002, y, z))[0][1]; lowf = pt((.20, .235, -1.55), (.45, .235, -1.50), (.62, .24, -1.42), (.70, .248, -1.375)); af = foot(af_[0], .25)
dark_f = outline(ln["arch_f"][:1], bf, [(-.02, ym(.235, -1.55))], lowf, pt(af)).intersection(B.box())
# Its openings, off the brightened head-on photograph: a plain panel for the plate, four staggered columns of upright slots on either side of it, rows of them below, small square ones under the upper edge.
slots = []
for k in range(1, 19):
    top_, low_ = (95, [405, 385, 357, 285][k - 15]) if k >= 15 else (330, 428)
    for y in np.arange(top_ + 23.5 * (k % 2), low_, 47): slots.append((1037 + 28.7 * k, y + 12, .0036, .0085))
slots += [(1037 + 59.5 * (k + .3), 77, .0048, .0044) for k in range(8)]
at_ = px("h", *[(x, y) for x, y, _, _ in slots]); holes = so.unary_union([sg.box(x - a, y - b, x + a, y + b) for (x, y), (_, _, a, b) in zip(at_, slots)])
H.put("body", "trim", B.cut(tidy(dark_f.difference(holes)), gap=0, cell=.012, step=.007, radius=.0008, depth=.012, inset=-.004)); H.put("body", "within", B.cut(tidy(holes.buffer(.03).buffer(-.02)).intersection(B.box()), gap=0, inset=.012, cell=.03, step=.02, radius=.001, depth=.002))
ar = foot(ar_[-1], .28); lowr = pt((.70, .275, 1.36), (.60, .262, 1.45), (.45, .255, 1.51), (.20, .25, 1.545)); dark_r = outline(ln["bump_r"][:1], past(ln["bump_r"], U, V), [(U + .02, ym(.25, 1.55))], lowr[::-1], pt(ar), ln["arch_r"][-2:]).intersection(B.box())
well = tidy(sg.Polygon([*pt((.30, .535, 1.55), (.285, .36, 1.55)), *pt((.24, .32, 1.55)), (U + .02, ym(.32, 1.55)), (U + .02, ym(.54, 1.55))]), .01).intersection(B.box()); both_w = well.union(affinity.scale(well, -1, 1, origin=(U, 0))).buffer(1e-5); wb_ = bowl(both_w, .012, .025)
H.put("body", "trim", B.cut(dark_r, gap=0, cell=.012, step=.007, radius=.004, depth=.03, inset=lambda q: -.004 + np.clip(wb_(q), 0, None) * shapely.contains_xy(both_w, q[:, 0], q[:, 1]), along=[A(q.exterior.coords) for q in (well, well.buffer(-.0125), well.buffer(-.025))]))
rr = tidy(sg.Polygon(px("i", (122, 1361), (132, 1342), (352, 1335), (352, 1352))), .002); raised(H, B, "body", "reflector", rr, .006, .0015, .008)
# the car's name, right of the middle. g1 looks at it from the left, so its places are taken as they are. 
wa, wb = B.beam(K["g1"].place, K["g1"].sight(A([(962, 795), (1190, 772)]) / 1.7 + [660, 820])); word(H, B, "name", "chrome", "MINIO GREEN", wa, wb, .018, .0021, .002)
# ---------------------------------------------------------------- mirrors, black, on a foot at the window's front corner
def mirror():
    o1, d1, o2, d2 = K["k3"].place, K["k3"].sight([K3((1600, 495))])[0], K["k5"].place, K["k5"].sight([(622, 722)])[0]; t = np.linalg.lstsq(np.c_[d1, -d2], o2 - o1, rcond=None)[0]; c = ((o1 + d1 * t[0]) + (o2 + d2 * t[1])) / 2 * [-1, 1, 1]; c[0] = .815
    out, back = nrm(A([1., .0, .16])), nrm(A([-.16, 0, 1.])); s = np.r_[0, .03, .08, .18, .35, .55, .72, .86, .95, 1.]; W = .165
    hi, lo = np.interp(s, [0, .08, .35, .7, .9, 1], [.040, .058, .064, .058, .042, .022]), np.interp(s, [0, .3, .7, 1], [.040, .046, .042, .020]); dp = np.interp(s, [0, .1, .4, .8, 1], [.045, .062, .068, .056, .030]); P = c + (s[:, None] - .5) * W * out + np.c_[s * 0, (hi - lo) / 2, s * 0]
    a = np.linspace(0, 2 * np.pi, 56, endpoint=False); ca, sa = np.cos(a), np.sin(a); pw = lambda v, p: np.sign(v) * np.abs(v) ** (2 / p); ring = np.stack([p + np.outer(np.where(ca > 0, .015 * pw(ca, 7), d * pw(ca, 2.3)), back) + np.outer((h + l) / 2 * pw(sa, 2.7), [0, 1, 0]) for p, h, l, d in zip(P, hi, lo, dp)])
    ring = np.concatenate([[ring[0].mean(0) + (ring[0] - ring[0].mean(0)) * .3], ring, [ring[-1].mean(0) + (ring[-1] - ring[-1].mean(0)) * .2]]); v, n, f = grid(ring, closed=True); m = v.mean(0)
    if ((v - m) * n).sum() < 0: n, f = -n, f[:, ::-1]
    dark = v[f].mean(1)[:, 1] < c[1] - .016; H.put("door-fr", "gloss", (v, n, f[~dark])); H.put("door-fr", "trim", (v, n, f[dark]))
    g = sg.Polygon([(-.072, -.026), (.048, -.034), (.066, -.018), (.067, .024), (.044, .046), (-.036, .049), (-.072, .036)]).buffer(-.010).buffer(.010); gc = c + back * .0165 + [0, .008, 0]; H.put("door-fr", "mirror", plate(g, lambda p, h: gc + p[:, :1] * out + p[:, 1:] * A([[0, 1., 0]]) + np.reshape(h, (-1, 1)) * back, .004, .0015, 2))
    r = A([.640, 1.085, c[2] + .01]); H.put("door-fr", "trim", tube(A([r, lerp(r, c - [.05, .035, 0], .5), c - [.045, .035, 0]]), np.stack([oval(a_, b_, 20, 4) for a_, b_ in ((.050, .018), (.040, .015), (.034, .013))]), up=(0, 1, 0))); return dict(part="door-fr", center=gc.round(4).tolist())
MIRROR = mirror()
# aerial and wiper
fin = A(Sh._X["fin"]); zf = np.linspace(fin[2] - .115, fin[2] + .030, 20); by = np.interp(zf, S["roof"].P[S["roof"].P[:, 0] < .01][:, 2], S["roof"].P[S["roof"].P[:, 0] < .01][:, 1]) - .002; topf = np.interp(zf, [zf[0], zf[0] + .04, fin[2] - .012, fin[2] + .008, zf[-1]], [0, .016, .054, .056, 0]); wf_ = .026 * np.sin(np.pi * np.clip((zf - zf[0] + .008) / .165, 0, 1)) ** .6
H.put("body", "gloss", face(grid(np.stack([np.c_[wf_ * np.cos(t), by + topf * np.sin(t) ** .8, zf] for t in np.linspace(0, np.pi, 13)], 1)), (0, 9, fin[2])), mirror=False)
def on_ws(*p): return A([WS.at(WS.on([(abs(x), y, -.9), (abs(x), y + 1e-4, -.9)], n=2)[:1], -d)[0] * [np.sign(x) if x else 1, 1, 1] for x, y, d in p])
for q in (((-.44, 1.015, .010), (-.20, 1.030, .016), (.02, 1.035, .016), (.14, 1.020, .012)), ((.02, 1.036, .016), (.16, 1.028, .012), (.30, 1.000, .010))): H.put("body", "trim", tube(even(on_ws(*q), 20, False), oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
w_ = L["ws_low"][L["ws_low"][:, 0] > .001][::6]; H.put("body", "trim", face(skin([w_ + [0, .008, .030], w_ + [0, -.016, .006], w_ + [0, -.024, -.03]], 2), (0, 9, -1)))
# ---------------------------------------------------------------- wheels: black pressed steel, 13 in, eight slots and four nuts
def wheel(part, x, z, side):
    """Built as seen from the right; the left one is the same wheel turned round."""
    def put_(fin, m):
        v, n, f = (np.asarray(q) for q in m); H.put(part, fin, (v * [side, 1, side] + [x * side, TYRE / 2, z], n * [side, 1, side], f), mirror=False)
    R0 = .1651; slot = affinity.scale(sg.Point(.118, 0).buffer(1, 16), .0085, .019); holes = so.unary_union([affinity.rotate(slot, k * 45 + 11, origin=(0, 0)) for k in range(8)]); r_ = lambda q: np.hypot(*q.T)
    dish = lambda q: np.interp(r_(q), [0, .026, .030, .050, .062, .085, .100, .130, .142, .152], [-.030, -.030, -.038, -.040, -.036, -.020, -.017, -.022, -.034, -.040]); put_("rimdark", wheels.relief(sg.Point(0, 0).buffer(.152, 72).difference(holes), dish, cell=.007, step=.006, wall=.010, draft=.05))
    put_("rimdark", wheels.orient(wheels.lathe(wheels.sharp([(R0 + .010, -.006), (R0 + .009, .002), (R0 + .003, .003), (R0 - .002, -.003), (.158, -.016), (.152, -.040), (.150, -.060)], .0015), 72), lambda V_: np.c_[V_[:, 0] * 0 + .6, V_[:, 1:] * -1])); put_("metal", wheels.orient(wheels.lathe([(.001, -.022), (.016, -.022), (.021, -.026), (.022, -.034)], 28), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0]))
    for k in range(4): a = np.radians(k * 90 + 20); c = A([np.cos(a), np.sin(a)]) * .043; put_("metal", wheels.relief(sg.Point(c).buffer(.0085, 3), lambda q: q[:, 0] * 0 - .028, cell=.01, step=.006, wall=.012))
    put_("within", wheels.orient(wheels.lathe([(.001, -.085), (.155, -.085)], 32), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:] * 0])); rw, hw = .118, .155 / 2; half_ = [(R0 + .004, rw / 2 - .003), (R0 + .012, rw / 2 + .005), (R0 + .022, rw / 2 + .005), (R0 + .040, hw - .006), (R0 + .058, hw), (R0 + .065, hw - .0015), (R0 + .080, hw - .006), (TYRE / 2 - .014, hw - .009), (TYRE / 2 - .007, hw - .014), (TYRE / 2 - .002, hw - .023)]
    tread = [q for c in (.036, .012, -.012, -.036) for q in ((TYRE / 2, c + .0045), (TYRE / 2 - .006, c + .0036), (TYRE / 2 - .006, c - .0036), (TYRE / 2, c - .0045))]; v, n, f = wheels.lathe(wheels.sharp(half_ + tread + [(r, -x_) for r, x_ in half_[::-1]], .0012), 84); put_("rubber", wheels.orient((v + [-rw / 2 - .002, 0, 0], n, f), lambda V_: np.c_[V_[:, 0] * 0, V_[:, 1:]]))
PIV = {}
for e, z_, x_ in (("f", -AXLE, .712), ("r", AXLE, .716)):
    for s_, n_ in ((1, "r"), (-1, "l")): wheel(f"wheel-{e}{n_}", x_, z_, s_)
    PIV[e] = (round(x_ - .06, 4), TYRE / 2, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, seats and dash behind the glass
Pf = [(.66, -.72), (.66, .72), (.44, .74), (.44, 1.36), (.50, 1.42), (0, 1.48), (0, -1.46), (.50, -1.40), (.44, -1.36), (.44, -.74)]; H.put("body", "within", face(plate(sg.Polygon(Pf), lambda p, h: np.c_[p[:, 0], np.interp(np.abs(p[:, 1]), [.8, 1.5], [.21, .27]) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.42, 24).intersection(sg.box(-.34, -.05, .34, .5)), lambda p, h: np.c_[.444 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + .266, p[:, 0] + z_], .004, 0, 1), (9, .27, z_)))
H.put("body", "within", block((0, .90, -.66), (1.16, .20, .30), .05), mirror=False); H.put("body", "within", block((.29, .99, .30), (.42, .60, .13), .06)); H.put("body", "within", block((.27, .93, 1.02), (.44, .50, .12), .05))
# the taxi of recipes/cars/vinfast_minio_taxi: plain shapes where its sides carry the company's sign and telephone number, placed as on the photographed one
if os.environ.get("CAR") == "vinfast_minio_taxi":
    def sticker(part, finish, crop, a, b, high):
        """A bar with round ends between two places of a photograph."""
        q = px(crop, a, b); d = q[1] - q[0]; w = np.linalg.norm(d); g = affinity.rotate(sg.box(-w / 2 + high * .3, -high * .2, w / 2 - high * .3, high * .2).buffer(high * .3), np.degrees(np.arctan2(d[1], d[0])), origin=(0, 0)); H.put(part, finish, B.cut(affinity.translate(g, *q.mean(0)), gap=0, inset=-.0009, radius=.0003, depth=.0006, cell=.03, step=.012))
    sticker("body", "decal", "a", (995, 1020), (1430, 1018), .045); sticker("body", "signal", "a", (870, 1020), (940, 1020), .052); sticker("door-fr", "decal", "b", (650, 914), (872, 910), .038); sticker("door-fr", "signal", "b", (886, 908), (976, 906), .038); sticker("door-fr", "decal", "b", (540, 880), (640, 870), .075)
B_mid = lambda y, z: float(B.at(pt((.002, y, z)))[0][2]); info = dict(pivots=PIV, mirror=MIRROR, front=round(B_mid(.47, -1.5) - .010, 4), rear=round(B_mid(.43, 1.5) - .004, 4)); (WORK / "body.json").write_text(json.dumps(info)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
print(sum(c.values()), "triangles before thinning", c)
