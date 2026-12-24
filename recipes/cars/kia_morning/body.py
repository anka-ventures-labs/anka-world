"""The outside: panels cut from the large surfaces along the traced lines, glass, lamps, grilles, handles. trim.py goes on from here.
Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the car's own."""
import json, os, pickle
import numpy as np, shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import shape as Sh
from shape import A, AXLE, DITCH, K, L, M, T, WORK, put, resample
from marks import SIDE
from traces import PIECE
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, arch, block, bowl, cover, each, lamp, mirror, outline, panel, past, plate, raised, ridged, strip, tidy, tube
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); TYRE = .4064 + 2 * .195 * .45
PIECE = {**PIECE, "z1": ("k8", 1290, 640, 5), "z2": ("k8", 900, 940, 2.4), "z3": ("k14", 1390, 420, 3.6)}
B, HB, RF, WS = Skin(S["hull"], (.36, -1.60, 1.50)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"])
U, V = B.size; PAINT = dict(gap=.0036, cell=.012, step=.006); BACK = dict(back=.022)
def px(piece, *p, sk=B): v, x, y, s = PIECE[piece]; return sk.lay(K[v], A(p, float) / s + [x, y], flip=SIDE[v] < 0)
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
def level(y, u0=0., u1=1., n=80): return B.F.to(np.linspace(u0, u1, n) * Sh.LONG, np.full(n, float(y)))
ln = {n: B.on(L[n]) for n in ("arch_f", "arch_r", "sill_hi", "sill_lo", "dA", "dB", "dC", "belt", "dlo_top", "glass_side", "glass_lo", "glass_up", "gate_lo", "lamp_ri", "lamp_ro", "qs", "low_r", "fs", "lamp_fu", "lamp_fl", "slim_u", "slim_l", "gr_u", "gr_l", "bon_front", "bon_side", "pillar", "ws_side", "low_f")}
ln["ditch"] = B.on(DITCH); t = A(T["lamp_r"]["k12"]); t = t[np.linalg.norm(t - K["k12"].project([M["tl"]])[0], axis=1).argmin():]; ln["lamp_ro"] = B.lay(K["k12"], t[np.linspace(0, len(t) - 1, 160).astype(int)]); ln["lamp_fl"] = B.lay(K["k6"], A(T["lamp_fl"]["k6"])[::3]); ln["vent"] = B.lay(K["k6"], A(T["vent"]["k6"])[::3])
for n, far, k in (("glass_lo", U, .03), ("glass_up", U, .04), ("gate_lo", U, .03), ("low_r", U, .04), ("bon_front", 0, .04), ("slim_u", 0, .04), ("slim_l", 0, .04), ("gr_u", 0, .05), ("gr_l", 0, .05), ("low_f", 0, .05)):      # the last hand's width is laid level to the middle
    q = ln[n]; q = q[np.abs(q[:, 0] - far) > k]; ln[n] = np.vstack([q, [(abs(far - k * .5), q[-1][1]), (abs(far - .001), q[-1][1])]])
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line]; i, j = (np.linalg.norm(q - A(p), axis=1).argmin() for p in (a, b)); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
end = lambda n, k: ln[n][k]
def join_(n, k, to, over=.05):
    """Lines that are to meet were traced one by one: an end is moved onto the other line, over the last few centimetres."""
    q = ln[n]; q = q[::-1] if k else q; w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; q = q + (A(to) - q[0]) * np.clip(1 - w / over, 0, 1)[:, None] ** 2; ln[n] = q[::-1] if k else q
