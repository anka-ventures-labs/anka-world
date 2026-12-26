"""The outside: panels cut from the large surfaces along the traced lines, glass, lamps, trim, wheels. Writes WORK/body.pkl and WORK/body.json.
Places in a photograph (`px`) are laid on the surface through its camera; places in metres are the car's own."""
import json, pickle
import shapely, shapely.geometry as sg, shapely.ops as so
from shapely import affinity
import shape as Sh
from shape import A, K, L, WORK, np, put, resample
from vehicles import panels, wheels
from vehicles.outside import Heap, Skin, arch, bowl, cover, each, lamp, mirror, outline, outward, panel, past, plate, raised, ridged, strip, tidy, tube
from vehicles.shapes import ease, even, face, grid, lerp, nrm, oval, skin
S = Sh.load(); H = Heap(); AXLE, TYRE = 1.275, .595                 # 185/60 R15 is .603 across; under the car's weight its middle stands .2975 high
B, HB, RF, WS, HA, DK = Skin(S["hull"], (.40, -1.98, 2.02)), Skin(S["bonnet"]), Skin(S["roof"]), Skin(S["screen"]), Skin(S["glass"]), Skin(S["deck"])
U, V = B.size; PAINT = dict(gap=.0036, cell=.013, step=.007)
ln = {n: B.on(L[n]) for n in ("arch_f", "arch_r", "sill_hi", "sill_lo", "dA", "dB", "dC", "qs", "fs", "belt", "sail", "dlo_top", "ditch", "ws_side", "rg_side", "bs1", "bs2", "lid", "deck", "tl_top", "tl_low", "rb_low", "bonnet", "hl_low", "mouth", "lip", "lip_low")}
end = lambda n, k: ln[n][k]
near = lambda q, a: np.linalg.norm(q - A(a), axis=1).argmin()
def seg(line, a, b):
    """The stretch of a line between the places nearest to a and b, in that direction."""
    q = ln[line] if isinstance(line, str) else line; i, j = near(q, a), near(q, b); return q[i:j + 1] if i <= j else q[j:i + 1][::-1]
def px(view, *p, sk=B): return sk.lay(K[view], p)
def pt(*p, sk=B): return A([sk.on([q, A(q) + [0, 1e-4, 0]], n=2)[0] for q in p])
def far(q):
    """A line whose last place lies near the car's middle runs on over it."""
    q = A(q, float); return np.vstack([q, [(U + .02 if q[-1][0] > U / 2 else -.02, q[-1][1])]])
def whole(g):
    """The pieces of a shape without crumbs. (`tidy` keeps the largest alone.)"""
    return so.unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1e-5])
MID = lambda n: ln[n][-1][1]
ln["qs"] = ln["qs"][::-1]; ln["bs1"] = panels.smooth(ln["bs1"], .008)
for n in ("deck", "lid", "lip", "lip_low"):                           # these were measured from the middle outwards
    ln[n] = ln[n][::-1]
