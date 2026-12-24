"""The outside: panels cut from the large surfaces along the traced lines, glass, lamps, grille. trim.py goes on from here and writes WORK/body.pkl.
Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the car's own."""
import json, pickle
import shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import shape as Sh
from shape import A, K, L, WORK, np, put, resample
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, block, bowl, cover, each, lamp, mirror, outline, outward, panel, past, plate, raised, ridged, strip, tidy, tube
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); AXLE, TYRE = 1.35, .712                  # 225/55 R19 is .730 across; under the car's weight its middle stands .355 high
B, HB, RF, WS, HA = Skin(S["hull"], (.46, -2.10, 2.05)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"]), Skin(S["glass"])
U, V = B.size; PAINT = dict(gap=.0036, cell=.014, step=.008)
def px(view, *p, sk=B): return sk.lay(K[view], p)
from traces import CUT
def at(piece, *p, sk=B):
    """Places read on an enlarged piece of a photograph."""
    v, x, y, s = CUT[piece]; return px(v, *[(a / s + x, b / s + y) for a, b in p], sk=sk)
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
ln = {n: B.on(L[n]) for n in ("arch_f", "arch_r", "sill_hi", "dA", "dB", "dC", "qs", "fs", "belt", "dlo_top", "ditch", "ws_side", "gate_a", "gate_b", "gate_c", "gate_lo", "lid", "tl_top", "tl_low", "clad_r", "clad_f", "hl_low", "vee", "brow", "rg_low")}
ln["lid"], ln["brow"] = ln["lid"][::-1], ln["brow"][::-1]            # these were measured from the middle outwards
ln["belt"] = np.vstack([ln["belt"][:1], panels.smooth(ln["belt"], .02)[1:-1], ln["belt"][-1:]])
end = lambda n, k: ln[n][k]
near = lambda q, a: np.linalg.norm(q - A(a), axis=1).argmin()
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line] if isinstance(line, str) else line; i, j = near(q, a), near(q, b); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
def far(q):
    """A line whose last place lies near the car's middle runs on over it."""
    q = A(q, float); return np.vstack([q, [(U + .02 if q[-1][0] > U / 2 else -.02, q[-1][1])]])
