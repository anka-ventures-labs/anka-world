"""The van's outside: panels cut from the large surfaces, glass, lamps, bumpers, wheels. Writes WORK/body.pkl and WORK/body.json. Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the van's own.
CAR=vinfast_ecvan_taxi adds the bands and plain shapes of the taxi company's delivery van."""
import json, os, pickle
import numpy as np, shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import marks, shape as Sh
from shape import A, AXLE, K, L, WORK, half, resample
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, arch, block, bowl, cover, each, lamp, mirror, outline, panel, plate, raised, ridged, tidy, tube, word
from vehicles.shapes import ease, even, face, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); TYRE = .3556 + 2 * .175 * .80; RIM = .1778
B, HB, RF, WS = Skin(S["hull"], (.62, -1.60, 1.70)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"]); U, V = B.size; PAINT = dict(gap=.004, cell=.014, step=.007)
VIEW = dict(q1="v0", q2="v0", q3="v7", q4="v7", q5="v11", q6="v11", q7="v11", q8="v11")
def px(q, *p, sk=B): return sk.lay(K[VIEW[q]], [getattr(marks, q)(*r) for r in p])
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
calm = lambda q, w=.04: panels.smooth(q, w)
ln = dict(groove=calm(B.on(Sh.GROOVE[4:])), dA=calm(B.on(L["dA"])), dB=calm(B.on(L["dB"])[3:], .02), arch_f=calm(B.on(L["arch_f"])), arch_r=calm(B.on(L["arch_r"])), sill=B.on(np.c_[np.full(60, .83), np.interp(np.linspace(-1.1, 1.1, 60), [-1.1, 1.1], [.266, .284]), np.linspace(-1.1, 1.1, 60)]), gate=calm(B.on(L["gate"])), foot=calm(B.on(half("gate_foot")), .1), bump_f=calm(B.on(half("bump_f")), .02),
    bon=calm(B.on(half("bon_front")), .06), bon_s=calm(B.on(Sh.BON)), ws=calm(B.on(half("ws_side"))), window=B.on(L["window"]))
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line]; i, j = (np.linalg.norm(q - A(p), axis=1).argmin() for p in (a, b)); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
end = lambda n, k: ln[n][k]; mid = lambda y, z: pt((.002, y, z))[0]
def level(q, u, gap=.05):
    """The last hand's width laid level to the van's middle."""
    q = q[np.abs(q[:, 0] - u) > gap]; return np.vstack([q, [(u, q[-1][1])]])
by_u = lambda q: q[np.argsort(q[:, 0])].T
# ---------------------------------------------------------------- where the panels end
turn_ = pt((.752, 1.628, 1.70))[0]; gate_g = ln["gate"][np.abs(ln["gate"][:, 1] - pt((.635, 1.618, 1.822))[0][1]).argmin()]; gy = gate_g[1]
# Read from a flat angle a seam bends with every millimetre of the side. The door's stand upright, and its window has straight edges and round corners.
def upright(q, y0):
    p = B.at(q); k = p[:, 1] > y0; z = np.polyval(np.polyfit(p[k, 1], p[k, 2], 1), p[:, 1]); w = np.clip((p[:, 1] - y0 + .12) / .12, 0, 1); w = w * w * (3 - 2 * w); p[:, 2] = p[:, 2] * (1 - w) + z * w; return calm(B.on(p, n=len(p)), .02)