# ---------------------------------------------------------------- painted panels
hl_t, hl_i, ts_hi, ts_lo, qb, tl_t, tl_i = pt(*(Sh.M[k] for k in ("hl_t", "hl_i", "ts_hi", "ts_lo", "qb", "tl_t", "tl_i")))
pillar = px("mf", (845, 299), (822, 311), (815, 318))               # short seam from the windscreen to the black triangle
sail = end("sail", 0); foot_f, foot_r = end("arch_f", -1), end("arch_r", 0)        # behind the front wheel, before the rear one
floor = lambda z, y=.215: pt((.80, y, z))[0]
belt_ = np.vstack([seg("sail", sail, end("belt", 0)), ln["belt"][3:]]); belt_ = np.vstack([belt_[:1], panels.smooth(belt_, .02)[1:-1], belt_[-1:]])
dlo = tidy(sg.Polygon(np.vstack([belt_, ln["dlo_top"][::-1]])).buffer(0), .004)
wing = outline(seg("dA", end("sail", 100), end("dA", -1)), [floor(-.83)], [floor(-.925)], seg("arch_f", foot_f, end("fs", -1)), ln["fs"][::-1], seg("hl_low", end("fs", 0), hl_t), seg("bonnet", hl_t, end("bonnet", 0)), seg("ws_side", end("ws_side", -1), pillar[0]), pillar, seg("dlo_top", pillar[-1], sail), seg("sail", sail, end("dA", 0)))
door_f = outline(ln["dA"], seg("sill_hi", end("dA", -1), end("dB", -1)), ln["dB"][::-1], seg(belt_, end("dB", 0), end("dA", 0)))
door_r = outline(ln["dB"], seg("sill_hi", end("dB", -1), end("dC", -1)), ln["dC"][::-1], seg(belt_, end("dC", 0), end("dB", 0)))
side = outline(pillar[::-1], seg("ws_side", pillar[0], end("ws_side", 0)), ln["ditch"][2:-2], ln["rg_side"], seg("bs1", end("rg_side", -1), ts_hi), seg("tl_top", ts_hi, tl_t), seg("tl_low", tl_t, qb), ln["qs"], seg("arch_r", end("qs", -1), foot_r), ln["dC"][::-1], seg(belt_, end("dC", 0), end("belt", -1)), seg("dlo_top", end("dlo_top", -1), pillar[-1]))
sill = outline([floor(-.83, .30)], [end("dA", -1)], seg("sill_hi", end("dA", -1), end("dC", -1)), [end("arch_r", 0), floor(.885, .255), floor(.905, .205)], ln["sill_lo"][::-1][6:-6], [floor(-.83, .195)])
for p in ("side", "wing"): globals()[p] = tidy(globals()[p].difference(dlo.buffer(.0004)))
sill = tidy(sill.difference(so.unary_union([door_f, door_r, wing, side])))
bump_r = outline(ln["qs"], seg("arch_r", end("qs", -1), end("arch_r", -1)), far(ln["rb_low"][30:]), far(ln["bs2"])[::-1], [ts_lo], seg("tl_low", ts_lo, qb)).intersection(B.box())
lid_hi = outline(far(ln["deck"])[::-1], seg("bs1", end("deck", 0), ts_hi), seg("tl_top", ts_hi, tl_i), far(ln["lid"])).intersection(B.box())
lid_lo = outline(far(ln["lid"]), far(ln["bs2"])[::-1], seg("tl_low", ts_lo, tl_i)).intersection(B.box())
HANDLE = {p: [pt(Sh.M[k])[0] for k in ks] for p, ks in (("door-fr", ("fh_f", "fh_r")), ("door-rr", ("rh_f", "rh_r")))}
def cup(part):
    """The hollow for the hand under a handle, and lines round it for the triangles."""
    a, b = HANDLE[part]; m, w = lerp(a, b, .52), nrm(b - a); far_ = lambda q: np.hypot((q - m) @ w / .060, (q - m) @ A([-w[1], w[0]]) / .030); t = np.linspace(0, 2 * np.pi, 50); ring_ = lambda r: m + np.outer(np.cos(t) * .060 * r, w) + np.outer(np.sin(t) * .030 * r, [-w[1], w[0]])
    return dict(inset=lambda q: .014 * ease(np.clip((1.12 - far_(q)) / .75, 0, 1)), along=[*B.along, ring_(1.12), ring_(.6)])
