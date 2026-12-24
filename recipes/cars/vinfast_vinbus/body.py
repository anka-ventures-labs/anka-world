"""The outside of the bus and what is seen through its windows. Every outline is read off a photograph and laid on the one large sheet of skin.py.
Writes WORK/vinfast_vinbus.pkl. The right side has the doors. The left is its reflection with windows in their place."""
from skin import *
import marks  # before kit, whose folder has one too
from kit import Heap, plate, tube, write_json  # the VF 5's
import os
import pickle
import sys

import shapely
import shapely.geometry as sg
import shapely.ops as so
from shapely import affinity
from vehicles import panels, wheels
from vehicles.shapes import face, fill, grid, lerp, nrm, oval

WORK = Path(os.environ.get("WORK", "."))
AXLE, STANDS = 2.778, .466
H = Heap()
PLAIN = "plain" in sys.argv  # what the far copy is thinned from: no open seams, louvres as lines, so that the triangles go where the outline is
CAMS = {k: marks.Cam(r["c"], r["size"], r["mid"]) for k, r in json.loads((HERE / "measured/cameras.json").read_text()).items()}


def fitted():
    p = WORK / "wall.pkl"
    if p.exists() and p.stat().st_mtime > max((HERE / f).stat().st_mtime for f in ("skin.py", "sheets_common.py")):
        return pickle.loads(p.read_bytes())
    s = wall()
    s.g = s.soft = s.F = None
    p.write_bytes(pickle.dumps(s))
    return s


S = fitted()
F = panels.Flat(S)
UB, VB = F.pu[-1], F.pv[-1]
step_ = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def P(crop, *pts, left=False):
    """Places in a crop of marks.py on the sheet, in flat metres. left: the photograph shows the bus's left."""
    v, x, y, k = marks.C[crop]
    c, m = CAMS[v], A([-1, 1, 1]) if left else A([1, 1, 1])
    d = c.sight(A(pts, float) * k + [x, y]) * m
    return panels.lay(c.place * m - [0, GROUND, 0], list(d), S, F)


def at(q, inset=0.0):
    u, v = F.back(np.atleast_2d(q))
    X = S.eval(u, v)
    return X - S.frame(u, v)[2] * np.reshape(inset, (-1, 1)) if np.any(inset) else X


def spot(p):
    u, v, _ = S.foot(np.atleast_2d(A(p, float)))
    return F.to(u, v)[0]


normal = lambda q: S.frame(*F.back(np.atleast_2d(q)))[2][0]
join_ = lambda *q: np.vstack(q)
curve = lambda q, sharp=50, closed=False: panels.curve(q, sharp, h=.02, closed=closed)
poly = lambda q, r=0.0, sharp=50: panels.rnd(panels.big(sg.Polygon(curve(q, sharp, True)).buffer(0)), r)
quad = lambda q, r=.02: panels.rnd(panels.big(sg.Polygon(q).buffer(0)), r)
full = sg.box(0, 0, UB, VB)
polys = lambda p: [g for g in getattr(p, "geoms", [p]) if g.geom_type == "Polygon" and g.area > 2e-5]


def put(finish, p, side="both", part="body", dark="gap", back=.02, **k):
    """A panel, its shut lines dark, a board behind it. side: both, right or left."""
    k = dict(gap=.004, cell=.05, step=.025, radius=.003, depth=.010) | k
    if PLAIN:
        k["gap"], k["radius"] = 0, min(k["radius"], .002)
        back, dark = 0, finish
        if k["depth"] < .025:
            k["depth"] = .003
    w, out = [], []
    for g in polys(p.intersection(full)):
        if k["gap"] and g.buffer(-.006).is_empty:
            continue
        out.append((finish, panels.cut(S, F, g, walls=w, **k)))
        if back:
            i = k.get("inset", 0.0)
            out.append((dark, panels.bare(S, F, g.buffer(.003), inset=(0.0 if callable(i) else i) + back, cell=.4, step=.2)))
    out += [(dark, m) for m in w]
    for f, m in out:
        lay_(part, f, m, side)


def lay_(part, finish, m, side="both"):
    v, n, f = m
    if side in ("both", "right"):
        H.put(part, finish, m, mirror=False)
    if side in ("both", "left"):
        H.put(part, finish[:-1] + "l" if finish.startswith("turn") else finish, (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]), mirror=False)


# ---------------------------------------------------------------- lines
over = lambda q, e=.05: join_(q[:1] + nrm(q[0] - q[1]) * e, q, q[-1:] + nrm(q[-1] - q[-2]) * e)
# lower edge of the green roof, from the middle of the nose to the middle of the tail
nose_r = P("f", (817, 121), (700, 121), (600, 122), (520, 124), (437, 128))
nose_r[0, 0] = -.02
side_r = P("s2", (1385, 229), (1270, 228), (1240, 235), (1200, 262), (1160, 297), (1135, 307), (1095, 307), (1070, 302), (1030, 273), (985, 240), (960, 220), (930, 213), (793, 209), (453, 203), (101, 186))
rear_r = P("s1", (1130, 176), (655, 153), (260, 141))
tail_r = P("r", (300, 207), (355, 198), (440, 203), (600, 217), (760, 233), (929, 250), left=True)
tail_r[-1, 0] = UB + .02
ROOFLINE = curve(join_(nose_r, side_r, rear_r, tail_r))
above = sg.Polygon(join_(ROOFLINE, [(UB + .02, 9), (-.02, 9)])).buffer(0)
belly = sg.box(-.02, -1, UB + .02, spot((1.22, .20, 0))[1])
LIPLOW = join_([(-.02, P("f", (800, 1020))[0, 1])], P("f", (500, 1020)), P("a", (770, 1648)))
HEM = curve(join_(LIPLOW, P("a", (735, 1660), (657, 1650)), P("s2", (1310, 848), (1146, 848), (845, 843), (440, 838)), P("s1", (1030, 838), (720, 838), (596, 841), (400, 835), (176, 806)), P("r", (330, 1523), (400, 1518), (452, 1512), (929, 1474), left=True), [(UB + .02, P("r", (929, 1474), left=True)[0, 1])]))
body_ = sg.Polygon(join_(HEM, [(UB + .02, 9), (-.02, 9)])).buffer(0)

