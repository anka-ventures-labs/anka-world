"""The outside: panels cut from the large sheets along the traced lines, glass, lamps, trim and wheels. Writes WORK/body.pkl."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
import shapely.ops as so
from vehicles import panels, wheels
from vehicles.crease import Creased
from vehicles.shapes import face, grid, lerp, nrm, oval, skin
from vehicles.sheet import resample

import sheets
from lines import CAMS
from sheets import L, X, Skin, right
from traces import T

H = Heap()
HERIO = os.environ.get("CAR", "vinfast_vf5") == "vinfast_herio"  # the fleet version: covered 16 inch wheels, its own name on the tailgate, a taxi's roof sign


# ---------------------------------------------------------------- traces onto sheets
def laid(S, view, p, mirror=False):
    """Pixels of a photograph on a sheet, in flat metres. mirror: the photograph shows the car's left."""
    c = CAMS[view]
    k = A([-1, 1, 1]) if mirror else A([1, 1, 1])
    return panels.lay(c.place * k, list(c.sight(A(p, float)) * k), S.S, S.F)


def tr(S, view, name, a=0, b=None, step=None, way=1):
    """A named trace, or part of it, on a sheet."""
    name_, side = name, name.endswith("L")
    p = T[view][name_][a:b][::way]
    q = laid(S, view, p, side)
    return q


def px(view, name, *p):
    """Extra places in the crop that a named trace was read from: x, y in the photograph's own pixels."""
    return A(p, float)


def joined(*parts):
    return np.vstack(parts)


curve = lambda q, sharp=38, closed=False: panels.curve(clean(q), sharp, closed=closed)


def clean(q, d=.002):
    k = [q[0]]
    for p in q[1:]:
        if np.linalg.norm(p - k[-1]) > d:
            k.append(p)
    return A(k)


def loop(S, view, name, r=0.0, sharp=38, grow=0.0):
    q = tr(S, view, name)
    p = sg.Polygon(curve(q[:-1] if np.linalg.norm(q[0] - q[-1]) < 1e-3 else q, sharp, True)).buffer(0)
    p = panels.big(panels.rnd(p, r)) if r else panels.big(p) if p.geom_type != "Polygon" else p
    return p.buffer(grow) if grow else p


def spot(p, S=None):
    """Where a place in space lies on a sheet, in flat metres."""
    S = S or B
    u, v, _ = S.S.foot(np.atleast_2d(A(p, float)))
    return S.F.to(u, v)[0]


full = lambda S: sg.box(S.F.pu[0], S.F.pv[0], S.F.pu[-1], S.F.pv[-1])
polys = lambda p: [g for g in getattr(p, "geoms", [p]) if g.geom_type == "Polygon" and g.area > 2e-5]


DOOR = None  # the front door on the band, once its seams are known


def panel(S, finish, poly, part="body", dark="gap", back=.020, **k):
    """A panel on the heap with the walls of its shut lines dark, and a board behind it so that no daylight comes through them."""
    w = []
    if DOOR is not None and S is B and part == "body" and DOOR.contains(poly.representative_point()):
        part = "door-fr"
    for p in polys(poly):
        if k.get("gap", .0035) and p.buffer(-.006).is_empty:
            continue  # a sliver between two traces
        H.put(part, finish, panels.cut(S.S, S.F, p, walls=w, **k))
        if back:
            i = k.get("inset", 0.0)
            i = 0.0 if callable(i) else i
            H.put(part, dark, panels.bare(S.S, S.F, p.buffer(.003), inset=i + back, cell=.12, step=.06))
    for m in w:
        H.put(part, dark, m)


def fitted():
    """The sheets, fitted once for each change of what they are made from."""
    p, src = WORK / "sheets.pkl", [HERE / "sheets.py", HERE / "measured/lines.json", HERE / "measured/points.json"]
    if p.exists() and p.stat().st_mtime > max(q.stat().st_mtime for q in src):
        return pickle.loads(p.read_bytes())
    o = dict(sheets.tops(), band=sheets.band()[0])
    for q in o.values():
        q.g = q.soft = q.F = None  # not for keeping
    p.write_bytes(pickle.dumps(o))
    return o


O = {k: Skin(v) for k, v in fitted().items()}
_b = O["band"]


def fold(*parts, high=.005, wide=(.07, .07), ease_=(.12, .12), sharp=.012):
    """A pressed line on the band, dying away at both ends. wide: to its left and right, seen along it."""
    q = panels.smooth(curve(clean(np.vstack(parts), .004), 180), .03)
    t = np.linspace(0, 1, len(q))
    return dict(line=q, high=high * step_(t / ease_[0]) * step_((1 - t) / ease_[1]), wide=wide, sharp=sharp)


step_ = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
_t = lambda n, a=0, b=None: laid(_b, "side", T["side"][n][a:b], True)
_s = lambda *p: laid(_b, "side", p, True)
_lipT = laid(_b, "rear", A([(100, 730), (200, 740), (310, 749), (520, 760), (900, 779)]) * 860 / 1500 + [100, 380], True)
_lipT = np.vstack([_lipT, [(_b.F.pu[-1] - .12, _lipT[-1, 1]), (_b.F.pu[-1] + .02, _lipT[-1, 1])]])  # level across the middle
FOLDS = [
    # the shoulder: level along both doors, then up behind the window
    fold(_s((470, 667), (600, 666), (760, 665), (900, 665), (1049, 664), (1200, 663), (1300, 660), (1361, 655), (1402, 642), (1432, 622), (1455, 598)), high=.0085, wide=(.10, .055), ease_=(.06, .12), sharp=.010),
    # the edge of the scoop: from below the rear handle down to the sill and forward along it
    fold(_s((1420, 752), (1402, 775), (1378, 803), (1345, 834), (1318, 862), (1290, 884), (1258, 895), (1158, 899), (1046, 903), (930, 910), (820, 917), (710, 920), (640, 916)), high=.0095, wide=(.17, .10), ease_=(.18, .30), sharp=.014),
    # the ring over the rear wheel, and a softer one in front
    fold(_s((1402, 868), (1425, 828), (1456, 792), (1500, 759), (1551, 737), (1619, 729), (1687, 739), (1742, 766)), high=.0075, wide=(.035, .09), ease_=(.12, .15), sharp=.007),
    fold(_t("flareFL"), high=.006, wide=(.05, .08), ease_=(.2, .2)),
    # the lip along the tailgate's lower edge, across the middle
    fold(_lipT, high=.0045, wide=(.10, .04), ease_=(.25, 1e-6), sharp=.010),
]
O["band"] = Skin(Creased(_b.S, FOLDS))
_h = panels.smooth(O["hood"].on(A([(.24, .80, -2.0), (.27, .90, -1.86), (.31, .97, -1.68), (.36, 1.02, -1.42), (.41, 1.05, -1.18)])), .05)
O["hood"] = Skin(Creased(O["hood"].S, [dict(line=_h, high=np.interp(np.linspace(0, 1, len(_h)), [0, .15, .75, 1], [0, .005, .005, 0]), wide=(.12, .12))]))
B, HD, WS, RF, RS, SG = (O[k] for k in ("band", "hood", "screen", "roof", "back", "side"))
UB, VB = B.F.pu[-1], B.F.pv[-1]