panel(H, B, "door-fr", "paint", door_f, **{**PAINT, **cup("door-fr")}); panel(H, B, "door-rr", "paint", door_r, **{**PAINT, **cup("door-rr")})
panel(H, B, "body", "paint", wing, **PAINT); panel(H, B, "body", "paint", side, **PAINT); panel(H, B, "body", "paint", sill, **{**PAINT, "gap": .002}, back=0); panel(H, B, "body", "paint", lid_hi, depth=.003, dark="paint", back=0, **PAINT); H.put("body", "within", B.cut(tidy(lid_hi.buffer(.005).difference(sg.LineString(far(ln["deck"])).buffer(.026))), gap=0, inset=.02, cell=.05, step=.03, radius=.001, depth=.002))       # its upper edge meets the lid's top: no dark wall there
# the boot lid's lower half: the plate lies in a shallow tray with slanting sides
tray = outline(px("br", (640, 545), (598, 590), (570, 635), (545, 665), (520, 680), (440, 676), (340, 660)), [(U + .02, px("br", (340, 660))[0][1]), (U + .02, MID("lid") + .05)], px("br", (640, 480)))
tray = tidy(tray.union(affinity.scale(tray, -1, 1, origin=(U, 0))).buffer(0), .012); dish = bowl(tray, .018, .045); below = shapely.box(-9, -9, 99, MID("lid") + .01)
panel(H, B, "body", "paint", lid_lo, inset=dish, along=[A(g.exterior.coords) for g in (tray, tray.buffer(-.045))], back=.05, **{**PAINT, "cell": .010})
refl = tidy(sg.Polygon(px("br", (912, 951), (895, 933), (872, 926), (800, 928), (720, 932), (657, 936), (690, 962), (725, 974), (800, 977), (855, 974), (890, 963))), .004)
panel(H, B, "body", "paint", bump_r.difference(refl.buffer(.002)), **PAINT)
raised(H, B, "body", "reflector", refl, -.004, .002, .012); H.put("body", "black", B.cut(refl.buffer(.006), gap=0, inset=.016, cell=.03, step=.012, radius=.0005, depth=.002))
# ---------------------------------------------------------------- the front: corners in the car's colour round a black mouth
mouth = ln["mouth"][24:]; low = px("wf", (640 + 1050 / 2.2, 370 + 1530 / 2.2), (640 + 950 / 2.2, 370 + 1538 / 2.2), (640 + 850 / 2.2, 370 + 1532 / 2.2), (640 + 700 / 2.2, 370 + 1520 / 2.2), (640 + 560 / 2.2, 370 + 1498 / 2.2), (640 + 480 / 2.2, 370 + 1465 / 2.2), (640 + 430 / 2.2, 370 + 1420 / 2.2))
inner = px("wf", (640 + 1370 / 2.2, 370 + 785 / 2.2), (640 + 1410 / 2.2, 370 + 783 / 2.2), (640 + 1460 / 2.2, 370 + 812 / 2.2))
corner = outline(ln["fs"], seg("arch_f", end("fs", -1), end("arch_f", 0)), low[::-1], mouth[::-1], inner[::-1], seg("hl_low", inner[0], end("fs", 0)))
z1 = lambda *p: px("wf", *[(640 + a / 2.2, 370 + b / 2.2) for a, b in p])
hole = tidy(sg.Polygon(z1((950, 922), (850, 933), (800, 958), (745, 1000), (710, 1050), (688, 1100), (660, 1170), (635, 1250), (610, 1320), (606, 1360), (640, 1388), (740, 1400), (830, 1380), (880, 1330), (898, 1290), (880, 1245), (800, 1205), (783, 1180), (800, 1120), (850, 1020), (900, 950))), .003); hole = hole.buffer(-.005).buffer(.010, 12).buffer(-.005, 12)
fin = z1((950, 922), (1060, 912), (1170, 902), (1260, 890))        # over the pocket the paint folds back, and the fold runs out towards the mouth
shapely.prepare(hole); brow = sg.LineString(np.vstack([z1((710, 1050), (745, 1000), (800, 958), (850, 933)), fin])); inside_ = tidy(outline(np.vstack([z1((688, 1100), (710, 1050), (745, 1000), (800, 958), (850, 933)), fin]), z1((1400, 930), (1420, 1060), (1300, 1230), (1150, 1430), (1000, 1490), (898, 1290))))
rest_ = sg.LineString(z1((1260, 890), (1400, 930), (1420, 1060), (1300, 1230), (1150, 1430), (1000, 1490), (900, 1290)))
def sink(q):
    """The field below that fold lies back, deepest under it."""
    g = shapely.points(q); d = shapely.distance(g, brow); t = shapely.line_locate_point(brow, g, normalized=True); return .026 * shapely.contains_xy(inside_, q[:, 0], q[:, 1]) * ease(np.clip(shapely.distance(g, rest_) / .05, 0, 1)) * np.exp(-(d / .11) ** 2) * np.clip((1.02 - t) / .45, 0, 1)