ln["dA"], ln["dB"] = upright(ln["dA"], .40), upright(ln["dB"], .55); ln["window"] = B.on(A([(.8, 1.172, -.765), (.78, 1.40, -.612), (.77, 1.622, -.462), (.77, 1.626, -.20), (.77, 1.622, .062), (.79, 1.40, .042), (.81, 1.214, .024), (.8, 1.195, -.40), (.8, 1.172, -.765)]), n=300)
ln["groove"] = np.vstack([ln["groove"][ln["groove"][:, 0] < turn_[0]], [turn_], [gate_g]]); foot = level(ln["foot"], U); ln["bump_f"] = calm(level(ln["bump_f"], 0.), .05); ln["bon"] = level(ln["bon"], 0.)
win = tidy(sg.Polygon(ln["window"]), .028); pillar = A(win.buffer(.050).exterior.coords); pillar = pillar[(pillar[:, 0] < win.centroid.x) & (pillar[:, 1] > win.bounds[1] + .05) & (pillar[:, 1] < end("groove", 0)[1] - .02)]; pillar = calm(pillar[np.argsort(pillar[:, 1])], .02)
over_door = seg("groove", pillar[-1] + [.03, .03], end("dB", 0)); door = outline(ln["dA"][::-1], pillar, over_door, ln["dB"])
sill_y = lambda u: np.interp(u, *by_u(ln["sill"])); at_sill = lambda q: [(q[0], sill_y(q[0]))]; dl = end("dB", -1); corner = end("ws", 0); feet = B.on(A(Sh.measured("lines")["foot_side"]["at"]), n=60)
wing = outline(at_sill(dl), [dl], ln["dA"][::-1], [corner], [end("bon_s", 0)], ln["bon_s"], ln["bon"][ln["bon"][:, 0] < end("bon_s", -1)[0]], ln["bump_f"][::-1], ln["arch_f"], at_sill(end("arch_f", -1))).intersection(B.box())
flank = outline(at_sill(dl), [dl], ln["dB"][::-1], seg("groove", end("dB", 0), gate_g), seg("gate", gate_g, end("gate", -1)), feet, ln["arch_r"][::-1], at_sill(end("arch_r", 0))).intersection(B.box())
gate = outline(seg("gate", gate_g, end("gate", -1)), foot, [(U + .02, foot[-1][1]), (U + .02, gy)]).intersection(B.box()); over_gate = seg("gate", end("gate", 0), gate_g); cap_t = outline([gate_g, (U + .02, gy), (U + .02, V + .02), (over_gate[0][0], V + .02)], over_gate[:-1]).intersection(B.box())
rail = outline([corner], ln["ws"], [(end("ws", -1)[0], V + .02), (over_gate[0][0], V + .02)], over_gate, seg("groove", gate_g, over_door[0]), pillar[::-1], [end("dA", 0)]).intersection(B.box())      # the windscreen's post and the rail over the groove, in one
lampf = tidy(sg.Polygon(px("q1", (482, 1040), (508, 1012), (640, 1010), (655, 1020), (664, 1050), (664, 1112), (648, 1152), (604, 1182), (572, 1172), (545, 1135), (510, 1090))), .012)
lampr = tidy(sg.Polygon(px("q4", (24, 690), (165, 690), (185, 700), (192, 750), (190, 900), (175, 980), (150, 1030), (128, 1037), (24, 1033))), .008); flap = tidy(sg.Polygon(px("q4", (298, 885), (318, 861), (375, 857), (392, 872), (396, 1030), (380, 1048), (318, 1054), (300, 1040))), .008)
hb = sg.Polygon(px("q4", (812, 812), (820, 806), (850, 806), (856, 815), (856, 848), (848, 855), (818, 850), (812, 842))).bounds; handle = affinity.scale(sg.box(*hb).buffer(-.012).buffer(.012), 1.0, .8)
# ---------------------------------------------------------------- stamped fields: on the side behind the door, fading out below, on the tailgate, and round the plate
fs = B.on(L["field"], n=120); side_f = tidy(sg.Polygon(np.vstack([fs, [(fs[-1][0] - .06, fs[-1][1] - .18), (fs[0][0] + .06, fs[-1][1] - .18)]])), .02)
whole = lambda q: tidy(sg.Polygon([*q, (U + .4, q[-1][1]), (U + .4, q[0][1])]), .045); gate_f = whole(px("q3", (640, 245), (1080, 245), (1145, 265), (1160, 300), (1155, 500), (1130, 570), (1010, 685), (940, 703), (640, 692))); fl = px("q3", (690, 1040), (1070, 1090), (1062, 1186), (800, 1262), (690, 1262)); plate_f = whole(fl)
def sunk(p, deep, wide):
    b = p.boundary; shapely.prepare(p); return lambda q: deep * ease(np.clip(shapely.distance(shapely.points(q), b) / wide, 0, 1)) * shapely.contains_xy(p, q[:, 0], q[:, 1])