# ---------------------------------------------------------------- the lines on the band
lip = tr(B, "fr", "lipR", way=-1)[1:]  # from beyond the middle to the bumper's lower corner
lip[0, 0] = 0
cut_ = tr(B, "fr", "lampcutR", 1, 8, way=-1)
side_ = laid(B, "fr", [(1066.0, 715), (1066, 858), (1064.8, 975.8), (980, 961.5)])
nose_edge = laid(B, "fr", [(944, 958.5), (930, 951), (921, 915)])
archF = joined(tr(B, "fr", "archFR", way=-1)[:8], tr(B, "side", "archFL", 9, None), laid(B, "side", A([(1000, 240), (1040, 310), (1075, 420), (1088, 512)]) * 640 / 1500 + [40, 780], True))
sill = joined(laid(B, "side", A([(1180, 510), (1230, 470), (1300, 440), (1500, 430)]) * 640 / 1500 + [40, 780], True), laid(B, "side", [(840, 954.5), (1041, 953.5), (1200, 954)], True), tr(B, "side", "clad2L"))
sill = clean(sill, .01)
archR = joined(laid(B, "side", A([(170, 536), (215, 535)]) * 580 / 1500 + [1300, 780], True), tr(B, "side", "archR2L", 1), tr(B, "side", "archRL", 4, 12))
tail = joined(tr(B, "rr", "pbotR", 5, None, way=-1), tr(B, "rear", "pbotR", 0, 5, way=-1))
tail[-1, 0] = UB
rough = lambda *q: np.vstack([curve(p)[:-1] if len(p) > 2 else p[:-1] for p in q[:-1]] + [curve(q[-1]) if len(q[-1]) > 2 else q[-1]])
skirt = rough(np.vstack([lip, cut_[:1]]), np.vstack([cut_, side_[:1]]), np.vstack([side_, nose_edge[:1]]), np.vstack([nose_edge, archF[:1]]), np.vstack([archF, sill[:1]]), np.vstack([sill, archR[:1]]), np.vstack([archR, tail[:1]]), tail)
# the lower edge of everything, past both wheels
wellF, wellR = tr(B, "side", "wellFL"), tr(B, "side", "wellRL")
low = lambda y, z0, z1: B.lay_xyz(y, z0, z1)
floorF = laid(B, "front", A([(712, 320), (330, 303), (200, 280), (110, 252)]) * 1460 / 1500 + [260, 860])
floorR = laid(B, "rear", A([(1425, 352), (1400, 368), (1300, 372), (1100, 366), (740, 358)]) * 1560 / 1500 + [100, 820])
floorF[0, 0], floorR[-1, 0] = 0, UB
hem = rough(np.vstack([floorF, wellF[:1]]), np.vstack([wellF, tr(B, "side", "silllowL")[:1]]), np.vstack([tr(B, "side", "silllowL")[:1], tr(B, "side", "silllow2L")]), np.vstack([wellR, floorR[:1]]), floorR)

def on(n, ext=.02, S=B):
    """A solved line on a sheet, its ends run on so that they cross their neighbours."""
    q = clean(S.on(L[n]), .003)
    a, b = q[0] - q[min(4, len(q) - 1)], q[-1] - q[-min(5, len(q))]
    return np.vstack([q[0] + nrm(a) * ext, q, q[-1] + nrm(b) * ext]) if ext else q


drl = clean(B.on(L["drllo"][L["drllo"][:, 0] > .004]), .003)
drl = drl if drl[0, 0] > drl[-1, 0] else drl[::-1]
drl = np.vstack([drl, [(-.01, drl[-1, 1])]])
box = [A([(0, 0), (UB, 0)]), A([(UB, 0), (UB, VB)]), A([(UB, VB), (0, VB)]), A([(0, VB), (0, 0)])]
tu, tl = on("tailup"), on("taillo")
tu = joined(tr(B, "rr", "tailupR", 2, None, way=-1), [(UB + .01, 0)])
tu[-1, 1] = tu[-2, 1]
tu = curve(tu, 60)
tl = joined(tr(B, "rr", "tailloR", 5, None, way=-1), tr(B, "rear", "tailloR", 1, 6, way=-1))
tl = curve(joined(tl[:1] + nrm(tl[0] - tl[1]) * .012, tl, [(UB + .01, tl[-1, 1])]), 60)
tu = np.vstack([tu[:1] + nrm(tu[0] - tu[8]) * .012, tu])
drl = np.vstack([[(drl[0, 0] + .002, VB + .02)], drl])
br = on("beltR", .09)
rise = joined(tr(B, "side", "beltL", 0, 6), tr(B, "side", "belt2L", 1, 12))  # the paint's edge below the side windows and climbing behind them
br = np.vstack([rise, br[br[:, 0] > rise[-1, 0] + .02]])
if "flat" in sys.argv:
    print("belt below the band's edge by", (VB - rise[:, 1]).round(4))
br = np.vstack([[(spot((.765, 1.07, -.862))[0] + .012, VB + .008)], curve(br, 60)])
da = on("doorA", .03)
da = da if da[0, 1] > da[-1, 1] else da[::-1]
da = np.vstack([[(spot((.765, 1.07, -.862))[0], VB + .02)], da[1:]])
ga = on("gate", .03)
ga = ga if ga[0, 1] > ga[-1, 1] else ga[::-1]
_g = spot(right("gs"))  # the corner where glass, pillar and tailgate meet: the seam ends on the sheet's edge there
ga = np.vstack([[(_g[0] - .004, VB + .01), (_g[0], VB - .001)], ga[ga[:, 1] < _g[1] - .006]])
br = br[br[:, 0] < _g[0] - .004]
_k = np.clip((br[:, 0] - _g[0] + .20) / .20, 0, 1)
br[:, 1] += _k ** 3 * (_g[1] - .003 - br[-1, 1])  # the paint's edge runs into that corner
br = np.vstack([br, [(_g[0], VB - .002), (_g[0] + .02, VB + .004)]])
_bo = br[np.argsort(br[:, 0])]
above_belt = lambda c: _bo[0, 0] < c.x < _bo[-1, 0] and c.y > np.interp(c.x, *_bo.T)
cutters = dict(skirt=skirt, hem=hem, drl=np.vstack([drl]), bseam=on("bseam", .03), doorA=da, doorB=on("doorB", .04), doorC=on("doorC", .03), qseam=on("qseam", .015), gate=ga, tu=tu, tl=tl, beltR=br)
_j = laid(B, "rr", A([(695, 483), (770, 514), (845, 545)]) * 840 / 1500 + [480, 680])
_d = nrm(_j[2] - _j[0])
ASTERN = sg.Polygon([_j[0] - 3 * _d, _j[0] + 3 * _d, _j[0] + 3 * _d + A([_d[1], -_d[0]]) * 4, _j[0] - 3 * _d + A([_d[1], -_d[0]]) * 4])  # all of the cladding behind that seam
FACES = panels.faces([*box, *cutters.values()])