panel(H, B, "body", "paint", corner.difference(hole), inset=sink, along=[A(brow.coords), A(brow.parallel_offset(.004, "right").coords), *B.along], back=.07, **{**PAINT, "cell": .009})
_b = bowl(hole.buffer(.008), .050, .030); H.put("body", "gloss", B.cut(hole.buffer(.008), gap=0, inset=lambda q: .004 + _b(q) + sink(q), cell=.008, step=.006, radius=.001, depth=.003))
fog = pt(Sh.M["fog"] + [.012, 0, -.012])[0]
raised(H, B, "body", "chrome", sg.Point(fog).buffer(.027, 24).difference(sg.Point(fog).buffer(.0235, 24)), -.024, .0015, .016); lamp(H, B, "body", "silver", sg.Point(fog).buffer(.0240, 24), lambda q: .036 - 14 * ((q - fog) ** 2).sum(1), .004); cover(H, B, "body", sg.Point(fog).buffer(.0225, 24), -.024)
# nose: a shield in the car's colour that carries the sign, between two black bands with a bright strip in each
z2 = lambda *p: px("wf", *[(1200 + a / 2.4, 560 + b / 2.4) for a, b in p])
bon = ln["bonnet"]; edge = far(bon); shield = tidy(outline(z2((560, 232), (640, 275), (720, 320), (780, 373), (700, 375), (760, 420), (830, 455), (890, 461)), [(-.02, z2((890, 461))[0][1]), (-.02, bon[-1][1] - .003)], seg("bonnet", end("bonnet", -1), z2((560, 232))[0]) - [0, .003]).intersection(B.box()), .003)
panel(H, B, "body", "paint", shield, **{**PAINT, "cell": .009})
face_ = outline(seg("bonnet", end("bonnet", -1), hl_i), seg("hl_low", hl_i, inner[0]), inner, mouth, [mouth[-1]], far(ln["lip"]), [(-.02, ln["lip"][-1][1]), (-.02, bon[-1][1])]).intersection(B.box())
face_ = tidy(face_.difference(shield.buffer(.001)).difference(corner.buffer(.0005))); upper = shapely.box(-1, z2((880, 505))[0][1], 9, 99)
bars_top = z2((880, 505))[0][1] - .012
mask = tidy(face_.intersection(outline(z2((1280, 760), (330, 505), (560, 540), (840, 505), (890, 505))[1:], [(-.05, bars_top + .012), (-.05, 9), (9, 9), (9, z2((330, 505))[0][1])])))
gulf = whole(face_.difference(mask))
panel(H, B, "body", "gloss", mask, gap=.0005, radius=.002, depth=.02, cell=.011, step=.006, inset=.006, back=0)
H.put("body", "within", B.cut(gulf.buffer(.070).intersection(B.box()), gap=0, cell=.03, step=.015, radius=.001, depth=.002, inset=.050))
y0_, y1_ = gulf.bounds[1], gulf.bounds[3]
for y in np.arange(y0_ + .012, y1_, .0300):                         # level bars, each with a lip that catches the light
    x = np.linspace(-.02, gulf.bounds[2] + .02, 60); sag = lambda h: np.c_[x, np.full(60, h) + .012 * (x / .5) ** 2]
    g = outline(sag(y), sag(y + .0125)[::-1]).intersection(gulf.buffer(-.001)).intersection(B.box())
    for g_ in each(g, 2e-5): H.put("body", "grille", B.cut(g_, gap=0, inset=lambda q, y=y: .004 + .9 * np.clip(q[:, 1] - y - .012 * (q[:, 0] / .5) ** 2, 0, .02), radius=.0012, depth=.022, cell=.03, step=.014))
bright = tidy(sg.Polygon(z2((343, 296), (480, 312), (620, 325), (735, 342), (765, 362), (770, 372), (700, 366), (560, 345), (430, 325), (343, 309))), .001); raised(H, B, "body", "chrome", bright, .002, .0015, .012, cell=.012)
def sign(at, w, h, high):
    """The maker's sign: two ovals that cross in a third. at: its middle on the flat map."""
    el = lambda cx, cy, a, b, t: affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 32), a, b), cx, cy).difference(affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 32), a - t, b - t * .85), cx, cy)); k = w / 2; m = h / 2
    g = so.unary_union([el(0, 0, k, m, .13 * k), el(0, .40 * m, .74 * k, .43 * m, .13 * k), el(0, -.02 * m, .27 * k, .93 * m, .105 * k)]); return affinity.translate(g, *at), high
for name, w, h, x0 in (("ef", .158, .112, 0.), ("er", .132, .090, U)):
    c = pt(A(Sh.M_[name]) + [.0005, 0, 0])[0]; g, high = sign((x0, c[1]), w, h, .006); field = affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 32), w / 2 - .004, h / 2 - .004), x0, c[1]).intersection(B.box())
    if name == "ef": H.put("body", "gloss", B.cut(field, gap=0, inset=-.0025, radius=.0005, depth=.004, cell=.02, step=.006))
    for g_ in each(g.intersection(B.box()), 1e-6): H.put("body", "chrome", B.cut(g_, gap=0, inset=-high, radius=.0016, depth=.007, cell=.006, step=.0035))
