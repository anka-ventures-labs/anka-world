"""The outside: panels cut from the large surfaces along the traced lines, glass, lamps, trim, wheels. trim.py goes on from here and writes WORK/body.pkl.
Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the car's own."""
import json, os, pickle
import numpy as np, shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import shape as Sh
from shape import A, K, L, WORK, put, resample
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, block, bowl, cover, each, lamp, outline, outward, panel, past, plate, raised, strip, tidy, tube, word
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); AXLE, TYRE = 1.42, .4572 + 2 * .235 * .55
B, HB, RF, WS, HA = Skin(S["hull"], (.55, -2.12, 2.20)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"]), Skin(S["hatch"])
U, V = B.size; PAINT = dict(gap=.0036, cell=.012, step=.006)
ln = {n: B.on(L[n]) for n in ("arch_f", "arch_r", "sill_hi", "dA", "dB", "dC", "qs", "fs", "belt", "dlo_top", "ditch", "ws_side", "gate_hi", "gate_lo", "gate_foot", "clad_r", "clad_f", "tl_top", "tl_low", "rg_low", "lb_top", "lb_low", "bonnet")}
ln["belt"] = ln["belt"][12:]                                       # behind the mirror nobody saw it
ln["clad_r"] = np.vstack([ln["clad_r"][:1], panels.smooth(B.lay(K["m2"], A(Sh.T["clad_r"]["m2"])[2:-1:3]), .02), ln["clad_r"][-1:]])   # its corner is sharp: read in the one photograph that looks square at it
_c = ln["clad_f"]; ln["clad_f"] = np.vstack([_c[_c[:, 0] > .06], [(.03, _c[_c[:, 0] > .06][-1][1]), (.002, _c[_c[:, 0] > .06][-1][1])]])      # traced a little past the middle
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line] if isinstance(line, str) else line; i, j = (np.linalg.norm(q - A(p), axis=1).argmin() for p in (a, b)); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
def px(view, *p, sk=B): return sk.lay(K[view], p)
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
end = lambda n, k: ln[n][k]
corner = px("s3", (791.5, 346))[0]                                  # where pillar, wing and mirror's foot meet
TOP = lambda y=None: [(U + .02, y)]
# ---------------------------------------------------------------- painted panels
foot = np.vstack([[end("dA", 0)], pt((.80, 1.092, -.75), (.785, 1.112, -.55)), [end("belt", 0)]])          # the mirror's black foot between door and glass
dlo = outline(foot, ln["belt"], ln["dlo_top"][:-14], [corner]); belt_c = end("belt", -1)
door_f = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("dB", -1)), ln["dB"][::-1], seg("belt", end("dB", 0), end("belt", 0)), foot[::-1])
door_r = outline(ln["dB"], seg("sill_hi", end("dB", -1), end("arch_r", 0)), seg("arch_r", end("arch_r", 0), end("dC", -1)), ln["dC"][::-1], seg("belt", end("dC", 0), end("dB", 0)))
cowl = np.vstack([[end("ws_side", -1)], [corner]]); bc = pt((.672, 1.140, -1.119))[0]
wing = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("arch_f", -1)), seg("arch_f", end("arch_f", -1), end("fs", -1)), ln["fs"][::-1], seg("bonnet", end("fs", 0), bc), cowl)
quarter = outline(cowl, seg("ws_side", end("ws_side", -1), end("ditch", 0)), ln["ditch"], seg("gate_hi", end("ditch", -1), end("gate_hi", -1)), seg("tl_top", end("gate_hi", -1), end("qs", 0)), ln["qs"], seg("arch_r", end("qs", -1), end("dC", -1)), ln["dC"][::-1], seg("belt", end("dC", 0), belt_c), ln["dlo_top"][:-14], [corner])
quarter = tidy(quarter.difference(dlo.buffer(.0004)))
corner_r = outline(ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", -1)), ln["clad_r"][::-1], ln["gate_lo"][::-1], seg("tl_low", end("gate_lo", 0), end("qs", 0)))
mid = lambda n: past(ln[n], U, V)
gate_lo = outline(ln["gate_lo"], past(ln["gate_foot"], U, V), np.vstack([[(U + .02, ln["tl_low"][0][1])], ln["tl_low"][:np.linalg.norm(ln["tl_low"] - end("gate_lo", 0), axis=1).argmin()]])).intersection(B.box())
gate_hi = outline(np.vstack([[(U + .02, ln["tl_top"][0][1])], ln["tl_top"][:np.linalg.norm(ln["tl_top"] - end("gate_hi", -1), axis=1).argmin()]]), seg("gate_hi", end("gate_hi", -1), end("rg_low", 0)), ln["rg_low"], [(U + .02, ln["rg_low"][-1][1])]).intersection(B.box())
bar_f = outline([(-.02, ln["lb_top"][-1][1])], ln["lb_top"][::-1], ln["lb_low"], [(-.02, ln["lb_low"][-1][1])]).intersection(B.box())
hl = tidy(sg.Polygon(px("m1", *A(Sh.T["hl"]["m1"])[::4])), .004)
nose = outline(ln["fs"], seg("arch_f", end("fs", -1), end("arch_f", 0)), ln["clad_f"], [(-.02, ln["clad_f"][-1][1]), (-.02, ln["bonnet"][-1][1])], seg("bonnet", ln["bonnet"][-1], end("fs", 0))).intersection(B.box())
rv = tidy(sg.Polygon(px("m2", *A(Sh.T["rv"]["m2"])[::4])), .004)
bar_r = outline([(U + .02, ln["tl_top"][0][1])], ln["tl_top"], ln["tl_low"][::-1], [(U + .02, ln["tl_low"][0][1])]).intersection(B.box())
flap = tidy(sg.Polygon(px("s1", (992, 404), (1046, 408), (1042, 430), (1028, 470), (1003, 482), (975, 480), (972.6, 466), (978, 430))), .010)   # charging flap, on the right wing alone
HANDLE = {p: [B.on([Sh.M[k], Sh.M[k] + [0, 1e-4, 0]], n=2)[0] for k in ks] for p, ks in (("door-fr", ("fh_f", "fh_r")), ("door-rr", ("rh_f", "rh_r")))}
def cup(part):
    """The hollow for the hand under a handle, and lines round it for the triangles."""
    a, b = HANDLE[part]; m, w = lerp(a, b, .52) - [0, .012], nrm(b - a); far = lambda q: np.hypot((q - m) @ w / .058, (q - m) @ A([-w[1], w[0]]) / .026); t = np.linspace(0, 2 * np.pi, 60); ring_ = lambda r: m + np.outer(np.cos(t) * .058 * r, w) + np.outer(np.sin(t) * .026 * r, [-w[1], w[0]])
    return dict(inset=lambda q: .015 * ease(np.clip((1.12 - far(q)) / .75, 0, 1)), along=[*B.along, ring_(1.12), ring_(.75), ring_(.4)])
panel(H, B, "door-fr", "paint", door_f, **{**PAINT, **cup("door-fr")}); panel(H, B, "door-rr", "paint", door_r, **{**PAINT, **cup("door-rr")})
panel(H, B, "body", "paint", wing, mirror="left", **PAINT); panel(H, B, "body", "paint", wing.difference(flap), mirror=False, **PAINT); panel(H, B, "body", "paint", flap, mirror=False, **{**PAINT, "gap": .003})
panel(H, B, "body", "paint", quarter, **PAINT); fs_at = seg("fs", end("fs", 0), end("lb_top", 0)); brow = outline(fs_at, ln["lb_top"], [(-.02, ln["lb_top"][-1][1]), (-.02, ln["bonnet"][-1][1])], seg("bonnet", ln["bonnet"][-1], end("fs", 0))).intersection(B.box())   # a panel of its own over the lamps
face_ = outline(seg("fs", fs_at[-1], end("fs", -1)), seg("arch_f", end("fs", -1), end("arch_f", 0)), ln["clad_f"], [(-.02, ln["clad_f"][-1][1]), (-.02, ln["lb_low"][-1][1])], ln["lb_low"][::-1], [end("lb_top", 0)]).intersection(B.box())
panel(H, B, "body", "paint", brow, **{**PAINT, "cell": .009}); panel(H, B, "body", "paint", face_.difference(hl), **{**PAINT, "cell": .009})
# the scoop round the vent behind the rear wheel: from a soft edge the paint sinks towards the vent
scoop = outline(px("m2", (876, 692), (960, 692), (1028, 702), (1072, 712), (1092, 728), (1104, 756), (1116, 804), (1126, 880), (1136, 980), (1139, 1052)), px("m2", (1088, 1059), (1000, 1010), (930, 960), (862, 928), (872, 850), (870, 760)))
edge_ = sg.LineString(px("m2", (872, 690), (960, 692), (1028, 702), (1072, 712), (1092, 728), (1104, 756), (1116, 804), (1126, 880), (1136, 980), (1139, 1058))); shapely.prepare(scoop); lowside = B.on(L["gate_lo"])[:, 0].mean()
def sink(q):
    d = shapely.distance(shapely.points(q), edge_) * shapely.contains_xy(scoop, q[:, 0], q[:, 1]); far = np.clip((lowside - q[:, 0]) / .16, 0, 1) if lowside > scoop.centroid.x else np.clip((q[:, 0] - lowside) / .16, 0, 1); t = np.clip(d / .085, 0, 1); return .042 * np.sqrt(t * t + .0025) * (2 - t) / 1.0012 * (d > 0) * ease(far) * ease(np.clip((q[:, 1] - scoop.bounds[1]) / .10, 0, 1) * .8 + .2)
panel(H, B, "body", "paint", corner_r.difference(rv), inset=sink, along=[A(edge_.coords), *B.along], back=.05, **{**PAINT, "cell": .008}); panel(H, B, "body", "paint", gate_lo, **PAINT); panel(H, B, "body", "paint", gate_hi, **PAINT)
# bonnet and roof
bl = HB.on(L["bonnet"]); wl = HB.on(L["ws_low"]); uh, vh = HB.size
hood = outline(past(bl, uh, vh), [(bl[-1][0], -.02), (wl[-1][0] + .004, -.02)], wl[::-1] + [.004, 0]).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.0036, cell=.014, step=.006)
dt, wt, sp = RF.on(L["ditch"]), RF.on(L["ws_top"]), RF.on(L["spoil"])
top = outline(dt, RF.on(put("gate_hi", 20, 0, .16)), sp[::-1], [(sp[0][0], -.02), (wt[-1][0], -.02)], wt[::-1]).intersection(RF.box()); lid = RF.on(A([(.50, 1.62, 1.885), (0, 1.65, 1.885)]))[:, 0].mean()      # the tailgate's seam, just behind the aerial
panel(H, RF, "body", "roof", top.intersection(sg.box(-1, -1, lid, 9)), gap=.008, cell=.02, step=.01, depth=.010); panel(H, RF, "body", "roof", top.intersection(sg.box(lid, -1, 99, 9)), gap=.005, cell=.014, step=.008, depth=.014)
# ---------------------------------------------------------------- glass
ws = outline(WS.on(L["ws_side"]), WS.on(L["ws_low"]), [(WS.on(L["ws_low"])[-1][0], -.02), (WS.on(L["ws_top"])[-1][0], -.02)], WS.on(L["ws_top"])[::-1]).intersection(WS.box())
clear = WS.shrunk(ws, .045)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.004, radius=.001, depth=.006, cell=.03, step=.012, inset=.002, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
wide = lambda a, w: sg.LineString([a[0] + nrm(a[0] - a[1]) * .2, *a, a[-1] + nrm(a[-1] - a[-2]) * .2]).buffer(w, cap_style=2)
line_ = lambda a, b: px("s1", *[lerp(A(a), A(b), t) for t in np.linspace(-.10, 1.12, 12)])      # straight as seen, which is not straight in the flat map
r1, r2, r3, r4, r5, r6 = (line_(*p) for p in (((665, 149), (633, 326)), ((623, 145), (606, 322)), ((421, 147), (379, 307)), ((415, 147), (373, 306)), ((386.5, 149), (327, 291.5)), ((375, 141.5), (302, 288))))   # edges of the panes, front to back
def between(a, b):
    """The strip of the windows between two such edges."""
    return sg.Polygon([*a, *b[::-1]]).buffer(0)