def whole(g): return so.unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-5])
# ---------------------------------------------------------------- painted panels
tl_t, tl_i, ts_hi, ts_lo = pt(*(Sh.M[k] for k in ("tl_t", "tl_i", "ts_hi", "ts_lo")))
dlo = tidy(sg.Polygon(np.vstack([ln["belt"], ln["dlo_top"][::-1]])).buffer(0), .003)
lamp_top = at("a2", (697, 356), (770, 360), (850, 366), (930, 376), (1000, 384))     # the lamp's upper edge along the wing, to where the bonnet begins
strip_in = at("a2", (1512, 515))[0]; brow_out = end("brow", 0)
wing_top = B.on(L["bonnet"][:160]); wing_top = wing_top[:near(wing_top, lamp_top[-1]) + 1]
cowl_c = end("ws_side", -1)
wing = outline(ln["dA"], seg("arch_f", end("dA", -1), end("fs", -1)), ln["fs"][::-1], seg("hl_low", end("fs", 0), end("hl_low", 0))[:-6], lamp_top, wing_top[::-1], [cowl_c], [end("belt", 0)])
door_f = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("dB", -1)), ln["dB"][::-1], seg("belt", end("dB", 0), end("belt", 0)))
door_r = outline(ln["dB"], seg("sill_hi", end("dB", -1), end("arch_r", 0)), seg("arch_r", end("arch_r", 0), end("dC", -1)), ln["dC"][::-1], seg("belt", end("dC", 0), end("dB", 0)))
side = outline([end("belt", 0)], ln["ws_side"][::-1], ln["ditch"][2:-2], ln["gate_a"], ln["gate_b"], ln["gate_c"], seg("tl_top", ts_hi, tl_t), seg("tl_low", tl_t, end("qs", -1)), ln["qs"][::-1], seg("arch_r", end("qs", 0), end("dC", -1)), ln["dC"][::-1], seg("belt", end("dC", 0), end("belt", -1)), ln["dlo_top"][::-1])
for p in ("side", "wing", "door_f", "door_r"): globals()[p] = tidy(globals()[p].difference(dlo.buffer(.0004)))
side = tidy(side.difference(so.unary_union([door_r, door_f, wing]).buffer(.0002)))
gl = ln["gate_lo"]
gate = outline(far(ln["lid"]), far(gl)[::-1], seg("tl_low", ts_lo, tl_i)).intersection(B.box())
gate_hi = outline(far(ln["lid"]), far(ln["rg_low"])[::-1], ln["gate_c"], seg("tl_top", ts_hi, tl_i)).intersection(B.box())
bump_r = outline(ln["qs"][::-1], seg("arch_r", end("qs", 0), end("arch_r", -1)), far(ln["clad_r"]), far(gl)[::-1], seg("tl_low", ts_lo, end("qs", -1))).intersection(B.box())
HANDLE = {p: [pt(Sh.M[k])[0] for k in ks] for p, ks in (("door-fr", ("fh_f", "fh_r")), ("door-rr", ("rh_f", "rh_r")))}
def cup(part):
    """The hollow for the hand under a handle, and lines round it for the triangles."""
    a, b = HANDLE[part]; m, w = lerp(a, b, .55), nrm(b - a); far_ = lambda q: np.hypot((q - m) @ w / .062, (q - m) @ A([-w[1], w[0]]) / .036); t = np.linspace(0, 2 * np.pi, 50); ring_ = lambda r: m + np.outer(np.cos(t) * .062 * r, w) + np.outer(np.sin(t) * .036 * r, [-w[1], w[0]])
    return dict(inset=lambda q: .015 * ease(np.clip((1.12 - far_(q)) / .75, 0, 1)), along=[*B.along, ring_(1.12), ring_(.6)])
panel(H, B, "door-fr", "paint", door_f, **{**PAINT, **cup("door-fr")}); panel(H, B, "door-rr", "paint", door_r, **{**PAINT, **cup("door-rr")})
panel(H, B, "body", "paint", wing, **PAINT); panel(H, B, "body", "paint", side, **PAINT); panel(H, B, "body", "paint", gate_hi, **PAINT)
# the tailgate: the plate lies in a tray whose upper corners run out into the lamps, and under it a ledge
tray = outline(at("b1", (1095, 898), (1020, 800), (950, 740), (880, 715), (760, 702), (640, 696)), [(U + .02, at("b1", (640, 696))[0][1]), (U + .02, at("b1", (640, 948))[0][1])], at("b1", (640, 948), (900, 952), (1010, 942), (1060, 925)))
tray = tidy(tray.union(affinity.scale(tray, -1, 1, origin=(U, 0))).buffer(0), .010); dish = bowl(tray, .030, .035)
panel(H, B, "body", "paint", gate, inset=dish, along=[A(g.exterior.coords) for g in (tray, tray.buffer(-.035))], back=.06, **{**PAINT, "cell": .011})
refl = tidy(sg.Polygon(px("jp2", *[(130 + a / 1.08, 90 + b / 1.08) for a, b in ((615, 681), (540, 668), (456, 659), (475, 684), (500, 702), (560, 708), (606, 707), (612, 698))])), .003)
panel(H, B, "body", "paint", bump_r, **PAINT)
# ---------------------------------------------------------------- the front bumper: a deep slot for the fog lamp under a fold that sweeps back from it
slot = tidy(outline(at("b3", (770, 640), (1000, 640), (1200, 640), (1302, 640), (1290, 662), (1262, 683), (1215, 693), (1000, 697), (803, 697), (780, 670))), .002)
intake_top = at("b3", (770, 640), (752, 612), (730, 598), (640, 594), (540, 590), (430, 585))
front = outline(ln["fs"], seg("arch_f", end("fs", -1), end("arch_f", 0)), ln["clad_f"], at("b3", (803, 697)), at("b3", (770, 640)), far(intake_top[1:]), far(ln["vee"])[::-1], seg("hl_low", end("hl_low", -1), end("fs", 0))).intersection(B.box())
fold = at("b3", (640, 575), (800, 578), (1000, 578), (1140, 580), (1230, 600), (1290, 622), (1320, 632))
shapely.prepare(slot); fold_ = sg.LineString(fold); room = tidy(outline(fold, at("b3", (1335, 640), (1290, 700), (1240, 730), (1100, 742), (870, 750), (640, 760))))
def scoop(q):
    """Under the fold the paint sinks towards the slot."""
    g = shapely.points(q); d = shapely.distance(g, fold_); e = shapely.distance(g, room.boundary); return .020 * shapely.contains_xy(room, q[:, 0], q[:, 1]) * ease(np.clip(d / .035, 0, 1)) * ease(np.clip(e / .05, 0, 1))
