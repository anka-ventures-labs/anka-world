"""The outside: panels cut from the large surfaces along the traced lines, glass, lamps, handles, mouldings. trim.py goes on from here.
Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the car's own."""
import json, os, pickle
import numpy as np, shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import shape as Sh
from shape import A, AXLE, K, L, M, T, WORK, put, resample
from traces import PIECE
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, arch, block, bowl, cover, each, lamp, mirror, outline, panel, past, plate, raised, ridged, strip, tidy, tube
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); TYRE = .3556 + 2 * .165 * .65
B, HB, RF, WS = Skin(S["hull"], (.36, -1.60, 1.56)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"])
U, V = B.size; PAINT = dict(gap=.0036, cell=.012, step=.006); BACK = dict(back=.022)
def px(piece, *p, sk=B): v, x, y, s = PIECE[piece]; return sk.lay(K[v], A(p, float) / s + [x, y])
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
def level(y, u0=0., u1=1., n=80): return B.F.to(np.linspace(u0, u1, n) * Sh.LONG, np.full(n, float(y)))       # a level line round the hull: the base's second co-ordinate is the height itself
ln = {n: B.on(L[n]) for n in ("arch_f", "arch_r", "sill_hi", "sill_lo", "dA", "dB", "dC", "belt", "dlo_top", "gate", "glass_lo", "glass_up", "gate_lo", "lamp_r", "qs", "low_r", "fs", "lamp_fu", "lamp_fl", "gr_u", "gr_l", "bon_front", "bon_side", "pillar", "ws_side", "groove", "low_f")}
ln["arch_r"] = ln["arch_r"][~((ln["arch_r"][:, 1] < B.on(A([(.79, .262, 1.57), (.79, .263, 1.57)]), n=2)[0][1]) & (np.arange(200) > 150))]
for n, far, k in (("glass_lo", U, .03), ("glass_up", U, .06), ("gate_lo", U, .06), ("low_r", U, .16), ("bon_front", 0, .03), ("gr_u", 0, .04), ("gr_l", 0, .23), ("low_f", 0, .04)):      # the last hand's width is laid level to the middle
    q = ln[n]; q = q[np.abs(q[:, 0] - far) > k]; ln[n] = np.vstack([q, [(abs(far - k * .5), q[-1][1]), (abs(far - .001), q[-1][1])]])
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line]; i, j = (np.linalg.norm(q - A(p), axis=1).argmin() for p in (a, b)); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
end = lambda n, k: ln[n][k]; mid = lambda q, u: [(u, q[1])]
# Lines that are to meet were traced one by one: each of these ends is moved onto the other line's end, over the last few centimetres.
def join_(n, k, to, over=.05):
    q = ln[n]; q = q[::-1] if k else q; w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; q = q + (A(to) - q[0]) * np.clip(1 - w / over, 0, 1)[:, None] ** 2; ln[n] = q[::-1] if k else q