if __name__ == "__main__" and "flat" in sys.argv:
    import cv2

    k = 420
    im = np.full((int(VB * k) + 40, int(UB * k) + 40, 3), 255, np.uint8)
    pt = lambda q: np.int32(np.c_[q[:, 0] * k + 20, im.shape[0] - 20 - q[:, 1] * k])
    rng = np.random.default_rng(3)
    for f in FACES:
        cv2.fillPoly(im, [pt(A(f.exterior.coords))], rng.integers(140, 250, 3).tolist())
    for n, q in cutters.items():
        cv2.polylines(im, [pt(q)], False, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(im, n, tuple(map(int, pt(q[len(q) // 2:][:1])[0])), 0, .4, (0, 0, 200), 1)
    cv2.imwrite(str(WORK / "flat.png"), im)
    print(len(FACES), UB, VB)
    sys.exit()


# ---------------------------------------------------------------- what is painted, what is not
sky = sg.Polygon(np.vstack([skirt, [(UB, VB + .1), (0, VB + .1)]])).buffer(0)
strip = sg.Polygon(np.vstack([drl[::-1] if drl[0, 0] > drl[-1, 0] else drl, [(0, VB + .1)]])).buffer(0)
tailstrip = sg.Polygon(np.vstack([tu, tl[::-1]])).buffer(0)
ground = sg.Polygon(np.vstack([hem, [(UB, -.1), (0, -.1)]])).buffer(0)
PAINT = dict(gap=.0040, cell=.0125)

_a, _b2 = da[np.argsort(da[:, 1])], cutters["doorB"][np.argsort(cutters["doorB"][:, 1])]
_y = np.linspace(spot((.83, .30, -.4))[1], VB + .01, 60)
DOOR = sg.Polygon(np.vstack([np.c_[np.interp(_y, _a[:, 1], _a[:, 0]), _y], np.c_[np.interp(_y, _b2[:, 1], _b2[:, 0]), _y][::-1]])).buffer(0)

# the handles: a bar in a tight recess of its own outline, and room for fingers above and below
HANDLES = []
for front, a, b in ((True, right("h0"), right("h1")), (False, right("h2"), right("h3"))):
    p, q = spot(a), spot(b)
    d = nrm(q - p)
    m = (p + q) / 2
    half = np.linalg.norm(q - p) / 2
    turn_ = lambda pts, m=m, d=d: m + A(pts)[:, :1] * d + A(pts)[:, 1:] * A([-d[1], d[0]])
    bar = sg.Polygon(turn_([(-half, -.002), (-half + .022, .0195), (half - .034, .0195), (half - .008, .010), (half, 0), (half - .008, -.012), (half - .030, -.0205), (-half + .022, -.0205)]))
    bar = panels.rnd(bar, .006)
    cup = affinity.scale(sg.Point(*m).buffer(1, 40), .052, .049)
    HANDLES.append((bar, cup, bar.buffer(.005).union(cup).buffer(-.003).buffer(.003), m, d, half))
dish = so.unary_union([h[2] for h in HANDLES])

flap = loop(B, "fr", "flap", .012)
for f in FACES:
    c = f.representative_point()
    if ground.contains(c):
        continue
    if sky.contains(c) and not strip.contains(c) and not tailstrip.contains(c):
        if f.area < .0006:
            continue
        if above_belt(c):
            panel(B, "pillar", f, gap=.0015, back=.006, cell=.012, radius=.0015)
            continue
        for g in polys(f.difference(dish)):
            panel(B, "paint", g, gap=.0036, cell=.0065 if spot((.8, .9, -1.0))[0] < c.x < spot((.8, .8, 1.52))[0] else .0125)
    elif sky.contains(c) and tailstrip.contains(c):
        panel(B, "black", f, gap=.002, inset=.002)
for bar, cup, hole, m, d, half in HANDLES:
    sdH = wheels.inside_by(hole)
    deep = lambda q, m=m, sdH=sdH: .009 * step_((sdH(q) + .001) / .008) + .020 * np.clip(1 - (((q - m) / .050) ** 2).sum(1), 0, 1) ** .8
    panel(B, "paint", hole, gap=0, back=0, inset=deep, cell=.005, step=.004, radius=.0006, depth=.001)
    sdB = wheels.inside_by(bar)
    crown = lambda q, sdB=sdB: .0095 - .0225 * (1 - (1 - np.clip(sdB(q) / .017, 0, 1)) ** 2.2)
    part_ = "door-fr" if bar is HANDLES[0][0] else "body"
    H.put(part_, "paint", panels.cut(B.S, B.F, bar, gap=0, inset=crown, cell=.0045, step=.004, radius=.001, depth=.006))
    cutline = sg.box(-.0009, -.0205, .0009, .0195)
    c_, s_ = d
    cutline = affinity.affine_transform(cutline, [c_, -s_, s_, c_, *(m + d * (half - .052 if bar is not HANDLES[1][0] else half - .060))])
    H.put(part_, "gap", panels.cut(B.S, B.F, cutline.intersection(bar.buffer(-.001)), gap=0, inset=-.0133, cell=.004, step=.003, radius=.0002, depth=.0003))
bar, cup, hole, m, d, half = HANDLES[0]  # the driver's has a lock
lock = panels.cut(B.S, B.F, sg.Point(*(m + d * (half - .028))).buffer(.0068, 20), gap=0, inset=-.0135, cell=.004, step=.003, radius=.0006, depth=.002)
H.put("door-fl", "chrome", (lock[0] * [-1, 1, 1], lock[1] * [-1, 1, 1], lock[2][:, ::-1]), mirror=False)

ring_ = panels.big(flap.difference(flap.buffer(-.0035)))
H.put("body", "black", panels.cut(B.S, B.F, ring_, gap=0, inset=-.0006, radius=.0002, depth=.0004, step=.008), mirror=False)

# ---------------------------------------------------------------- the front
top_ = curve(joined(tr(B, "front", "drlupR"), [(-.01, tr(B, "front", "drlupR", -1)[0, 1])]), 50)
face_ = sg.Polygon(np.vstack([top_, drl[1:][::-1]])).buffer(0)
face_ = panels.big(face_) if face_.geom_type != "Polygon" else face_
blade = sg.Polygon(curve(joined(tr(B, "front", "bladeupR"), tr(B, "front", "bladeloR", way=-1)[1:-1]), 50, True)).buffer(0)
blade = panels.big(blade) if blade.geom_type != "Polygon" else blade
panel(B, "black", face_.difference(blade.buffer(.001)), gap=.002, inset=.004, back=0, radius=.0008, depth=.0015)  # no board: the band curls under here
panel(B, "drl", blade, gap=0, back=0, inset=-.001, radius=.002, depth=.006, cell=.012)

lampF = loop(B, "fr", "lampR", .008)
trim = [f for f in FACES if not sky.contains(f.representative_point()) and not ground.contains(f.representative_point())]
lampB = loop(B, "rr", "lampR", .003)
grille = sg.Polygon(laid(B, "front", A([(720, 134), (480, 124), (400, 114), (335, 112), (270, 172), (300, 196), (330, 206), (500, 224), (720, 240)]) * 1460 / 1500 + [260, 860]))
g_ = A(grille.exterior.coords)[:-1]
g_[[0, -1], 0] = -.01  # on over the middle
grille = sg.Polygon(g_).buffer(0).intersection(full(B))
_f = lambda pts: laid(B, "front", A(pts) * 1460 / 1500 + [260, 860])
_up = _f([(-20, 128), (20, 170), (60, 195), (150, 235), (300, 261), (344, 256), (384, 241), (560, 254), (712, 266)])
_lo = _f([(-20, 172), (30, 211), (80, 236), (200, 274), (330, 296), (400, 303), (712, 312)])
_up, _lo = joined(_up, [(-.01, _up[-1, 1])]), joined(_lo, [(-.01, _lo[-1, 1])])
skidF = sg.Polygon(np.vstack([curve(_up, 30), curve(_lo, 30)[::-1]])).buffer(0)
# the rear bumper from behind: (x, y) in the 1500 pixel crop "r4" of traces.py, its right half, from the middle out
_r = lambda *p: laid(B, "rear", A(p, float) * 1560 / 1500 + [100, 820])


def region(line, *close):
    """A polygon from a line that starts at the middle and runs outwards, carried on beyond the middle so that nothing ends there."""
    q = curve(line[::-1], 60)
    q = np.vstack([q, [(UB + .4, q[-1, 1])]])
    return sg.Polygon(np.vstack([q, *close])).buffer(0)


far_u = spot((.80, .5, 1.62))[0]
ledge = _r((740, 237), (900, 240), (1000, 242), (1040, 239), (1068, 226), (1108, 190), (1132, 172), (1160, 165), (1230, 163), (1320, 163), (1455, 160))
ledge = np.vstack([ledge, [(far_u - .2, ledge[-1, 1])]])
ABOVE = region(ledge, [(far_u - .2, 9), (UB + .4, 9)])
trayR = region(_r((740, 237), (900, 240), (1000, 242), (1040, 239), (1068, 226), (1108, 190), (1140, 150), (1168, 100), (1185, 62)), [(spot((.4, .72, 1.88))[0], 9), (UB + .4, 9)])
arch_ = _r((740, 324), (900, 327), (1000, 328), (1030, 319), (1056, 298), (1080, 276), (1104, 265), (1130, 261), (1200, 261), (1280, 263), (1310, 271), (1335, 290), (1362, 330), (1392, 376))
SKID = region(arch_, [(arch_[-1, 0], -9), (UB + .4, -9)])
FOG = panels.rnd(sg.Polygon(_r((1098, 322), (1122, 305), (1150, 299), (1265, 301), (1290, 312), (1318, 345), (1340, 385), (1150, 385))).buffer(0), .010)
STRIP = region(_r((740, 252), (900, 255), (1000, 257), (1040, 262), (1040, 290), (1000, 314), (900, 313), (740, 310)), [(UB + .4, _r((740, 310))[0, 1])])
sillgap = clean(joined(laid(B, "side", [(505, 998.5), (840, 997)], True), laid(B, "side", [(1041, 989 + 7), (1383, 989)], True)), .01)
under = sg.Polygon(joined(sillgap, [(sillgap[-1, 0], -.05), (sillgap[0, 0], -.05)])).buffer(0)
doorlow = cutters["doorB"]
CROP = lambda pts: A(pts, float) * 860 / 1500 + [980, 520]
padF = sg.Polygon(laid(B, "fr", CROP([(152, 632), (300, 640), (450, 664), (580, 664), (664, 596), (706, 660), (752, 788), (800, 852), (740, 930), (560, 948), (300, 940), (172, 916)]))).buffer(0)
sdP = wheels.inside_by(panels.rnd(padF, .01))
sdA, sdT, sdK, sdF, sdS = (wheels.inside_by(p) for p in (ABOVE, trayR, SKID, FOG, STRIP))


def relief(q):
    """How far the dark cladding stands in from the sheet: a ribbed field below each headlamp."""
    rib = .5 + .5 * np.sin((q[:, 1] + .005 * np.sin(q[:, 0] * 60)) * 2 * np.pi / .027)
    p = step_(sdP(q) / .006)
    return -.005 + p * (.006 + .0045 * rib)


def stern(q):
    """The same for the tail: a ledge under the lamps, the number plate's sunk place, a sunk strip, and the lip that arches over each fog lamp."""
    d = -.007 + .021 * step_((sdA(q) + .003) / .018) + .009 * step_((sdT(q) - .002) / .026)
    d = d + .007 * step_(sdS(q) / .014)
    return d - .014 * step_((sdK(q) + .002) / .017) + .012 * step_(sdF(q) / .012)


for f in trim:
    f = f.difference(so.unary_union([lampF.buffer(.002), lampB.buffer(.002), grille]))
    band_ = f.intersection(sg.box(sillgap[0, 0] + .001, -1, sillgap[-1, 0] - .001, VB)).difference(under.buffer(.0005))
    doorclad = sg.box(spot((.82, .4, -.79))[0], -1, spot((.82, .4, .74))[0], VB).intersection(band_)
    rest = f.difference(doorclad.buffer(.0005))
    for g in polys(rest.difference(ASTERN)) + polys(rest.intersection(ASTERN)):
        front, tail_ = g.bounds[0] < .3, g.bounds[2] > UB - .3
        panel(B, "trim", g, gap=.002, **(dict(inset=relief, cell=.0062, back=.03) if front else dict(inset=stern, cell=.0040, step=.004, back=.045) if tail_ else dict(inset=-.004)))
    x = spot((.83, .42, .165))[0]
    for g in polys(doorclad):
        for h in polys(g.intersection(sg.box(-9, -9, x, 9))) + polys(g.intersection(sg.box(x, -9, 9, 9))):
            panel(B, "trim", h, gap=.004, inset=-.006)
panel(B, "within", grille, gap=0, inset=.055, back=0, radius=.001, depth=.002)
q = panels.even(A(grille.exterior.coords)[:-1], .012)  # the mouth's walls
q = q[q[:, 0] > 2e-3]
v, n, t = grid(np.stack([B.at(q, i) for i in (-.004, .056)], 1))
t = t[np.linalg.norm(v[t[:, 0]] - v[t[:, 1]], axis=1) < .08]
H.put("body", "within", (v, n, t), (v, -n, t[:, ::-1]))
for y in (.415, .375):  # two slats across it
    x = np.linspace(0, .40, 16)
    q = np.array([spot((a, y, -2.04 + .25 * a * a)) for a in x])
    P = B.at(q, .022)
    P[0, 0] = 0
    H.put("body", "black", tube(P, oval(.012, .005, 12, 3), up=(0, 1, 0)))
for sk, out in ((skidF, .022),):
    for g in polys(sk.intersection(full(B))):
        lo_ = _up[0, 0]
        grow = (lambda q: -.005 - out * step_((lo_ - q[:, 0]) / .22)) if sk is skidF else -out
        panel(B, "skid", g, gap=0, inset=grow, radius=.008, depth=.010, back=0)

# headlamp: a dark bowl, what shines in it, a clear cover
CROP = lambda pts: A(pts, float) * 860 / 1500 + [980, 520]
inlamp = lambda pts, sharp=30, r=0: panels.rnd(sg.Polygon(laid(B, "fr", CROP(pts))).buffer(0), r)
panel(B, "bowl", lampF, gap=0, inset=.040, back=0, radius=.001, depth=.002)
q = panels.even(A(lampF.exterior.coords)[:-1], .010)
v, n, t = grid(np.stack([B.at(np.vstack([q, q[:1]]), i) for i in (.0, .041)], 1))
H.put("body", "bowl", (v, n, t), (v, -n, t[:, ::-1]))
Yarm = inlamp([(383, 352), (432, 362), (470, 485), (588, 498), (596, 522), (492, 520), (440, 622), (366, 622), (428, 498)])
hexa = inlamp([(188, 366), (366, 366), (416, 490), (352, 600), (184, 580)])
H.put("body", "chrome", panels.cut(B.S, B.F, panels.big(lampF.buffer(-.003).difference(lampF.buffer(-.0085))), gap=0, inset=.007, radius=.001, depth=.02))
ringh = panels.big(hexa.buffer(.004).difference(hexa.buffer(-.004)))
panel(B, "chrome", ringh, gap=0, inset=.014, back=0, radius=.0015, depth=.012)
panel(B, "drl", Yarm, gap=0, inset=.010, back=0, radius=.003, depth=.02)
panel(B, "black", hexa, gap=0, inset=.022, back=0, radius=.004, depth=.016)
wink = inlamp([(482, 536), (562, 526), (610, 560), (570, 622), (452, 628)])
panel(B, "turn-fr", wink, gap=0, inset=.018, back=0, radius=.002, depth=.012)
glint = inlamp([(446, 380), (478, 388), (545, 440), (590, 490), (482, 476)])
panel(B, "chrome", glint, gap=0, inset=.026, back=0, radius=.002, depth=.008)
hc = A(laid(B, "fr", CROP([(285, 462)])))
eye = B.at(hc, .020)[0]
en = B.S.frame(*B.F.back(hc))[2][0]
en = nrm(en * [.35, .2, 1])


def dome(c, n, r, high, rows=9, m=32):
    x = nrm(np.cross([0, 1.0, 0], n))
    y = np.cross(n, x)
    t, a = np.linspace(0, np.pi / 2, rows), np.linspace(0, 2 * np.pi, m + 1)
    P = c + r * np.sin(t)[:, None, None] * (np.cos(a)[None, :, None] * x + np.sin(a)[None, :, None] * y) + high * np.cos(t)[:, None, None] * n
    return face(grid(P), c + n * 9)


H.put("body", "beam", dome(eye, en, .034, .014))
H.put("body", "chrome", tube(np.array([eye + .037 * (np.cos(a) * nrm(np.cross([0, 1.0, 0], en)) + np.sin(a) * np.cross(en, nrm(np.cross([0, 1.0, 0], en)))) for a in np.linspace(0, 2 * np.pi, 33)[:-1]]), oval(.003, .004, 10), up=en, closed=True))
panel(B, "lens", lampF, gap=.002, back=0, inset=-.001, radius=.002, depth=.006)

# rear lamps
CR = lambda pts: A(pts, float) * 960 / 1500 + [20, 330]
inrear = lambda pts: sg.Polygon(laid(B, "rr", CR(pts))).buffer(0)
panel(B, "smoked", lampB, gap=.002, back=0, inset=-.003, radius=.004, depth=.016)
for finish, pts in (("brake", [(792, 822), (900, 838), (872, 880), (770, 862)]), ("turn-rr", [(922, 837), (1050, 857), (1010, 905), (888, 893)]), ("tail", [(1082, 860), (1255, 872), (1290, 880), (1235, 932), (1055, 922)]), ("tail", [(765, 872), (870, 890), (1015, 915), (1235, 942), (1275, 890), (1320, 890), (1290, 960), (1240, 968), (1050, 962), (880, 930), (800, 905)])):
    panel(B, finish, inrear(pts), gap=0, back=0, inset=-.0045, radius=.0015, depth=.006)
red = sg.Polygon(joined(tr(B, "rear", "tredupR", 0, 5), tr(B, "rr", "tredupR", 5), tr(B, "rr", "tredloR", 4, 6, way=-1), tr(B, "rear", "tredloR", 1, 6, way=-1))).buffer(0)
panel(B, "tail", red, gap=0, back=0, inset=-.001, radius=.002, depth=.006)
CL = lambda pts: A(pts, float) * 1560 / 1500 + [100, 820]
low_ = lambda pts: sg.Polygon(laid(B, "rear", CL(pts))).buffer(0)
fog = low_([(1190, 322), (1275, 330), (1292, 355), (1200, 352)])
clear_ = low_([(1098, 322), (1190, 322), (1200, 352), (1140, 350), (1115, 340)])
panel(B, "reflector", fog, gap=0, back=0, inset=-.0125, radius=.002, depth=.006)
c_ = panels.cut(B.S, B.F, clear_, gap=0, inset=-.0125, radius=.002, depth=.006)
H.put("body", "reverse", c_, mirror=False)
H.put("body", "reflector", (c_[0] * [-1, 1, 1], c_[1] * [-1, 1, 1], c_[2][:, ::-1]), mirror=False)
for s in ("s3", "s4"):
    p = spot(X[s])
    panel(B, "black", sg.Point(*p).buffer(.0115, 24), gap=0, back=0, inset=-.0085, radius=.002, depth=.004, cell=.006, step=.003)


def badge(c, n, wide, high, finish="chrome"):
    """The maker's V as a plain raised shape: two arms that taper to a point."""
    x = nrm(np.cross([0, 1.0, 0], n)) * (1 if n[2] < 0 else 1)
    y = np.cross(n, x)
    w, h = wide / 2, high
    p = sg.Polygon([(-w, h), (-w * .84, h), (0, h * .30), (w * .84, h), (w, h), (0, 0)])
    H.put("body", finish, plate(p.buffer(-.0008).buffer(.0008), lambda q, k: c + q[:, :1] * x + q[:, 1:] * y + (np.reshape(k, (-1, 1)) + .006) * n, .008, .0015, 2), mirror=False)


n0 = lambda p: B.S.frame(*B.F.back(np.atleast_2d(p)))[2][0] * [0, 1, 1]
fz = spot((0, .66, -2.05))
badge(B.at(fz)[0], nrm(n0(fz)), .092, .088)
bz = spot((0, .986, 1.85))
badge(B.at(bz)[0], nrm(n0(bz)), .094, .092)
# the model's name on the tailgate: flat bars with square corners, in the box that the photograph from behind shows
stroke = {"V": [[(0, 1), (.42, 0), (1, 1)]], "F": [[(.95, 1), (.22, 1), (0, 0)], [(.14, .52), (.8, .52)]], "5": [[(1, 1), (.20, 1), (.13, .57), (.76, .57), (.93, .47), (.89, .12), (.72, 0), (.02, 0)]],
          "H": [[(.15, 1), (0, 0)], [(1, 1), (.85, 0)], [(.07, .5), (.93, .5)]], "E": [[(1, 1), (.15, 1), (0, 0), (.85, 0)], [(.07, .5), (.85, .5)]], "R": [[(0, 0), (.15, 1), (1, 1), (.93, .5), (.07, .5)], [(.5, .5), (.85, 0)]], "I": [[(.5, 1), (.38, 0)]],
          "O": [[(.15, 1), (1, 1), (.85, 0), (0, 0), (.15, 1)]], "G": [[(1, 1), (.15, 1), (0, 0), (.85, 0), (.92, .5), (.5, .5)]], "N": [[(0, 0), (.15, 1), (.85, 0), (1, 1)]]}
name = "HERIO GREEN" if HERIO else "VF5"
box_ = laid(B, "rear", A([(748, 838), (962, 838), (974, 785), (744, 785)]) * 780 / 1500 + [880, 380])  # low left, low right, high right, high left
along, tall_ = box_[1] - box_[0], ((box_[3] - box_[0]) + (box_[2] - box_[1])) / 2
origin = box_[0]
if HERIO:  # longer and smaller: from its own photographs, by eye
    origin, along, tall_ = origin - along * .55, along * 1.75, tall_ * .75
n_, bar_w = len(name), (.0016 if HERIO else .0021)
for k, ch in enumerate(name):
    for line_ in stroke.get(ch, []):
        P = np.array([origin + along * ((k + (.80 if ch != "I" else .8) * x) / (n_ - .2)) + tall_ * (.06 + .88 * y) for x, y in line_])
        g = sg.LineString(P).buffer(bar_w, cap_style="flat", join_style="mitre")
        H.put("name", "chrome", panels.cut(B.S, B.F, panels.big(g) if g.geom_type != "Polygon" else g, gap=0, inset=-.0022, cell=.004, step=.0035, radius=.0006, depth=.0022), mirror=False)

# ---------------------------------------------------------------- top: bonnet, glass, roof
hoodcut = on("hood", .03, HD)
front_ = tr(HD, "front", "drlupR", way=1)
front_ = curve(joined(front_[:1] + nrm(front_[0] - front_[2]) * .0, front_, [(-.01, front_[-1, 1])]), 60)
F_ = panels.faces([*[A(full(HD).exterior.coords)], hoodcut, np.vstack([front_[:1] + nrm(front_[0] - front_[4]) * .03, front_])])
panel(HD, "paint", panels.face(F_, spot((.2, 1.0, -1.6), HD)), **PAINT)
pane = lambda S, finish, poly, inset=0.0: H.put("body", finish, panels.bare(S.S, S.F, poly, inset=inset, cell=.05, step=.03))  # glass alone: its rim is in a frame
pane(WS, "windscreen", full(WS))
_v = spot(right("sp"), RS)[1]  # the glass ends under the spoiler and does not come out beside it
RS_ = sg.Polygon([(0, 0), (RS.F.pu[-1], 0), (RS.F.pu[-1], _v - .004), (RS.F.pu[-1] * .8, _v + .02), (0, RS.F.pv[-1])])
pane(RS, "rearscreen", RS_)
sp = on("spoil", 0, RF)
sp = sp if sp[0, 0] < sp[-1, 0] else sp[::-1]
sp = np.vstack([[(-.01, sp[0, 1] - .012)], sp, sp[-1:] + nrm(sp[-1] - sp[-6]) * .04])
# The spoiler's upper edge, from the photographs from behind and from the side: it sweeps down to the corner where roof, pillar and screen meet.
UPPER = A([(0, 1.487, 1.495), (.12, 1.487, 1.487), (.2, 1.486, 1.476), (.3, 1.483, 1.456), (.38, 1.478, 1.439), (.44, 1.470, 1.427), (.49, 1.455, 1.415), (.525, 1.428, 1.399), (.556, 1.394, 1.373), (.584, 1.367, 1.340), (.609, 1.352, 1.304)])
rim_q = panels.smooth(np.array([spot(p, RF) for p in sheets.PchipInterpolator(UPPER[:, 0], UPPER)(np.linspace(0, .609, 80))]), .02)
rim_q[0, 0] = 0
rim_x = np.vstack([[(-.01, rim_q[0, 1])], rim_q, rim_q[-1:] + nrm(rim_q[-1] - rim_q[-6]) * .05])
behind_ = lambda c: c.y > np.interp(c.x, *rim_x[np.argsort(rim_x[:, 0])].T)
for g in panels.faces([A(full(RF).exterior.coords), sp, rim_x]):  # the roof, and the spoiler that opens with the tailgate
    if not behind_(g.representative_point()):
        panel(RF, "roof", g, gap=.0035, radius=.0015, depth=.005, back=.012, cell=.011)

# where the panes meet: the pillar's front, and the dark tray below the windscreen
foot = WS.at(np.c_[np.linspace(0, WS.F.pu[-1], 60), np.zeros(60)])
behind = HD.at(np.c_[np.linspace(0, HD.F.pu[-1], 60), np.full(60, HD.F.pv[-1])], .012)
corner_ = B.at([spot((.765, 1.07, -.87))], .004)[0]
H.put("body", "pillar", face(skin([behind, lerp(behind, foot, .6) - [0, .012, 0], foot + [0, .002, 0]], [4, 3]), (0, 9, -1)))
belt_ = B.at(np.array([spot(p) for p in lerp(right("hb"), A([.765, 1.07, -.875]), np.linspace(0, 1, 12)[:, None])]), .004)
H.put("body", "pillar", face(skin([belt_, panels.even(np.vstack([behind[-1], foot[-1], SG.at([[0, 0]])[0]]), .02, False)[np.linspace(0, len(panels.even(np.vstack([behind[-1], foot[-1], SG.at([[0, 0]])[0]]), .02, False)) - 1, 12).round().astype(int)]], 3), (.6, 9, -1)))
pw = WS.at(np.c_[np.full(80, WS.F.pu[-1]), np.linspace(0, WS.F.pv[-1], 80)])
t_ = np.linspace(0, 1, 200)
sg_ = np.vstack([SG.at(np.c_[np.zeros(20), np.linspace(0, SG.F.pv[-1], 20)]), SG.at(np.c_[np.linspace(0, SG.F.pu[-1] * .5, 180), np.full(180, SG.F.pv[-1])])])
near = sg_[((pw[:, None] - sg_[None]) ** 2).sum(2).argmin(1)]
H.put("body", "pillar", face(skin([pw, (pw + near) / 2 + [.003, .003, -.003], near], [3, 3]), (3, 3, -6)))
rt = SG.at(np.c_[np.linspace(.12 * SG.F.pu[-1], SG.F.pu[-1], 160), np.full(160, SG.F.pv[-1])])
re_ = RF.at(np.c_[np.full(400, RF.F.pu[-1]), np.linspace(0, RF.F.pv[-1], 400)], .006)
near = re_[((rt[:, None] - re_[None]) ** 2).sum(2).argmin(1)]


def slit(a, b, toward, most=.03):
    v, n, f = face(skin([a, b], 3), toward)
    k = np.linalg.norm(a - b, axis=1).repeat(4) < most  # where the two edges really lie side by side
    H.put("body", "pillar", (v, n, f[k[f].all(1)]))


slit(rt, near, (9, 1.2, .3))
_e = SG.at(np.c_[np.full(40, SG.F.pu[-1]), np.linspace(0, SG.F.pv[-1], 40)])  # behind the door's glass, up to where the band begins
_u = np.linspace(spot(_e[0])[0], spot(right("ct"))[0], 40)
H.put("body", "pillar", face(skin([_e, B.at(np.c_[_u, np.full(40, VB)], .001)], 6), (9, 2, 1.0)))

us = np.linspace(spot((.70, 1.19, .94))[0], spot(right("gs"))[0], 120)
rail = B.at(np.c_[us, np.full(120, VB)], .003)
to_ = np.vstack([re_[re_[:, 2] < 1.304], RS.at(np.c_[np.full(100, RS.F.pu[-1]), np.linspace(RS.F.pv[-1], 0, 100)], .004)])
near = to_[((rail[:, None] - to_[None]) ** 2).sum(2).argmin(1)]
slit(rail, near, (9, 2, 1.2))

# side windows in their dark frames
gF = panels.rnd(sg.Polygon(tr(SG, "side", "glassFL")).buffer(0), .006)
gR = panels.rnd(sg.Polygon(tr(SG, "side", "glassRL")).buffer(0), .012)
seam = tr(SG, "side", "doorBL", 0, 2)
seam = np.vstack([seam[:1] + nrm(seam[0] - seam[1]) * .05, seam, seam[-1:] + nrm(seam[1] - seam[0]) * .05])
for g in panels.faces([A(full(SG).exterior.coords), seam]):
    g = g.difference(gF.union(gR).buffer(.0005))
    if HERIO:  # the taxi firm covers the post between the doors with its own colour
        panel(SG, "paint", g.intersection(sg.box(gF.bounds[2] - .03, -1, gR.bounds[0] + .03, 9)).difference(gF.union(gR).buffer(.010)), gap=.003, inset=-.001, back=0, depth=.004, part="post")
    panel(SG, "pillar", g, gap=.004, inset=0, back=.009, part="door-fr" if g.centroid.x < gF.bounds[2] else "body")
bare_ = lambda g: panels.bare(SG.S, SG.F, g, inset=.006, cell=.05, step=.03)
H.put("door-fr", "pane-r", bare_(gF))
H.put("body", "tint", bare_(gR))
# the edges that an open door shows, its own and the body's
for part_, poly_, deep_, way_ in (("door-fr", DOOR.intersection(full(B)).buffer(-.0025), .055, 1), ("body", DOOR.intersection(full(B)).buffer(.0025), .080, -1)):
    e = panels.even(A(panels.big(poly_).exterior.coords)[:-1], .012)
    e = e[e[:, 1] < VB - .004]
    e = np.roll(e, -int(np.argmax(np.linalg.norm(e - np.roll(e, 1, 0), axis=1))), 0)  # open above, where the glass is
    Q = np.stack([B.at(e, d) for d in (.004, deep_ * .5, deep_)], 1)
    c_ = Q.reshape(-1, 3).mean(0)
    m = face(grid(Q), c_)
    H.put(part_, "pillar", m if way_ < 0 else (m[0], -m[1], m[2][:, ::-1]))  # dark, for its ends show from inside beside the dash

# ---------------------------------------------------------------- wheels
W4 = lambda pts: (A(pts, float) - 600) / 2400 * [1, -1]
arm = sg.Polygon(W4([(285, 190), (338, 145), (398, 122), (585, 400), (640, 560), (560, 640), (500, 520), (497, 440), (490, 400)]))
hook = sg.Polygon(W4([(100, 460), (106, 424), (385, 497), (425, 499), (445, 478), (476, 420), (500, 400), (510, 470), (450, 530), (395, 532)]))
flank = sg.Polygon(W4([(195, 285), (285, 190), (490, 400), (476, 424), (432, 414)]))
ridge = [W4([(290, 185), (490, 400)]), W4([(340, 145), (552, 447)])]
quarter = so.unary_union([arm, hook, flank])
RIM = .2385


def rim_face():
    F = so.unary_union([affinity.rotate(quarter, 90 * k, origin=(0, 0)) for k in range(4)] + [sg.Point(0, 0).buffer(.068, 48)])
    ringp = sg.Point(0, 0).buffer(.2352, 160).difference(sg.Point(0, 0).buffer(.2125, 160))
    F = F.union(ringp).buffer(.0015).buffer(-.003).buffer(.0015)
    sd = wheels.inside_by(F)
    turn = [A([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) for a in np.arange(4) * np.pi / 2]
    def height(q):
        r = np.hypot(*q.T)
        h = -np.interp(r, [0, .05, .10, .16, .212, .22, .24], [.030, .028, .022, .012, .003, -.003, -.003])
        d0 = nrm(ridge[0][1] - ridge[0][0])
        side_of = lambda p: (p[:, 0] - ridge[0][0][0]) * d0[1] - (p[:, 1] - ridge[0][0][1]) * d0[0]
        way = np.sign(side_of(A([flank.centroid.coords[0]])))[0]
        near = wheels.inside_by(flank)
        for R_ in turn:  # each broad arm falls away on one side
            p = q @ R_
            d = way * side_of(p)
            h = h - .27 * (np.sqrt(d * d + 4e-5) + d) * step_((near(p) + .006) / .012)
        return h + .0022 * (1 - np.exp(-np.maximum(sd(q), -.001) / .004))

    return wheels.relief(F, height, wall=.040, cell=.006, step=.005)


def cover():
    """The fleet version's plastic wheel cover: eight blades, each rising to the step at the next, and four openings between them."""
    out, m, r = [], 12, np.linspace(.030, .2085, 34)
    for k in range(8):
        t = np.linspace(0, 1, m)
        a = np.radians(33 + 45 * k) + (t[None, :] - .5) * np.pi / 4 - .55 * (r[:, None] / .2) ** 1.6
        h = -.012 - .016 * np.clip(1 - r[:, None] / .205, 0, 1) ** 2 - .011 * t[None, :] * np.clip((r[:, None] - .030) / .05, 0, 1) * np.clip((.2085 - r[:, None]) / .012, 0, 1)
        P = np.stack([h, r[:, None] * np.cos(a), r[:, None] * np.sin(a)], -1)
        v, n, f = face(grid(P), (9, 0, 0))
        if k % 2 == 0:
            c = v[f].mean(1)
            q, u = np.hypot(c[:, 1], c[:, 2]), f.min(1) % m
            f = f[~((q > .122) & (q < .184) & (u >= 2) & (u <= 9))]
        out.append((v, n, f))
        e = P[:, -1]
        w = np.stack([e, np.c_[np.interp(r, r, -.012 - .016 * np.clip(1 - r / .205, 0, 1) ** 2), e[:, 1:]]])
        g_ = grid(w)
        out += [g_, (g_[0], -g_[1], g_[2][:, ::-1])]
    lip_ = wheels.orient(wheels.lathe([(.2075, -.012), (.2115, -.0085), (.2165, -.0095), (.2190, -.016)], 96), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:] * 0])
    hub_ = wheels.relief(sg.Point(0, 0).buffer(.034, 40), lambda q: -.026 - 2 * (q ** 2).sum(1), wall=.01)
    return out + [lip_, hub_]


def wheel(z):
    lip = .165 / 2 + .006
    if HERIO:
        k = .222 / .2365
        lip = .150 / 2 + .006
        parts = [("cover", m) for m in cover()]
        parts.append(("black", wheels.relief(sg.Point(0, 0).buffer(.20, 48), lambda q: np.full(len(q), -.085), wall=.01)))
        parts.append(("black", wheels.orient(wheels.barrel(.222, .165), lambda V: -np.c_[V[:, 0] * 0, V[:, 1:]])))
        parts.append(("rubber", wheels.orient(tyre(195, 60, 16, .150, -lip), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]])))
        return parts
    parts = [("rim", rim_face())]
    parts.append(("rim", wheels.orient(wheels.barrel(RIM, .165 + .015), lambda V: -np.c_[V[:, 0] * 0, V[:, 1:]])))
    parts.append(("rubber", wheels.orient(tyre(205, 55, 17, .165, -lip), lambda V: np.c_[V[:, 0] * 0, V[:, 1:]])))
    parts.append(("metal", wheels.orient(wheels.disc(.138 if z < 0 else .130), lambda V: np.c_[V[:, 0] * 0 + 1, V[:, 1:]])))
    parts.append(("black", wheels.relief(sg.Point(0, 0).buffer(.0285, 40), lambda q: -.020 - 3 * (q ** 2).sum(1), wall=.02)))
    V_ = sg.Polygon([(-.0145, .0125), (-.0095, .0125), (0, -.0045), (.0095, .0125), (.0145, .0125), (0, -.0135)])
    parts.append(("chrome", wheels.relief(V_, lambda q: np.full(len(q), -.0192), wall=.003, cell=.004, step=.003)))
    for k in range(4):
        c = A([np.cos(np.radians(121 + 90 * k)), np.sin(np.radians(121 + 90 * k))]) * .0535
        parts.append(("black", wheels.relief(affinity.translate(sg.Point(0, 0).buffer(.0165, 28), *c), lambda q: np.full(len(q), -.0245), wall=.004)))
        parts.append(("metal", wheels.relief(affinity.translate(sg.Point(0, 0).buffer(.0085, 6), *c), lambda q: np.full(len(q), -.018), wall=.02)))
    return parts


def tyre(*size, **k):
    """wheels.tyre turned smooth: the same section and grooves, without the cuts across, which thinning turns into the teeth of a gear."""
    v = wheels.tyre(*size, **k)[0]
    a = v[:, 0]
    rings = np.nonzero(np.r_[True, np.abs(np.diff(a)) > 1e-9])[0]
    r = np.hypot(v[:, 1], v[:, 2])
    prof = np.array([(r[i:j].max(), a[i]) for i, j in zip(rings, np.r_[rings[1:], len(a)])])
    return wheels.lathe(prof, 120)


PIV = {}
for n_, z in (("f", -AXLE), ("r", AXLE)):
    outer = float(np.mean([X["w" + n_ + "R"][0], -X["w" + n_ + "L"][0]])) + (.022 if n_ == "f" else .011)  # the lip, a little outside the measured cap, and at the rear as far in as the published width asks
    PIV[n_] = (outer - .165 / 2 - .006, STANDS, z)
    for finish, (v, n, f) in wheel(z):
        # Not mirrored: the maker casts one wheel, and its hooks turn the same way on both sides.
        H.put(f"wheel-{n_}l", finish, (v * [-1, 1, 1] + [-outer, STANDS, z], n * [-1, 1, 1], f[:, ::-1]), mirror=False)
        H.put(f"wheel-{n_}r", finish, (v * [1, 1, -1] + [outer, STANDS, z], n * [1, 1, -1], f[:, ::-1]), mirror=False)
m = wheels.caliper(r0=.085, r1=.150, mid=0.0)
H.put("hub-fr", "metal", (m[0] + [PIV["f"][0] + .085, STANDS, -AXLE], m[1], m[2]))

# ---------------------------------------------------------------- wells, floor, what is seen through the glass
for z, W_ in ((-AXLE, wellF), (AXLE, wellR)):
    q = clean(W_, .02)
    rim3 = B.at(q, .004)
    c = A([0, .33, z])
    G = np.stack([rim3, rim3 * [0, 1, 1] + (rim3[:, :1] - .03) * [1, 0, 0] + (rim3 - c) * [0, .06, .06], rim3 * [0, 1, 1] + [.54, 0, 0] + (rim3 - c) * [0, .05, .05], (rim3 - c) * [0, .2, .2] + c + [.535, 0, 0]])
    m = face(grid(G), (.72, .36, z))
    H.put("body", "liner", m, (m[0], -m[1], m[2][:, ::-1]))
P = [(.78, -.90), (.80, -.5), (.80, .5), (.78, .84), (.54, .90), (.54, 1.55), (.45, 1.66), (0, 1.70), (0, -1.98), (.42, -1.92), (.62, -1.78), (.54, -1.66), (.54, -.92)]
H.put("body", "liner", face(plate(sg.Polygon(P), lambda p, h: np.c_[p[:, 0], .225 + .10 * np.clip((np.abs(p[:, 1]) - .95) / .4, 0, 1) - np.reshape(h, -1), p[:, 1]], .002, 0, 1), (0, -300, 0)))


# ---------------------------------------------------------------- mirrors, wipers, fin, spoiler
def shell():
    """A door mirror: ovals from its inner to its outer end, painted above, dark below, the glass behind, and its foot on the door."""
    n = np.linspace(0, 1, 70)
    full_ = np.clip(1 - np.abs(2 * n - 1) ** 3.6, 0, 1) ** .5
    path = np.c_[lerp(.782, .969, n), lerp(1.088, 1.099, n), lerp(-.684, -.632, n)]
    sec = np.stack([oval(max(.058 * (1 - .22 * a) * f, .002), max(.0665 * (1 - .14 * a) * f, .002), 96, 2.7) for a, f in zip(n, full_)])
    v, nn, f = tube(path, sec, up=(0, 1, 0))
    c = v[f].mean(1)
    y = np.interp(c[:, 0], path[:, 0], path[:, 1]) + .006
    back_ = c[:, 2] > np.interp(c[:, 0], path[:, 0], path[:, 2]) + .044
    H.put("door-fr", "roof", (v, nn, f[(c[:, 1] > y) & ~back_]))  # mirrors go with the roof on two-coloured cars
    H.put("door-fr", "black", (v, nn, f[(c[:, 1] <= y) | back_]))
    w = nrm(A([-.27, -.05, 1.0]))
    x = nrm(np.cross([0, 1.0, 0], w))
    yy = np.cross(w, x)
    m = A([.880, 1.094, -.6115])
    H.put("door-fr", "mirror", plate(sg.box(-.046, -.030, .058, .030).buffer(.016), lambda p, h: m + p[:, :1] * x + p[:, 1:2] * yy + np.reshape(h, (-1, 1)) * w, .004, .001, 1))
    H.put("door-fr", "black", tube([(.835, 1.050, -.680), (.805, 1.012, -.695), (.770, .995, -.710)], np.stack([oval(.040, .030, 20, 3), oval(.043, .028, 20, 3), oval(.046, .034, 20, 3)]), up=(0, 0, 1)))


shell()
on_glass = lambda S, p, i: S.at([spot(p, S)], i)[0]
for pts in ([(-.05, 1.055, -1.21), (.18, 1.075, -1.16), (.50, 1.085, -1.03)], [(-.58, 1.075, -1.0), (-.35, 1.075, -1.12), (-.10, 1.075, -1.17)]):
    s_ = [on_glass(WS, A(p) * [np.sign(p[0]) or 1, 1, 1], -.016) * [np.sign(p[0]) or 1, 1, 1] for p in pts]
    H.put("body", "black", tube(panels.even(A(s_), .03, False), oval(.010, .007, 8), up=(0, 1, 0)), mirror=False)
t = np.linspace(0, 1, 14)
P = np.c_[t * 0, np.interp(t, [0, .5, .9, 1], [1.545, 1.572, 1.594, 1.590]), lerp(.935, 1.06, t)]
base = 1.543
fin = np.stack([np.stack([np.r_[(0.026 * np.sqrt(t[i]) + .002) * k, base + (P[i, 1] - base) * (1 - abs(k) ** 1.7), P[i, 2]] for k in np.linspace(-1, 1, 15)]) for i in range(14)])
m = face(grid(fin), (0, 9, .8))
H.put("body", "black", m, mirror=False)
H.put("body", "black", face(grid(np.stack([fin[-1], fin[-1] * [1, 0, 1] + [0, base, 0]])), (0, 1.5, 9)), mirror=False)
# the spoiler: a painted edge below its top, a dark underside back to the screen, and the stop lamp in the middle
top = RF.at(rim_q)
LOWER = A([(0, 1.447, 1.492), (.2, 1.445, 1.477), (.34, 1.438, 1.448), (.44, 1.425, 1.422), (.50, 1.408, 1.403), (.545, 1.383, 1.370), (.58, 1.361, 1.337), (.6095, 1.3505, 1.303)])
edge2 = sheets.PchipInterpolator(LOWER[:, 0], LOWER)(np.clip(top[:, 0], 0, .6095))
mid_ = (top + edge2) / 2 + nrm(np.c_[top[:, 0] * .5, top[:, 0] * 0, np.ones(len(top))]) * .004 * np.clip(np.linalg.norm(top - edge2, axis=1) / .03, 0, 1)[:, None]
glass_ = np.array([RS.at([spot((x_, 1.425 - .074 * (x_ / .605) ** 5, 1.42), RS)], .0)[0] for x_ in np.minimum(edge2[:, 0], .605)])
# What looks like its lower edge from behind is the black print on the glass.
q = clean(laid(RS, "rear", T["rear"]["spolo"][4:]), .004)
q[0, 0] = 0
top_v = RS.F.pv[-1]
panel(RS, "black", sg.Polygon(np.vstack([q, [(RS.F.pu[-1], q[-1, 1]), (RS.F.pu[-1], top_v), (0, top_v)]])).buffer(0).intersection(RS_), gap=0, back=0, inset=-.0012, radius=.0004, depth=.0006, cell=.03)
H.put("body", "roof", face(skin([top, mid_, edge2], [4, 4]), (0, 1.45, 9)))
under_ = lerp(edge2, glass_, .30) + [0, .010, 0]
for a_, b_, m_ in ((edge2, under_, 3), (under_, glass_, 6)):  # paint goes on under it for a hand's breadth, but not in the middle
    v, n, f = face(skin([a_, b_], m_), (0, -9, 3))
    out_ = (v[f].mean(1)[:, 0] > .236) & (a_ is edge2)
    H.put("body", "roof", (v, n, f[out_]))
    H.put("body", "black", (v, n, f[~out_]))
xs = np.linspace(-.232, .232, 32)
at_ = lambda x_, d, o: np.array([(q, np.interp(abs(q), edge2[:, 0], edge2[:, 1]) - d, np.interp(abs(q), edge2[:, 0], edge2[:, 2]) + o) for q in x_])
slim_ = np.clip((.236 - np.abs(xs)) / .030, 0, 1)[:, None]  # its ends taper
house = skin([at_(xs, -.004, .003), at_(xs, .002, .006), at_(xs, .010, .004) * (1 - slim_) + at_(xs, .043, -.006) * slim_, at_(xs, .014, -.03) * (1 - slim_) + at_(xs, .050, -.045) * slim_], [3, 5, 4])
H.put("body", "black", face(house, (0, 1.40, 9)), mirror=False)
xs = np.linspace(-.198, .198, 32)
H.put("body", "brake", face(skin([at_(xs, .009, .0090), at_(xs, .031, .0025)], 3), (0, 1.40, 9)), mirror=False)
wip = list(RS.at(laid(RS, "rear", A([(712, 316), (800, 322), (930, 330), (1056, 352)]) * 1170 / 1500 + [330, 90]), -.022))
H.put("body", "black", tube(panels.even(A(wip), .02, False), np.stack([oval(.022 * k + .006, .012 * k + .004, 12, 3) for k in np.linspace(1, 0, len(panels.even(A(wip), .02, False)))]), up=(0, 1, 0)), mirror=False)

if HERIO:  # a taxi's sign on the roof, plain, in nodes of its own as the name and the door post are, so that this version can also be hung on the VF 5's body: a place that needs words on it hangs its own
    prof = sg.Polygon([(-.185, 0), (-.165, .055), (-.120, .075), (-.105, .118), (.105, .118), (.120, .075), (.165, .055), (.185, 0)]).buffer(-.008).buffer(.008)
    y0 = RF.at([spot((0, 1.545, .12), RF)])[0][1] + .004
    H.put("sign", "sign", plate(prof, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .075 - np.reshape(k, -1)], .11, .010, 3), mirror=False)
    H.put("sign", "sign", face(plate(prof, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .185 + np.reshape(k, -1)], .11, .010, 3), (0, 1.6, 9)), mirror=False)
    bar_ = sg.box(-.075, .078, .075, .108).buffer(.003)
    H.put("sign", "signband", plate(bar_, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .063 - np.reshape(k, -1)], .012, .002, 1), plate(bar_, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .197 + np.reshape(k, -1)], .012, .002, 1), mirror=False)