# the lip under the grille: a blade in the car's colour, black at its ends
lip = outline(far(ln["lip"])[::-1], far(ln["lip_low"])).intersection(B.box()); panel(H, B, "body", "paint", lip, inset=lambda q: -.006 * np.clip((ln["lip"][0][0] + .03 - q[:, 0]) / .2, 0, 1), **{**PAINT, "gap": .002, "cell": .009}, back=0)
foot_ = pt((.002, .222, -2.17), (.50, .215, -2.05), (.70, .215, -1.80)); chin = outline(far(ln["lip_low"]), [(-.02, foot_[0][1])], foot_, [(low[-1][0] - .02, foot_[2][1])], low[::-1][1:], [mouth[-1]], [end("lip", 0)]).intersection(B.box())
panel(H, B, "body", "trim", tidy(chin.difference(corner.buffer(.0005)).difference(lip)), gap=0, radius=.003, depth=.03, cell=.02, step=.010, inset=.008, back=0)
# ---------------------------------------------------------------- bonnet, roof, boot lid's top
bl = HB.on(L["bonnet"]); uh, vh = HB.size; cowl = HB.on(Sh.COWL + [0, .004, .010]); hood = outline(past(bl, uh, vh), [(bl[-1][0], -.02), (cowl[0][0], -.02)], cowl).intersection(HB.box()); panel(H, HB, "body", "paint", hood, gap=.0036, cell=.013, step=.007, back=0); H.put("body", "within", HB.cut(tidy(hood.buffer(-.035).union(affinity.scale(hood, 1, -1, origin=(0, 0)).buffer(-.035)).intersection(HB.box())), gap=0, inset=.02, cell=.05, step=.03, radius=.001, depth=.002))
dt, wt, rt = RF.on(L["ditch"]), RF.on(L["ws_top"]), RF.on(L["rg_top"]); top = outline(dt, rt[::-1], [(rt[0][0], -.02), (wt[0][0], -.02)], wt).intersection(RF.box()); panel(H, RF, "body", "roof", top, gap=.007, cell=.022, step=.010, depth=.012)
b1 = DK.on(L["bs1"][: near(L["bs1"], L["deck"][-1]) + 1]); dl, rl = DK.on(L["deck"][::1]), DK.on(put("rg_low", 80)); panel(H, DK, "body", "paint", outline(b1, dl[::-1], [(dl[0][0], -.02), (rl[-1][0], -.02)], rl[::-1]).intersection(DK.box()), gap=.0006, cell=.014, step=.007, depth=.003, dark="paint", back=0)
# ---------------------------------------------------------------- glass
ws = outline(WS.on(L["ws_side"]), WS.on(Sh.COWL[::-1]), [(WS.on(Sh.COWL)[0][0], -.02), (WS.on(L["ws_top"])[0][0], -.02)], WS.on(L["ws_top"])).intersection(WS.box()); clear = WS.shrunk(ws, .035)
panel(H, WS, "body", "gloss", ws.difference(clear), gap=.004, radius=.001, depth=.006, cell=.03, step=.012, inset=.002, back=0); panel(H, WS, "body", "windscreen", clear.buffer(.001).intersection(WS.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
rg = outline(HA.on(L["rg_side"]), HA.on(put("rg_low", 80)), [(HA.on(put("rg_low", 80))[-1][0], -.02), (HA.on(L["rg_top"])[0][0], -.02)], HA.on(L["rg_top"])).intersection(HA.box()); see = HA.shrunk(rg, .030)
panel(H, HA, "body", "gloss", rg.difference(see), gap=.004, radius=.001, depth=.006, cell=.03, step=.012, inset=.002, back=0); panel(H, HA, "body", "rearscreen", see.buffer(.001).intersection(HA.box()), gap=0, radius=.0005, depth=.002, cell=.03, step=.012, inset=.0021, back=0)
def line_(v, a, b):
    """An edge of a pane, straight, and longer than the pane at both ends."""
    a, b = px(v, a, b); return np.stack([a + (a - b) * .8, b + (b - a) * .8])
y1 = lambda a, b: line_("mf", *[(180 + p / 2.1, 70 + q / 2.1) for p, q in (a, b)])
r0, r1, r2, r3, r4, r5 = (y1(*p) for p in (((1245, 372), (1322, 628)), ((722, 160), (655, 490)), ((655, 160), (562, 482)), ((355, 225), (290, 445)), ((338, 225), (278, 440)), ((232, 262), (172, 405))))   # edges of the panes, front to back
def between(a, b): return sg.Polygon([*a, *b[::-1]]).buffer(0)
clear_ = dlo.buffer(-.020, join_style=1).buffer(-.010).buffer(.010)
quarter_ = sg.Polygon([*r5, (99, r5[-1][1]), (99, r5[0][1])]).buffer(0)
panes = [("door-fr", tidy(clear_.intersection(between(r0, r1)), .008)), ("door-rr", tidy(clear_.intersection(between(r2, r3)), .006)), ("door-rr", tidy(clear_.intersection(between(r4, r5)), .004))]
for part, p in panes: panel(H, B, part, "tint", p, gap=0, radius=.0008, depth=.004, cell=.04, step=.012, inset=.0040, back=0)
frame = dlo.difference(so.unary_union([p.buffer(-.0005) for _, p in panes])); panel(H, B, "body", "black", frame, gap=.002, radius=.0015, depth=.008, cell=.03, step=.010, inset=.0025, back=0)
bright_ = lambda q: strip(H, B, "body", "chrome", q, .0075, .0030, depth=.005)
bright_(belt_[near(belt_, end("dA", 0)) + 10:-4] + [0, .012])
# ---------------------------------------------------------------- headlamps: dark bowls behind clear glass, three hooks of light and the turn signal at the inner end
hl = tidy(outline(seg("bonnet", hl_t, hl_i) - [0, .004], [hl_i], ln["hl_low"][::-1]), .003); hl = tidy(hl.difference(corner.buffer(.001)).difference(wing.buffer(.001)))
deep = bowl(hl, .045, .030); lamp(H, B, "body", "black", hl.buffer(.0015), lambda q: .003 + deep(q), .010, .006)
band = tidy(sg.Polygon(z1((390, 330), (470, 395), (560, 452), (640, 490), (780, 520), (980, 555), (1160, 588), (1300, 612), (1160, 602), (980, 572), (780, 538), (640, 508), (540, 470), (450, 420), (380, 362))), .001)
for g_ in each(hl.buffer(-.004).intersection(band), 1e-5): H.put("body", "silver", B.cut(g_, gap=0, inset=.014, radius=.001, depth=.01, cell=.012, step=.006))
hooks = [z1((660, 520), (680, 560), (700, 592)), z1((738, 620), (790, 628), (842, 634)), z1((845, 568), (868, 610), (888, 640), (915, 658), (970, 665), (1028, 670)), z1((1018, 595), (1040, 640), (1062, 672), (1090, 690), (1150, 695), (1218, 700)), z1((1108, 583), (1160, 615), (1220, 645), (1300, 665), (1400, 680), (1520, 688))]
for q in hooks: H.put("body", "drl", B.cut(sg.LineString(panels.smooth(even(q, 40, False), .010)).buffer(.0036, cap_style=2).intersection(hl.buffer(-.003)), gap=0, inset=.012, radius=.0015, depth=.006, cell=.01, step=.005))
for c_, a_, b_ in ((z1((765, 575))[0], .036, .026), (z1((950, 605))[0], .040, .026), (z1((1125, 655))[0], .030, .020)):
    g_ = affinity.translate(affinity.scale(sg.Point(0, 0).buffer(1, 24), a_, b_), *c_).intersection(hl.buffer(-.006)); lamp(H, B, "body", "silver", g_, lambda q, c_=c_: .030 + 6 * ((q - c_) ** 2).sum(1), .006)
    lamp(H, B, "body", "beam", affinity.scale(g_, .55, .55), lambda q, c_=c_: .022 + 6 * ((q - c_) ** 2).sum(1), .005)
turn = tidy(sg.Polygon(z1((1290, 615), (1400, 628), (1490, 655), (1535, 680), (1400, 665), (1300, 645))), .003).intersection(hl.buffer(-.004)); lamp(H, B, "body", "turn-fr", turn, lambda q: .010 + .003 * np.abs((q[:, 0] / .007) % 1 * 2 - 1), .004); cover(H, B, "body", hl.buffer(-.001), -.0005)
# ---------------------------------------------------------------- tail lamps: red glass over the whole, clear below, split where the boot lid opens
tl = tidy(outline(ln["tl_top"], ln["tl_low"][::-1]), .003); y6 = lambda *p: px("mr", *[(60 + a / 1.8, 80 + b / 1.8) for a, b in p])
cut_ = sg.LineString(np.vstack([y6((952, 480), (948, 510), (910, 545), (893, 590), (885, 640), (880, 700), (878, 730))])).buffer(.0035)
deep = bowl(tl, .030, .018); lamp(H, B, "body", "black", tl.buffer(.0015), lambda q: .003 + deep(q), .010, .006)
clear_l = [tidy(sg.Polygon(y6((900, 604), (1000, 600), (1100, 598), (1190, 602), (1170, 640), (1130, 664), (1050, 668), (960, 668), (898, 664))), .004), tidy(sg.Polygon(y6((624, 596), (700, 600), (790, 598), (875, 602), (872, 658), (800, 640), (700, 620))), .003)]
body_l = tl.buffer(-.0035).difference(cut_); red_ = whole(body_l.difference(so.unary_union([g.buffer(.0015) for g in clear_l])))
rib = lambda q: .016 + .0025 * np.abs((q[:, 0] / .009) % 1 * 2 - 1)
for g_ in each(tidy(sg.Polygon(y6((925, 560), (1000, 555), (1215, 552), (1200, 578), (1000, 580), (912, 582)))).intersection(red_), 1e-5) + each(tidy(sg.Polygon(y6((680, 560), (780, 552), (880, 548), (876, 578), (780, 580), (650, 582)))).intersection(red_), 1e-5): lamp(H, B, "body", "tail", g_, rib, .006)
for g_ in each(tidy(sg.Polygon(y6((935, 520), (1000, 512), (1250, 508), (1225, 540), (1000, 542), (925, 548)))).intersection(red_), 1e-5): lamp(H, B, "body", "brake", g_, rib, .006)
for g_, f in zip(clear_l, ("turn-rr", "reverse")):
    for q_ in each(g_.intersection(body_l), 1e-5): lamp(H, B, "body", f, q_, rib, .005)
for g_ in each(red_, 1e-5): H.put("body", "taillens", B.cut(g_, gap=0, inset=.0005, radius=.0012, depth=.003, cell=.02, step=.006))
for g_ in clear_l: cover(H, B, "body", g_.intersection(body_l), -.0005)
# the car's name, left of the plate, and its grade on the right
xr_ = lambda *p: px("xr", *p); a_, b_ = pt((.523, .795, 2.13), (.405, .795, 2.16)); wide_ = np.linalg.norm(b_ - a_); way = (b_ - a_) / wide_
def letters(shapes, a, w, h, mirror_):
    """Letters as wide strokes; on the left side of the car they are drawn from the outside inwards."""
    for q, wd in shapes: H.put("name", "chrome", B.cut(sg.LineString(a + np.outer(A(q)[:, 0] * w, way) + np.outer(A(q)[:, 1] * h, [0, 1]) + np.outer(A(q)[:, 1] * h * .22, way)).buffer(wd, cap_style=2, join_style=2), gap=0, inset=-.0035, radius=.0007, depth=.004, cell=.02, step=.006), mirror=mirror_)
letters([([(0, 1), (.10, 0), (.24, 1)], .0024), ([(.33, 0), (.33, 1)], .0026), ([(.44, .5), (.46, .12), (.54, 0), (.62, 0), (.70, .12), (.72, .5), (.70, .88), (.62, 1), (.54, 1), (.46, .88), (.44, .5)], .0022), ([(1, .92), (.92, 1), (.84, 1), (.79, .80), (.84, .55), (.95, .45), (1, .20), (.94, 0), (.82, 0), (.77, .08)], .0022)], a_, wide_, .024, "left")
g0 = pt((.478, .765, 2.14))[0]; way = -way; letters([([(1, .85), (.80, 1), (.25, 1), (0, .75), (0, .25), (.25, 0), (.75, 0), (1, .2), (1, .5), (.55, .5)], .0022)], g0 - [.0, 0], -.036, .022, False)
if __name__ == "__main__": import trim