shapely.prepare(room)
panel(H, B, "body", "paint", front.difference(slot), inset=scoop, along=[fold, *B.along], back=.08, **{**PAINT, "cell": .011})
_b = bowl(slot.buffer(.006), .045, .020); H.put("body", "gloss", B.cut(slot.buffer(.006), gap=0, inset=lambda q: .003 + _b(q) + scoop(q), cell=.009, step=.006, radius=.001, depth=.003))
for k in (.33, .66):
    y_ = lerp(slot.bounds[1], slot.bounds[3], k); raised(H, B, "body", "trim", slot.buffer(-.006).intersection(sg.box(slot.bounds[0], y_ - .003, slot.bounds[2] - .09, y_ + .003)), -.026, .001, .010)
fog = at("a2", (1075, 948))[0]; raised(H, B, "body", "chrome", sg.Point(fog).buffer(.017, 20).difference(sg.Point(fog).buffer(.0140, 20)), -.024, .001, .012); lamp(H, B, "body", "silver", sg.Point(fog).buffer(.0142, 20), .034, .005); cover(H, B, "body", sg.Point(fog).buffer(.0140, 20), -.024)
# ---------------------------------------------------------------- grille: a bright V round a dark net, and the maker's sign
inner_v = np.vstack([at("a3", (175, 295), (163, 345), (185, 415), (225, 490), (300, 570), (400, 610), (560, 635), (700, 643))])
mouth = tidy(outline(far(ln["brow"]), far(inner_v)[::-1]).intersection(B.box())); vee_ = tidy(outline(inner_v[:1], [end("vee", 0)], far(ln["vee"][8:]), far(inner_v)[::-1]).intersection(B.box()), .001)
spine = np.vstack([lerp(resample(np.c_[far(ln["vee"][8:]), 0 * far(ln["vee"][8:])[:, 0]], 60)[:, :2], resample(np.c_[far(inner_v), 0 * far(inner_v)[:, 0]], 60)[:, :2], .55)])
bright = tidy(vee_.intersection(sg.Polygon(np.vstack([spine, far(inner_v)[::-1]])).buffer(.0005))); dark_v = whole(vee_.difference(bright))
panel(H, B, "body", "gloss", dark_v, gap=0, radius=.001, depth=.02, cell=.02, step=.008, inset=.006, back=0)
raised(H, B, "body", "chrome", bright, .003, .003, .020, cell=.010, step=.006)
H.put("body", "within", B.cut(so.unary_union([affinity.translate(mouth, d, -abs(d) * .3) for d in (0, .03, .06)]).buffer(.026).intersection(B.box()), gap=0, cell=.03, step=.015, radius=.001, depth=.002, inset=.085))
rim_ = A(mouth.buffer(.004).exterior.coords); rim_ = rim_[rim_[:, 0] > .0005]; rim_ = np.roll(rim_, -1 - np.linalg.norm(np.roll(rim_, -1, 0) - rim_, axis=1).argmax(), 0); m_ = rim_.mean(0); H.put("body", "within", face(grid(np.stack([B.at(rim_, d) for d in (.014, .050, .090)], 1)), B.at(m_[None], .05)[0]))      # the walls of the hole that the net lies in
x0, y0, x1, y1 = mouth.bounds; net = mouth.buffer(-.002); shapely.prepare(net); bars = []
for j, y in enumerate(np.arange(y0, y1, .0125)):                     # short level dashes, each a small roof, staggered from row to row
    for x in np.arange(-.02 + (j % 2) * .018, x1, .036): bars.append((x, y))