CAR = "vinfast_herio" if HERIO else "vinfast_vf5"


def sinking():
    """The circle on which the front window sinks, in the view from ahead, from three places on its middle line, and the line it sinks behind. The left window."""
    u = (gF.bounds[0] + gF.bounds[2]) / 2
    q = SG.at(np.c_[np.full(60, u), np.linspace(gF.bounds[1], gF.bounds[3], 60)])
    q = q[np.argsort(q[:, 1])]
    p = A([[np.interp(y, q[:, 1], q[:, 0]) * -1, y] for y in np.linspace(q[0, 1] + .03, q[-1, 1] - .03, 3)])
    c = np.linalg.solve(2 * (p[1:] - p[0]), (p[1:] ** 2).sum(1) - (p[0] ** 2).sum())
    b = SG.at(np.c_[np.linspace(gF.bounds[0] + .1, gF.bounds[2] - .02, 20), np.full(20, gF.bounds[1])])
    k = np.polyfit(b[:, 2], b[:, 1], 1)
    return dict(axis=c.tolist(), travel=float(.34 / np.hypot(*(p[0] - c))), belt=[float(k[1]), float(k[0])])


def screen_grid(across=33, up=13):
    out = []
    for v in np.linspace(.03, .97, up) * WS.F.pv[-1]:
        q = WS.at(np.c_[np.linspace(0, WS.F.pu[-1], 60), np.full(60, v)])
        q = q[np.argsort(q[:, 0])]
        for x in np.linspace(-q[-1, 0], q[-1, 0], across):
            out += [round(float(x), 4)] + [round(float(np.interp(abs(x), q[:, 0], q[:, k])), 4) for k in (1, 2)]
    return dict(across=across, up=up, points=out)