fin = poly(P("s2", (948, 402), (1035, 402), (1055, 408), (1190, 510), (1300, 582), (1408, 655), (1408, 838), (1190, 848), (1146, 848), (1146, 770), (1142, 700), (1128, 650), (1098, 608), (1005, 497), (945, 414)), .008)
door_x = P("s2", (1190, 500), (1190, 848))[:, 0].mean()
sill_y = P("s2", (1300, 822))[0, 1]
front_x = P("a", (660, 1400), (660, 1550))[:, 0].mean()  # where the front bumper begins
seam_f = P("f", (535, 825), (534, 958))[:, 0].mean()
bump_top = join_(P("a", (640, 1183), (668, 1205), (740, 1265), (830, 1310), (935, 1318), (1017, 1315)), P("f", (650, 827), (770, 828), (776, 836), (817, 837)))
bump_top[-1, 0] = -.02
lip_ = join_(P("a", (735, 1660), (760, 1630), (840, 1560), (900, 1538), (1058, 1518)), P("f", (650, 957), (817, 950)))
lip_[-1, 0] = -.02
bumper = panels.big(sg.Polygon(join_(curve(bump_top), curve(lip_)[::-1], [(front_x + .05, P("a", (657, 1650))[0, 1])])).buffer(0)).intersection(sg.box(-1, -1, front_x - .001, 9))
lip = panels.big(sg.Polygon(join_(curve(lip_), LIPLOW)).buffer(0))

box_side = P("s1", (190, 492), (435, 497), (470, 508), (585, 590), (598, 612), (596, 841), (400, 835), (176, 806))
box_rear = P("r", (330, 1523), (400, 1518), (452, 1512), (450, 1360), (448, 1003), (390, 922), (345, 910), left=True)
box = poly(join_(box_side, box_rear), .006)
split_ = P("s1", (190, 492), (176, 806))[:, 0].mean()
vent = poly(P("s1", (245, 535), (445, 537), (480, 550), (560, 610), (576, 640), (568, 800), (548, 825), (420, 818), (232, 790), (212, 768), (218, 565)), .012)
slats = poly(P("s1", (245, 562), (445, 562), (545, 632), (543, 795), (405, 790), (240, 763)), .006)
stern_top = join_(P("r", (452, 1355), (929, 1326), left=True), [(UB + .02, P("r", (929, 1326), left=True)[0, 1])])
stern_low = join_(P("r", (452, 1512), (929, 1474), left=True), [(UB + .02, P("r", (929, 1474), left=True)[0, 1])])
stern = sg.Polygon(join_(stern_top, stern_low[::-1])).buffer(0)
tray = panels.rnd(sg.Polygon(join_(P("r", (738, 1330), (795, 1428), (815, 1446), (929, 1434), left=True), [(UB + .3, P("r", (929, 1434), left=True)[0, 1]), (UB + .3, 9), (P("r", (738, 1330), left=True)[0, 0] - .02, 9)])).buffer(0), .01)

lampblue = lambda *q: sg.LineString(curve(join_(*q), 40)).buffer(.0165, cap_style="flat")
blue = [
    sg.Polygon(join_(ROOFLINE - [0, .012], (ROOFLINE - [0, .043])[::-1])).buffer(0).difference(sg.box(*P("s2", (1150, 330))[0], *(P("s2", (1066, 262))[0] + [0, .1]))),
    lampblue([(UB + .05, P("r", (929, 893), left=True)[0, 1])], P("r", (929, 893), (452, 890), (285, 888), left=True), P("s1", (200, 485), (640, 490), (880, 496), (915, 502), (950, 522), (1120, 650), (1330, 800), (1360, 818), (1390, 823), (1443, 823))),
    lampblue(P("s2", (442, 826), (540, 826), (570, 818), (600, 800), (785, 660), (873, 598), (990, 512), (996, 500), (940, 410), (937, 400), (946, 395), (1035, 394), (1057, 401), (1190, 497))),
    lampblue(P("s2", (1204, 508), (1390, 633))),
    lampblue(P("a", (677, 1160), (800, 1172), (960, 1191)), P("f", (700, 748), (735, 755), (755, 775), (777, 822))),
]
BLUE = so.unary_union(blue)