near = lambda n, p: ln[n][np.linalg.norm(ln[n] - A(p), axis=1).argmin()]
heel = B.on(A([(.80, .335, .765), (.80, .336, .765)]), n=2)[0]; q = ln["sill_hi"]; ln["sill_hi"] = q[q[:, 0] < heel[0]]; heel = ln["sill_hi"][-1]; q = ln["dC"]; ln["dC"] = np.vstack([q[q[:, 1] > heel[1] + .055], heel])
join_("belt", 0, end("dlo_top", 0)); join_("belt", 1, end("dlo_top", -1)); join_("dC", 0, end("belt", -1)); join_("bon_side", 1, end("belt", 0)); join_("bon_side", 0, end("lamp_fu", 0)); join_("lamp_fl", 1, end("lamp_fu", 0)); join_("lamp_fl", 0, end("lamp_fu", -1))
join_("dA", 0, near("belt", end("dA", 0))); join_("dB", 0, near("belt", end("dB", 0))); join_("sill_hi", 0, end("dA", -1)); join_("sill_hi", 1, end("dC", -1)); join_("dB", 1, near("sill_hi", end("dB", -1))); join_("ws_side", 1, end("pillar", -1)); join_("pillar", 0, near("bon_side", end("pillar", 0)))
join_("fs", 0, near("lamp_fl", end("fs", 0))); join_("fs", 1, near("arch_f", end("fs", -1))); join_("qs", 1, near("arch_r", end("qs", -1))); join_("qs", 0, near("lamp_r", end("qs", 0))); join_("gate_lo", 0, near("lamp_r", end("gate_lo", 0))); join_("glass_lo", 0, end("gate", -1)); join_("bon_front", 0, near("lamp_fu", end("bon_front", 0))); join_("gr_l", 0, end("gr_u", 0)); join_("groove", 0, end("gate", 0), .30)
gt = near("lamp_r", B.on(A([M["gt"], M["gt"] + [0, 1e-4, 0]]), n=2)[0]); gg = near("gate", B.on(A([M["gg"], M["gg"] + [0, 1e-4, 0]]), n=2)[0]); join_("glass_up", 0, gg)
# ---------------------------------------------------------------- painted panels
corner = end("dlo_top", 0); dlo = outline(ln["belt"], ln["dlo_top"][::-1]); tick = near("sill_hi", pt((.79, .29, -.725))[0]); tock = near("sill_lo", tick)
lr = ln["lamp_r"]; closed = sg.Polygon(lr).buffer(0); at_r = lambda p: np.linalg.norm(lr - A(p), axis=1).argmin()
def round_r(a, b, way):
    """Along the tail lamp's outline from a to b, `way` +1 or -1 in the order it was traced."""
    i, j = at_r(a), at_r(b); n = len(lr); k = [i]
    while k[-1] != j: k.append((k[-1] + way) % n)
    return lr[k]
front = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("dB", -1)), ln["dB"][::-1], seg("belt", end("dB", 0), end("dA", 0)))
rear_ = outline(ln["dB"], seg("sill_hi", end("dB", -1), end("dC", -1)), ln["dC"][::-1], seg("belt", end("dC", 0), end("dB", 0)))
wing = outline(ln["bon_side"], seg("belt", corner, end("dA", 0)), ln["dA"], seg("sill_hi", end("dA", -1), tick), [tock], seg("sill_lo", tock, end("sill_lo", 0)), seg("arch_f", end("arch_f", -1), end("fs", -1)), ln["fs"][::-1], seg("lamp_fl", end("fs", 0), end("lamp_fl", -1)))
quarter = outline([tick], seg("sill_hi", tick, end("dC", -1)), ln["dC"][::-1], ln["dlo_top"][::-1], seg("bon_side", corner, end("pillar", 0)), ln["pillar"], ln["ws_side"][::-1], ln["groove"][::-1], ln["gate"], [gt], round_r(gt, end("qs", 0), -1), ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", 0)), seg("sill_lo", end("sill_lo", -1), tock))
low_half = sg.box(-1, -9, 99, (end("dB", 0)[1] + end("dB", -1)[1]) / 2); round_low = lambda p: tidy(p.buffer(-.028).buffer(.028).intersection(low_half).union(p.difference(low_half)).buffer(1e-5)); f0, r0_ = front, rear_; front, rear_ = round_low(front), round_low(rear_)      # the doors' lower corners are round
front = tidy(front.union(f0.intersection(sg.Point(end("dB", -1)).buffer(.08))).buffer(1e-5)); rear_ = tidy(rear_.union(r0_.intersection(sg.Point(end("dB", -1)).buffer(.08))).buffer(1e-5)); wing = tidy(wing.union(f0.difference(front)).buffer(.0003).difference(front)); quarter = quarter.union(r0_.difference(rear_)).buffer(.0003).difference(rear_)
quarter = tidy(quarter.difference(closed.buffer(.001)))
rear = outline(ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", -1)), past(ln["low_r"], U, V), past(ln["gate_lo"], U, V)[::-1], round_r(end("gate_lo", 0), end("qs", 0), 1)).intersection(B.box())
gate = outline(ln["gate_lo"][:1], past(ln["gate_lo"], U, V), past(ln["glass_lo"], U, V)[::-1], [gt], round_r(gt, end("gate_lo", 0), 1)).intersection(B.box()); gate = tidy(gate.difference(closed.buffer(.001)))
hl = outline(ln["lamp_fu"], ln["lamp_fl"]); nose = outline(ln["fs"], seg("arch_f", end("fs", -1), end("arch_f", 0)), past(ln["low_f"], U, V), past(ln["bon_front"], U, V)[::-1], seg("lamp_fu", end("bon_front", 0), end("lamp_fu", -1)), seg("lamp_fl", end("lamp_fl", 0), end("fs", 0))).intersection(B.box())
grille = outline(ln["gr_u"], past(ln["gr_u"], U, V)[-1:], past(ln["gr_l"], U, V)[::-1]).intersection(B.box()); grille = grille.union(affinity.scale(grille, -1, 1, origin=(0, 0))).buffer(1e-5).buffer(-.012).buffer(.012).intersection(B.box())
fog = tidy(sg.Polygon(px("c2", (415,1180),(440,1120),(490,1040),(520,995),(550,982),(700,984),(722,990),(740,1025),(800,1090),(880,1180),(893,1192),(870,1215),(800,1240),(700,1238),(560,1225),(440,1205),(415,1190))), .006)
s_up, s_lo = px("c2", (880, 583), (1000, 562), (1150, 532), (1290, 498)), px("c2", (905, 655), (1050, 628), (1200, 600), (1310, 575)); s_up, s_lo = (np.vstack([[(p[0][0] + .05, p[0][1] + (p[0][1] - p[1][1]) * .3)], p, [(-.01, p[-1][1])]]) for p in (s_up, s_lo))
slot = tidy(sg.Polygon([*s_up, *s_lo[::-1]]).buffer(0).difference(hl.buffer(.003)).intersection(B.box()))
face_f = nose.difference(so.unary_union([grille, fog, slot, slot.buffer(.007).intersection(hl.buffer(.007))]))
def handle(piece, bar, bowl_):
    return tidy(sg.Polygon(px(piece, *bar)), .003), tidy(sg.Polygon(px(piece, *bowl_)), .012)
hF = handle("a2", [(735,632),(760,620),(820,611),(880,604),(905,607),(908,620),(885,636),(830,650),(780,656),(755,654),(737,641)], [(731,640),(745,615),(790,595),(840,588),(885,595),(910,615),(900,640),(870,665),(830,682),(790,675),(755,660)])
hR = handle("a2", [(1355,545),(1375,534),(1430,527),(1490,521),(1503,529),(1500,545),(1480,555),(1430,566),(1385,570),(1365,562)], [(1353,550),(1370,525),(1410,508),(1450,505),(1490,515),(1507,533),(1495,560),(1465,582),(1430,594),(1395,585),(1365,568)])
for part, door, (bar, cup) in (("door-fr", front, hF), ("door-rr", rear_, hR)):
    in_ = bowl(cup, .016, .020); panel(H, B, part, "paint", door.difference(cup), **PAINT, **BACK); H.put(part, "paint", B.cut(cup, gap=0, inset=in_, radius=.0004, depth=.001, cell=.005, step=.004)); b = bar.bounds; spine = [(b[0] + .004, (b[1] + b[3]) / 2), (b[2] - .004, (b[1] + b[3]) / 2)]
    ridged(H, B, part, "chrome", bar, spine, .004, .013, .016, cell=.006, step=.004)
panel(H, B, "body", "paint", wing, **PAINT, **BACK)
flap = sg.Point(B.on(A([M["fuel"], M["fuel"] + [0, 1e-4, 0]]), n=2)[0]).buffer(.089, 32)
panel(H, B, "body", "paint", quarter, mirror=False, **PAINT, **BACK); left = Heap(); panel(left, B, "body", "paint", quarter.difference(flap), mirror=False, **PAINT, **BACK); panel(left, B, "body", "paint", flap, mirror=False, gap=.003, cell=.014, step=.006)
for (p, f), ms in left.items():
    for v, n, t in ms: H.put(p, f, (v * [-1, 1, 1], n * [-1, 1, 1], t[:, ::-1]), mirror=False)
rings = lambda *p: [A(q.exterior.coords) for q in p if not q.is_empty and q.geom_type == "Polygon"]
# The rear bumper: one smooth skin of its own. The plate's recess and the scoop round each reflector are laid on it as plain even steps, with rows of triangles along every one of their edges, so that the light has nothing to break on; the reflector is a part by itself.
Q = Skin(S["bumper"]); UQ = Q.size[0]; onto = lambda q: Q.F.to(*Q.S.foot(B.at(q))[:2]); seal = tidy(sg.Polygon(onto(resample(np.c_[A(rear.exterior.coords), np.zeros(len(rear.exterior.coords))], 900)[:, :2]))).union(sg.box(UQ - .012, onto([[U, ln["low_r"][-1][1]]])[0][1], UQ, onto([[U, ln["gate_lo"][-1][1]]])[0][1])).buffer(.0005).buffer(-.0005).intersection(Q.box())
step_ = lambda t: (lambda c: c ** 3 * (c * (6 * c - 15) + 10))(np.clip(t, 0, 1)); pq = lambda *p: Q.lay(K["w1"], A(p, float)); (tx, ty), (cx, cy), (dx, dy) = px("d1", (545, 1442), (786, 1490), (655, 1640), sk=Q); top_ = lambda x: cy + (ty - cy) * step_((x - cx) / (tx - cx)); side_ = lambda y: cx + (dx - cx) * np.clip((cy - y) / (cy - dy), -.2, 1.2)
shelf, ledge = (lambda p: p[np.argsort(p[:, 0])])(pq((560, 1094), (640, 1104), (700, 1112), (780, 1117), (834, 1120))), (lambda p: p[np.argsort(p[:, 0])])(pq((560, 1242), (620, 1243), (700, 1237), (778, 1214), (822, 1180), (834, 1160))); out_ = min(shelf[0][0], ledge[0][0]); roll = lambda p, x: np.interp(x, p[:, 0], p[:, 1])
def sunk(q):
    """How far in the bumper lies: the flat for the plate, steep above, slanting at its sides, running out below; and the scoop for the reflector, which runs out towards the plate."""
    x, y = np.asarray(q).T; s = side_(y); return .015 * step_((x - s + .020) / .115) * step_((top_(x) + .004 - y) / .020) * step_((y - dy + .012) / .085) + .010 * step_((x - out_) / .040) * step_((s - .010 - x) / .170) * step_((roll(shelf, x) + .003 - y) / .020) * step_((y - roll(ledge, x) + .012) / .055)
HELD = []      # what is drawn evenly here and must not be thinned
def even_(*m):
    HELD.extend(A(q[0]) * [k, 1, 1] for q in m for k in (1, -1)); return m
xx, xr = np.linspace(cx - .02, UQ - .001, 40), np.linspace(out_ + .002, cx - .045, 40); rows = [np.c_[xx, top_(xx) + d] for d in (-.006, -.024, .012)] + [np.c_[xr, roll(shelf, xr) + d] for d in (-.007, -.025)] + [np.c_[xr, roll(ledge, xr) + d] for d in (.006, .024, .042)]; walls = []
H.put("body", "paint", *even_(Q.cut(seal, gap=.0036, step=.0075, cell=.0125, inset=sunk, along=rows, walls=walls))); H.put("body", "black", *walls); H.put("body", "within", Q.cut(seal.buffer(.004), gap=0, inset=.045, cell=.05, step=.03, radius=.001, depth=.002))
rr = tidy(sg.Polygon(pq((722, 1126), (738, 1127), (800, 1125), (818, 1127), (821, 1136), (812, 1163), (800, 1184), (780, 1199), (745, 1208), (690, 1214), (678, 1212), (677, 1203), (698, 1158), (708, 1137))), .009); H.put("body", "reflector", Q.cut(rr, gap=0, inset=lambda q: sunk(q) - .004, radius=.002, depth=.010, cell=.008, step=.004)); H.put("body", "black", Q.cut(rr.buffer(.0022), gap=0, inset=lambda q: sunk(q) - .0012, radius=.0006, depth=.006, cell=.008, step=.004))
panel(H, B, "body", "paint", gate, **{**PAINT, "cell": .010}, **BACK)
panel(H, B, "body", "paint", face_f, **{**PAINT, "cell": .010}, back=0)
# ---------------------------------------------------------------- bonnet, roof, spoiler
hs, hl_, hf, hp, hc = (HB.on(q) for q in (L["bon_side"], L["lamp_fu"], L["bon_front"], L["pillar"], L["cowl"])); uh, vh = HB.size; k0 = np.linalg.norm(hl_ - hf[0], axis=1).argmin(); k1 = np.linalg.norm(hs - hp[0], axis=1).argmin()
hood = outline(hl_[:k0][::-1], hs[:k1], hp, past(hc, uh, vh), past(hf, uh, vh)[::-1]).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.0036, cell=.014, step=.006, back=0)
H.put("body", "within", *[HB.cut(g, gap=0, inset=.030, cell=.05, step=.03, radius=.001, depth=.002) for g in each(HB.shrunk(hood, .012))])
rg, rt, re_, rk = RF.on(L["groove"]), RF.on(L["ws_top"][L["ws_top"][:, 0] > .001]), RF.on(L["roof_end"][:150]), RF.on(L["gate"][:88]); lip = RF.on(L["lip"][:-1]); ur, vr = RF.size
e0 = rg[0]; seam_ = panels.smooth(np.vstack([e0, e0 + [-.013, -.08], e0 + [-.019, -.20], [e0[0] - .019, .04], [e0[0] - .019, -.01]]), .05)      # seen so flat that 4 mm of the roof's height move it by 4 cm: laid straight across instead
top = outline(rg, rt, [(rt[-1][0], -.01)], seam_[::-1]).intersection(RF.box()); tail = outline(seam_, [(lip[-1][0], -.02)], lip[::-1], rk[::-1]).intersection(RF.box())
panel(H, RF, "body", "roof", top, gap=.004, cell=.02, step=.010, depth=.012, back=0); H.put("body", "paint", *even_(*[RF.cut(g, gap=.0035, cell=.022, step=.014, depth=.010, radius=.004) for g in each(tail)]))
H.put("body", "within", *[RF.cut(g, gap=0, inset=.030, cell=.06, step=.03, radius=.001, depth=.002) for g in each(RF.shrunk(top.union(tail).buffer(.002).intersection(RF.box()), .02).difference(sg.box(lip[-1][0] - .16, -9, 99, 9)))])
g_ = B.at(ln["groove"][1:-3], .004); H.put("body", "black", face(skin([g_ + [.010, .003, 0], g_ + [0, -.006, 0], g_ + [-.016, .002, 0]], 2), (0, 9, .5)))      # the black strip in the roof's groove
# the spoiler's rear face, down to the glass, with the third brake lamp in it
n_ = 60; a_ = RF.at(RF.on(L["lip"][:-1], n=n_), .0045); a_ = np.vstack([a_, [[0, *a_[-1][1:]]]]); gu = L["glass_up"][:232]; b_ = resample(np.vstack([gu, [[0, *gu[-1][1:]]]]), n_ + 1) + [0, .002, .0015]; b_[:, 0] = np.clip(b_[:, 0], 0, 9)
back_of = lambda t, d=0.: a_ * (1 - t) + b_ * t + [0, -.35 * d, d]
H.put("body", "paint", *even_(face(skin([back_of(0, -.003), back_of(.08), back_of(.35, .008), back_of(.7, .009), back_of(1., .004)], [1, 2, 2, 2]), (0, 1.3, 9))))
k_ = back_of(0)[:, 0] < .150; q0 = lambda t, d: back_of(t, d)[k_]; e_ = np.clip((.150 - back_of(0)[k_][:, 0]) / .03, 0, 1)[:, None] ** .5
r0, r1 = (lerp(q0(.55, .0120), q0(t, .0120), e_) for t in (.16, .90)); H.put("body", "brake", face(skin([r0, lerp(r0, r1, .5) + [0, 0, .0015], r1], 2), (0, 1.3, 9)))
# ---------------------------------------------------------------- windscreen and rear glass, with their black borders
_t, _l = WS.on(L["ws_top"][L["ws_top"][:, 0] > .001]), WS.on(L["cowl"][:-1]); ws = outline(WS.on(L["ws_side"]), _l, [(_l[-1][0], -.02), (_t[-1][0], -.02)], _t[::-1]).intersection(WS.box()); clear = WS.shrunk(ws, .042)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.003, radius=.001, depth=.010, cell=.03, step=.012, inset=.002, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
rs = outline(seg("gate", gg, end("gate", -1)), past(ln["glass_lo"], U, V), (lambda q: q + np.c_[0 * q[:, 0], np.clip((q[:, 0] - q[:, 0].min() - .02) * .1, -.004, .008)])(past(ln["glass_up"], U, V)[::-1])).intersection(B.box()); see = B.shrunk(rs, .090).buffer(.03).intersection(B.box())
panel(H, B, "body", "gloss", rs.difference(see), gap=.003, radius=.001, depth=.010, cell=.03, step=.012, inset=.002, back=0); panel(H, B, "body", "rearscreen", see.buffer(.001).intersection(B.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
# ---------------------------------------------------------------- side windows: painted frames, black moulding under the glass, black corner that carries the mirror
line_ = lambda q: np.vstack([q[0] + (q[0] - q[-1]) * .4, q, q[-1] + (q[-1] - q[0]) * .4])
glass_f = tidy(sg.Polygon(px("a2", (275,365),(300,335),(350,288),(400,245),(450,212),(500,185),(550,162),(600,145),(650,134),(700,128),(798,124),(812,220),(830,355),(850,502),(700,527),(600,543),(355,590),(279,602),(277,480))), .003)
glass_r = tidy(sg.Polygon(px("a2", (880,122),(1000,125),(1100,132),(1200,143),(1255,152),(1290,290),(1322,430),(1150,455),(962,488),(925,310))), .003); glass_q = tidy(sg.Polygon(px("a2", (1272,156),(1300,163),(1330,180),(1370,222),(1420,285),(1472,350),(1440,380),(1400,404),(1341,427),(1310,300))), .006)
cut_ = line_(np.vstack([end("dB", 0), px("a2", (835, 102))])); frames = dlo.buffer(-.0004)
sa = line_(px("a2", (273, 352), (278, 600))); left_of = sg.Polygon([*sa, sa[-1] - [1.2, 0], sa[0] - [1.2, 0]]).buffer(0); sail = tidy(frames.intersection(left_of), .002)
band = frames.difference(affinity.translate(sg.Polygon([*ln["belt"], ln["belt"][-1] + [0, .9], ln["belt"][0] + [0, .9]]).buffer(0), 0, .024)); band = tidy(band.difference(sail.buffer(.0005)))
rest = frames.difference(so.unary_union([sail, band]).buffer(.0004)); before = sg.Polygon([*cut_, cut_[-1] - [3, 0], cut_[0] - [3, 0]]).buffer(0)
seal_f, seal_r = glass_f.buffer(.006).intersection(rest), so.unary_union([glass_r, glass_q]).buffer(.016).buffer(-.010).intersection(rest)
for part, side, glasses, seal in (("door-fr", rest.intersection(before), [glass_f], seal_f), ("door-rr", rest.difference(before), [glass_r, glass_q], seal_r)):
    side = side.difference(sg.LineString(cut_).buffer(.0018)); panel(H, B, part, "paint", tidy(side.difference(seal), .001), gap=.0025, radius=.002, depth=.010, cell=.02, step=.008, back=.012)
    panel(H, B, part, "gloss", tidy(seal.difference(so.unary_union(glasses).buffer(-.0004))), gap=0, radius=.0008, depth=.008, cell=.02, step=.008, inset=.003, back=0)
    for g in glasses: panel(H, B, part, "tint", g.intersection(rest), gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0045, back=0)
    strip_ = band.intersection(before) if part == "door-fr" else band.difference(before); panel(H, B, part, "trim", tidy(strip_.difference(sg.LineString(cut_).buffer(.0018)), .001), gap=.002, radius=.003, depth=.010, cell=.02, step=.008, inset=-.003, back=.012)
panel(H, B, "door-fr", "trim", sail, gap=.002, radius=.002, depth=.010, cell=.02, step=.008, inset=.0005, back=.012)
# ---------------------------------------------------------------- the black mouldings low on the doors
mF = tidy(sg.Polygon([*px("e1", (1056, 1152), (1075, 1141), (1200, 1125), (1400, 1096), (1600, 1062), (1800, 1033)), *px("e2", (150, 1028), (311, 1010), (318, 1133), (150, 1142)), *px("e1", (1800, 1143), (1600, 1155), (1300, 1175), (1100, 1184), (1080, 1181), (1062, 1166))]), .003)
mR = tidy(sg.Polygon(px("e2", (322, 1009), (450, 996), (560, 991), (700, 996), (860, 1013), (890, 1022), (898, 1040), (880, 1070), (840, 1097), (780, 1107), (550, 1121), (329, 1132))), .004)
for part, m_ in (("door-fr", mF), ("door-rr", mR)): raised(H, B, part, "trim", m_, .007, .005, .010, cell=.014, step=.006)
# ---------------------------------------------------------------- grille: two slats, a wide smooth bar that carries the plate, four slats below it
H.put("body", "within", *[B.cut(g, gap=0, inset=.050, cell=.03, step=.02, radius=.001, depth=.002) for g in each(grille.buffer(.008).intersection(B.box()))])
def bar_(y0, y1): lo_, hi_ = level(y0, 0, .25), level(y1, 0, .25); return sg.Polygon([(-.02, lo_[0][1]), *lo_, *hi_[::-1], (-.02, hi_[0][1])]).buffer(0).intersection(B.shrunk(grille, .0005))
for y0, y1, fin, deep in ((.585, .5915, "grille_", .012), (.566, .5725, "grille_", .010), (.418, .556, "grille", .006), (.3985, .405, "grille_", .012), (.3725, .379, "grille_", .014), (.3465, .353, "grille_", .016), (.3205, .327, "grille_", .018)):
    p = bar_(y0, y1)
    for g in each(p, 1e-5):
        if fin == "grille": edge_ = g.union(affinity.scale(g, -1, 1, origin=(0, 0))).buffer(1e-5).boundary; H.put("body", fin, B.cut(g, gap=0, inset=lambda q, d=deep: d + .5 * np.clip(.030 - shapely.distance(shapely.points(q), edge_), 0, .030) ** 2 / .030, radius=.004, depth=.040, cell=.012, step=.007))
        else: H.put("body", "grille", B.cut(g, gap=0, inset=deep, radius=.0022, depth=.030, cell=.02, step=.010))
frame_ = grille.difference(B.shrunk(grille, .007)); H.put("body", "black", *[B.cut(g, gap=0, inset=.0015, radius=.002, depth=.045, cell=.012, step=.007) for g in each(frame_, 1e-6)])
# the slot under the bonnet's edge, a bright line in it, and the badge
H.put("body", "grille", *[B.cut(g, gap=0, inset=bowl(slot.union(affinity.scale(slot, -1, 1, origin=(0, 0))).buffer(1e-5), .016, .012), radius=.0008, depth=.006, cell=.007, step=.005) for g in each(slot)])
c_ = [px("c2", *q) for q in (((952, 612), (1050, 594), (1200, 566), (1281, 550)), ((952, 607), (1050, 588), (1200, 559), (1281, 542)))]; ch = tidy(sg.Polygon([*c_[0], *c_[1][::-1]]).buffer(.0010)); ridged(H, B, "body", "chrome", ch, lerp(c_[0], c_[1], .5), -.004, .001, .010, cell=.005, step=.003)
# ---------------------------------------------------------------- fog lamps in their black corners
eye = px("c2", (618, 1110))[0]; fb = bowl(fog, .030, .030); pot = sg.Point(eye).buffer(.0465, 32)
H.put("body", "trim", *[B.cut(g, gap=0, inset=lambda q: .002 + np.clip(fb(q), 0, None), radius=.002, depth=.012, cell=.008, step=.006, along=rings(fog.buffer(-.015), fog.buffer(-.030))) for g in each(fog.difference(pot))])
H.put("body", "black", B.cut(pot.difference(pot.buffer(-.005)), gap=0, inset=.014, radius=.001, depth=.030, cell=.006, step=.004)); lamp(H, B, "body", "silver", pot.buffer(-.004), lambda q: .040 - 9 * ((q - eye) ** 2).sum(1) + .0012 * np.abs((q[:, 0] / .008) % 1 * 2 - 1), .004); H.put("body", "lens", B.cut(pot.buffer(-.0045), gap=0, inset=lambda q: .015 + 2.2 * ((q - eye) ** 2).sum(1), radius=.001, depth=.002, cell=.012, step=.006))
# ---------------------------------------------------------------- headlamps, read from the enlarged photograph (j1)
j = lambda *p: tidy(sg.Polygon(px("j1", *p)), .003); inn = hl.buffer(-.0065).buffer(-.004).buffer(.004); lamp(H, B, "body", "black", hl.difference(inn.buffer(-.001)), .003, .008)
main = j((335,300),(345,250),(380,215),(430,205),(520,230),(640,295),(760,372),(860,418),(985,470),(975,560),(985,620),(1030,672),(960,690),(700,672),(560,655),(470,625),(400,520),(350,400)).intersection(inn.buffer(-.004)); turn = j((1000,478),(1060,470),(1200,555),(1262,590),(1180,640),(1068,672),(1040,665),(1005,600),(990,540)).intersection(inn.buffer(-.004))
m1, m2 = px("j1", (470, 390))[0], px("j1", (760, 480))[0]; r1 = lambda c: lambda q: np.hypot(*(q - c).T); facet = lambda q: .0012 * np.abs((q[:, 0] / .011) % 1 * 2 - 1); inn_ = bowl(inn, .010, .012)
lamp(H, B, "body", "silver", inn.difference(main).difference(turn), lambda q: .006 + np.clip(inn_(q), 0, None), .005)
def deep_(q): d1, d2 = r1(m1)(q), r1(m2)(q); return .016 + np.clip(bowl(main, .030, .022)(q), 0, None) + np.where(d1 < .070, .022 * (1 - (d1 / .070) ** 2), 0) + np.where(d2 < .075, .018 * (1 - (d2 / .075) ** 2), 0) + facet(q)
d_ = lambda c, r, r0=0.: sg.Point(c).buffer(r, 32).difference(sg.Point(c).buffer(r0, 32)) if r0 else sg.Point(c).buffer(r, 32)
lamp(H, B, "body", "silver", main.difference(d_(m1, .021)), deep_, .0045); lamp(H, B, "body", "beam", d_(m1, .0215).intersection(main), lambda q: .040 - .010 * np.sqrt(np.clip(1 - (r1(m1)(q) / .022) ** 2, 0, 1)), .003); raised(H, B, "body", "chrome", d_(m1, .026, .021).intersection(main), -.034, .001, .010)
m3 = px("j1", (1010, 555))[0]; lamp(H, B, "body", "silver", turn, lambda q: .016 + .5 * np.clip(bowl(turn, .028, .020)(q), 0, None) + .0010 * np.abs((q[:, 0] / .006) % 1 * 2 - 1), .004); lamp(H, B, "body", "turn-fr", d_(m3 + [-.022, .002], .015).intersection(turn.buffer(-.002)), .016, .003)
cover(H, B, "body", inn.buffer(-.0005), -.0008)
# ---------------------------------------------------------------- tail lamps, from the photograph behind on the right (d1)
fr_ = tidy(sg.Polygon(px("d1", (1000,945),(1050,932),(1150,920),(1250,913),(1350,913),(1366,930),(1358,985),(1338,1060),(1312,1120),(1283,1147),(1200,1147),(1130,1132),(1080,1092),(1040,1040),(1010,985))), .006); red = closed.buffer(-.0025); lamp(H, B, "body", "black", closed.difference(red), .003, .006)
low_ = px("d1", (1030, 1043), (1337, 1043)); way = (low_[1] - low_[0]); half = sg.Polygon([low_[0] - way, low_[1] + way, low_[1] + way - [0, 1], low_[0] - way - [0, 1]]).buffer(0); in_ = fr_.buffer(-.005); fb_ = bowl(in_, .022, .012); rib = lambda q: .0010 * np.abs((q[:, 1] / .007) % 1 * 2 - 1)
lamp(H, B, "body", "tail", red.difference(fr_), lambda q: .003 + np.clip(bowl(red, .008, .015)(q), 0, None), .0045); raised(H, B, "body", "silver", fr_.difference(in_), -.004, .001, .010)
up_ = in_.difference(half.buffer(.0015)); dn = in_.intersection(half.buffer(-.0015)); wb = px("d1", (1205, 1100))[0][0]; lamp(H, B, "body", "brake", up_, lambda q: .006 + fb_(q) * .8 + rib(q), .004); raised(H, B, "body", "silver", in_.intersection(half.buffer(.0015)).difference(half.buffer(-.0015)), -.005, .0008, .012)
lamp(H, B, "body", "reverse", dn.intersection(sg.box(wb, -9, 99, 9)), lambda q: .006 + fb_(q) + rib(q), .004); lamp(H, B, "body", "turn-rr", dn.intersection(sg.box(-9, -9, wb - .001, 9)), lambda q: .006 + fb_(q) + rib(q), .004); cover(H, B, "body", red, -.0004)

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "half.pkl", "wb")); c = {}
    for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
    print(sum(c.values()), c)