f1, f2, f3 = sunk(side_f, .007, .030), sunk(gate_f, .008, .030), sunk(plate_f, .005, .05); side_in = lambda q: f1(q) * ease(np.clip((q[:, 1] - fs[-1][1]) / .22, 0, 1)); gate_in = lambda q: f2(q) + f3(q) * ease(np.clip(1 - (q[:, 1] - fl[-1][1]) / .25, 0, 1)); rings = lambda p, w: [A(p.buffer(-k * w).exterior.coords) for k in (.02, .25, .5, .75, 1)]
panel(H, B, "door-fr", "paint", door.difference(win).difference(handle), **PAINT); panel(H, B, "body", "paint", wing.difference(lampf), **PAINT); panel(H, B, "body", "paint", rail, **PAINT)
fk = {**PAINT, "inset": side_in, "along": [*B.along, *[q[q[:, 1] > fs[-1][1]] for q in rings(side_f, .030)]]}; panel(H, B, "body", "paint", flank.difference(lampr), mirror="left", **fk); panel(H, B, "body", "paint", flank.difference(lampr).difference(flap), mirror=False, **fk); panel(H, B, "body", "paint", flap, mirror=False, **{**PAINT, "gap": .003})
panel(H, B, "body", "paint", gate, **{**PAINT, "cell": .012, "inset": gate_in, "along": rings(gate_f, .030)}); panel(H, B, "body", "paint", cap_t, **PAINT)
lamp(H, B, "door-fr", "black", handle, bowl(handle, .022, .012), .006); hb = handle.bounds; raised(H, B, "door-fr", "gloss", tidy(sg.box(hb[0] + .006, (hb[1] + hb[3]) / 2 - .002, hb[2] - .006, hb[3] - .006), .004), .004, .003, .016)
uh, vh = HB.size; bl, bs, wl = calm(HB.on(half("bon_front")), .06), HB.on(Sh.BON), HB.on(half("ws_low")); bs = bs[:np.linalg.norm(bs - bl[0], axis=1).argmin() + 1]; bl = np.vstack([bl[bl[:, 1] > .05], [(bl[-1][0], -.02)]])
hood = outline(bs, bl, [(wl[-1][0] + .006, -.02)], wl[::-1] + [.006, 0]).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.004, cell=.016, step=.008); lip = HB.at(bl[:-1:3], .003); H.put("body", "black", face(skin([lip, lip + [0, -.012, .006], lip + [0, -.030, .050]], 2), (0, .7, -9)))
panel(H, RF, "body", "roof", RF.box(), gap=0, cell=.022, step=.012, depth=.004, radius=.0005, back=0)
# ---------------------------------------------------------------- glass
ws = outline(WS.on(half("ws_side")), WS.on(half("ws_top")), [(WS.on(half("ws_top"))[-1][0], -.02), (WS.on(half("ws_low"))[-1][0], -.02)], WS.on(half("ws_low"))[::-1]).intersection(WS.box()); clear = WS.shrunk(ws, .040)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.003, radius=.001, depth=.006, cell=.03, step=.012, inset=.001, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0012, back=0)
pane = tidy(win.buffer(-.022, join_style=1).buffer(-.02).buffer(.02)); panel(H, B, "door-fr", "gloss", win.buffer(-.001).difference(pane), gap=.002, radius=.0015, depth=.008, cell=.03, step=.010, inset=.003, back=0); panel(H, B, "door-fr", "tint", pane.buffer(.0005), gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0042, back=0)
# ---------------------------------------------------------------- behind: lamps of three fields in a red frame, badge, bar, name
def cell(*p): return tidy(sg.Polygon(px("q4", *p)), .005).intersection(lampr.buffer(-.006))
cells = [cell((35, 706), (155, 706), (166, 720), (166, 795), (158, 803), (35, 803)), cell((38, 815), (160, 815), (168, 820), (166, 897), (38, 897)), cell((38, 918), (164, 918), (160, 960), (140, 1005), (125, 1014), (38, 1014))]; rib = lambda q: .0015 * np.abs((q[:, 1] / .008) % 1 * 2 - 1); boxes = [bowl(c, .022, .010, rib) for c in cells]
lamp(H, B, "body", "tail", lampr.buffer(-.0008).difference(so.unary_union(cells)), .001, .006); lamp(H, B, "body", "silver", so.unary_union(cells[1:]).buffer(.0005), lambda q: np.maximum(boxes[1](q), boxes[2](q)), .005); lamp(H, B, "body", "tail", cells[0].buffer(.0005), boxes[0], .005)
for name, k, r in (("brake", 0, .012), ("turn-rr", 1, .010), ("reverse", 2, .010)): lamp(H, B, "body", name, tidy(cells[k].buffer(-r), .006), lambda q, k=k: boxes[k](q) - .004, .005)
cover(H, B, "body", lampr.buffer(-.002), .0015)
def badge(tips, notch, foot_, x):
    """The V: two blades that meet at the foot, and the ridge along one. x: how far out its tips are; the others are heights."""
    m = 0 if tips[0] < U / 2 else U; g = lambda d, y: (m + d if m == 0 else m - d, y); t, n, f = tips[1], notch[1], foot_[1]; return tidy(sg.Polygon([g(-.004, n), g(x - .012, t), g(x, t + .001), g(x - .006, t - .020), g(.012, f + .010), g(-.004, f)])), [g(x - .005, t - .004), g(0, (n + f) / 2)]