# ---------------------------------------------------------------- openings
arch = lambda q: panels.big(sg.Polygon(curve(q, 60, True)).buffer(0))
wellR = arch(P("s1", (715, 860), (715, 838), (718, 760), (745, 690), (800, 638), (880, 612), (960, 632), (1010, 690), (1030, 760), (1031, 838), (1031, 860)))
wellF = arch(P("s2", (848, 865), (848, 843), (850, 760), (880, 690), (930, 640), (985, 623), (1040, 630), (1090, 670), (1112, 740), (1116, 848), (1116, 865)))
wells = wellR.union(wellF)
flare = (wellR.buffer(.055).union(wellF.buffer(.055))).difference(wells).difference(fin.buffer(.002)).intersection(body_)
s1, s2 = (lambda *q: P("s1", *q)), (lambda *q: P("s2", *q))
W_BACK = [quad(s1((160, 205), (628, 218), (628, 455), (160, 452))), quad(s1((672, 220), (1108, 232), (1108, 575), (985, 490), (672, 462))), quad(s1((1165, 238), (1385, 243), (1385, 610), (1165, 605)))]
W_MID = [quad(s2((455, 238), (768, 243), (768, 610), (478, 606))), quad(s2((800, 246), (930, 250), (1050, 335), (1180, 348), (1180, 470), (1060, 384), (936, 378), (926, 400), (975, 500), (800, 618)))]
exit_ = sg.Polygon(s2((87, 312), (437, 312), (437, 822), (87, 822))).buffer(0)
mid_x = s2((270, 500))[0, 0]
entry = sg.box(front_x + .012, sill_y, door_x, s2((1300, 318))[0, 1])
PANES_EXIT = [quad(s2(*q), .015) for q in ([(122, 350), (245, 350), (245, 590), (120, 590)], [(118, 612), (245, 612), (245, 722), (118, 722)], [(297, 350), (420, 350), (418, 590), (297, 590)], [(297, 612), (415, 612), (415, 722), (297, 722)])]
PANE_ENTRY = quad(s2((1205, 357), (1358, 357), (1378, 600), (1360, 598), (1205, 490)), .015)
PANE_LEFT = [quad(join_(s1((1395, 243)), s2((250, 235), (250, 640)), s1((1395, 640)))), quad(s2((270, 235), (445, 238), (468, 606), (270, 640)))]  # where the other side has its doors
screen_side = P("a", (690, 385), (706, 1070))
screen = panels.rnd(sg.Polygon(join_(P("f", (817, 255), (575, 255), (545, 240)), screen_side, P("f", (450, 634), (817, 634)))).buffer(0), .03)
screen = screen.union(sg.box(-.02, screen.bounds[1], .10, P("f", (800, 255))[0, 1])).buffer(0)
back_pane = quad(join_(P("r", (437, 232), (452, 765), (929, 773), left=True), [(UB + .02, P("r", (929, 773), left=True)[0, 1]), (UB + .02, P("r", (929, 264), left=True)[0, 1])], P("r", (929, 264), left=True)), .0)
display = sg.box(-.02, P("f", (800, 214))[0, 1], P("f", (540, 170))[0, 0], P("f", (800, 140))[0, 1])
route_side = quad(s2((505, 228), (752, 232), (752, 276), (505, 270)), .004)
route_rear = sg.box(P("r", (700, 350), left=True)[0, 0], P("r", (929, 408), left=True)[0, 1], UB + .02, P("r", (929, 322), left=True)[0, 1])

# ---------------------------------------------------------------- the skin
def decal(finish, p, out=.0025, side="both", step=.012):
    """A film on the skin: a face without a rim, for the thinner takes a rim's directions for the face's on things so slight."""
    for g in polys(p.intersection(full)):
        lay_("body", finish, panels.bare(S, F, g, inset=-out, cell=.12, step=step), side)


green = lambda p, **k: put("paint", p, **(dict(inset=-.030, radius=.010, depth=.030, gap=.006, back=0) | k))
GREENS = so.unary_union([fin, box, bumper, stern])
# roof: with joints where the photographs show them
joints = [s2((793, 150))[0, 0], s2((101, 150))[0, 0], s1((655, 100))[0, 0], P("a", (812, 190))[0, 0] - .0]
for a, b in zip([-.02, *sorted(joints)], [*sorted(joints), UB + .02]):
    put("paint", above.intersection(sg.box(a, -1, b, 9)), gap=.004, inset=-.010, radius=.006, depth=.020, cell=.06)
green(fin.intersection(sg.box(-9, sill_y + .002, door_x, 9)))
green(fin.intersection(sg.box(-9, -9, door_x, sill_y - .002)))
green(fin.intersection(sg.box(door_x, -9, 99, 9)))
nick = panels.rnd(sg.box(-.02, P("f", (800, 948))[0, 1], P("f", (694, 900))[0, 0], P("f", (800, 868))[0, 1]), 0)  # the plate's shallow field
sdN = wheels.inside_by(sg.box(-9, nick.bounds[1], nick.bounds[2], nick.bounds[3]).buffer(-.03).buffer(.03))
green(bumper.intersection(sg.box(seam_f, -9, 99, 9)))
green(bumper.intersection(sg.box(-9, -9, seam_f, 9)), inset=lambda q: -.030 + .010 * step_(sdN(q) / .03), cell=.013, step=.015)
put("lip", lip, inset=-.004, radius=.008, depth=.03, back=0)
sdV, sdS = wheels.inside_by(vent), wheels.inside_by(slats)
y0 = slats.bounds[1]


def louvre(q):
    """The motor's air: a sunk frame, in it fourteen slats that lean outwards below."""
    saw = ((q[:, 1] - y0) / ((slats.bounds[3] - y0) / 14)) % 1
    d = -.030 + .010 * step_(1 - np.abs(sdV(q)) / .008)
    return d + step_(sdS(q) / .006) * (.004 + .026 * np.clip(saw * 1.25, 0, 1) ** 1.2)


if PLAIN:
    green(box.intersection(sg.box(-9, -9, split_, 99)))
    tall = (slats.bounds[3] - y0) / 14
    for i in range(14):
        decal("lip", slats.intersection(sg.box(-9, y0 + (i + .72) * tall, 99, y0 + (i + 1.0) * tall)), .034, step=.2)
else:
    green(box.intersection(sg.box(-9, -9, split_, 9)).difference(slats.buffer(.02)), inset=louvre, cell=.022, step=.018)
    green(slats.buffer(.02), inset=louvre, cell=.0085, step=.01, gap=0, radius=.0005, depth=.001, back=.03)