FRAMES = []  # for the cabin: what is seen from inside round the side windows
for g in panels.faces([A(full(SG).exterior.coords), seam]):
    front_ = g.centroid.x < gF.bounds[2]
    for q in polys(g.difference((gF if front_ else gR).buffer(-.004))):
        v, n, f = panels.bare(SG.S, SG.F, q, inset=.0235, cell=.06, step=.02)
        FRAMES.append(("door-fr" if front_ else "cabin", (v, -n, f[:, ::-1])))
        ring_ = panels.even(A((gF if front_ else gR).buffer(-.004).exterior.coords)[:-1], .02)
    Q = np.stack([SG.at(np.vstack([ring_, ring_[:1]]), d) for d in (.007, .0235)], 1)
    m = grid(Q)
    FRAMES += [("door-fr" if front_ else "cabin", m), ("door-fr" if front_ else "cabin", (m[0], -m[1], m[2][:, ::-1]))]
pickle.dump(FRAMES, open(WORK / "frames.pkl", "wb"))
MIRRORS = [dict(part="door-f" + s, center=[k * .880, 1.094, -.608], span=[.120, .070], yaw=k * 15.1, tilt=-3.0, fov=28, toe=round(-k * .27, 4)) for s, k in (("l", -1), ("r", 1))]
INFO = dict(pivots=PIV, mirror=MIRRORS, windscreen=screen_grid(), pane=sinking(), hinge=[.800, .62, -.800], handle=right("h0").tolist())
write_json(WORK / f"{CAR}.json", INFO)
pickle.dump(dict(H), open(WORK / f"{CAR}.pkl", "wb"))
pt = {k: sum(len(m[2]) for m in L_) for k, L_ in H.items()}
print("triangles", sum(pt.values()), sorted(pt.items(), key=lambda q: -q[1])[:8])
a = np.vstack([m[0][np.unique(m[2])] for L_ in H.values() for m in L_])
print("box", a.min(0).round(3), a.max(0).round(3))