bars = A(bars); ok = shapely.contains_xy(net, bars[:, 0], bars[:, 1]) & shapely.contains_xy(net, bars[:, 0] + .024, bars[:, 1] + .004) & (bars[:, 0] > 0); bars = bars[ok]
d4 = [B.at(bars + o, i) for o, i in ((A([0, 0]), .062), (A([.026, .004]), .062), (A([.027, .0095]), .066), (A([.001, .0055]), .066))]; ridge = [B.at(bars + o, .048) for o in (A([.002, .0040]), A([.024, .0075]))]
tri = np.concatenate([np.stack(t, 1) for t in ((d4[0], d4[1], ridge[1]), (d4[0], ridge[1], ridge[0]), (d4[3], ridge[0], ridge[1]), (d4[3], ridge[1], d4[2]), (d4[0], ridge[0], d4[3]), (d4[1], d4[2], ridge[1]))]); nn = nrm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])); flip = nn[:, 2] > .3; tri[flip] = tri[flip][:, ::-1]; nn = np.where(flip[:, None], -nn, nn)
H.put("body", "grille", (tri.reshape(-1, 3), np.repeat(nn, 3, 0), np.arange(len(tri) * 3).reshape(-1, 3)))
def sign(at_, w, h, t):
    """The maker's sign: a rounded ring, and wings in it that meet in a point."""
    s = lambda q: A(q, float) * [w / 2, h / 2] + at_; r = affinity.translate(affinity.scale(sg.box(-.36, -.36, .36, .36).buffer(.64, 16), w / 2, h / 2, origin=(0, 0)), *at_)
    hole = affinity.translate(affinity.scale(sg.box(-.36, -.36, .36, .36).buffer(.64, 16), w / 2 - t, h / 2 - t, origin=(0, 0)), *at_); wings = sg.Polygon(s([(-.92, .42), (-.60, .47), (-.25, .36), (0, -.02), (.25, .36), (.60, .47), (.92, .42), (.62, .22), (.32, .10), (.10, -.12), (0, -.42), (-.10, -.12), (-.32, .10), (-.62, .22)])).buffer(0)
    return r.difference(hole).union(wings.intersection(r))
for name, w, h, x0_, up, deep in (("ef", .150, .124, 0., -.058, .014), ("er", .125, .104, U, .010, .012)):
    c = pt(A(Sh.M_[name]) + [.0005, 0, 0])[0]
    if name == "ef": H.put("body", "gloss", B.cut(affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 32), .092, .080), 0, c[1]).intersection(B.box()), gap=0, inset=.066, radius=.002, depth=.02, cell=.02, step=.007))
    for g_ in each(sign(A([x0_, c[1]]), w, h, .010).intersection(B.box()), 1e-6): H.put("body", "chrome", B.cut(g_, gap=0, inset=-up, radius=.0022, depth=deep, cell=.007, step=.004))