lamp_u = poly(P("r", (374, 982), (392, 995), (430, 1042), (432, 1200), (411, 1193), (409, 1075), (375, 1036), left=True), .002, 25)
lamp_m = poly(P("r", (379, 1058), (400, 1080), (400, 1172), (379, 1160), left=True), .002, 25)
lamp_w = poly(P("r", (379, 1168), (400, 1178), (433, 1262), (434, 1384), (415, 1352), (413, 1287), (379, 1216), left=True), .002, 25)
lamp_l = poly(P("r", (379, 1238), (401, 1262), (402, 1352), (379, 1335), left=True), .002, 25)
lamps_ = panels.rnd(so.unary_union([lamp_u, lamp_m, lamp_w, lamp_l]).buffer(.03).buffer(-.017), .004)
green(box.intersection(sg.box(split_, -9, 99, 9)).difference(lamps_))
put("black", lamps_, inset=-.012, gap=0, cell=.03, back=0, depth=.03)
for f, g in (("tail", lamp_u), ("reverse", lamp_m), ("turn-rr", lamp_w), ("brake", lamp_l)):
    put(f, g, inset=-.020, gap=0, cell=.02, step=.012, radius=.004, depth=.012, back=0)
sdT = wheels.inside_by(tray)
green(stern, inset=lambda q: -.030 + .055 * step_((sdT(q) + .004) / .055), cell=.012, step=.012, back=.05)
put("reflector", poly(P("r", (353, 1468), (432, 1463), (446, 1482), (372, 1488), left=True), .002), inset=-.040, gap=0, back=0, cell=.03)
for q in ((400, 1402), (729, 1380)):
    put("lip", sg.Point(*P("r", q, left=True)[0]).buffer(.016), inset=-.033, gap=0, back=0, cell=.02, step=.01, radius=.001, depth=.002)

# black: what is neither green nor open. Lower down it is dull with dust
dark = body_.difference(above).difference(GREENS.buffer(.002)).difference(lip.buffer(.002)).difference(wells).difference(BLUE.buffer(.0005)).difference(flare)
dusty = sg.box(front_x + .1, -9, split_, spot((1.22, .92, 0))[1])
left_open = so.unary_union([*W_BACK, *W_MID, *PANE_LEFT])
right_open = so.unary_union([*W_BACK, *W_MID, exit_.buffer(.004), entry.buffer(.004)])
common = so.unary_union([screen, back_pane, display, route_rear])
seams = [s1((655, 300))[0, 0], s1((1120, 300))[0, 0], s2((785, 400))[0, 0], s2((452, 300))[0, 0]]
cuts = [-.02, front_x, *sorted(seams), split_, P("r", (452, 700), left=True)[0, 0], UB + .02]
for side, open_ in (("right", right_open.union(route_side)), ("left", left_open)):
    rest = dark.difference(open_).difference(common)
    for a, b in zip(cuts, cuts[1:]):
        g = rest.intersection(sg.box(a, -9, b, 9))
        put("black", g.difference(dusty), side, gap=.003, back=0)
        put("skirt", g.intersection(dusty), side, gap=.003, back=0)
        # what is seen of it from inside
        for h in polys(g.union(GREENS.intersection(sg.box(a, -9, b, 9)).difference(open_)).intersection(sg.box(-9, spot((1.2, .40, 0))[1], 9, 9))):
            v, n, f = panels.bare(S, F, h, inset=.05, cell=.4, step=.2)
            lay_("body", "lining", (v, -n, f[:, ::-1]), side)
    for g in ([*W_BACK, *W_MID] if side == "right" else [*W_BACK, *W_MID, *PANE_LEFT]):
        lay_("body", "tint", panels.bare(S, F, g, inset=.002, cell=.25, step=.1), side)
decal("stripe", BLUE)
decal("stripe", lampblue(P("s1", (1440, 823)), P("s2", (445, 826))), .003, "left")  # below the doors of the other side it goes on
put("skirt", flare, gap=.002, back=0, inset=-.030, cell=.03, radius=.008, depth=.028)
lay_("body", "windscreen", panels.bare(S, F, screen.intersection(full), inset=.002, cell=.12, step=.06))
lay_("body", "tint", panels.bare(S, F, back_pane.difference(route_rear).intersection(full), inset=.002, cell=.2, step=.08))
put("matrix", display, gap=.002, back=0, inset=.001)
put("matrix", route_rear, gap=.002, back=0, inset=.001)
put("matrix", route_side, "right", gap=.002, back=0, inset=.001)

# the doors, on the right only
leafs = [exit_.intersection(sg.box(mid_x + .006, -9, 99, 9)), exit_.intersection(sg.box(-9, -9, mid_x - .006, 9))]
for g in leafs:
    put("frame", g.difference(so.unary_union(PANES_EXIT)), "right", gap=.008, inset=.030, back=0, depth=.03)
put("rubber", sg.box(mid_x - .012, exit_.bounds[1], mid_x + .012, exit_.bounds[3]), "right", gap=0, inset=.024, back=0)
door_f = entry.difference(fin.buffer(.004)).difference(PANE_ENTRY).difference(BLUE)
put("frame", door_f, "right", gap=.008, inset=.012, back=0, depth=.03)
for g in [*PANES_EXIT, PANE_ENTRY]:
    lay_("body", "tint", panels.bare(S, F, g, inset=.034 if g is not PANE_ENTRY else .016, cell=.25, step=.1), "right")
sill = s2((90, 820), (436, 820))
lay_("body", "metal", tube(at(join_(*[lerp(sill[:1], sill[1:], t) for t in np.linspace(0, 1, 6)]), -.004), oval(.012, .02, 12, 4), up=(0, 1, 0)), "right")