inner = dlo.buffer(-.024, join_style=1).buffer(-.012).buffer(.012); front_ = sg.Polygon([*r1, (-1, r1[-1][1]), (-1, r1[0][1])]).buffer(0); stop = sg.box(px("s3", (872, 330))[0][0], -1, 99, 99)
back_ = sg.Polygon([*r6, (99, r6[-1][1]), (99, r6[0][1])]).buffer(0)
panes = [("door-fr", tidy(inner.intersection(front_).intersection(stop), .006)), ("door-rr", tidy(inner.intersection(between(r2, r3)), .006)), ("door-rr", tidy(inner.intersection(between(r4, r5)), .004)), ("body", tidy(inner.intersection(back_), .020))]
for part, p in panes: panel(H, B, part, "tint", p, gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0035, back=0)
panel(H, B, "body", "gloss", dlo.difference(so.unary_union([p.buffer(-.0005) for _, p in panes])), gap=.002, radius=.0015, depth=.008, cell=.03, step=.010, inset=.0025, back=0)
strip(H, B, "body", "trim", ln["belt"][4:] + [0, .010], .014, .0035)                       # the moulding under the windows
hg = outline(HA.on(put("gate_hi", 80, .0, .75)), HA.on(L["rg_low"]), [(-.02, HA.on(L["rg_low"])[-1][1]), (-.02, HA.on(put("gate_hi", 80, .0, .75))[0][1])]).intersection(HA.box()); see = hg.union(affinity.scale(hg, -1, 1, origin=(0, 0))).buffer(1e-5).buffer(-.125).buffer(.05).intersection(HA.box())
panel(H, HA, "body", "gloss", hg.difference(see), gap=.004, radius=.0015, depth=.008, cell=.03, step=.012, inset=.002, back=0); panel(H, HA, "body", "rearscreen", see.buffer(.001).intersection(HA.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
# ---------------------------------------------------------------- light bar and lamps, in front
panel(H, B, "body", "gloss", bar_f, gap=.003, radius=.003, depth=.02, cell=.010, step=.005, inset=.003, back=.03)
c1 = lambda *p: px("s1", *(A(p) / 2.5 + [1180, 330])); m1 = lambda *p: px("m1", *(A(p) / 2.4 + [740, 320]))
drl = m1((102, 573), (300, 625), (600, 687), (900, 735), (1048, 760)); H.put("body", "drl", B.cut(sg.LineString(drl).buffer(.0052, cap_style=2).intersection(bar_f.buffer(-.004)), gap=0, inset=.0010, radius=.002, depth=.004, cell=.01, step=.006))
wingl = m1((1096, 762), (1300, 760), (1600, 752), (1690, 762), (1740, 810), (1788, 884)); H.put("body", "drl", B.cut(sg.LineString(panels.smooth(even(wingl, 60, False), .02)).buffer(.0036, cap_style=2).intersection(bar_f.buffer(-.003)), gap=0, inset=.0010, radius=.0015, depth=.004, cell=.01, step=.005))
def badge(z, x, ys):
    """The V: two blades that meet at the foot. x: how far out its tips are, ys: tips, inner corner, foot."""
    q = pt((-.002, ys[1], z), (x - .012, ys[0], z), (x, ys[0] + .002, z), (x - .007, ys[0] - .022, z), (.012, ys[2] + .012, z), (-.002, ys[2], z)); return tidy(sg.Polygon(q).buffer(0).union(sg.box(-.01, min(q[:, 1]) + .004, .0005, q[0][1]) if z < 0 else sg.box(U - .0005, min(q[:, 1]) + .004, U + .01, q[0][1])))
raised(H, B, "body", "chrome", badge(-2.3, .049, (.850, .795, .756)), .010, .003, .012, cell=.006)
hc = np.array(hl.centroid.coords[0]); hy0, hy1 = hl.bounds[1], hl.bounds[3]; split = hy0 + .30 * (hy1 - hy0); glassy = hl.intersection(sg.box(-9, split, 9, 9)).buffer(-.003); base_ = hl.intersection(sg.box(-9, -9, 9, split)).buffer(-.002)
deep = bowl(glassy, .040, .022); lamp(H, B, "body", "black", hl.buffer(.001), lambda q: np.where(shapely.contains_xy(glassy, q[:, 0], q[:, 1]), .004 + deep(q), .004), .005)
top_c = A([hc[0] + .004, hy1 - .070]); low_c = A([hc[0] + .002, split + .058])
for c_, r_, fin in ((top_c, .026, "beam"), ):
    raised(H, B, "body", "silver", sg.Point(c_).buffer(r_ + .003, 32).difference(sg.Point(c_).buffer(r_, 32)), -.018, .002, .024); lamp(H, B, "body", fin, sg.Point(c_).buffer(r_ + .0005, 32), lambda q: .020 + .012 * ((q - c_) ** 2).sum(1) / r_ ** 2, .004)
trough = tidy(glassy.intersection(sg.box(-9, low_c[1] - .016, 9, low_c[1] + .016)).buffer(-.010), .004); lamp(H, B, "body", "silver", trough, lambda q: .026 + .004 * np.abs((q[:, 0] / .010) % 1 * 2 - 1), .003); lamp(H, B, "body", "turn-fr", tidy(glassy.intersection(sg.box(-9, split + .006, 9, split + .014)).buffer(-.002)), .012, .006)
cover(H, B, "body", glassy, -.0005)
# ---------------------------------------------------------------- light bar and lamps, behind
m2 = lambda *p: px("m2", *p); inner_l = tidy(sg.Polygon(m2((884, 582), (1046, 580), (1010, 602), (962, 622), (900, 626), (884, 626))), .003)
panel(H, B, "body", "gloss", bar_r.difference(inner_l), gap=.003, radius=.003, depth=.02, cell=.010, step=.005, inset=.002, back=.03)
red = [m2((1194, 519), (1150, 522), (1100, 531), (1000, 540), (884, 545)), m2((862, 542), (700, 531), (560, 519), (490, 514), (462, 520), (444, 536), (430, 560))]
for q, w in zip(red, (.0085, .0068)): H.put("body", "tail", B.cut(sg.LineString(panels.smooth(even(q, 60, False), .015)).buffer(w, cap_style=2).intersection(bar_r.buffer(-.004)), gap=0, inset=.0005, radius=.0015, depth=.004, cell=.01, step=.005))
raised(H, B, "body", "chrome", badge(2.4, .048, (1.120, 1.070, 1.028)), .008, .003, .012, cell=.006)
box_l = bowl(inner_l, .014, .006, lambda q: .002 * np.abs((q[:, 0] / .008) % 1 * 2 - 1)); lamp(H, B, "body", "silver", inner_l, box_l, .003)
xs = inner_l.bounds; lamp(H, B, "body", "turn-rr", inner_l.intersection(sg.box(xs[0], xs[3] - .012, xs[2], xs[3])).buffer(-.0015), lambda q: box_l(q) - .005, .003); lamp(H, B, "body", "reverse", inner_l.intersection(sg.box(xs[0], xs[1], xs[2], xs[3] - .014)).buffer(-.0015), lambda q: box_l(q) - .005, .003); cover(H, B, "body", inner_l, .0005)
rr = tidy(sg.Polygon(px("m2", *A(Sh.T["rr"]["m2"])[::4])), .003)
# under the spoiler: a black face from its edge down and in to the glass, and in its straight middle the high brake lamp
ed = resample(L["spoil"], 90); ed[:, 0] = np.maximum(ed[:, 0], 0); down = ed + [0, -.012, -.006]; low_ = np.c_[ed[:, 0] * .985, ed[:, 1] - .034, ed[:, 2] - .030]; glass_ = np.c_[ed[:, 0] * .96, np.interp(ed[:, 0], [0, .4, .585], [1.500, 1.500, 1.475]), np.zeros(90)]; glass_[:, 2] = HA.at(HA.on(np.c_[glass_[:, 0], glass_[:, 1], np.full(90, 2.12)], n=90), -.001)[:, 2]
H.put("body", "gloss", face(skin([ed + [0, -.004, -.001], down], 2), (0, 1.5, 9)), face(skin([down, low_], 2), (0, 1.0, 4)), face(skin([low_, glass_], 6), (0, 1.0, 4)))
k_ = down[:, 0] < .205; H.put("body", "brake", face(skin([lerp(down[k_], low_[k_], .12) + [0, 0, .003], lerp(down[k_], low_[k_], .92) + [0, 0, .003]], 2), (0, 1.0, 4)))