# ---------------------------------------------------------------- lamps in front: dark glass with one round projector, and the bright strip that runs on from the V under it
hl = tidy(outline(lamp_top, at("a2", (1100, 402), (1250, 420), (1450, 458)), [brow_out], [strip_in], at("a2", (1500, 545), (1420, 560), (1300, 556), (1180, 545), (1085, 520)), at("a2", (1050, 533)), seg("hl_low", at("a2", (1000, 535))[0], end("hl_low", 0))[:-6]), .002)
hl = tidy(hl.difference(so.unary_union([wing, front]).buffer(.001))); deep_ = bowl(hl, .050, .030); lamp(H, B, "body", "black", hl.buffer(.0015), lambda q: .003 + deep_(q), .011, .006)
band = tidy(sg.Polygon(at("a2", (1085, 512), (1200, 522), (1320, 530), (1420, 530), (1512, 515), (1505, 540), (1475, 556), (1420, 562), (1300, 556), (1180, 540))), .001); raised(H, B, "body", "chrome", band, .003, .002, .020, cell=.010)
eye = at("a2", (1060, 462))[0]; ring = lambda a, b: sg.Point(eye).buffer(b, 32).difference(sg.Point(eye).buffer(a, 32)).intersection(hl.buffer(-.003))
raised(H, B, "body", "silver", ring(.036, .044), -.012, .002, .030); lamp(H, B, "body", "beam", sg.Point(eye).buffer(.030, 32).intersection(hl.buffer(-.003)), lambda q: .018 + 9 * ((q - eye) ** 2).sum(1), .006); lamp(H, B, "body", "silver", sg.Point(eye).buffer(.037, 32).intersection(hl.buffer(-.003)), .034, .008)
drl = at("a2", (790, 408), (850, 430), (920, 442), (985, 446)); drl2 = at("a2", (1145, 455), (1250, 468), (1350, 482), (1440, 492))
for q in (drl, drl2): H.put("body", "drl", B.cut(sg.LineString(panels.smooth(even(q, 40, False), .010)).buffer(.0048, cap_style=2).intersection(hl.buffer(-.004)), gap=0, inset=.012, radius=.0015, depth=.006, cell=.01, step=.006))
turn = tidy(sg.Polygon(at("a2", (800, 385), (980, 398), (985, 418), (850, 408))), .002).intersection(hl.buffer(-.004)); lamp(H, B, "body", "turn-fr", turn, .014, .008); cover(H, B, "body", hl.difference(band.buffer(.001)).buffer(-.001), -.0005)
# ---------------------------------------------------------------- lamps behind: dark red glass over two rings and a wedge of light
tl = tidy(outline(ln["tl_top"], ln["tl_low"][::-1]), .002); deep_t = bowl(tl, .030, .018); lamp(H, B, "body", "black", tl.buffer(.0015), lambda q: .003 + deep_t(q), .011, .006)
cut_ = sg.LineString(at("b1", (1290, 540), (1262, 590), (1275, 640), (1292, 700))).buffer(.0030); body_l = whole(tl.buffer(-.0035).difference(cut_)); ce = at("b1", (1355, 622))[0]
disc = lambda a, b: sg.Point(ce).buffer(b, 32).difference(sg.Point(ce).buffer(a, 32)).intersection(body_l) if a else sg.Point(ce).buffer(b, 32).intersection(body_l)
for g_ in each(disc(.050, .062), 1e-5): lamp(H, B, "body", "tail", g_, .008, .006)
for g_ in each(disc(0, .038), 1e-5): lamp(H, B, "body", "turn-rr", g_, lambda q: .012 + 8 * ((q - ce) ** 2).sum(1), .006)
bar_o = tidy(sg.Polygon(at("b1", (1500, 566), (1645, 566), (1640, 590), (1560, 592), (1500, 596)))).intersection(body_l); bar_i = tidy(sg.Polygon(at("b1", (1090, 582), (1255, 570), (1250, 596), (1150, 612)))).intersection(body_l); rev = tidy(sg.Polygon(at("b1", (1160, 625), (1245, 628), (1246, 652), (1200, 645)))).intersection(body_l)
for g_, f in ((bar_o, "tail"), (bar_i, "brake"), (rev, "reverse")):
    for q_ in each(g_, 1e-5): lamp(H, B, "body", f, q_, .008, .006)