# ---------------------------------------------------------------- small things on the skin
disc = lambda p, r, finish, out, side="right", n=28: decal(finish, sg.Point(*p).buffer(r, n // 4), out, side)
for c in ((180, 448), (358, 453)):  # no entry, and enter here
    p = s2(c)[0]
    disc(p, .098, "red", -.028)
    decal("white", sg.box(p[0] - .055, p[1] - .013, p[0] + .055, p[1] + .013), -.026, "right")
p = s2((1293, 470))[0]
disc(p, .088, "paint", -.012)
decal("white", affinity.translate(sg.Polygon([(-.012, -.05), (.012, -.05), (.012, .008), (.036, .008), (0, .055), (-.036, .008), (-.012, .008)]), *p), -.010, "right")
for c, o in ((s1((1396, 612))[0], .004), (s2((1150, 574))[0], .036)):
    disc(c, .042, "yellow", o)
    disc(c, .024, "red", o + .006)
disc(s1((1426, 654))[0], .045, "stripe", .004)
for c, o in ((s1((320, 522))[0], .034), (s1((1154, 790))[0], .006), (s2((495, 795))[0], .006), (s2((1164, 645))[0], .034)):
    put("amber", panels.rnd(sg.box(c[0] - .062, c[1] - .013, c[0] + .062, c[1] + .013), .006), gap=0, back=0, inset=-o, cell=.05, step=.02, radius=.004, depth=.010)
c = s2((1150, 615))[0]
put("turn-fr", panels.rnd(sg.box(c[0] - .062, c[1] - .013, c[0] + .062, c[1] + .013), .006), gap=0, back=0, inset=-.034, cell=.05, step=.02, radius=.004, depth=.010)
c = s2((1253, 626))[0]
put("lip", panels.rnd(sg.box(c[0] - .06, c[1] - .045, c[0] + .06, c[1] + .045), .012), "right", gap=0, back=0, inset=-.032, cell=.05, step=.02, radius=.002, depth=.003)
put("reflector", poly(P("r", (424, 100), (470, 107), (490, 118), (503, 133), (470, 132), (436, 122), left=True), .002), gap=0, back=0, inset=-.020, cell=.03, step=.02, radius=.004, depth=.012)
# headlamps: three round eyes in the black
for name, r, finish in (("l1", .036, "turn-fr"), ("l2", .050, "beam"), ("l3", .044, "beam")):
    p = P("f", {"l1": (381, 771), "l2": (426, 781), "l3": (472, 788)}[name])[0]
    ring = sg.Point(*p).buffer(r, 10)
    put("bowl", ring.difference(ring.buffer(-.010)), gap=0, back=0, inset=-.008, cell=.02, step=.012, radius=.002, depth=.012)
    if name == "l2":
        put("drl", ring.buffer(-.010).difference(ring.buffer(-.020)), gap=0, back=0, inset=-.006, cell=.02, step=.01, radius=.001, depth=.006)
    put(finish, ring.buffer(-.010 if name != "l2" else -.020), gap=0, back=0, inset=-.005, cell=.02, step=.01, radius=.004, depth=.006)


def badge(c, n, wide, high, w=.18, dip=.36, out=.008):
    """The maker's V as a plain raised shape."""
    x = nrm(np.cross([0, 1.0, 0], n))
    y = np.cross(n, x)
    a, h = wide / 2, high
    p = sg.Polygon([(-a, h), (-a * (1 - w), h), (0, h * dip), (a * (1 - w), h), (a, h), (0, 0)])
    H.put("body", "chrome", plate(p.buffer(-.001).buffer(.001), lambda q, k: c + q[:, :1] * x + q[:, 1:] * y + (np.reshape(k, (-1, 1)) + out) * n, .012, .003, 2), mirror=False)


badge(at([(0, P("f", (817, 815))[0, 1])])[0], nrm(normal((0, 1.0)) * [0, 1, 1]), .245, .225, .20)
q = P("r", (929, 866), left=True)[0]
badge(at([(UB, q[1])])[0], nrm(normal((UB, q[1])) * [0, 1, 1]), .165, .155, .20)
for s in (1, -1):  # on both sides of the roof, a pair of wings
    p0, p1, p2 = s2((1113, 247), (1150, 185), (1079, 183))
    mid = s2((1100, 215))[0]
    for tri in ([p0, p1, p1 + (p2 - p1) * .16, p0 + (p2 - p0) * .22], [p0 + (p1 - p0) * -.02 + [.012, .05], p2, p2 + (p1 - p2) * .10 + [0, -.01], p0 + [-.0, .08]]):
        g = sg.Polygon(tri).convex_hull
        lay_("body", "chrome", panels.cut(S, F, g, gap=0, inset=-.022, cell=.05, step=.03, radius=.003, depth=.010), "right" if s > 0 else "left")

# ---------------------------------------------------------------- the roof's top
edge = at(np.c_[F.pu, np.full(len(F.pu), VB)])[::4]
edge[0, 0] = edge[-1, 0] = 0
ring_ = join_(edge, (edge * [-1, 1, 1])[::-1][1:-1])
lid = sg.Polygon(ring_[:, [0, 2]]).buffer(0)
v2, t2 = fill(lid, .16)
d = shapely.distance(shapely.points(v2), lid.exterior)
w = 1 / (np.linalg.norm(v2[:, None] - ring_[None][:, :, [0, 2]], axis=2) + 1e-6) ** 4  # the rim's height all round, the nearest most: no ridges as from the nearest alone
near = (w * ring_[:, 1]).sum(1) / w.sum(1)
crown = lambda p: ROOF(np.clip(p[:, 1], -4.6, 5.4)) + .035 * (1 - (p[:, 0] / 1.05) ** 2)
hi = near + (np.maximum(crown(v2), near) - near) * step_(d / .35)
v = np.c_[v2[:, 0], hi, v2[:, 1]]
n = np.zeros_like(v)
g_ = np.cross(v[t2[:, 1]] - v[t2[:, 0]], v[t2[:, 2]] - v[t2[:, 0]])
t2 = np.where((g_[:, 1] < 0)[:, None], t2[:, ::-1], t2)
g_ = np.where((g_[:, 1] < 0)[:, None], -g_, g_)
for k in range(3):
    np.add.at(n, t2[:, k], g_)
H.put("body", "paint", (v, nrm(n), t2), mirror=False)


def block(lo, hi, r=.03, finish="lip", mirror=False):
    lo, hi = A(lo, float), A(hi, float)
    p = panels.rnd(sg.box(lo[0], lo[2], hi[0], hi[2]), r)
    H.put("body", finish, plate(p, lambda q, k: np.c_[q[:, 0], hi[1] + np.reshape(k, -1), q[:, 1]], hi[1] - lo[1], min(r, .02), 2), mirror=mirror)


block((-.62, 3.05, .95), (.62, 3.16, 2.75), .06, "aircon")  # invented: air conditioning, seen from high windows only
for s in (1, -1):  # marker lamps over the windscreen
    c = A([.913 * s, 2.995, -4.27])
    H.put("body", "lip", plate(panels.rnd(sg.box(-.075, -.03, .075, .03), .02), lambda q, k: c + np.c_[q[:, 0], np.reshape(k, -1), q[:, 1] * 1.6], .05, .012, 2), mirror=False)

# ---------------------------------------------------------------- mirrors and wipers
arm = A([(1.215, 2.49, -4.12), (1.25, 2.495, -4.5), (1.295, 2.47, -4.88), (1.315, 2.41, -5.10), (1.315, 2.30, -5.18)])
H.put("body", "lip", tube(panels.even(arm, .05, False), np.stack([oval(a, b, 16, 3) for a, b in np.linspace((.050, .075), (.055, .055), len(panels.even(arm, .05, False)))]), up=(0, 1, 0)), mirror=False)


def head(c, wide, high, deep, yaw):
    """A mirror's housing, seen as a rounded box, and its glass behind."""
    a = np.radians(yaw)
    n = A([-np.sin(a), 0, np.cos(a)])  # where the glass looks: back
    x = np.cross([0, 1.0, 0], n)
    shape = panels.rnd(sg.box(-wide / 2, -high / 2, wide / 2, high / 2), wide * .30)
    H.put("body", "lip", plate(shape, lambda q, k: A(c) - deep / 2 * n + q[:, :1] * x + q[:, 1:] * [0, 1.0, 0] - np.reshape(k, (-1, 1)) * n, deep, .04, 4), mirror=False)
    H.put("body", "mirror", plate(shape.buffer(-.02), lambda q, k: A(c) + (deep / 2 + .003) * n + q[:, :1] * x + q[:, 1:] * [0, 1.0, 0] + np.reshape(k, (-1, 1)) * n, .004, .001, 1), mirror=False)


head((1.31, 2.07, -5.17), .235, .54, .15, 24)
head((-1.355, 2.09, -4.52), .20, .60, .14, -20)
arm = A([(-1.215, 2.44, -4.16), (-1.29, 2.47, -4.35), (-1.35, 2.43, -4.50)])
H.put("body", "lip", tube(panels.even(arm, .05, False), oval(.045, .05, 14, 3), up=(0, 1, 0)), mirror=False)
for pts, s in (((480, 716), (680, 648)), 1), (((1115, 703), (900, 622)), -1):
    m = A([[(817 * 2 - x) if s < 0 else x, y] for x, y in pts], float)
    p = P("f", *m)
    path = at(join_(*[lerp(p[:1], p[1:], t) for t in np.linspace(0, 1, 8)]), -.05) * [s, 1, 1]
    H.put("body", "lip", tube(path, oval(.016, .011, 10, 3), up=(0, 0, 1)), mirror=False)
for a, b, s in (((560, 648), (925, 640), 1), ((1030, 620), (665, 622), -1)):
    q = P("f", *[((817 * 2 - x) if x > 817 else x, y) for x, y in np.c_[np.linspace(a[0], b[0], 12), np.linspace(a[1], b[1], 12)]])
    xs = np.linspace(a[0], b[0], 12)
    path = at(q, -.022) * np.c_[np.where(xs > 817, -1, 1), np.ones(12), np.ones(12)]
    H.put("body", "lip", tube(path, oval(.007, .009, 8), up=(0, 1, 0)), mirror=False)

# ---------------------------------------------------------------- wheels: 275/70 R22.5, by the measured diameter
RIM = .292


def nuts(r, at_, n=10, size=.017, high=.030):
    return [("steel", wheels.relief(affinity.translate(sg.Point(0, 0).buffer(size, 2), r * np.cos(a), r * np.sin(a)), lambda q: np.full(len(q), at_ + high), wall=high, cell=.02, step=.02)) for a in np.arange(n) * 2 * np.pi / n]


def wheel(front):
    lip_ = .210 / 2 + .006
    tyre = wheels.tyre(275, 70, 22.5, .210, -lip_, OD=.957)[0]
    a = tyre[:, 0]
    rings = np.nonzero(np.r_[True, np.abs(np.diff(a)) > 1e-9])[0]
    r = np.hypot(tyre[:, 1], tyre[:, 2])
    prof = A([(r[i:j].max(), a[i]) for i, j in zip(rings, np.r_[rings[1:], len(a)])])
    parts = [("rubber", wheels.orient(wheels.lathe(prof, 96), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]]))]
    parts.append(("steel", wheels.orient(wheels.barrel(RIM, .225), lambda V: -np.c_[V[:, 0] * 0, V[:, 1:]])))
    face_ = sg.Point(0, 0).buffer(.262, 24).difference(so.unary_union([affinity.rotate(affinity.scale(sg.Point(.205, 0).buffer(.024, 6), .75, 1.15), 36 * k + 18, origin=(0, 0)) for k in range(10)]))
    if front:
        h = lambda q: np.interp(np.hypot(*q.T), [0, .12, .165, .19, .235, .262], [.018, .018, .006, -.010, -.050, -.070])
        parts.append(("steel", wheels.relief(face_, h, wall=.012, cell=.02, step=.018)))
        parts.append(("hub", wheels.orient(wheels.lathe([(.001, .085), (.085, .084), (.100, .074), (.106, .018)], 40), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]])))
        parts += nuts(.1425, .012)
    else:
        h = lambda q: np.interp(np.hypot(*q.T), [0, .165, .20, .235, .262], [-.150, -.150, -.140, -.100, -.075])
        parts.append(("steel", wheels.relief(face_.difference(sg.Point(0, 0).buffer(.112, 16)), h, wall=.012, cell=.02, step=.018)))
        parts.append(("lip", wheels.orient(wheels.lathe([(.001, -.105), (.08, -.106), (.098, -.120), (.100, -.20)], 40), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]])))
        parts += nuts(.1425, -.150)
    parts.append(("lip", wheels.relief(sg.Point(0, 0).buffer(.25, 16), lambda q: np.full(len(q), -.17), wall=.01, cell=.1, step=.08)))
    return parts