near = lambda n, p: ln[n][np.linalg.norm(ln[n] - A(p), axis=1).argmin()]
heel = B.on(A([(.79, .322, .745), (.79, .323, .745)]), n=2)[0]; q = ln["sill_hi"]; ln["sill_hi"] = q[q[:, 0] < heel[0]]; heel = ln["sill_hi"][-1]; q = ln["dC"]; ln["dC"] = np.vstack([q[q[:, 1] > heel[1] + .055], heel])
q = ln["dlo_top"]; u0, u1 = (B.on(A([(.6, 1.40, z), (.6, 1.401, z)]), n=2)[0][0] for z in (-.30, .78)); m = (q[:, 0] > u0) & (q[:, 0] < u1) & (q[:, 1] > q[:, 1].max() - .12); c = np.polyfit(q[m, 0] - u0, q[m, 1], 3); k = np.clip(np.minimum(q[:, 0] - u0, u1 - q[:, 0]) / .12, 0, 1) * m; ln["dlo_top"] = np.c_[q[:, 0], q[:, 1] * (1 - k) + np.polyval(c, q[:, 0] - u0) * k]      # the rain visors of the photographed car put a wave into it
join_("belt", 0, end("dlo_top", 0)); join_("belt", 1, end("dlo_top", -1)); join_("dC", 0, end("belt", -1)); join_("bon_side", 0, end("lamp_fu", 0)); join_("bon_side", 1, near("ws_side", end("bon_side", -1))); join_("lamp_fl", 1, end("lamp_fu", 0)); join_("lamp_fl", 0, end("lamp_fu", -1)); join_("pillar", 0, near("ws_side", end("pillar", 0))); join_("pillar", 1, near("dlo_top", end("pillar", -1)))
join_("dA", 0, near("belt", end("dA", 0))); join_("dB", 0, near("belt", end("dB", 0))); join_("sill_hi", 0, end("dA", -1)); join_("sill_hi", 1, end("dC", -1)); join_("dB", 1, near("sill_hi", end("dB", -1)))
join_("lamp_ro", 0, end("lamp_ri", -1)); join_("lamp_ro", 1, end("lamp_ri", 0)); join_("glass_side", 1, near("lamp_ri", end("glass_side", -1))); join_("ditch", 0, end("ws_side", 0)); join_("ditch", 1, end("glass_side", 0)); join_("glass_up", 0, end("glass_side", 0))
join_("fs", 0, near("lamp_fl", end("fs", 0))); join_("fs", 1, near("arch_f", end("fs", -1))); join_("qs", 1, near("arch_r", end("qs", -1))); join_("qs", 0, near("lamp_ro", end("qs", 0))); join_("gate_lo", 0, end("lamp_ri", -1)); join_("bon_front", 0, near("lamp_fu", end("bon_front", 0))); join_("gr_l", 0, end("gr_u", 0))
tu = near("lamp_ri", end("glass_lo", 0)); join_("glass_lo", 0, tu); ps, pt_, bs = end("pillar", 0), end("pillar", -1), end("bon_side", -1)
# ---------------------------------------------------------------- painted panels
corner = end("dlo_top", 0); dlo = outline(ln["belt"], ln["dlo_top"][::-1]); lr = np.vstack([ln["lamp_ri"], ln["lamp_ro"]]); closed = sg.Polygon(lr).buffer(0); tick = near("sill_hi", pt((.77, .29, -.70))[0]); tock = near("sill_lo", tick)
front = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("dB", -1)), ln["dB"][::-1], seg("belt", end("dB", 0), end("dA", 0)))
rear_ = outline(ln["dB"], seg("sill_hi", end("dB", -1), end("dC", -1)), ln["dC"][::-1], seg("belt", end("dC", 0), end("dB", 0)))
low_half = sg.box(-1, -9, 99, (end("dB", 0)[1] + end("dB", -1)[1]) / 2); round_low = lambda p: tidy(p.buffer(-.028).buffer(.028).intersection(low_half).union(p.difference(low_half)).buffer(1e-5)); f0, r0_ = front, rear_; front, rear_ = round_low(front), round_low(rear_)      # the doors' lower corners are round
front = tidy(front.union(f0.intersection(sg.Point(end("dB", -1)).buffer(.08))).buffer(1e-5)); rear_ = tidy(rear_.union(r0_.intersection(sg.Point(end("dB", -1)).buffer(.08))).buffer(1e-5))
wing = outline(ln["bon_side"], seg("ws_side", bs, ps), ln["pillar"], seg("dlo_top", pt_, corner), seg("belt", corner, end("dA", 0)), ln["dA"], seg("sill_hi", end("dA", -1), tick), [tock], seg("sill_lo", tock, end("sill_lo", 0)), seg("arch_f", end("arch_f", -1), end("fs", -1)), ln["fs"][::-1], seg("lamp_fl", end("fs", 0), end("lamp_fl", -1)))
quarter = outline([tick], seg("sill_hi", tick, end("dC", -1)), ln["dC"][::-1], seg("dlo_top", end("dlo_top", -1), pt_), ln["pillar"][::-1], seg("ws_side", ps, end("ws_side", 0)), ln["ditch"], ln["glass_side"], seg("lamp_ro", end("lamp_ro", -1), end("qs", 0)), ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", 0)), seg("sill_lo", end("sill_lo", -1), tock)); quarter = quarter.union(r0_.difference(rear_)).buffer(.0003).difference(rear_); wing = tidy(wing.union(f0.difference(front)).buffer(.0003).difference(front)); quarter = tidy(quarter.difference(closed.buffer(.001)))
rear = outline(ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", -1)), past(ln["low_r"], U, V), past(ln["gate_lo"], U, V)[::-1], seg("lamp_ro", end("lamp_ro", 0), end("qs", 0))).intersection(B.box())
gate = outline(ln["gate_lo"][:1], past(ln["gate_lo"], U, V), past(ln["glass_lo"], U, V)[::-1], seg("lamp_ri", tu, end("lamp_ri", -1))).intersection(B.box()); gate = tidy(gate.difference(closed.buffer(.001)))
hl = outline(ln["lamp_fu"], ln["lamp_fl"]); nose = outline(ln["fs"], seg("arch_f", end("fs", -1), end("arch_f", 0)), past(ln["low_f"], U, V), past(ln["bon_front"], U, V)[::-1], seg("lamp_fu", end("bon_front", 0), end("lamp_fu", -1)), seg("lamp_fl", end("lamp_fl", 0), end("fs", 0))).intersection(B.box())
both = lambda p: p.union(affinity.scale(p, -1, 1, origin=(0, 0))).buffer(1e-5)
grille = both(outline(past(ln["gr_u"], U, V), past(ln["gr_l"], U, V)[::-1]).intersection(B.box())).buffer(-.010).buffer(.010).intersection(B.box())
on_ = lambda q: np.vstack([q[0] + nrm(q[0] - q[12]) * .07, q]); slim = both(outline(past(on_(ln["slim_u"]), U, V), past(on_(ln["slim_l"]), U, V)[::-1]).intersection(B.box())).difference(hl.buffer(.002)).difference(sg.box(hl.bounds[0] + .06, -9, 9, 9)).intersection(B.box())      # up to the lamp
vent = tidy(sg.Polygon(ln["vent"]), .006); rib = tidy(sg.Polygon([*px("e2", (765, 1212), (800, 1228), (900, 1218), (925, 1215)), *px("e2", (925, 1232), (900, 1236), (800, 1250), (765, 1262))])).difference(so.unary_union([grille, vent]).buffer(.0005))
face_f = nose.difference(so.unary_union([grille, slim, vent, rib]).buffer(.0025).buffer(-.0025)); face_f = both(face_f).buffer(-.002).buffer(.002).intersection(B.box())
def bits(finish, g, **k):
    """Every piece of a shape in one finish, without a gap."""
    H.put("body", finish, *[B.cut(q, gap=0, **k) for q in each(tidy(g), 1e-6)])
def handle(bar, c, r): return tidy(sg.Polygon(px("a2", *bar)), .004), sg.Point(px("a2", c)[0]).buffer(r, 32)
hF = handle([(720,535),(735,524),(820,514),(840,519),(838,533),(800,545),(740,553),(723,546)], (782, 536), .037); hR = handle([(1187,490),(1200,480),(1280,472),(1290,479),(1288,490),(1250,500),(1200,508),(1190,501)], (1241, 490), .037)
for part, door, (bar, cup) in (("door-fr", front, hF), ("door-rr", rear_, hR)):
    in_ = bowl(cup, .018, .022); panel(H, B, part, "paint", door.difference(cup), **PAINT, **BACK); H.put(part, "paint", B.cut(cup, gap=0, inset=in_, radius=.0004, depth=.001, cell=.006, step=.004)); b = bar.bounds; ridged(H, B, part, "gloss", bar, [(b[0] + .006, (b[1] + b[3]) / 2), (b[2] - .006, (b[1] + b[3]) / 2)], .006, .017, .020, cell=.007, step=.004)
panel(H, B, "body", "paint", wing, **PAINT, **BACK)
flap = affinity.rotate(affinity.scale(sg.Point(B.on(A([M["fuel"], M["fuel"] + [0, 1e-4, 0]]), n=2)[0]).buffer(1, 32), .062, .082), 0)
panel(H, B, "body", "paint", quarter, mirror=False, **PAINT, **BACK); left = Heap(); panel(left, B, "body", "paint", quarter.difference(flap), mirror=False, **PAINT, **BACK); panel(left, B, "body", "paint", flap, mirror=False, gap=.003, cell=.014, step=.006)
for (p, f), ms in left.items():
    for v, n, t in ms: H.put(p, f, (v * [-1, 1, 1], n * [-1, 1, 1], t[:, ::-1]), mirror=False)
# ---------------------------------------------------------------- rear bumper: a flat for the plate under a crisp edge, reflectors and black slits at the corners, the black lower part with a bright line and two mock exhausts
step_ = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1)); (cx, cy), (dx, dy) = px("d2", (585, 1050), (440, 1262))
def sunk(q): x, y = np.asarray(q).T; side = cx + (dx - cx) * np.clip((cy - y) / (cy - dy), 0, 1); return .024 * step_((x - side) / .050) * step_((cy + .003 - y) / .012) * step_((y - dy + .02) / .05)
refl = tidy(sg.Polygon(px("d2", (585,1084), (600,1050), (900,1047), (935,1056), (950,1070), (950,1084))), .003); clearlens = refl.intersection(sg.box(px("d2", (705, 1065))[0][0], -9, 99, 9)); slit = tidy(sg.Polygon(px("d2", (897,1090), (950,1090), (951,1225), (935,1231), (915,1205), (902,1160))), .004)
panel(H, B, "body", "paint", rear.difference(refl.union(slit)), **{**PAINT, "cell": .008}, inset=sunk, back=.050, along=[A([(cx - .01, cy - .002), (U - .002, cy - .002)]), A([(cx - .01, cy - .010), (U - .002, cy - .010)])])
bits("reflector", refl.difference(clearlens.buffer(.0005)), inset=.001, radius=.002, depth=.010, cell=.008, step=.004); bits("silver", clearlens, inset=lambda q: .003 + .0012 * np.abs((q[:, 0] / .007) % 1 * 2 - 1), radius=.001, depth=.008, cell=.004, step=.004); cover(H, B, "body", clearlens, -.0008)
H.put("body", "within", B.cut(slit, gap=0, inset=.022, cell=.02, step=.01, radius=.001, depth=.002)); H.put("body", "black", B.cut(slit.difference(slit.buffer(-.004)), gap=0, inset=.001, radius=.001, depth=.022, cell=.010, step=.005))
for k in (1130, 1165, 1200): H.put("body", "black", *[B.cut(g, gap=0, inset=.007, radius=.001, depth=.014, cell=.010, step=.006) for g in each(sg.LineString(px("d2", (890, k - 4), (955, k + 2))).buffer(.003, cap_style=2).intersection(slit.buffer(-.002)), 1e-6)])
panel(H, B, "body", "paint", gate, **{**PAINT, "cell": .010}, **BACK)
j0 = np.linalg.norm(ln["low_r"] - px("d2", (820, 1447))[0], axis=1).argmin(); low_ = past(ln["low_r"][j0:], U, V); foot_ = pt((.50, .215, 1.60), (.30, .205, 1.62)); diff = outline(low_, [(U + .02, foot_[-1][1])], foot_[::-1]).intersection(B.box())
H.put("body", "gloss", *[B.cut(g, gap=.002, inset=.004, radius=.003, depth=.020, cell=.012, step=.007) for g in each(diff)]); bright = tidy(sg.LineString(np.vstack([[(U + .02, px("d2", (120, 1318))[0][1])], px("d2", (120, 1318), (400, 1318), (600, 1318), (645, 1326), (690, 1360), (740, 1412), (768, 1440))])).buffer(.0045, cap_style=2)).intersection(diff.buffer(-.002)); raised(H, B, "body", "silver", bright, .001, .0015, .010)
pipe = tidy(sg.Polygon(px("d2", (482,1372), (500,1368), (630,1366), (655,1382), (700,1436), (486,1437))), .004); raised(H, B, "body", "chrome", pipe.difference(pipe.buffer(-.0055)), .003, .0015, .012); H.put("body", "within", B.cut(pipe.buffer(-.005), gap=0, inset=.012, cell=.02, step=.01, radius=.001, depth=.002)); raised(H, B, "body", "chrome", tidy(sg.LineString(px("d2", (512, 1402), (620, 1402))).buffer(.002)), -.004, .0008, .008)
panel(H, B, "body", "paint", face_f, **{**PAINT, "cell": .010}, back=0)
# ---------------------------------------------------------------- bonnet, roof, spoiler
hs, hl_, hf, hc = (HB.on(q) for q in (L["bon_side"], L["lamp_fu"], L["bon_front"][:-6], L["cowl"])); uh, vh = HB.size; k0 = np.linalg.norm(hl_ - hf[0], axis=1).argmin(); hf = np.vstack([hf, [(hf[-1][0], -.02)]]); hc = np.vstack([hc[hc[:, 1] > .02], [(hc[-1][0], -.02)]])
hood = outline(hl_[:k0][::-1], hs, hc, hf[::-1]).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.0036, cell=.014, step=.006, back=0); H.put("body", "within", *[HB.cut(g, gap=0, inset=.030, cell=.05, step=.03, radius=.001, depth=.002) for g in each(HB.shrunk(hood, .012))])
rg, rt, lip = RF.on(DITCH), RF.on(L["ws_top"][L["ws_top"][:, 0] > .001]), RF.on(L["lip"][:-1]); ur, vr = RF.size; e0 = rg[-1]; sx = RF.on(A([(.4, 1.43, 1.20), (.0, 1.46, 1.20)]))[:, 0].mean()
whole = outline(rg, lip, [(lip[-1][0], -.02), (rt[-1][0], -.02)], rt[::-1]).intersection(RF.box()); top, tail = whole.intersection(sg.box(-9, -9, sx, 9)), whole.intersection(sg.box(sx, -9, 99, 9))
panel(H, RF, "body", "roof", top, gap=.004, cell=.02, step=.010, depth=.012, back=0); panel(H, RF, "body", "roof", tail, gap=.0035, cell=.012, step=.007, depth=.010, radius=.004, back=0); H.put("body", "within", *[RF.cut(g, gap=0, inset=.030, cell=.06, step=.03, radius=.001, depth=.002) for g in each(RF.shrunk(whole, .02))])
g_ = B.at(ln["ditch"][4:-4], .004); H.put("body", "black", face(skin([g_ + [.010, .003, 0], g_ + [0, -.006, 0], g_ + [-.016, .002, 0]], 2), (0, 9, .5)))
n_ = 90; a_ = RF.at(RF.on(L["lip"][:-1], n=n_), .0045); a_ = np.vstack([a_, [[0, *a_[-1][1:]]]]); gu = L["glass_up"][:-4]; b_ = resample(np.vstack([gu, [[0, *gu[-1][1:]]]]), n_ + 1) + [0, .002, .0015]; b_[:, 0] = np.clip(b_[:, 0], 0, 9)
back_of = lambda t, d=0.: a_ * (1 - t) + b_ * t + [0, -.35 * d, d]; H.put("body", "gloss", face(skin([back_of(0, -.003), back_of(.08), back_of(.5, .002), back_of(1.)], [2, 3, 3]), (0, 1.3, 9)))
k_ = back_of(0)[:, 0] < .134; q0 = lambda t, d: back_of(t, d)[k_]; e_ = np.clip((.134 - back_of(0)[k_][:, 0]) / .03, 0, 1)[:, None] ** .5; r0, r1 = (lerp(q0(.50, .0035), q0(t, .0035), e_) for t in (.24, .80)); H.put("body", "brake", face(skin([r0, lerp(r0, r1, .5) + [0, 0, .0015], r1], 2), (0, 1.3, 9)))
# ---------------------------------------------------------------- windscreen and rear glass, with their black borders
_t, _l = WS.on(L["ws_top"][L["ws_top"][:, 0] > .001]), WS.on(L["cowl"][:-6]); ws = outline(WS.on(L["ws_side"]), _l, [(_l[-1][0], -.02), (_t[-1][0], -.02)], _t[::-1]).intersection(WS.box()); clear = WS.shrunk(ws, .042)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.003, radius=.001, depth=.010, cell=.03, step=.012, inset=.002, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
rs = outline(ln["glass_side"], seg("lamp_ri", end("glass_side", -1), tu), past(ln["glass_lo"], U, V), past(ln["glass_up"], U, V)[::-1] + [0, .008]).intersection(B.box()); rs = tidy(rs.difference(closed.buffer(.001))); see = B.shrunk(rs, .090).buffer(.03).intersection(B.box())
panel(H, B, "body", "gloss", rs.difference(see), gap=.003, radius=.001, depth=.010, cell=.03, step=.012, inset=.002, back=0); panel(H, B, "body", "rearscreen", see.buffer(.001).intersection(B.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
# ---------------------------------------------------------------- side windows. The photographed car wears bright rain visors over them: what those hide, the glass's upper edge, runs even with the seam
line_ = lambda q: np.vstack([q[0] + (q[0] - q[-1]) * .5, q, q[-1] + (q[-1] - q[0]) * .5]); side_of = lambda q, way: sg.Polygon([*q, q[-1] + [way, 0], q[0] + [way, 0]]).buffer(0); frames = dlo.buffer(-.0004)
band = frames.difference(affinity.translate(sg.Polygon([*ln["belt"], ln["belt"][-1] + [0, .9], ln["belt"][0] + [0, .9]]).buffer(0), 0, .015)); sail_ = line_(px("a2", (229, 390), (232, 480))); sail = tidy(frames.intersection(side_of(sail_, -3)), .002); band = tidy(band.difference(sail.buffer(.0005))); rest = frames.difference(so.unary_union([sail, band]).buffer(.0004))
p1, p2, p3, p4, p5 = (line_(px("a2", *q)) for q in (((746, 150), (795, 415)), ((783, 140), (838, 412)), ((815, 145), (880, 405)), ((1088, 185), (1132, 382)), ((1103, 185), (1146, 380)))); room = dlo.buffer(-.030).buffer(-.012).buffer(.012); low_room = dlo.buffer(-.013); room = room.union(low_room.intersection(affinity.translate(sg.Polygon([*ln["belt"], ln["belt"][-1] - [0, .9], ln["belt"][0] - [0, .9]]).buffer(0), 0, .030))).buffer(-.008).buffer(.008)
glass_f = tidy(room.intersection(side_of(p1, -3)).difference(sail.buffer(.006)), .006); glass_r = tidy(room.intersection(side_of(p3, 3)).intersection(side_of(p4, -3)), .004); glass_q = tidy(room.intersection(side_of(p5, 3)), .006); before = side_of(p2, -3)
seal_f, seal_r = glass_f.buffer(.007).intersection(rest), so.unary_union([glass_r, glass_q, room.intersection(side_of(line_(px("a2", (1080, 185), (1124, 382))), 3)).intersection(side_of(line_(px("a2", (1111, 185), (1154, 380))), -3))]).buffer(.007).intersection(rest)
sill_ = rest.intersection(affinity.translate(sg.Polygon([*ln["belt"], ln["belt"][-1] - [0, .9], ln["belt"][0] - [0, .9]]).buffer(0), 0, .036)); seal_f, seal_r = seal_f.union(sill_.intersection(before)).buffer(.0004), seal_r.union(sill_.difference(before)).buffer(.0004)      # black between glass and moulding
for part, side, glasses, seal in (("door-fr", rest.intersection(before), [glass_f], seal_f), ("door-rr", rest.difference(before), [glass_r, glass_q], seal_r)):
    side = side.difference(sg.LineString(p2).buffer(.0018)); panel(H, B, part, "paint", tidy(side.difference(seal), .001), gap=.0025, radius=.002, depth=.010, cell=.02, step=.008, back=.012)
    panel(H, B, part, "gloss", tidy(seal.difference(so.unary_union(glasses).buffer(-.0004))), gap=0, radius=.0008, depth=.008, cell=.02, step=.008, inset=.003, back=0)
    for g in glasses: panel(H, B, part, "tint", g.intersection(rest), gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0045, back=0)
    strip_ = band.intersection(before) if part == "door-fr" else band.difference(before); panel(H, B, part, "trim", tidy(strip_.difference(sg.LineString(p2).buffer(.0018)), .001), gap=.002, radius=.003, depth=.010, cell=.02, step=.008, inset=-.003, back=.012)
panel(H, B, "door-fr", "trim", sail, gap=.002, radius=.002, depth=.010, cell=.02, step=.008, inset=.0005, back=.012)
raised(H, B, "body", "gloss", tidy(sg.Polygon(px("a2", (310,1093), (330,1084), (500,1064), (700,1040), (900,1016), (1100,994), (1152,996), (1130,1005), (900,1034), (700,1058), (500,1080), (330,1098), (314,1099))), .003), .003, .002, .008)
# ---------------------------------------------------------------- the slim grille between the lamps: bright strip above, black with a bright bar on each side, broad patterned bright band below
su, sl = (past(px("e2", *q), U, V) for q in (((600,716),(575,717),(400,729),(290,738),(225,768),(85,770)), ((640,816),(610,820),(450,838),(290,852),(235,833),(85,833)))); su, sl = (np.vstack([q[:-1], [(-.02, q[-2][1])]]) for q in (su, sl))
hi_ = slim.intersection(sg.Polygon([*su, (-.02, su[-1][1] + .3), su[0] + [0, .3]]).buffer(0)); lo_ = slim.intersection(sg.Polygon([*sl, (-.02, sl[-1][1] - .3), sl[0] - [0, .3]]).buffer(0)); core = slim.difference(so.unary_union([hi_, lo_]).buffer(.0004))
for g in each(hi_, 1e-6): H.put("body", "silver", B.cut(g, gap=.001, inset=-.002, radius=.002, depth=.012, cell=.010, step=.005))
for g in each(lo_, 1e-6): H.put("body", "silver", B.cut(g, gap=.001, inset=lambda q: -.001 + .0009 * np.abs((q[:, 0] / .010 + q[:, 1] / .010) % 1 * 2 - 1), radius=.002, depth=.012, cell=.005, step=.005))
H.put("body", "gloss", *[B.cut(g, gap=0, inset=bowl(both(core), .018, .012), radius=.0008, depth=.004, cell=.008, step=.006) for g in each(core)]); raised(H, B, "body", "chrome", tidy(sg.Polygon(px("e2", (240,790),(250,783),(400,773),(540,765),(556,769),(554,779),(400,790),(250,800),(242,797))), .003), -.006, .002, .010)
# ---------------------------------------------------------------- the large grille: black surround, slats above the plate, honeycomb below it, fog lamps in bright frames
up_ = np.vstack([px("z2", (980, 30), (960, 62), (925, 100), (885, 125), (840, 142), (740, 150), (400, 152), (144, 152))]); mouth = both(sg.Polygon([*up_, (-.02, up_[-1][1]), (-.02, up_[-1][1] + .2), up_[0] + [0, .2]]).buffer(0).intersection(B.shrunk(grille, .004)).intersection(B.box())).intersection(B.box())
comb = both(tidy(sg.Polygon([*px("z2", (740, 440), (890, 434), (928, 450), (930, 480), (905, 715), (870, 726), (144, 730)), (-.02, px("z2", (144, 730))[0][1]), (-.02, px("z2", (144, 440))[0][1])]), .004).intersection(B.box())).intersection(B.box()); fo = tidy(sg.Polygon(px("z2", (962,455),(985,442),(1200,440),(1235,455),(1285,530),(1280,558),(1130,692),(1095,706),(960,708),(937,690),(945,560))), .010)
panel(H, B, "body", "gloss", grille.difference(so.unary_union([mouth, comb, fo])), gap=.002, radius=.003, depth=.016, cell=.012, step=.007, inset=.003, back=0)
for hole, deep in ((mouth, .045), (comb, .040)): H.put("body", "within", *[B.cut(g, gap=0, inset=deep, cell=.03, step=.02, radius=.001, depth=.002) for g in each(hole.buffer(.030).intersection(B.box()))])
for k in (60, 90, 121):
    q = px("z2", (144, k), (500, k), (960, k)); H.put("body", "grille", *[B.cut(g, gap=0, inset=.014, radius=.0016, depth=.026, cell=.02, step=.010) for g in each(sg.LineString([(-.02, q[0][1]), *q]).buffer(.0022, cap_style=2).intersection(mouth), 1e-6)])
for x in (318, 645): H.put("body", "grille", *[B.cut(g, gap=0, inset=.012, radius=.0012, depth=.020, cell=.02, step=.008) for g in each(sg.LineString(px("z2", (x, 30), (x, 160))).buffer(.0022, cap_style=2).intersection(mouth), 1e-6)])
cb = comb.bounds; cells = []
for i in range(-1, 9):
    for j_ in range(7): c = (i * .0545, cb[3] - .012 - j_ * .0315 - (i % 2) * .0158); cells.append(affinity.scale(sg.Polygon([(-1, 0), (-.58, .5), (.58, .5), (1, 0), (.58, -.5), (-.58, -.5)]), .0335, .0265, origin=(0, 0)).buffer(0)); cells[-1] = affinity.translate(cells[-1], *c)
box_ = sg.box(-.02, -9, px("z2", (330, 600))[0][0], px("z2", (330, 640))[0][1] + .0); radar = comb.intersection(sg.box(-1, px("z2", (330, 636))[0][1], px("z2", (330, 600))[0][0], 9)); net = comb.difference(so.unary_union(cells)).difference(radar)
H.put("body", "grille", *[B.cut(g, gap=0, inset=.010, radius=.0010, depth=.022, cell=.02, step=.009) for g in each(net, 1e-6)], *[B.cut(g, gap=0, inset=.006, radius=.002, depth=.020, cell=.02, step=.010) for g in each(radar)])
fi = fo.buffer(-.0125); raised(H, B, "body", "silver", fo.difference(fi), .004, .003, .020, cell=.008); eye = px("z2", (1077, 562))[0]; d_ = lambda c, r, r0=0.: sg.Point(c).buffer(r, 32).difference(sg.Point(c).buffer(r0, 32)) if r0 else sg.Point(c).buffer(r, 32)
lamp(H, B, "body", "smoke", fi.difference(d_(eye, .022)), lambda q: .006 + np.clip(bowl(fi, .030, .030)(q), 0, None) + .0010 * np.abs((np.arctan2(*(q - eye).T) / .22) % 1 * 2 - 1), .004); lamp(H, B, "body", "silver", d_(eye, .0225), lambda q: .022 + 12 * ((q - eye) ** 2).sum(1), .003); cover(H, B, "body", fi, -.0045)
# the slits at the corners
H.put("body", "gloss", *[B.cut(g, gap=.001, inset=lambda q: .002 + np.clip(bowl(vent, .040, .035)(q), 0, None), radius=.002, depth=.010, cell=.009, step=.006) for g in each(vent)]); H.put("body", "gloss", *[B.cut(g, gap=0, inset=-.001, radius=.003, depth=.012, cell=.012, step=.006) for g in each(rib, 1e-6)])
# ---------------------------------------------------------------- headlamps, read from the enlarged photograph (z1): dark, a lens in a six-sided bright ring, a bright band that is the daytime light, the indicator's row below it
z = lambda *p: tidy(sg.Polygon(px("z1", *p)), .002); inn = hl.buffer(-.0055).buffer(-.004).buffer(.004); lamp(H, B, "body", "black", hl.difference(inn.buffer(-.001)), .003, .008); inn_ = bowl(inn, .022, .020); hold = inn.buffer(-.003)
hexa = z((655,520),(720,495),(860,480),(900,490),(965,570),(970,610),(905,825),(735,860),(650,780),(598,695),(610,590)).intersection(hold); core_ = z((670,535),(730,510),(850,497),(890,505),(950,580),(955,610),(893,810),(740,842),(665,765),(618,695),(628,600)).intersection(hold); c1 = px("z1", (775, 655))[0]
band_ = z((365,975),(520,945),(750,890),(950,840),(1060,810),(1150,770),(1190,720),(1210,640),(1225,510),(1262,500),(1255,650),(1235,740),(1190,810),(1100,870),(950,920),(750,985),(560,1035),(412,1060)).intersection(hold); row = z((430,1080),(560,1050),(750,1000),(950,935),(1100,885),(1190,840),(1170,920),(1080,985),(930,1060),(780,1110),(640,1155),(540,1165),(480,1130)).intersection(hold)
marks_ = so.unary_union([z(*q) for q in (((410,845),(560,800),(555,865),(405,910)), ((1015,410),(1155,370),(1150,460),(1010,500)), ((1025,660),(1180,600),(1175,680),(1020,735)))]).intersection(hold); lamp(H, B, "body", "smoke", inn.difference(so.unary_union([hexa, band_, row, marks_]).buffer(-.0004)), lambda q: .006 + np.clip(inn_(q), 0, None), .005)
raised(H, B, "body", "chrome", hexa.difference(core_), -.010, .0008, .020); lamp(H, B, "body", "black", core_.difference(d_(c1, .029)), .026, .005); lamp(H, B, "body", "beam", d_(c1, .0295).intersection(core_), lambda q: .024 - .016 * np.sqrt(np.clip(1 - (np.hypot(*(q - c1).T) / .0305) ** 2, 0, 1)), .003)
lamp(H, B, "body", "drl", band_, lambda q: .010 - .003 * np.clip(shapely.distance(shapely.points(q), band_.boundary) / .006, 0, 1), .004); lamp(H, B, "body", "turn-fr", row, lambda q: .014 + .0015 * np.abs((q[:, 0] / .030) % 1 * 2 - 1), .004); lamp(H, B, "body", "silver", marks_, .017, .004); cover(H, B, "body", inn.buffer(-.0005), -.0008)
# ---------------------------------------------------------------- tail lamps, from the photograph from behind (z3): red all round, a bright line in it, a clear window with indicator and reversing lamp
red = closed.buffer(-.0025); lamp(H, B, "body", "black", closed.difference(red), .003, .006); y3 = lambda *p: tidy(sg.Polygon(px("z3", *p)), .003); win = y3((415,400),(545,400),(575,425),(588,470),(590,790),(550,830),(405,898),(425,800),(432,600),(430,480)).intersection(red.buffer(-.004)); rb = bowl(red, .010, .020)
line3 = px("z3", (330, 292), (560, 285), (690, 300), (750, 380), (775, 500), (782, 640), (780, 800), (770, 930), (740, 1000), (620, 1065), (400, 1150), (190, 1215)); glow = sg.LineString(line3).buffer(.0055).intersection(red.buffer(-.004)); lamp(H, B, "body", "tail", red.difference(so.unary_union([win, glow])), lambda q: .003 + np.clip(rb(q), 0, None) + .0008 * np.abs((q[:, 1] / .011) % 1 * 2 - 1), .0045); lamp(H, B, "body", "brake", glow, lambda q: .004 + .3 * np.clip(rb(q), 0, None), .0035)
wy = px("z3", (500, 610))[0][1]; wb = win.buffer(-.002); rib_ = lambda q: .006 + .0012 * np.abs((q[:, 0] / .010) % 1 * 2 - 1); raised(H, B, "body", "silver", win.difference(wb), -.004, .0006, .010); lamp(H, B, "body", "turn-rr", wb.intersection(sg.box(-9, wy, 99, 9)), rib_, .004); lamp(H, B, "body", "reverse", wb.intersection(sg.box(-9, -9, 99, wy - .001)), rib_, .004); cover(H, B, "body", red, -.0004)
if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "half.pkl", "wb")); c = {}
    for (p, f), ms in H.items(): c[f] = c.get(f, 0) + sum(len(m[2]) for m in ms)
    print(sum(c.values()), c)
