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


def panel(S, finish, poly, part="body", dark="gap", back=.020, **k):
    """A panel on the heap with the walls of its shut lines dark, and a board behind it so that no daylight comes through them."""
    w = []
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


def fold(*parts, high=.005, wide=(.07, .07), ease_=.12):
    """A pressed line on the band, dying away at both ends."""
    q = panels.smooth(clean(np.vstack(parts), .004), .02)
    t = np.linspace(0, 1, len(q))
    return dict(line=q, high=high * np.clip(np.minimum(t, 1 - t) / ease_, 0, 1) ** .7, wide=wide)


_t = lambda n, a=0, b=None: laid(_b, "side", T["side"][n][a:b], True)
FOLDS = [
    fold(_t("shoulderL"), _t("shoulder2L"), high=.007, wide=(.10, .06)),
    fold(_t("flareFL"), high=.006, wide=(.08, .08), ease_=.4),
    fold(_t("flareRL"), laid(_b, "side", A([(1100, 890), (1180, 930), (1240, 985)]) * 640 / 1500 + [1240, 370], True), high=.006, wide=(.08, .08), ease_=.4),
    fold(laid(_b, "rr", A([(1475, 292), (1420, 215), (1440, 188), (1600, 190), (1760, 180)]) * 960 / 1500 + [20, 330])[2:], high=.004, wide=(.06, .06)),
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
band_top = sg.Polygon(np.vstack([br, [(br[-1, 0], VB + .1), (br[0, 0], VB + .1)]])).buffer(0)
cutters = dict(skirt=skirt, hem=hem, drl=np.vstack([drl]), bseam=on("bseam", .03), doorA=da, doorB=on("doorB", .04), doorC=on("doorC", .03), qseam=on("qseam", .015), gate=on("gate", .03), tu=tu, tl=tl, beltR=br)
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

# the handles: a dish pressed into the door and a bar across it
HANDLES = []
dishes = []
for front, a, b in ((True, right("h0"), right("h1")), (False, right("h2"), right("h3"))):
    m = spot((a + b) / 2)
    dishes.append(affinity.scale(sg.Point(*m).buffer(1, 40), .064, .052))
    HANDLES.append((a, b, m))
dish = so.unary_union(dishes)

flap = loop(B, "fr", "flap", .012)
for f in FACES:
    c = f.representative_point()
    if ground.contains(c):
        continue
    if sky.contains(c) and not strip.contains(c) and not tailstrip.contains(c):
        if f.area < .0006:
            continue
        if band_top.contains(c):
            panel(B, "pillar", f, gap=.002, dark="pillar", back=.004)
            continue
        for g in polys(f.difference(dish)):
            panel(B, "paint", g, **PAINT)
    elif sky.contains(c) and tailstrip.contains(c):
        panel(B, "black", f, gap=.002, inset=.002)
for d in dishes:
    m = A(d.centroid.coords[0])
    r = A([.064, .052])
    deep = lambda q, m=m: .028 * np.clip(1 - (((q - m) / r) ** 2).sum(1), 0, 1) ** .7
    panel(B, "paint", d, gap=0, back=0, inset=deep, cell=.006, step=.005, radius=.0008, depth=.002)
for a, b, m in HANDLES:
    t = np.linspace(0, 1, 22)
    n = B.S.frame(*B.F.back(m[None]))[2][0]
    up = nrm(np.cross(n, b - a) if np.cross(n, b - a)[1] > 0 else -np.cross(n, b - a))
    P = lerp(a, b, t[:, None])
    fat = np.sqrt(np.clip(1 - np.abs(2 * t - 1) ** 6, 0, 1))
    P = P + n * (.002 + .013 * fat[:, None])
    sec = np.stack([oval(max(.0180 * k, .002), max(.0085 * k, .002), 20, 2.6) for k in np.maximum(fat, .25)])
    H.put("body", "paint", tube(P, sec, up=n))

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
lampB = loop(B, "rr", "lampR", .008)
grille = sg.Polygon(laid(B, "front", A([(720, 134), (480, 124), (400, 114), (335, 112), (270, 172), (300, 196), (330, 206), (500, 224), (720, 240)]) * 1460 / 1500 + [260, 860]))
g_ = A(grille.exterior.coords)[:-1]
g_[[0, -1], 0] = -.01  # on over the middle
grille = sg.Polygon(g_).buffer(0).intersection(full(B))
_f = lambda pts: laid(B, "front", A(pts) * 1460 / 1500 + [260, 860])
_up = _f([(-20, 128), (20, 170), (60, 195), (150, 235), (300, 261), (344, 256), (384, 241), (560, 254), (712, 266)])
_lo = _f([(-20, 172), (30, 211), (80, 236), (200, 274), (330, 296), (400, 303), (712, 312)])
_up, _lo = joined(_up, [(-.01, _up[-1, 1])]), joined(_lo, [(-.01, _lo[-1, 1])])
skidF = sg.Polygon(np.vstack([curve(_up, 30), curve(_lo, 30)[::-1]])).buffer(0)
skidR = sg.Polygon(joined(tr(B, "rear", "skidup", 9, None)[::-1], [(floorR[0])], floorR[1:])).buffer(0)
trayR = sg.Polygon(laid(B, "rear", A([(740, 58), (1190, 62), (1190, 80), (1150, 130), (1105, 185), (1060, 232), (1000, 240), (740, 237)]) * 1560 / 1500 + [100, 820])).buffer(0)
sillgap = clean(joined(laid(B, "side", [(505, 998.5), (840, 997)], True), laid(B, "side", [(1041, 989 + 7), (1383, 989)], True)), .01)
under = sg.Polygon(joined(sillgap, [(sillgap[-1, 0], -.05), (sillgap[0, 0], -.05)])).buffer(0)
doorlow = cutters["doorB"]
CROP = lambda pts: A(pts, float) * 860 / 1500 + [980, 520]
padF = sg.Polygon(laid(B, "fr", CROP([(152, 632), (300, 640), (450, 664), (580, 664), (664, 596), (706, 660), (752, 788), (800, 852), (740, 930), (560, 948), (300, 940), (172, 916)]))).buffer(0)
sdP = wheels.inside_by(panels.rnd(padF, .01))
tray = panels.rnd(trayR.union(sg.box(trayR.bounds[2] - .004, trayR.bounds[1], UB + .4, trayR.bounds[3])), .02).intersection(full(B))
step_ = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def relief(q):
    """How far the dark cladding stands in from the sheet: a ribbed field below each headlamp."""
    rib = np.abs(((q[:, 1] + .005 * np.sin(q[:, 0] * 80)) / .027) % 1 - .5) * 2
    p = step_(sdP(q) / .006)
    return -.005 + p * (.006 + .0045 * rib)


for f in trim:
    f = f.difference(so.unary_union([lampF.buffer(.002), lampB.buffer(.002), grille]))
    band_ = f.intersection(sg.box(sillgap[0, 0] + .001, -1, sillgap[-1, 0] - .001, VB)).difference(under.buffer(.0005))
    doorclad = sg.box(spot((.82, .4, -.79))[0], -1, spot((.82, .4, .74))[0], VB).intersection(band_)
    rest = f.difference(doorclad.buffer(.0005))
    for g in polys(rest):
        if g.bounds[0] < .3:
            panel(B, "trim", g, gap=.002, inset=relief, cell=.0065)
        elif g.bounds[2] > UB - .3:  # the tail: the number plate's place is sunk by a centimetre
            for h in polys(g.difference(tray)):
                panel(B, "trim", h, gap=.002, inset=-.005, radius=.005, cell=.012)
            for h in polys(g.intersection(tray)):
                panel(B, "trim", h, gap=0, inset=.005, cell=.012)
        else:
            panel(B, "trim", g, gap=.002, inset=-.004)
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
skirtR = panels.rnd(panels.big(skidR.intersection(affinity.translate(skidR, 0, .010)).buffer(-.012).buffer(.012)), .004)  # the arch round each fog lamp
for sk, out in ((skidF, .022), (skirtR, .012)):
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
panel(B, "reflector", fog, gap=0, back=0, inset=-.017, radius=.002, depth=.006)
c_ = panels.cut(B.S, B.F, clear_, gap=0, inset=-.017, radius=.002, depth=.006)
H.put("body", "reverse", c_, mirror=False)
H.put("body", "reflector", (c_[0] * [-1, 1, 1], c_[1] * [-1, 1, 1], c_[2][:, ::-1]), mirror=False)
for s in ("s3", "s4"):
    p = spot(X[s])
    panel(B, "black", sg.Point(*p).buffer(.0115, 24), gap=0, back=0, inset=-.006, radius=.002, depth=.004, cell=.006, step=.003)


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
# the model's name on the tailgate, as plain bars
z5 = lambda x, y: B.at([spot((x, y, 1.87))], -.004)[0]
stroke = {"V": [[(0, 1), (.42, 0), (1, 1)]], "F": [[(.95, 1), (.22, 1), (0, 0)], [(.14, .52), (.8, .52)]], "5": [[(1, 1), (.25, 1), (.12, .55), (.85, .55), (.8, 0), (0, 0)]],
          "H": [[(.15, 1), (0, 0)], [(1, 1), (.85, 0)], [(.07, .5), (.93, .5)]], "E": [[(1, 1), (.15, 1), (0, 0), (.85, 0)], [(.07, .5), (.85, .5)]], "R": [[(0, 0), (.15, 1), (1, 1), (.93, .5), (.07, .5)], [(.5, .5), (.85, 0)]], "I": [[(.5, 1), (.38, 0)]],
          "O": [[(.15, 1), (1, 1), (.85, 0), (0, 0), (.15, 1)]], "G": [[(1, 1), (.15, 1), (0, 0), (.85, 0), (.92, .5), (.5, .5)]], "N": [[(0, 0), (.15, 1), (.85, 0), (1, 1)]]}
name, start, pitch, wide_, tall = ("HERIO GREEN", .290, .0245, .0175, .020) if HERIO else ("VF5", .370, .0425, .034, .027)
for k, ch in enumerate(name):
    for line_ in stroke.get(ch, []):
        P = np.vstack([z5(start + pitch * k + wide_ * x, .770 + tall * y) for x, y in line_])
        H.put("name", "chrome", tube(panels.even(P, .004, False), oval(.0042 if not HERIO else .0027, .0022, 8, 4), up=(0, 0, 1)), mirror=False)

# ---------------------------------------------------------------- top: bonnet, glass, roof
hoodcut = on("hood", .03, HD)
front_ = tr(HD, "front", "drlupR", way=1)
front_ = curve(joined(front_[:1] + nrm(front_[0] - front_[2]) * .0, front_, [(-.01, front_[-1, 1])]), 60)
F_ = panels.faces([*[A(full(HD).exterior.coords)], hoodcut, np.vstack([front_[:1] + nrm(front_[0] - front_[4]) * .03, front_])])
panel(HD, "paint", panels.face(F_, spot((.2, 1.0, -1.6), HD)), **PAINT)
pane = lambda S, finish, poly, inset=0.0: H.put("body", finish, panels.bare(S.S, S.F, poly, inset=inset, cell=.05, step=.03))  # glass alone: its rim is in a frame
pane(WS, "windscreen", full(WS))
pane(RS, "rearscreen", full(RS))
sp = on("spoil", 0, RF)
sp = sp if sp[0, 0] < sp[-1, 0] else sp[::-1]
sp = np.vstack([[(-.01, sp[0, 1] - .012)], sp, sp[-1:] + nrm(sp[-1] - sp[-6]) * .04])
for g in panels.faces([A(full(RF).exterior.coords), sp]):  # the roof, and the spoiler that opens with the tailgate
    panel(RF, "paint", g, gap=.0035, radius=.002, depth=.006, back=.012)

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
H.put("body", "pillar", face(skin([rt, near], 2), (9, 1.2, .3)))

us = np.linspace(spot((.70, 1.19, .94))[0], spot(right("gs"))[0], 120)
rail = B.at(np.c_[us, np.full(120, VB)], .003)
to_ = np.vstack([re_[re_[:, 2] < 1.312], RS.at(np.c_[np.full(100, RS.F.pu[-1]), np.linspace(RS.F.pv[-1], 0, 100)], .004)])
near = to_[((rail[:, None] - to_[None]) ** 2).sum(2).argmin(1)]
H.put("body", "pillar", face(skin([rail, near], 3), (9, 2, 1.2)))

# side windows in their dark frames
gF = panels.rnd(sg.Polygon(tr(SG, "side", "glassFL")).buffer(0), .006)
gR = panels.rnd(sg.Polygon(tr(SG, "side", "glassRL")).buffer(0), .012)
seam = tr(SG, "side", "doorBL", 0, 2)
seam = np.vstack([seam[:1] + nrm(seam[0] - seam[1]) * .05, seam, seam[-1:] + nrm(seam[1] - seam[0]) * .05])
for g in panels.faces([A(full(SG).exterior.coords), seam]):
    g = g.difference(gF.union(gR).buffer(.0005))
    if HERIO:  # the taxi firm covers the post between the doors with its own colour
        panel(SG, "paint", g.intersection(sg.box(gF.bounds[2] - .03, -1, gR.bounds[0] + .03, 9)).difference(gF.union(gR).buffer(.010)), gap=.003, inset=-.001, back=0, depth=.004, part="post")
    panel(SG, "pillar", g, gap=.004, inset=0)
for g in (gF, gR):
    pane(SG, "tint", g, .006)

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
    outer = float(np.mean([X["w" + n_ + "R"][0], -X["w" + n_ + "L"][0]])) + .022  # the lip, a little outside the measured cap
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


def block(lo, hi, r=.04, finish="within"):
    lo, hi = A(lo, float), A(hi, float)
    p = sg.box(lo[0], lo[1], hi[0], hi[1]).buffer(-r).buffer(r)
    H.put("body", finish, plate(p, lambda q, k: np.c_[q, hi[2] + np.reshape(k, -1)], hi[2] - lo[2], r * .6, 3), mirror=False)


block((-.70, .24, -.90), (.70, .93, 1.55))
block((-.66, .80, -1.0), (.66, 1.0, -.62), finish="within")  # dash
for x in (-.36, .36):
    block((x - .23, .7, .28), (x + .23, 1.10, .40), .06)
    block((x - .12, 1.08, .30), (x + .12, 1.27, .40), .05)
    block((x - .12, 1.08, 1.12), (x + .12, 1.24, 1.20), .05)
block((-.62, .7, 1.10), (.62, 1.08, 1.24), .06)
steer = A([-.36, .97, -.42])
H.put("body", "within", tube(np.array([steer + .18 * A([np.cos(a), np.sin(a) * .9, np.sin(a) * .42]) for a in np.linspace(0, 2 * np.pi, 33)[:-1]]), oval(.014, .014, 8), up=(0, .4, 1), closed=True), mirror=False)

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
    H.put("body", "paint", (v, nn, f[(c[:, 1] > y) & ~back_]))
    H.put("body", "black", (v, nn, f[(c[:, 1] <= y) | back_]))
    w = nrm(A([-.27, -.05, 1.0]))
    x = nrm(np.cross([0, 1.0, 0], w))
    yy = np.cross(w, x)
    m = A([.880, 1.094, -.6115])
    H.put("body", "mirror", plate(sg.box(-.046, -.030, .058, .030).buffer(.016), lambda p, h: m + p[:, :1] * x + p[:, 1:2] * yy + np.reshape(h, (-1, 1)) * w, .004, .001, 1))
    H.put("body", "black", tube([(.835, 1.050, -.680), (.805, 1.012, -.695), (.770, .995, -.710)], np.stack([oval(.040, .030, 20, 3), oval(.043, .028, 20, 3), oval(.046, .034, 20, 3)]), up=(0, 0, 1)))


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
top = RF.at(np.c_[np.linspace(0, RF.F.pu[-1], 60), np.full(60, RF.F.pv[-1])], 0)
LOWER = A([(0, 1.449, 1.492), (.2, 1.447, 1.478), (.36, 1.438, 1.446), (.46, 1.420, 1.414), (.545, 1.385, 1.375), (.612, 1.352, 1.305)])
edge2 = sheets.PchipInterpolator(LOWER[:, 0], LOWER)(np.linspace(0, .612, 60))
mid_ = (top + edge2) / 2 + nrm(np.c_[top[:, 0] * .4, top[:, 0] * 0, np.ones(60)]) * .005
glass_ = np.array([RS.at([spot((x_, 1.402 - .05 * (x_ / .6) ** 4, 1.44), RS)], .0)[0] for x_ in np.minimum(edge2[:, 0], .598)])
# What looks like its lower edge from behind is the black print on the glass.
q = clean(laid(RS, "rear", T["rear"]["spolo"][4:]), .004)
q[0, 0] = 0
top_v = RS.F.pv[-1]
panel(RS, "black", sg.Polygon(np.vstack([q, [(RS.F.pu[-1], q[-1, 1]), (RS.F.pu[-1], top_v), (0, top_v)]])).buffer(0), gap=0, back=0, inset=-.0012, radius=.0004, depth=.0006, cell=.03)
H.put("body", "paint", face(skin([top, mid_, edge2], [4, 4]), (0, 1.45, 9)))
v, n, f = face(skin([edge2, lerp(edge2, glass_, .5) + [0, .012, 0], glass_], [5, 5]), (0, -9, 3))
far_ = v[f].mean(1)[:, 0] > .30
H.put("body", "black", (v, n, f[~far_]))
H.put("body", "paint", (v, n, f[far_]))
xs = np.linspace(-.232, .232, 32)
at_ = lambda x_, d, o: np.array([(q, np.interp(abs(q), edge2[:, 0], edge2[:, 1]) - d, np.interp(abs(q), edge2[:, 0], edge2[:, 2]) + o) for q in x_])
house = skin([at_(xs, -.004, .004), at_(xs, .004, .006), at_(xs, .050, -.014), at_(xs, .056, -.050)], [3, 5, 4])
H.put("body", "black", face(house, (0, 1.40, 9)), mirror=False)
xs = np.linspace(-.185, .185, 32)
H.put("body", "brake", face(skin([at_(xs, .012, .0095), at_(xs, .034, .0010)], 3), (0, 1.40, 9)), mirror=False)
wip = list(RS.at(laid(RS, "rear", A([(712, 316), (800, 322), (930, 330), (1056, 352)]) * 1170 / 1500 + [330, 90]), -.022))
H.put("body", "black", tube(panels.even(A(wip), .02, False), np.stack([oval(.022 * k + .006, .012 * k + .004, 12, 3) for k in np.linspace(1, 0, len(panels.even(A(wip), .02, False)))]), up=(0, 1, 0)), mirror=False)

if HERIO:  # a taxi's sign on the roof, plain, in nodes of its own as the name and the door post are, so that this version can also be hung on the VF 5's body: a place that needs words on it hangs its own
    prof = sg.Polygon([(-.185, 0), (-.165, .055), (-.120, .075), (-.105, .118), (.105, .118), (.120, .075), (.165, .055), (.185, 0)]).buffer(-.008).buffer(.008)
    y0 = RF.at([spot((0, 1.545, .12), RF)])[0][1] + .004
    H.put("sign", "sign", plate(prof, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .075 - np.reshape(k, -1)], .11, .010, 3), mirror=False)
    H.put("sign", "sign", face(plate(prof, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .185 + np.reshape(k, -1)], .11, .010, 3), (0, 1.6, 9)), mirror=False)
    bar_ = sg.box(-.075, .078, .075, .108).buffer(.003)
    H.put("sign", "signband", plate(bar_, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .072 - np.reshape(k, -1)], .003, .001, 1), plate(bar_, lambda q, k: np.c_[q[:, 0], y0 + q[:, 1], .188 + np.reshape(k, -1)], .003, .001, 1), mirror=False)

CAR = "vinfast_herio" if HERIO else "vinfast_vf5"
write_json(WORK / f"{CAR}.json", dict(pivots=PIV))
pickle.dump(dict(H), open(WORK / f"{CAR}.pkl", "wb"))
pt = {k: sum(len(m[2]) for m in L_) for k, L_ in H.items()}
print("triangles", sum(pt.values()), sorted(pt.items(), key=lambda q: -q[1])[:8])
a = np.vstack([m[0][np.unique(m[2])] for L_ in H.values() for m in L_])
print("box", a.min(0).round(3), a.max(0).round(3))