PIV = {}
for e, z in (("f", -AXLE), ("r", AXLE)):
    outer = 1.172 + .012
    PIV[e] = (outer - .111, STANDS, z)
    for finish, (v, n, f) in wheel(e == "f"):
        v = v * [1, 1, 1] + [outer, STANDS, z]
        v[:, 1] = np.maximum(v[:, 1], 0)
        H.put(f"wheel-{e}r", finish, (v, n, f))
for w, z in ((wellF, -AXLE), (wellR, AXLE)):
    q = panels.even(A(w.exterior.coords)[:-1], .06)
    q = np.roll(q, -int(np.argmin(q[:, 1])), 0)
    rim = at(q, -.004)
    G = np.stack([rim, rim * [0, 1, 1] + [.80, 0, 0]])
    m = face(grid(np.concatenate([G, G[:, :1]], 1)), (1.0, .45, z))
    H.put("body", "gap", (m[0], m[1], m[2]), (m[0], -m[1], m[2][:, ::-1]))
    b_ = plate(w.buffer(.02), lambda p, k: np.c_[.80 - np.reshape(k, -1), at(p)[:, 1:]], .01, 0, 1)
    H.put("body", "gap", b_, (b_[0], -b_[1], b_[2][:, ::-1]))
q = at(np.c_[np.linspace(0, UB, 60), np.interp(np.linspace(0, UB, 60), HEM[np.argsort(HEM[:, 0]), 0], HEM[np.argsort(HEM[:, 0]), 1]) + .03], .03)
under = sg.Polygon(join_(q[:, [0, 2]], (q[:, [0, 2]] * [-1, 1])[::-1])).buffer(0)
v2, t2 = fill(under.difference(so.unary_union([sg.box(s * .8 if s > 0 else -1.3, z - .55, 1.3 if s > 0 else -.8, z + .55) for s in (1, -1) for z in (-AXLE, AXLE)])))
for y, up in ((.24, -1), (.37, 1)):
    v = np.c_[v2[:, 0], y + (np.clip((v2[:, 1] - 3.3) / 2.0, 0, 1) * .20 if up < 0 else 0 * v2[:, 1]), v2[:, 1]]
    c = np.cross(v[t2[:, 1]] - v[t2[:, 0]], v[t2[:, 2]] - v[t2[:, 0]])[:, 1]
    H.put("body", "gap" if up < 0 else "floor", (v, np.tile(A([0, up, 0.]), (len(v), 1)), np.where((c * up < 0)[:, None], t2[:, ::-1], t2)), mirror=False)