gx = lambda n: pt(Sh.X[n])[0]; ridged(H, B, "body", "chrome", *badge(gx("bt_r"), gx("bf") + [0, .034], gx("bf"), .050), .007, .016)
h1, h2, kx = gx("ht_r"), gx("hb_r"), gx("key"); H.put("body", "gloss", B.cut(tidy(sg.box(h1[0], h2[1], U + .01, h1[1]), .003).intersection(B.box()), gap=0, inset=lambda q: -.004 - .030 * np.clip((q[:, 1] - h2[1]) / (h1[1] - h2[1]), 0, 1) ** .7, radius=.003, depth=.036, cell=.012, step=.008)); raised(H, B, "body", "chrome", sg.Point(U, kx[1]).buffer(.013, 24).intersection(B.box()), .004, .002, .008)
word(H, B, "name", "chrome", "EC VAN", *B.beam(K["v7"].place, np.vstack([K["v7"].sight(marks.q3(*p)) for p in ((1040, 1440), (1205, 1448))])), .030, .0036, .003)
# ---------------------------------------------------------------- the nose: lamps, the bright line through them, the V
deep = bowl(lampf, .035, .020); lamp(H, B, "body", "black", lampf.buffer(.001), lambda q: .003 + deep(q), .006); eye = px("q1", (607, 1118))[0]; disc = lambda r, r0=0.: (sg.Point(eye).buffer(r, 36).difference(sg.Point(eye).buffer(r0, 36)) if r0 else sg.Point(eye).buffer(r, 36)).intersection(lampf.buffer(-.005))
raised(H, B, "body", "silver", disc(.058, .050), -.014, .002, .02); raised(H, B, "body", "silver", disc(.050, .034), -.022, .002, .02); lamp(H, B, "body", "beam", disc(.0335), lambda q: .020 + .012 * ((q - eye) ** 2).sum(1) / .0335 ** 2, .005); lamp(H, B, "body", "turn-fr", tidy(sg.Polygon(px("q1", (520, 1020), (636, 1018), (645, 1030), (645, 1040), (505, 1040))).intersection(lampf.buffer(-.006)), .003), .012, .006)
br = px("q1", (683, 1048), (655, 1050), (600, 1054), (500, 1066), (400, 1072), (330, 1073)); br = calm(np.vstack([br, [(pt((.055, .90, -1.79))[0][0], br[-1][1])]]), .03); H.put("body", "drl", B.cut(sg.LineString(br).buffer(.0055, cap_style=2), gap=0, inset=-.006, radius=.002, depth=.012, cell=.012, step=.006)); cover(H, B, "body", lampf.buffer(-.004).difference(sg.LineString(br).buffer(.007)), .0005)
v1, v2 = px("q1", (308, 1040), (270, 1150)); ridged(H, B, "body", "chrome", *badge(v1, v2 + [0, .036], v2, .050), .007, .016)
# ---------------------------------------------------------------- bumpers, dark, standing out from the body
m_y = lambda y, z: mid(y, z)[1]; twin = lambda p: p.union(affinity.scale(p, -1, 1, origin=(0, 0))).buffer(1e-5)
db_f = outline(ln["bump_f"], [(-.02, m_y(.285, -1.80))], pt((.35, .285, -1.78), (.60, .285, -1.74), (.72, .290, -1.68), (.80, .300, -1.57)), [end("arch_f", 0) - [0, .20], end("arch_f", 0)]).intersection(B.box()); by = lambda q: np.interp(q[:, 0], *by_u(ln["bump_f"])); field = tidy(sg.Polygon([(-.02, m_y(.612, -1.8)), *pt((.60, .600, -1.74), (.66, .560, -1.73), (.60, .535, -1.75)), (-.02, m_y(.535, -1.8))]), .004).intersection(B.box())
slots = [sg.box(-.02, m_y(y, -1.8) - .007, pt((x, y, -1.76))[0][0], m_y(y, -1.8) + .007).intersection(B.box()) for y, x in ((.375, .40), (.345, .37))]; fog = sg.Point(pt((.60, .375, -1.74))[0]).buffer(.040, 24); fd = bowl(fog, .024, .010); out_f = lambda q: -.018 * ease(np.clip((by(q) - q[:, 1]) / .045, 0, 1)) * ease(np.clip((q[:, 1] - m_y(.265, -1.8)) / .06, .35, 1)) * ease(np.clip((end("arch_f", 0)[0] - q[:, 0]) / .14, 0, 1)); steps = lambda q, *d: [q - [0, k] for k in d]      # flush where it meets the arch
H.put("body", "trim", B.cut(tidy(db_f.difference(so.unary_union(slots))), gap=0, cell=.012, step=.008, radius=.003, depth=.03, along=steps(ln["bump_f"], .003, .022, .045), inset=lambda q: out_f(q) + np.clip(fd(q), 0, None) * shapely.contains_xy(fog, q[:, 0], q[:, 1])))
for g in slots: H.put("body", "within", B.cut(g.buffer(.006).intersection(B.box()), gap=0, inset=-.006, cell=.03, step=.015, radius=.001, depth=.002))
H.put("body", "gloss", B.cut(field, gap=0, inset=lambda q: out_f(q) - .0015, cell=.02, step=.01, radius=.001, depth=.004)); raised(H, B, "body", "black", fog.buffer(-.012), .008, .002, .012)
edge_r = np.vstack([foot, feet]); ey = lambda q: np.interp(q[:, 0], *by_u(edge_r)); db_r = outline(foot[::-1], feet, [feet[-1] - [0, .035]], pt((.800, .275, 1.66), (.745, .262, 1.78), (.62, .258, 1.87), (.35, .255, 1.915)), [(U + .02, m_y(.255, 1.92))]).intersection(B.box())
out_r = lambda q: -.027 * ease(np.clip((ey(q) - q[:, 1]) / .030, 0, 1)) * np.interp(q[:, 1], [m_y(.255, 1.9), m_y(.30, 1.9), m_y(.345, 1.9)], [.25, .62, 1.]) * ease(np.clip((q[:, 0] - end("arch_r", -1)[0]) / .10, 0, 1)) - .001
H.put("body", "trim", B.cut(db_r, gap=0, cell=.012, step=.008, radius=.003, depth=.05, along=steps(edge_r[np.argsort(edge_r[:, 0])], .003, .015, .030), inset=out_r)); ref = tidy(sg.Polygon(pt((.395, .342, 1.9), (.578, .338, 1.88), (.580, .312, 1.88), (.398, .316, 1.9))), .002); H.put("body", "reflector", B.cut(ref, gap=0, inset=lambda q: out_r(q) - .002, radius=.001, depth=.006, cell=.02, step=.008))
xs = np.linspace(.001, .74, 24)
for e, y, ends in ((-1, .285, [-1.80, -1.77, -1.62]), (1, .262, [1.915, 1.90, 1.76])): z_ = np.interp(xs, [0, .5, .74], ends); H.put("body", "trim", face(skin([np.c_[xs, np.full(24, y), z_], np.c_[xs, np.full(24, y - .020), z_ - e * .05], np.c_[xs * .9, np.full(24, .26), np.full(24, e * 1.50)]], 2), (0, -9, e * 1.7)))
# ---------------------------------------------------------------- arches, sill, mirrors, wipers
down = lambda p, y: A([p[0], min(y, p[1]), p[2]]); af, ar = B.at(ln["arch_f"][::3], .001), B.at(ln["arch_r"][::3], .001); arch(H, np.vstack([[down(af[0], .30)], af, [down(af[-1], .25)]]), af, -AXLE, TYRE / 2, .50); arch(H, np.vstack([[down(ar[0], .25)], ar, [down(ar[-1], .30)]]), ar, AXLE, TYRE / 2, .50)
sl = B.at(ln["sill"], .002); sl = sl[(sl[:, 2] > af[-1][2]) & (sl[:, 2] < ar[0][2])]; sl = resample(sl[np.argsort(sl[:, 2])], 50); H.put("body", "trim", face(skin([sl + [0, .004, 0], sl + [-.010, -.012, 0], sl + [-.05, -.020, 0], sl + [-.16, -.022, 0]], 2), (4, -4, 0)))
MIRROR = mirror(H, "door-fr", (.955, 1.265, -.665), .150, .185, .075, foot=(.800, 1.175, -.655), cap="trim", low="trim", square=5.)
on_ws = lambda *p: A([WS.at(WS.on([(abs(x), y, -.95), (abs(x), y + 1e-4, -.95)], n=2)[:1], -d)[0] * [np.sign(x) if x else 1, 1, 1] for x, y, d in p])
for q in (((-.56, 1.175, .010), (-.30, 1.190, .016), (-.02, 1.195, .016), (.10, 1.185, .012)), ((.08, 1.195, .016), (.30, 1.190, .014), (.56, 1.178, .010))): H.put("body", "trim", tube(even(on_ws(*q), 20, False), oval(.005, .009, 8), up=(0, 1, 0)), mirror=False)
wl_ = half("ws_low")[::4]; H.put("body", "trim", face(skin([wl_ + [0, .008, .020], wl_ + [0, -.016, .004], wl_ + [0, -.024, -.03]], 2), (0, 9, -1)))
# ---------------------------------------------------------------- wheels: black pressed steel, 14 in
PIV = {}
for e, z_ in (("f", -AXLE), ("r", AXLE)):
    for s_, n_ in ((1, "r"), (-1, "l")):
        for fin, m in [*wheels.pressed(RIM, holes=12, size=(.0085, .0085), at=.73, nuts=5), ("rubber", wheels.tread(.175, TYRE / 2, RIM, .127))]: v, n, f = (np.asarray(q) for q in m); H.put(f"wheel-{e}{n_}", fin, (v * [s_, 1, s_] + [.812 * s_, TYRE / 2, z_], n * [s_, 1, s_], f), mirror=False)
    PIV[e] = (.750, TYRE / 2, z_)
