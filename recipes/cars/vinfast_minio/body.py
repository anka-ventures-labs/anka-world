"""The outside: panels cut from the large surfaces along the traced lines, glass, lamps, trim, wheels. Writes WORK/body.pkl and WORK/body.json.
Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the car's own."""
import json, os, pickle
import numpy as np, shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import shape as Sh
from marks import G3, K3
from shape import A, AXLE, K, L, M, WORK, put, resample
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, block, bowl, cover, each, lamp, outline, panel, past, plate, raised, ridged, strip, tidy, tube, word
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); TYRE = .3302 + 2 * .155 * .65
B, HB, RF, WS = Skin(S["hull"], (.36, -1.38, 1.46)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"])
U, V = B.size; PAINT = dict(gap=.0036, cell=.012, step=.006)
ln = {n: B.on(L[n]) for n in ("arch_f", "arch_r", "sill_hi", "dA", "dB", "qs", "fs", "belt", "dlo_top", "gate_hi", "tail", "bump_r", "bump_f", "band", "bon_front", "bon_side", "ws_side", "lamp_f")}; ln["ditch"] = B.on(Sh.DITCH); _t = A(Sh.T["bon_front"]["k3"]); ln["bon_front"] = panels.smooth(B.lay(K["k3"], _t[(_t[:, 0] > K["k3"].project([(0, .9, -1.5)])[0][0, 0] + 2)][::4]), .03)      # the edge over the lamps as it is seen against what lies behind it
ln["fs"] = panels.smooth(B.lay(K["k5"], A(Sh.T["fs"]["k5"])[::4]), .03)
for n, far in (("bump_f", 0), ("band", 0), ("bon_front", 0), ("bump_r", U), ("tail", U)):      # the last hand's width is laid level to the middle: there the photographs show a badge, a notch for the hand, a ribbon
    q = ln[n]; k = np.abs(q[:, 0] - far) > (.10 if n == "tail" else .06); y = q[k][-1][1]; ln[n] = np.vstack([q[k], [(abs(far - .03), y), (abs(far - .001), y)]])
CROP = dict(a=("g3", 100, 40, 1.9, G3), b=("g3", 850, 130, 1.9, G3), e=("g2", 620, 900, 1.7), i=("g1", 660, 820, 1.7), m=("k3", 180, 640, 1.9, K3), n=("k3", 960, 640, 1.9, K3), p=("k3", 120, 80, 1, K3), r=("k5", 390, 440, 2.8), h=("k3", 180, 1360, 1.4, K3), z=("k3", 900, 1280, 1.5))
def px(crop, *p, sk=B):
    v, x, y, s, *whole = CROP[crop]; q = A(p, float) / s + [x, y]; return sk.lay(K[v], A([whole[0](r) for r in q]) if whole else q)
_h = sg.Polygon(ln["lamp_f"]).buffer(0); shapely.prepare(_h); _f = ln["fs"][~shapely.contains_xy(_h.buffer(.002), *ln["fs"].T)]; _w = _f[0] + nrm(_f[0] - _f[8]) * np.linspace(0, .08, 60)[:, None]; ln["fs"] = np.vstack([ln["lamp_f"][np.linalg.norm(ln["lamp_f"][:, None] - _w[None], axis=2).min(1).argmin()], _f])      # the wing's seam starts at the lamp
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line]; i, j = (np.linalg.norm(q - A(p), axis=1).argmin() for p in (a, b)); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
end = lambda n, k: ln[n][k]; mid_y = lambda q, u: [(u, q[1])]
# ---------------------------------------------------------------- painted panels
corner = end("ws_side", 0); dlo = outline(ln["belt"], ln["dlo_top"])
door = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("dB", -1)), ln["dB"][::-1], seg("belt", end("dB", 0), end("dA", 0)))
wing = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("arch_f", -1)), seg("arch_f", end("arch_f", -1), end("fs", -1)), ln["fs"][::-1], seg("lamp_f", end("fs", 0), end("lamp_f", -1)), seg("bon_front", end("lamp_f", -1), end("bon_side", -1)), ln["bon_side"][::-1], [corner], seg("belt", corner, end("dA", 0)))
quarter = outline(ln["dB"], seg("sill_hi", end("dB", -1), end("arch_r", 0)), seg("arch_r", end("arch_r", 0), end("qs", -1)), ln["qs"][::-1], seg("tail", end("qs", 0), end("tail", 0)), ln["gate_hi"][::-1], ln["ditch"][::-1], ln["ws_side"][::-1], seg("belt", corner, end("dB", 0))); quarter = tidy(quarter.difference(dlo.buffer(.0004)))
tail_ = seg("tail", end("qs", 0), end("tail", -1)); rear = outline(ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", -1)), past(ln["bump_r"], U, V), past(tail_, U, V)[::-1]).intersection(B.box())
bf, bd = past(ln["bump_f"], U, V), past(ln["band"], U, V)
ln["band"] = panels.smooth(ln["band"], .05)
nose = outline(ln["fs"], seg("arch_f", end("fs", -1), end("arch_f", 0)), bf, bd[::-1], seg("lamp_f", end("band", 0), end("fs", 0))).intersection(B.box())
band = outline(bd, past(ln["bon_front"], U, V)[::-1] - [0, .042], ln["lamp_f"][::-1]).intersection(B.box()); hl = outline(ln["lamp_f"], seg("bon_front", end("lamp_f", -1), end("lamp_f", 0)) - [0, .004]); band = tidy(band.difference(hl))
flap = tidy(sg.Polygon(px("a", (570, 850), (590, 812), (640, 798), (750, 798), (800, 815), (820, 855), (820, 970), (800, 1010), (750, 1025), (640, 1022), (590, 1000), (572, 960))), .02)      # charging flap, on the right alone
post = [px("b", *p) for p in (((120, 72), (145, 300), (168, 542)), ((4, 72), (12, 300), (20, 542)))]                      # the painted post between the windows
HANDLE = tidy(sg.Polygon(px("b", (108, 768), (122, 753), (230, 755), (278, 765), (296, 795), (297, 822), (285, 831), (160, 830), (128, 818))), .006)
panel(H, B, "door-fr", "paint", door.difference(HANDLE), **PAINT); panel(H, B, "body", "paint", wing, **PAINT)
panel(H, B, "body", "paint", quarter, mirror="left", **PAINT); panel(H, B, "body", "paint", quarter.difference(flap), mirror=False, **PAINT); panel(H, B, "body", "paint", flap, mirror=False, **{**PAINT, "gap": .003})
panel(H, B, "body", "paint", rear, **{**PAINT, "cell": .010}); panel(H, B, "body", "paint", nose, **{**PAINT, "cell": .010})
lamp(H, B, "door-fr", "black", HANDLE, bowl(HANDLE, .024, .012), .006); hb = HANDLE.bounds; raised(H, B, "door-fr", "gloss", tidy(HANDLE.buffer(-.004).intersection(sg.box(hb[0], (hb[1] + hb[3]) / 2 - .001, hb[2], hb[3])), .004), .005, .003, .016)
bl, bs, wl = HB.on(L["bon_front"]), HB.on(L["bon_side"]), HB.on(L["ws_low"]); uh, vh = HB.size; k0 = np.linalg.norm(bl - bs[-1], axis=1).argmin()
hood = outline(bs, past(bl[k0:], uh, vh), [(bl[-1][0], -.02), (wl[-1][0] + .004, -.02)], wl[::-1] + [.004, 0]).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.0036, cell=.014, step=.006, back=0); H.put("body", "within", HB.cut(hood.buffer(.004).difference(sg.LineString(past(bl[k0:], uh, vh)).buffer(.030)).intersection(HB.box()), gap=0, inset=.020, cell=.05, step=.03, radius=.001, depth=.002))      # the dark board behind its seams ends before the front edge, where nothing would hide it
lip = HB.at(bl[k0::4], .004); run = np.linalg.norm(lip - lip[0], axis=1); run = np.clip(run / .07, .03, 1)[:, None]; run = run * run * (3 - 2 * run); lip = lip + [0, -.002, 0] * (1 - run)
H.put("body", "gloss", face(skin([lip, lip + run * [0, -.014, .004], lip + run * [0, -.026, .045]], 2), (0, .7, -9)))      # the bonnet's lip turns under, over the lamps, and runs out towards the seam, or its end would stand out as a spur
for sk_, p_ in ((HB, hood.difference(sg.LineString(bl).buffer(.05)).difference(sg.Point(bs[0]).buffer(.06))), (WS, outline(WS.on(L["ws_side"]), WS.on(L["ws_top"][L["ws_top"][:, 0] > .001]), [(WS.on(L["ws_top"])[-1][0], 0), (WS.on(L["ws_low"])[-1][0], 0)], WS.on(L["ws_low"][L["ws_low"][:, 0] > .001])[::-1]))): H.put("body", "gloss", *[sk_.cut(g, gap=0, inset=.012, cell=.02, step=.01, radius=.001, depth=.002) for g in each(p_.buffer(.002).intersection(sk_.box()).difference(sk_.shrunk(p_, .02)))])      # what shows through the gaps round bonnet and windscreen
dt, wt, sp, gh = RF.on(Sh.DITCH), RF.on(L["ws_top"][L["ws_top"][:, 0] > .001]), RF.on(L["spoil"]), RF.on(L["gate_hi"])
top = outline(dt, gh, sp, [(sp[-1][0], -.02), (wt[-1][0], -.02)], wt[::-1]).intersection(RF.box()); lid = RF.on(A([(.42, 1.53, 1.272), (0, 1.55, 1.272)]))[:, 0].mean()
panel(H, RF, "body", "roof", top.intersection(sg.box(-1, -1, lid, 9)), gap=.004, cell=.02, step=.01, depth=.010); panel(H, RF, "body", "roof", top.intersection(sg.box(lid, -1, 99, 9)), gap=.005, cell=.012, step=.007, depth=.012)
# ---------------------------------------------------------------- glass
ws = outline(WS.on(L["ws_side"]), WS.on(L["ws_top"][L["ws_top"][:, 0] > .001]), [(WS.on(L["ws_top"])[-1][0], -.02), (WS.on(L["ws_low"])[-1][0], -.02)], WS.on(L["ws_low"][L["ws_low"][:, 0] > .001])[::-1]).intersection(WS.box()); clear = WS.shrunk(ws, .045)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.004, radius=.001, depth=.006, cell=.03, step=.012, inset=.002, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
line_ = lambda q: np.vstack([q[0] + (q[0] - q[-1]) * .4, q, q[-1] + (q[-1] - q[0]) * .4]); p1, p2 = line_(post[0]), line_(post[1]); inner = dlo.buffer(-.022, join_style=1).buffer(-.012).buffer(.012)
post_ = sg.Polygon([*p1, *p2[::-1]]).intersection(inner); stop = px("r", (612, 690))[0][0]; p3 = p2 + [.014, 0]
front_ = tidy(inner.intersection(sg.Polygon([*p1, (stop, p1[-1][1]), (stop, p1[0][1])]).buffer(0)), .006); back_ = tidy(inner.intersection(sg.Polygon([*p3, (99, p3[-1][1]), (99, p3[0][1])]).buffer(0)), .010)
for part, p in (("door-fr", front_), ("body", back_)): panel(H, B, part, "tint", p, gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0035, back=0)
panel(H, B, "door-fr", "paint", tidy(post_), gap=.001, radius=.001, depth=.006, cell=.02, step=.008, inset=.001, back=0)
panel(H, B, "body", "gloss", dlo.difference(so.unary_union([front_, back_, post_]).buffer(-.0005)), gap=.002, radius=.0015, depth=.008, cell=.03, step=.010, inset=.0025, back=0)
# ---------------------------------------------------------------- the black tail: glass from edge to edge, clear in the middle, with lamps and a bright bar in it
up_ = pt((.545, 1.44, 1.33), (.40, 1.475, 1.40), (.20, 1.482, 1.42), (.002, 1.484, 1.43)); black = outline(past(ln["tail"], U, V), [(U + .02, up_[-1][1])], up_[::-1]).intersection(B.box())
see = tidy(sg.Polygon([*px("i", (248, 340), (255, 270), (285, 212), (340, 183), (450, 174), (600, 174), (760, 178)), (U + .02, px("i", (760, 178))[0][1]), (U + .02, px("i", (760, 555))[0][1]), *px("i", (760, 555), (520, 560), (430, 548), (350, 510), (290, 450), (256, 390))]), .02).intersection(B.box())
red = tidy(sg.Polygon(px("e", *(A(p) for p in ((308, 590), (315, 565), (335, 552), (380, 548), (415, 555), (432, 580), (440, 630), (446, 700), (453, 770), (450, 798), (430, 806), (395, 795), (365, 770), (345, 735), (325, 680))))), .006)
panel(H, B, "body", "gloss", black.difference(see).difference(red), gap=.003, radius=.0025, depth=.012, cell=.012, step=.006, inset=.002, back=0); panel(H, B, "body", "rearscreen", see.buffer(.001).intersection(B.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
seam = px("e", (265, 487), (340, 490), (390, 505), (430, 540), (455, 590), (470, 680), (478, 760), (485, 850)); H.put("body", "black", B.cut(sg.LineString(seam).buffer(.0016), gap=0, inset=.0012, radius=.0004, depth=.001, cell=.01, step=.006))
y1, y2 = px("e", (385, 692), (395, 737))[:, 1]; box_ = bowl(red, .020, .007, lambda q: .0015 * np.abs((q[:, 1] / .009) % 1 * 2 - 1)); wide_ = lambda a, b: red.intersection(sg.box(-9, min(a, b), 99, max(a, b))).buffer(-.0008)
lamp(H, B, "body", "tail", wide_(y1, 9), lambda q: box_(q), .003); lamp(H, B, "body", "brake", tidy(red.buffer(-.016).intersection(sg.box(-9, y1 + .008, 99, 9)), .004), lambda q: box_(q) - .003, .003); lamp(H, B, "body", "silver", wide_(y2, y1), box_, .003); m_ = (y1 + y2) / 2; lamp(H, B, "body", "reverse", wide_(y2 + .002, m_ - .001).buffer(-.001), lambda q: box_(q) - .004, .003); lamp(H, B, "body", "turn-rr", wide_(m_ + .001, y1 - .002).buffer(-.001), lambda q: box_(q) - .004, .003); lamp(H, B, "body", "tail", wide_(-9, y2), box_, .003); cover(H, B, "body", red, -.0002)
bar_r = tidy(sg.Polygon(px("i", (290, 728), (450, 728), (600, 730), (665, 732), (700, 752), (758, 818), (738, 820), (690, 795), (650, 768), (590, 765), (450, 762), (290, 768)))); ridged(H, B, "body", "chrome", bar_r, px("i", (292, 744), (450, 743), (600, 745), (652, 748), (694, 772), (745, 816)), .006, .014)
def badge(tips, notch, foot, x):
    """The V: two blades that meet at the foot, and the ridge along one. x: how far out its tips are; heights of tips, inner corner and foot."""
    m = 0 if tips[0] < U / 2 else U; g = lambda d, y: (m + d if m == 0 else m - d, y); return tidy(sg.Polygon([g(-.004, notch), g(x - .010, tips[1]), g(x, tips[1] + .001), g(x - .005, tips[1] - .018), g(.010, foot + .008), g(-.004, foot)])), [g(x - .004, tips[1] - .003), g(0, (notch + foot) / 2)]
vt, vb, vn = px("i", (828, 716), (783, 812), (783, 775)); ridged(H, B, "body", "chrome", *badge(vt, vn[1], vb[1], .046), .006, .013)