# ---------------------------------------------------------------- inside, simple: floor, ceiling, seats, rails, the driver's place
v2, t2 = fill(sg.box(-1.12, -4.3, 1.12, 5.2))
v = np.c_[v2[:, 0], np.full(len(v2), 2.60), v2[:, 1]]
c = np.cross(v[t2[:, 1]] - v[t2[:, 0]], v[t2[:, 2]] - v[t2[:, 0]])[:, 1]
H.put("body", "lining", (v, np.tile(A([0, -1.0, 0]), (len(v), 1)), np.where((c > 0)[:, None], t2[:, ::-1], t2)), mirror=False)
raised = 2.05  # behind this the floor is higher, over battery and motor
block((-1.10, .37, raised), (1.10, .80, 5.15), .02, "floor")
for z in (-AXLE, AXLE - .0):
    for s in (1, -1):
        block((min(s * .70, s * 1.12), .37, z - .55), (max(s * .70, s * 1.12), 1.02 if z < 0 else 1.05, z + .55), .03, "within")


def seat(x, y, z, turn=1):
    """A bus seat: a shell of plastic with a grip over its back. turn 1 looks ahead."""
    t = np.linspace(0, 1, 12)
    prof = A([(.21, .42), (.10, .445), (-.05, .43), (-.17, .43), (-.215, .50), (-.245, .70), (-.275, .93)])  # ahead, up
    p = panels.even(prof, .07, False)
    path = np.c_[np.full(len(p), x), y + p[:, 1], z - turn * p[:, 0]]
    H.put("body", "seat", tube(path, oval(.205, .022, 14, 4), up=(0, 1, .001)), mirror=False)
    g = A([(-.12, .90), (-.11, 1.0), (-.06, 1.045), (.06, 1.045), (.11, 1.0), (.12, .90)])
    H.put("body", "rail", tube(panels.even(np.c_[x + g[:, 0], y + g[:, 1], np.full(6, z + turn * .285)], .05, False), oval(.013, .013, 6), up=(0, 0, 1)), mirror=False)
    H.put("body", "within", tube([(x, y, z + .02), (x, y + .42, z + .02)], oval(.05, .10, 8), up=(0, 0, 1)), mirror=False)