lit = so.unary_union([disc(.050, .062), disc(0, .038), bar_o, bar_i, rev]); fin_t = whole(tl.buffer(-.003).intersection(sg.Polygon(np.vstack([ln["tl_top"], (ln["tl_top"] - [0, .017])[::-1]]))))
for g_ in each(whole(body_l.difference(lit.buffer(.001)).difference(fin_t.buffer(.0005))), 1e-5): H.put("body", "taillens", B.cut(g_, gap=0, inset=.0005, radius=.0012, depth=.003, cell=.02, step=.007))
for g_ in each(fin_t, 1e-5): H.put("body", "gloss", B.cut(g_, gap=0, inset=-.0010, radius=.0012, depth=.004, cell=.02, step=.007))
cover(H, B, "body", whole(lit.buffer(.0008).intersection(body_l)), -.0005)
# ---------------------------------------------------------------- bonnet with the panel before it, roof
bl = HB.on(L["bonnet"]); uh, vh = HB.size; cw = HB.on(Sh.COWL + [0, .004, .012]); nose_c = near(bl, HB.on(A([(.763, .887, -1.936), (.763, .8871, -1.936)]), n=2)[0]); bc_ = near(bl, HB.on(A([(.60, .905, -2.09), (.60, .9051, -2.09)]), n=2)[0])
hood = outline(past(bl, uh, vh), [(bl[-1][0], -.02), (cw[0][0], -.02)], cw[:near(cw, bl[0]) + 1]).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.0036, cell=.014, step=.008, back=0)
H.put("body", "within", HB.cut(tidy(hood.union(affinity.scale(hood, 1, -1, origin=(0, 0))).buffer(-.035).intersection(HB.box())), gap=0, inset=.02, cell=.05, step=.03, radius=.001, depth=.002))
br = HB.on(L["brow"])[::-1]; nose = outline(bl[bc_:], [(bl[-1][0], -.02), (br[-1][0], -.02)], br[::-1]).intersection(HB.box()); panel(H, HB, "body", "paint", nose, gap=.0036, cell=.012, step=.007, back=0, depth=.012)
dt, wt, sp = RF.on(L["ditch"]), RF.on(L["ws_top"]), RF.on(L["spoil"]); sp_ = L["spoil"][L["spoil"][:, 0] < .53]; sp = RF.on(sp_); top = outline(dt, sp[::-1], [(sp[0][0], -.02), (wt[0][0], -.02)], wt).intersection(RF.box()); lid_z = RF.on(A([(.55, 1.60, 1.55), (0, 1.64, 1.55)]))[:, 0].mean()
panel(H, RF, "body", "roof", top.intersection(sg.box(-1, -1, lid_z, 9)), gap=.007, cell=.024, step=.010, depth=.012); panel(H, RF, "body", "roof", top.intersection(sg.box(lid_z, -1, 99, 9)), gap=.005, cell=.018, step=.008, depth=.016)
# the spoiler's side, which turns down to the tailgate's black piece
p0, s0 = L["ditch"][-1], sp_[-1]; inner_e = lerp(p0, s0, np.linspace(0, 1, 40)[:, None]); far_e = resample(np.vstack([L["gate_a"], L["spoil"][L["spoil"][:, 0] > .53][::-1]]), 40); H.put("body", "roof", face(skin([inner_e, lerp(inner_e, far_e, .5) + [.003, .004, .002], far_e, far_e + [-.012, -.004, -.002]], [5, 5, 1]), (3, 5, 3)))
# ---------------------------------------------------------------- glass
ws = outline(WS.on(L["ws_side"]), WS.on(Sh.COWL[::-1]), [(WS.on(Sh.COWL)[0][0], -.02), (WS.on(L["ws_top"])[0][0], -.02)], WS.on(L["ws_top"])).intersection(WS.box()); clear = WS.shrunk(ws, .040)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.004, radius=.001, depth=.006, cell=.03, step=.012, inset=.002, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
ed, rl = HA.on(Sh.EDGE), HA.on(L["rg_low"]); rl = rl if rl[0][1] > rl[-1][1] else rl[::-1]; rg = outline(ed[::-1], rl, [(rl[-1][0], -.02), (ed[-1][0], -.02)]).intersection(HA.box()); see = HA.shrunk(rg, .035)
panel(H, HA, "body", "gloss", rg.difference(see), gap=.002, radius=.001, depth=.006, cell=.03, step=.012, inset=.001, back=0); panel(H, HA, "body", "rearscreen", see.buffer(.001).intersection(HA.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0011, back=0)
# the black piece between the rear window and the body, and the black face under the spoiler
e3, g3 = resample(Sh.EDGE, 40), resample(L["gate_b"], 40)[::-1] - [.004, 0, 0]; H.put("body", "gloss", face(skin([g3 - [.012, 0, 0], g3, lerp(g3, e3, .5) + [.006, 0, .004], e3, e3 - [.015, 0, .004]], [1, 3, 3, 1]), (3, 1.4, 4)))
s3 = resample(L["spoil"], 80); s3[:, 0] = np.maximum(s3[:, 0], 0); down = s3 + [0, -.016, -.010]; low_ = np.c_[s3[:, 0] * .985, np.full(80, 1.505), 1.795 - .30 * (s3[:, 0] * .985) ** 2]; H.put("body", "gloss", face(skin([s3 + [0, -.006, -.002], down, low_], [2, 5]), (0, .8, 5)))
k_ = s3[:, 0] < .16; H.put("body", "brake", face(skin([lerp(s3[k_], down[k_], .55) + [0, 0, .002], lerp(down[k_], low_[k_], .30) + [0, 0, .003]], 2), (0, 1.0, 6)))
line_ = lambda a, b: (lambda q: np.stack([q[0] + (q[0] - q[1]) * .8, q[1] + (q[1] - q[0]) * .8]))(at("p6", a, b))      # an edge of a pane, straight, and longer than the pane at both ends
r1, r2, r3, r4 = (line_(*p) for p in (((760, 140), (782, 300)), ((690, 140), (697, 298)), ((475, 160), (438, 292)), ((435, 165), (365, 285))))
between = lambda a, b: sg.Polygon([*a, *b[::-1]]).buffer(0)
rear_end = sg.Polygon([*at("p6", (300, 212), (300, 240), (340, 288), (345, 330), (250, 330), (230, 200))]).buffer(0)
clear_ = dlo.buffer(-.022, join_style=1).buffer(-.010).buffer(.010); front_ = sg.Polygon([*r1, (-1, r1[1][1]), (-1, r1[0][1])]).buffer(0); stop = sg.box(at("p6", (1112, 290))[0][0], -1, 99, 99); back_ = sg.Polygon([*r4, (99, r4[1][1]), (99, r4[0][1])]).buffer(0)
panes = [("door-fr", tidy(clear_.intersection(front_).intersection(stop), .008)), ("door-rr", tidy(clear_.intersection(between(r2, r3)), .006)), ("body", tidy(clear_.intersection(back_).difference(rear_end.buffer(.004)), .010))]
for part, p in panes: panel(H, B, part, "tint", p, gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0040, back=0)
panel(H, B, "body", "black", dlo.difference(so.unary_union([p.buffer(-.0005) for _, p in panes])), gap=.002, radius=.0015, depth=.008, cell=.03, step=.010, inset=.0025, back=0)
tail_t = tidy(rear_end.intersection(dlo.buffer(-.002)), .002); raised(H, B, "body", "chrome", tail_t, .0015, .002, .008, cell=.012); strip(H, B, "body", "chrome", seg("belt", end("belt", 4), tail_t.centroid.coords[0] + A([-.02, 0])) + [0, .010], .010, .0030, depth=.006)
if __name__ == "__main__": import trim