# ---------------------------------------------------------------- what nobody looks at: floor, wells, dash, seats, and a wall behind them
H.put("body", "within", face(plate(sg.Polygon([(.74, -.90), (.74, .92), (.50, .94), (.50, 1.60), (.60, 1.66), (0, 1.80), (0, -1.70), (.58, -1.60), (.50, -1.56), (.50, -.92)]), lambda p, h: np.c_[p[:, 0], np.full(len(p), .235) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))
for z_ in (-AXLE, AXLE): H.put("body", "within", face(plate(sg.Point(0, 0).buffer(.46, 24).intersection(sg.box(-.40, -.07, .40, .55)), lambda p, h: np.c_[.504 + np.reshape(h, -1) * np.ones(len(p)), p[:, 1] + TYRE / 2, p[:, 0] + z_], .004, 0, 1), (9, .3, z_)))
H.put("body", "within", block((0, 1.05, -.72), (1.30, .22, .34), .05), mirror=False); H.put("body", "within", block((.36, 1.10, .13), (.46, .72, .14), .06)); H.put("body", "within", face(plate(sg.box(-.74, .30, .74, 1.66).buffer(-.05).buffer(.05), lambda p, h: np.c_[p, .24 + np.reshape(h, -1) * np.ones(len(p))], .01, 0, 1), (0, 1, -9)), mirror=False)
# ---------------------------------------------------------------- the company's two bands, and plain shapes in place of its sign, words and telephone number, all read in v0
if os.environ.get("CAR") == "vinfast_ecvan_taxi":
    painted = {"body": so.unary_union([flank.difference(lampr), wing.difference(lampf), rail]).buffer(-.004), "door-fr": door.difference(win).difference(handle).buffer(-.004)}; lay = dict(gap=0, radius=.0003, depth=.0006, cell=.012, step=.007)
    amber = ((640, 90), (905, 82), (880, 230), (830, 390), (690, 725), (860, 1000), (1140, 1410), (1155, 1450), (890, 1495), (780, 1340), (600, 1100), (480, 900), (375, 780), (415, 672), (530, 640), (545, 420), (600, 210)); lime = ((-90, 100), (355, 95), (300, 250), (60, 262), (10, 330), (-40, 420), (-165, 720), (80, 710), (60, 810), (250, 1050), (500, 1390), (620, 1550), (320, 1585), (200, 1440), (-20, 1130), (-120, 940), (-230, 780), (-215, 700), (-60, 330))
    for fin, g in (("band", amber), ("lime", lime)):
        g = sg.Polygon(px("q2", *g)).buffer(0).difference(win.buffer(.004))
        for part, p in painted.items():
            for q in each(tidy(g.intersection(p)), 1e-4): H.put(part, fin, B.cut(q, inset=lambda r: side_in(r) - .0014, **lay))
    def sticker(part, finish, a, b, high):
        """A bar with round ends between two places of the photograph."""
        q = px("q2", a, b); d = q[1] - q[0]; w = np.linalg.norm(d); g = affinity.rotate(sg.box(-w / 2 + high * .3, -high * .2, w / 2 - high * .3, high * .2).buffer(high * .3), np.degrees(np.arctan2(d[1], d[0])), origin=(0, 0)); H.put(part, finish, B.cut(affinity.translate(g, *q.mean(0)), inset=lambda r: side_in(r) - .0024, **lay))
    for r in (("body", "dark", (690, 335), (1095, 300), .125), ("body", "band", (1180, 460), (1560, 430), .125), ("body", "decal", (915, 805), (1195, 780), .07), ("door-fr", "decal", (180, 1000), (470, 975), .055), ("door-fr", "decal", (60, 980), (190, 965), .13)): sticker(*r)
info = dict(pivots=PIV, mirror=MIRROR, front=round(float(B.at([mid(.445, -1.8)])[0][2]) - .024, 4), rear=round(float(B.at([mid(.80, 1.92)])[0][2]) + .004, 4)); (WORK / "body.json").write_text(json.dumps(info)); pickle.dump(dict(H), open(WORK / "body.pkl", "wb")); c = {}
for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
print(sum(c.values()), "triangles before thinning", c)