for z in (2.55, 3.35, 4.15):
    for x in (-.93, -.50, .50, .93):
        seat(x, .80, z)
for x in (-.92, -.46, 0, .46, .92):
    seat(x, .80, 4.85)
for z in (-1.35, -.55, .25, 1.05):
    for x in (-.93, -.50):
        seat(x, .37, z)
for x in (.50, .93):
    seat(x, .37, -1.35)
for x, z in ((.62, -1.75), (.62, -.72), (.62, .82), (-.30, -1.75), (-.30, .65), (.30, 2.10), (-.30, 2.10), (.62, -3.45)):
    H.put("body", "rail", tube([(x, .37, z), (x, 2.60, z)], oval(.017, .017, 8), up=(0, 0, 1)), mirror=False)
for x in (-.42, .42):
    H.put("body", "rail", tube([(x, 2.05, -3.2), (x, 2.05, 4.9)], oval(.016, .016, 8), up=(0, 1, 0)), mirror=False)
    for z in np.arange(-2.9, 2.0, .42):
        H.put("body", "within", tube([(x, 2.05, z), (x, 1.86, z)], oval(.012, .025, 6), up=(0, 0, 1)), mirror=False)
block((-1.10, .37, -4.25), (-.28, .62, -3.05), .03, "within")  # the driver's step
block((-1.12, .62, -4.60), (.55, 1.10, -4.18), .06, "within")  # dash
seat(-.72, .72, -3.45)
block((-.98, 1.0, -3.22), (-.46, 1.95, -3.10), .05, "seat")
H.put("body", "lining", plate(panels.rnd(sg.box(-1.12, .62, -.22, 1.35), .04), lambda q, k: np.c_[q, -3.0 + np.reshape(k, -1)], .03, .005, 1), mirror=False)  # the partition behind
w = A([-.75, 1.40, -4.02])
tilt = np.radians(28)
H.put("body", "lip", tube(np.array([w + .23 * A([np.cos(a), np.sin(a) * np.sin(tilt), -np.sin(a) * np.cos(tilt)]) for a in np.linspace(0, 2 * np.pi, 33)[:-1]]), oval(.015, .015, 8), up=(0, 1, .3), closed=True), mirror=False)
H.put("body", "lip", tube([w, w + [0, -.45, -.18]], oval(.05, .05, 8), up=(0, 0, 1)), mirror=False)


def flat_on(q0, q1):
    """The middle of a stretch of skin in space, for what a place hangs on it."""
    c = at([((q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2)])[0]
    return c


INFO = dict(pivots=PIV)
d = display.bounds
INFO["displays"] = [
    dict(show="route", side="front", center=[0, round(float(at([(0, (d[1] + d[3]) / 2)])[0][1]), 3), round(float(at([(0, (d[1] + d[3]) / 2)])[0][2]) - .004, 3)], size=[round(2 * d[2], 2), round(d[3] - d[1], 3)]),
    dict(show="route", side="rear", center=[0, round(float(at([(UB, (route_rear.bounds[1] + route_rear.bounds[3]) / 2)])[0][1]), 3), round(float(at([(UB, (route_rear.bounds[1] + route_rear.bounds[3]) / 2)])[0][2]) + .004, 3)], size=[round(float(2 * (UB - route_rear.bounds[0])), 2), round(route_rear.bounds[3] - route_rear.bounds[1], 3)]),
    dict(show="route", side="right", center=[round(float(x), 3) for x in at([route_side.centroid.coords[0]], -.004)[0]], size=[round(route_side.bounds[2] - route_side.bounds[0], 2), round(route_side.bounds[3] - route_side.bounds[1], 3)]),
]
for side, c in (("rear", P("r", (929, 1128), left=True)[0] * [0, 1] + [UB, 0]), ("right", s1((315, 440))[0]), ("left", s1((315, 440))[0])):  # its number, large and white
    p = at([c], -.004)[0]
    INFO["displays"].append(dict(show="number", side=side, center=[round(float(x), 3) for x in p * ([-1, 1, 1] if side == "left" else [1, 1, 1])], size=[1.0, .235] if side == "rear" else [.70, .16]))
for row in INFO["displays"]:
    row["glows"] = row["show"] == "route"
    row["center"][2 if row["side"] in ("front", "rear") else 0] += {"front": -.006, "rear": .003, "right": .003, "left": -.003}[row["side"]]
b, w = display.bounds, route_rear.bounds
lean = lambda u, lo, hi: (lambda q: round(-abs(float(np.arctan2(q[1, 2] - q[0, 2], q[1, 1] - q[0, 1]))), 3))(at([(u, lo), (u, hi)]))
mid_, end_ = at([(0, (b[1] + b[3]) / 2), (b[2], (b[1] + b[3]) / 2)])
INFO["displays"][0] |= dict(tilt=lean(0, b[1], b[3]), bow=round(float(end_[2] - mid_[2]), 3))
INFO["displays"][1] |= dict(tilt=lean(UB, w[1], w[3]))
NAME = "vinfast_vinbus" + "_plain" * PLAIN
write_json(WORK / f"{NAME}.json", INFO)
pickle.dump(dict(H), open(WORK / f"{NAME}.pkl", "wb"))
pt = {k: sum(len(m[2]) for m in L_) for k, L_ in H.items()}
print("triangles", sum(pt.values()), sorted(pt.items(), key=lambda q: -q[1])[:8])
a = np.vstack([m[0][np.unique(m[2])] for k, L_ in H.items() for m in L_ if k[1] == "paint"])
print("box", a.min(0).round(3), a.max(0).round(3), INFO["displays"])
