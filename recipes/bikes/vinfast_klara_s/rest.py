"""Everything else that hangs on the frame: seat, rail, lamps, badges, footrests, motor wheel, its brake and covers, springs, flap, stands, liners."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from shapely import affinity

from body import BAND, BAND_FRONT, BOX, FLANK, FLAT_FLANK, INNER, LENS, LID_ON, LID_SKIN, POCKET, SHIELD, TOP_ED, TRIM, TURN, base, full, line, rail, seen_loop, PIX, arch, floor_y
from head import RR, ring_, rim_profile
from vehicles import panels, wheels
from vehicles.shapes import even, face, fill, grid, join, lerp, nrm, oval, stitches
from vehicles.twowheel import Skin, bar, bolt, grooves, lathe, limb, loft, melt, plate, reflector, skinned, spring, tube, tyre, word

H = Heap()
CELL = float(os.environ.get("CELL", 0.0042))
curve_of = lambda *p: (lambda q: PchipInterpolator(q[:, 0], q[:, 1:]))(A(sorted(p), float))
ZY = lambda *p: PIX(*p)                    # places in the side drawing are written (z, y)

# ================================================================ seat
# Its outline from the side is drawn. Its widths: at the bottom that of the body it sits on, higher up from the picture from behind and above.
TOPL = curve_of((-.0555, .6180), (-.0540, .6340), (-.0500, .6520), (-.0400, .6760), (-.0200, .7070), (0, .7300), (.0200, .7475), (.0400, .7555), (.0600, .7575), (.10, .7565), (.20, .7510), (.28, .7460), (.33, .7470), (.36, .7490), (.39, .7540), (.415, .7630), (.435, .7740), (.450, .7820), (.470, .7845), (.56, .7850), (.64, .7870), (.685, .7905), (.698, .7890), (.706, .7800), (.7125, .7600))
LOWL = curve_of((-.0555, .6150), (-.0530, .5950), (-.0490, .5800), (-.0440, .5715), (-.02, .5710), (.03, .5710), (.050, .5740), (.065, .5860), (.080, .6060), (.10, .6190), (.15, .6480), (.20, .6700), (.25, .6810), (.30, .6838), (.40, .6800), (.47, .6750), (.52, .6735), (.60, .6680), (.66, .6660), (.690, .6680), (.700, .7000), (.7080, .7300), (.7125, .7595))
W_LOW = curve_of((-.0555, .012), (-.053, .034), (-.048, .052), (-.030, .072), (0, .098), (.04, .125), (.08, .1430), (.12, .1380), (.20, .1380), (.30, .1405), (.40, .1460), (.50, .1500), (.60, .1410), (.65, .1330), (.69, .1170), (.704, .098), (.7125, .066))
W_MID = curve_of((-.0555, .012), (-.053, .032), (-.048, .046), (-.030, .050), (0, .064), (.04, .083), (.08, .1060), (.12, .1330), (.20, .1530), (.30, .1595), (.40, .1590), (.50, .1510), (.60, .1375), (.65, .1290), (.69, .1160), (.704, .098), (.7125, .066))
W_TOP = curve_of((-.0555, .010), (-.053, .024), (-.048, .031), (-.030, .038), (0, .043), (.04, .051), (.08, .0700), (.12, .0960), (.20, .1330), (.30, .1410), (.40, .1400), (.50, .1330), (.60, .1200), (.65, .1120), (.69, .1000), (.704, .082), (.7125, .050))
zs = np.r_[np.linspace(-.0555, -.045, 9)[:-1], np.linspace(-.045, .05, 18)[:-1], np.linspace(.05, .36, 30)[:-1], np.linspace(.36, .47, 18)[:-1], np.linspace(.47, .68, 20)[:-1], np.linspace(.68, .7125, 12)]
# Shares of the way round a section, the same for all, so that no wave runs along the seat.
SHARE = A([0, .20, .30, .325, .43, .53, .61, .67, .74, .83, .915, 1.0])
rows = []
for z in zs:
    hi, lo, wl, wm, wt = (float(f(z)[0]) for f in (TOPL, LOWL, W_LOW, W_MID, W_TOP))
    h = max(hi - lo, .001)
    r = min(.006, h * .1)
    # Under the rim, up the side, over a shoulder, and a top that is a little hollow for the rider and a little round for the passenger.
    crown = np.interp(z, [-.05, .05, .25, .45, .60, .70], [.0, .003, -.001, .003, .004, .002]) * min(1, h / .1)
    p = [(0, lo + .004), (wl * .75, lo + .003), (wl - r, lo), (wl, lo + r), (lerp(wl, wm, .55), lo + h * .28), (wm, lo + h * .55), (lerp(wm, wt, .30), lo + h * .77), (wt + (wm - wt) * .28, lo + h * .885), (wt, hi - h * .035 - crown), (wt * .72, hi - crown * .55), (wt * .36, hi - crown * .15), (0, hi)]
    p = A(p)
    q = PchipInterpolator(SHARE, p)(np.linspace(0, 1, 64))
    rows.append(np.c_[q, np.full(len(q), z)])
SEAT = np.stack(rows)
H.put("body", "seat", face(grid(SEAT), (3, 1.5, .3)), mirror=True)
H.put("body", "black", plate(sg.Polygon(np.vstack([np.c_[W_LOW(zs)[:, 0] * .94, zs][(zs > .01) & (zs < .66)], np.c_[-W_LOW(zs)[:, 0] * .94, zs][(zs > .01) & (zs < .66)][::-1]])).simplify(.001), lambda q, h: np.c_[q[:, 0], LOWL(np.clip(q[:, 1], -.05, .70))[:, 0] + np.reshape(h, -1) + .003, q[:, 1]], .022, .001, 1, .03))
# Seams: a joint between two rows of light thread. Each is a line over the seat, given by where it lies along the bike at each height.
from scipy.spatial import cKDTree
fine = SEAT
row_n = grid(SEAT)[1].reshape(SEAT.shape)
row_n = row_n * np.where((row_n * (SEAT - [0, .66, .3])).sum(-1).mean() > 0, 1, -1)
from scipy.interpolate import RegularGridInterpolator
seat_at = RegularGridInterpolator((zs, np.linspace(0, 1, SEAT.shape[1])), SEAT)
seat_n = RegularGridInterpolator((zs, np.linspace(0, 1, SEAT.shape[1])), row_n)


def seam_line(z_of, lo=.12, hi=1.0, n=90):
    """A line over the right half of the seat; z_of(t) where t goes from the side's foot to the middle."""
    t = np.linspace(lo, hi, n)
    q = np.c_[z_of(t), t]
    return seat_at(q), nrm(seat_n(q))


# The joint in front crosses the nose, the middle one goes up from the body and over the seat where it steps up, the rear one runs round the passenger's place.
SEAMS = [(PchipInterpolator([.12, .30, .50, .65, .80, 1], [-.030, -.022, .000, .034, .056, .062]), .16, 1.0), (PchipInterpolator([.12, .30, .50, .65, .80, 1], [.365, .392, .428, .452, .458, .458]), .16, 1.0)]
for f, lo, hi in SEAMS:
    P, N = seam_line(f, lo, hi)
    s_ = nrm(np.cross(N, np.gradient(P, axis=0)))
    H.put("body", "groove", face(grid(np.stack([P + s_ * k + N * .0005 for k in (-.0010, .0010)], 1)), (3, 1.5, .3)), mirror=True)
    for k in (-.0048, .0048): H.put("body", "thread", stitches(P + s_ * k, N, .0072, .0050, .00060, .0006), mirror=True)
t = np.linspace(0, 1, 110)
u = PchipInterpolator([0, .12, .35, .55, .70, .84, 1], [.16, .32, .58, .70, .760, .84, 1.0])(t)
z = PchipInterpolator([0, .12, .35, .55, .70, .84, 1], [.385, .425, .535, .625, .673, .691, .695])(t)
q = np.c_[z, u]
P, N = seat_at(q), nrm(seat_n(q))
s_ = nrm(np.cross(N, np.gradient(P, axis=0)))
H.put("body", "groove", face(grid(np.stack([P + s_ * k + N * .0005 for k in (-.0010, .0010)], 1)), (3, 1.5, .3)), mirror=True)
for k in (-.0048, .0048): H.put("body", "thread", stitches(P + s_ * k, N, .0072, .0050, .00060, .0006), mirror=True)

# ================================================================ grab rail: a flat band of four edges that the drawing and the view from above give
UP_O = rail((0, .1590, .6640, .4950), (.10, .1650, .6850, .5260), (.25, .1700, .7100, .5730), (.42, .1650, .7430, .6500), (.58, .1530, .7590, .7050), (.70, .1370, .7675, .7450), (.80, .1120, .7735, .7730), (.90, .0690, .7780, .7930), (1, 0, .7800, .8000))
LO_O = rail((0, .1655, .6530, .5780), (.10, .1680, .6690, .6010), (.25, .1700, .6885, .6300), (.42, .1650, .7120, .6680), (.58, .1545, .7290, .7150), (.70, .1400, .7400, .7580), (.80, .1160, .7490, .7930), (.90, .0720, .7560, .8210), (1, 0, .7610, .8310))
k_ = np.linspace(0, 1, len(UP_O))
turned = np.interp(k_, [0, .55, .85, 1], [0, .15, .85, 1])          # at the sides the band is 14 mm thick inwards, across the back forwards
UP_I, LO_I = (np.c_[np.maximum(E[:, 0] - lerp(.0135, .002, turned), 0), E[:, 1] - lerp(.001, .0035, turned), E[:, 2] - lerp(0, .0150, turned)] for E in (UP_O, LO_O))


def round_ring(a, b, c, d, r=.0035):
    """A section through four edges, its corners rounded."""
    out = []
    for p, q_, s in ((d, a, b), (a, b, c), (b, c, d), (c, d, a)):
        e, f = nrm(p - q_), nrm(s - q_)
        for w in (0, .35, .65, 1): out.append(q_ + e * r * (1 - w) ** 1.5 + f * r * w**1.5)
    return np.stack(out, 1)


G = round_ring(UP_O, LO_O, LO_I, UP_I)[:: 3]
G = np.vstack([G, round_ring(UP_O, LO_O, LO_I, UP_I)[-1:]])
c = G.mean(1, keepdims=True)
g_ = np.cross(np.gradient(G, axis=0), np.roll(G, -1, 1) - np.roll(G, 1, 1))
m = grid(G, closed=True)
H.put("body", "silver", (m[0], nrm((g_ * np.sign((g_ * (G - c)).sum(-1, keepdims=True))).reshape(-1, 3)), m[2]), mirror=True)
H.put("body", "black", plate(sg.Polygon(ZY((.47, .660), (.60, .646), (.60, .662), (.55, .690), (.50, .672))), lambda q, h: np.c_[.146 + np.reshape(h, -1), q[:, 1], q[:, 0]], .012, .001, 1), mirror=True)

# ================================================================ lamps in the shield: a bright blade over a clear lens
blade = TRIM.buffer(-.0010).buffer(.0004)
H.put("body", "satin", SHIELD.raised(blade, .0110, .0075, .0016, .006, 3), mirror=True)
H.put("body", "gloss", SHIELD.cut(TURN.buffer(.003), gap=0, inset=.0085, radius=.0005, depth=.001, cell=.02, step=.01), mirror=True)
lens_ = LENS.buffer(-.0012).difference(TRIM.buffer(.0004))
lens_ = panels.big(lens_)
# Eight bowls under a clear lens.
glass, bowls = SHIELD.lamp(lens_, .0012, .0070, (.013, .030), bowl=.9, h=.005)
H.put("body", "lens", glass, mirror=True)
H.put("body", "turn-fr", bowls, mirror=True)

# ================================================================ the tail lamp of 2022: a raised hood. Its outline from the side is drawn, its lens is seen in one photograph from the left
b0 = TOP_ED[TOP_ED[:, 2] > .560]
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(b0, axis=0), axis=1))]
b0 = even(b0, 241, False)
kk = np.linspace(0, 1, 241)
# Seen from above each line of the hood is its foot drawn inwards, square to it.
plan = np.vstack([b0, (b0 * [-1, 1, 1])[::-1][1:]])[:, [0, 2]]
plan = gaussian_filter1d(plan, 9, axis=0, mode="nearest")
way_ = np.gradient(plan, axis=0)
nn = np.c_[way_[:, 1], -way_[:, 0]] / np.linalg.norm(way_, axis=1)[:, None]
nn = gaussian_filter1d(nn * np.sign((nn * (plan - [0, .6])).sum(1).mean()), 9, axis=0, mode="nearest")[:241]
nn[-1, 0] = 0
back = np.clip(nn[:, 1], 0, 1) ** 2


def drawn_in(d, y):
    q = b0[:, [0, 2]] - nn * np.reshape(d, (-1, 1))
    q[-1, 0] = 0
    return np.c_[q[:, 0], y(q[:, 1]) if callable(y) else y, q[:, 1]]


WALL = drawn_in(.0015, b0[:, 1] + .0145)
crest_y = lambda z: np.interp(z, [.58, .6246, .855], [.6745, .6670, .6080])
CREST = drawn_in(lerp(.0055, .0075, back), lambda z: np.maximum(crest_y(z), WALL[:, 1] + .004))
hood_y = PchipInterpolator([.54, .60, .672, .75, .822, .845], [.6745, .6735, .6715, .6560, .6405, .6330])
SHOULDER = drawn_in(lerp(.026, .036, back), lambda z: hood_y(np.clip(z, .54, .845)) - .0045)
PROFILE = PchipInterpolator([0, 1, 2, 3], np.stack([b0 + [0, -.001, 0], WALL, CREST, SHOULDER]), axis=0)
u_corner = float(np.interp(.075, b0[::-1, 0], kk[::-1]))


def hood(finish, u0, u1, v0, v1):
    """A strip of the hood: its lines from v0 to v1 (0 foot, 1 top of the wall, 2 crest, 3 shoulder), from share u0 to u1 of the way to the middle behind."""
    i = np.unique(np.r_[np.searchsorted(kk, u0), np.arange(np.searchsorted(kk, u0), np.searchsorted(kk, u1) + 1, 3), np.searchsorted(kk, u1)]).clip(0, 240)
    H.put("body", finish, face(grid(PROFILE(np.linspace(v0, v1, max(3, int((v1 - v0) * 7) + 1)))[:, i]), (2, 1.2, 3)), mirror=True)




LONG = float(np.linalg.norm(np.diff(b0, axis=0), axis=1).sum())
WIDE_ = float(np.linalg.norm(np.diff(PROFILE(np.linspace(1, 2.75, 20)), axis=0), axis=2).sum(0).mean())
on_hood = lambda q: A([[np.interp(a, kk * LONG, c) for c in PROFILE(1 + 1.75 * b / WIDE_).T] for a, b in q])


def under_hood(q, h):
    """(metres along the hood's foot, across it from the top of its wall), `h` over the glass."""
    e = 1e-3
    lo, hi = A([0, 0]), A([LONG, WIDE_])
    a = on_hood(np.clip(q + [e, 0], lo, hi)) - on_hood(np.clip(q - [e, 0], lo, hi))
    b = on_hood(np.clip(q + [0, e], lo, hi)) - on_hood(np.clip(q - [0, e], lo, hi))
    n = nrm(np.cross(a, b))
    return on_hood(q) + n * np.sign((n * [1, 1, .6]).sum(1))[:, None] * np.reshape(h, (-1, 1))


def bowls(finish, u0, u1, v0, v1, pitch, **k):
    H.put("body", finish, reflector(sg.box(u0 * LONG, (v0 - 1) / 1.75 * WIDE_, u1 * LONG, (v1 - 1) / 1.75 * WIDE_), under_hood, .0060, pitch, (1, 0), **k), mirror=True)


# A clear skin over red mirrors: a narrow one all round, and behind the wide one that brakes, with the turn lamps at its corners.
hood("cover", 0, 1, 0, 1)
hood("lens", 0, 1, 1, 2)
hood("lens", u_corner - .20, 1, 2, 2.75)
bowls("tail", 0, 1, 1, 2, (.014, .02), bowl=.6, h=.006)
bowls("turn-rr", u_corner - .20, u_corner - .015, 2, 2.75, (.013, .013), bowl=.8, h=.005)
bowls("brake", u_corner, 1, 2, 2.75, (.012, .013), bowl=.8, h=.005)
hood("cover", 0, u_corner - .20, 2, 3)
hood("cover", u_corner - .20, 1, 2.75, 3)
hood("cover", u_corner - .015, u_corner, 1.99, 2.76)
lid_ = sg.Polygon(np.vstack([SHOULDER[:, [0, 2]], (SHOULDER[:, [0, 2]] * [-1, 1])[::-1][1:]])).buffer(0)
v2, t2 = fill(lid_, .012)
edge_l = sg.LineString(SHOULDER[:, [0, 2]])
rise_l = lambda q: hood_y(np.clip(q[:, 1], .54, .845)) - .0045 + .0045 * (1 - np.exp(-shapely.distance(lid_.exterior, shapely.points(q)) / .012))
P = np.c_[v2[:, 0], rise_l(v2), v2[:, 1]]
from vehicles.shapes import smoothn
N = smoothn(P, t2)
H.put("body", "cover", (P, N * np.sign(N[:, 1:2]), t2))
# The dark hollow on top is drawn on the manual's cover, 40 mm long; its width is a guess.
on_top = lambda q, h: np.c_[q[:, 0], hood_y(q[:, 1]) + np.reshape(h, -1) + .0008, q[:, 1]]
H.put("body", "gloss", plate(affinity.scale(sg.Point(0, .730).buffer(.020, 14), 1.25, .85), on_top, .004, .0006, 1, .01))
H.put("body", "metal", plate(sg.Point(0, .730).buffer(.0085, 12), lambda q, h: on_top(q, h) + [0, .0012, 0], .003, .0006, 1))

# ================================================================ dark plate with the V in the shield, badges, writing
V_PX = PIX((1640, 2058), (1680, 2150), (1755, 2330), (1800, 2415), (1825, 2425), (1900, 2425))
half = SHIELD.seen("d_front", V_PX)
top_u = SHIELD.F.pu[-1]
half = np.vstack([[top_u - .0035, 0], [top_u - .0035, half[0, 1]], half[1:-1], [half[-1, 0], 0]])
plate_ = SHIELD.over(sg.Polygon(half).buffer(0)).buffer(-.004).buffer(.004)
H.put("body", "gloss", SHIELD.slab(plate_, .0060, .0030, .0016, .007, 2))
rim_ = panels.big(plate_.buffer(.0016).difference(plate_.buffer(-.0004)))
H.put("body", "black", SHIELD.slab(plate_.buffer(.0014), .0040, .0026, .0010, .01, 1))


def vee(high, wide, thick):
    """VinFast's V: two blades that meet at the foot, wider there than at the tips. The foot is at (0, 0)."""
    r = sg.Polygon([(0, 0), (wide / 2, high), (wide / 2 - thick * .55, high), (0, thick * 1.55)])
    return [r, affinity.scale(r, -1, 1, origin=(0, 0))]


c_u = plate_.bounds[0] + .034
for i, (p, l) in enumerate([(q, 1) for q in vee(.056, .072, .0150)]):
    H.put("body", "chrome", SHIELD.slab(affinity.translate(affinity.affine_transform(p, [0, 1, 1, 0, 0, 0]), c_u, 0).buffer(-.0004), .0045, -.0020, .0012, .006, 2))
# On the tail: the V over the name. Their places come from the two views from behind.
tail_u = FLANK.F.pu[-1]
behind = lambda *px: A([tail_u, 0]) - FLANK.seen("black_rear", PIX(*px)) * [1, -1]
foot_, tip_, base_ = behind((1033, 3097))[0], behind((1109, 2937))[0], behind((1040, 3178), (1040, 3140))


def on_tail(poly, finish, thick, r):
    """A shape drawn (across, up) on the tail: across from its middle, up in flat metres of the flank's sheet, over both halves."""
    def place(q, h):
        s = np.where(q[:, 0] < 0, -1.0, 1.0)[:, None] * [1, 0, 0] + [0, 1, 1]
        uv = FLANK.F.back(np.c_[tail_u - np.abs(q[:, 0]), q[:, 1]])
        return FLAT_FLANK.eval(*uv) * s + FLAT_FLANK.frame(*uv)[2] * s * (np.reshape(h, (-1, 1)) + thick)
    H.put("body", finish, plate(poly, place, thick + .0012, r, 2, .006))


for p in vee(tip_[1] - foot_[1], abs(tip_[0]) * 2, .0190): on_tail(affinity.translate(p, 0, foot_[1]).buffer(-.0004), "chrome", .0036, .0012)
high = base_[1, 1] - base_[0, 1]
name_ = word("VINFAST", 1.0, .85, .19)
wide_ = abs(behind((1204, 3130))[0, 0]) * 2 / (name_[-1].bounds[2] - name_[0].bounds[0])
for p in name_: on_tail(affinity.translate(affinity.scale(p, wide_, high, origin=(0, 0)), 0, base_[:, 1].mean()), "chrome", .0018, .0004)
# Seams of the tail's middle panel.
for x in (.0805,):
    q = line([.0880, .5815, .8555], [.0850, .5490, .8950], [.0820, .5255, .9120], [.0806, .5015, .9240], [.0767, .4790, .9225], n=50)
    uu, vv, _ = FLAT_FLANK.foot(q)
    P, N = FLAT_FLANK.eval(uu, vv), FLAT_FLANK.frame(uu, vv)[2]
    s_ = nrm(np.cross(N, np.gradient(P, axis=0)))
    H.put("body", "groove", face(grid(np.stack([P + s_ * k + N * .0012 for k in (-.0008, .0008)], 1)), (.3, .6, 3)), mirror=True)

# Writing on the side lid, from the picture on the manual's cover.
lid = lambda *px: LID_SKIN.seen("cover", PIX(*px), True)
S_A = PIX((1673, 957), (1690, 946), (1720, 939), (1780, 934), (1860, 932), (1948, 932), (1982, 951.5), (2060, 954.5), (2150, 961), (2230, 969), (2303, 983), (2230, 974), (2150, 966), (2060, 960), (1977, 957.5), (1940, 940), (1860, 940), (1780, 942), (1720, 947))
S_B = PIX((1957, 933), (2060, 936), (2150, 942), (2230, 949), (2280, 958), (2316, 976), (2270, 967), (2200, 959), (2100, 952), (1991, 948))
for s in (S_A, S_B): H.put("body", "stripe", LID_SKIN.raised(panels.big(sg.Polygon(lid(*s)).buffer(0)), .0006, 0, .0001, .012, 1), mirror=True)
LET = {"K": ([[(0, 0), (.0, 1)], [(.78, 1), (.02, .42)], [(.22, .56), (.86, 0)]], .86), "L": ([[(0, 1), (0, 0), (.74, 0)]], .74), "A": ([[(0, 0), (.46, 1), (.56, 1), (1.02, 0)], [(.52, .28), (.90, .28)]], 1.02), "R": ([[(0, 0), (0, 1), (.70, 1), (.84, .84), (.84, .60), (.70, .44), (.04, .44)], [(.42, .44), (.88, 0)]], .88)}
at_ = lambda a, b: lid((2126 + 134 * a + 9 * b, 1134 - 45 * a - 19 * b))[0]
f0 = at_(0, 0)
ex, ey = at_(1, 0) - f0, at_(0, 1) - f0


def lettered(poly, finish, thick=.0022, r=.0004):
    """Put on the left lid as it reads there, and turned round in its own place on the right one, so that it reads forwards too."""
    v, n, f = LID_SKIN.raised(poly, thick, 0, r, .012, 1)
    H.put("body", finish, (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
    way_ = nrm(ex)
    R_ = np.eye(2) - 2 * np.outer(way_, way_)
    c_ = f0 + ex * .62
    q = affinity.affine_transform(poly, [R_[0, 0], R_[0, 1], R_[1, 0], R_[1, 1], *(c_ - R_ @ c_)])
    H.put("body", finish, LID_SKIN.raised(q, thick, 0, r, .012, 1))


x0 = 0.0
total = sum(LET[c][1] for c in "KLARA") + .30 * 4
for c in "KLARA":
    strokes, w = LET[c]
    g_ = shapely.unary_union([sg.LineString([f0 + ex * ((x0 + a) / total) + ey * b for a, b in s]).buffer(.0013, cap_style="flat", join_style="mitre") for s in strokes])
    lettered(panels.big(g_), "alloy")
    x0 += w + .30
S_C = [(2306, 1055), (2278, 1064), (2272, 1069), (2272, 1074), (2279, 1077), (2293, 1077), (2297, 1081), (2293, 1088), (2287, 1092), (2248, 1105)]
sline = sg.LineString(lid(*S_C))
under = sg.LineString(lid((2119, 1149), (2240, 1104.5)))
for g_, wide in ((sline, .0029), (under, .0019)):
    lettered(g_.buffer(wide + .0009, cap_style="flat", join_style="mitre", mitre_limit=2), "stripe", .0006, .0001)
    lettered(g_.buffer(wide, cap_style="flat", join_style="mitre", mitre_limit=2), "green", .0012, .0002)
# The green S on the shield is on the scooter's left only.
sh = lambda *px: SHIELD.seen("display", PIX(*px), True)
S_ = sg.LineString(sh((503, 524), (478, 530), (473.5, 533.5), (473.5, 537.5), (478, 539.5), (489, 540.5), (491.5, 544), (489, 549), (484, 552.5), (456, 562.5)))
tail1 = sg.Polygon(sh((499, 541), (514, 537.5), (576, 524.5), (514, 541), (503, 544), (497, 552), (489, 557), (447, 577), (486, 553.5), (493, 549)))
for g_, f in ((S_.buffer(.0042, cap_style="flat", join_style="mitre", mitre_limit=2), "stripe"), (S_.buffer(.0031, cap_style="flat", join_style="mitre", mitre_limit=2), "green"), (panels.big(tail1.buffer(0)), "green")):
    v, n, t_ = SHIELD.raised(panels.big(g_), .0006 if f == "stripe" else .0010, 0, .0001, .012, 1)
    H.put("body", f, (v * [-1, 1, 1], n * [-1, 1, 1], t_[:, ::-1]))

# ================================================================ inside of the shield: key, hook, box lid, screws, all from the rider's drawing
rider = lambda poly, left=False: (lambda P: INNER.F.to(*INNER.S.foot(P)[:2]))(np.c_[np.abs(poly[:, 0]), poly[:, 1], np.interp(poly[:, 1], [.60, .70, .80, .90], [-.38, -.35, -.31, -.27])])


def on_inner(poly, view="d_rider"):
    """An outline (x, y) as the rider sees it, on the inside of the shield. Its right half, or the left one mirrored."""
    c = CAMS["d_rider"]
    P = np.c_[np.abs(poly[:, 0]), poly[:, 1], np.zeros(len(poly))]
    return INNER.seen("d_rider", c.project(P)[0])


def put_inner(poly, finish, thick, sink=0.0, r=.0015, sides=(1,), h=.01):
    g_ = panels.big(sg.Polygon(on_inner(poly)).buffer(0))
    v, n, f = INNER.raised(g_, thick, sink, r, h, 2)
    for s in sides: H.put("body", finish, (v * [s, 1, 1], n * [s, 1, 1], f if s > 0 else f[:, ::-1]))
    return g_


KEY = PIX((.0650, .8380), (.0690, .8420), (.0985, .8475), (.1040, .8455), (.1155, .8205), (.1155, .8120), (.1100, .8050), (.0940, .7945), (.0885, .7945), (.0665, .8020), (.0635, .8080))
put_inner(even(np.vstack([affinity.scale(sg.Polygon(KEY), 1.10, 1.10).exterior.coords]), 60, False), "black", .0060, .002)
put_inner(even(np.vstack([KEY, KEY[:1]]), 60, False), "alloy", .0095, .002, .0020)
for x, y, r_, up, f in ((.0905, .8215, .0068, .0102, "gloss"), (.1040, .8230, .0066, .0110, "alloy"), (.0760, .8185, .0034, .0100, "gloss")):
    put_inner(A(sg.Point(x, y).buffer(r_, 10).exterior.coords)[:-1], f, up, .006, .0008)
hook_ = lambda q, h: np.c_[q[:, 0], q[:, 1], np.interp(q[:, 1], [.70, .858], [HOOK_Z(.70), HOOK_Z(.858)]) + np.reshape(h, -1)]
HOOK_Z = lambda y: float(INNER.S.eval(np.array([np.interp(y, INNER.S.eval(np.linspace(0, 1, 200), np.zeros(200))[:, 1], np.linspace(0, 1, 200))]), np.zeros(1))[0, 2])
ring2 = sg.box(-.030, -.030, .030, .030).buffer(.0055, quad_segs=5)
hook_at = lambda up: (lambda q, h: np.c_[q[:, 0], q[:, 1] + .807, np.interp(q[:, 1] + .807, [.76, .858], [HOOK_Z(.76), HOOK_Z(.858)]) + up + np.reshape(h, -1)])
H.put("body", "black", plate(ring2.difference(ring2.buffer(-.0045)), hook_at(.0100), .020, .0020, 2, .01), plate(ring2.buffer(-.004), hook_at(.0030), .010, .0004, 1, .02))
H.put("body", "gloss", plate(sg.box(-.016, -.018, .016, .011).buffer(.002), hook_at(.0075), .008, .0012, 1), plate(sg.box(.018, -.018, .0245, .013).buffer(.0015), hook_at(.0130), .012, .0012, 1))
H.put("body", "metal", bolt([0, .807 - .003, HOOK_Z(.804) + .0075], [0, .30, .95], .0062, .0030, 14))
LIDX = PIX((-.1800, .7000), (-.1700, .7500), (-.1600, .8000), (-.1565, .8230), (-.1500, .8350), (-.1380, .8400), (-.1100, .8405), (-.0850, .8360), (-.0680, .8270), (-.0590, .8150), (-.0565, .8020), (-.0560, .7000), (-.0570, .6500), (-.0610, .6380), (-.0720, .6325), (-.1650, .6310), (-.1800, .6370), (-.1860, .6500))
g_ = sg.Polygon(on_inner(LIDX)).buffer(-.004).buffer(.004)
v, n, f = INNER.raised(panels.big(panels.big(g_).buffer(.0012).difference(g_.buffer(-.0010))), .0006, .0002, .0001, .01, 1)
H.put("body", "groove", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
v, n, f = INNER.raised(g_.buffer(-.0016), .0050, .0022, .0018, .012, 2)
H.put("body", "mat", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
HEXL = PIX((-.1340, .8110), (-.1230, .8280), (-.0990, .8255), (-.0870, .8060), (-.0980, .7895), (-.1240, .7920))
put_inner(even(np.vstack([HEXL, HEXL[:1]]), 48, False), "black", .0062, .001, .0015, (-1,))
put_inner(even(np.vstack([(HEXL - HEXL.mean(0)) * [.86, .42] + HEXL.mean(0) + [0, .003]] * 1), 6, False), "mat", .0085, .001, .0015, (-1,))
for x, y in ((.1725, .8500),): put_inner(A(affinity.scale(sg.Point(x, y).buffer(.0068, 10), .95, 1.15).exterior.coords)[:-1], "gloss", .0010, .0002, .0002, (1, -1))
for name, r_ in (("mat_screw1", .0060), ("mat_screw2", .0055)):
    u, v, _ = INNER.S.foot(MARK[name][None])
    H.put("body", "gloss", INNER.raised(sg.Point(INNER.F.to(u, v)[0]).buffer(r_, 10), .0010, .0002, .0002, .01, 1), mirror=True)
u, v, _ = SHIELD.S.foot(MARK["screw_low"][None])
P, N = SHIELD.S.eval(u, v)[0], SHIELD.S.frame(u, v)[2][0]
H.put("body", "metal", bolt(P, N, .0058, .0020, 14), mirror=True)
# The round bolt in the lower body, in a ring.
u, v, _ = BAND.S.foot(A([[.21, .1720, .1955]]))
P, N = BAND.S.eval(u, v)[0], BAND.S.frame(u, v)[2][0]
H.put("body", "groove", lathe(P - N * .001, P + N, [(0, .0135), (.0016, .0135), (.0018, .0105), (.0012, .0001)], 24), mirror=True)
H.put("body", "metal", bolt(P + N * .0008, N, .0080, .0030, 14), mirror=True)

# ================================================================ footrests, folded into their pockets
H.put("body", "black", base.cut(POCKET.buffer(.003), gap=0, inset=.020, radius=.001, depth=.002, cell=.02, step=.01), mirror=True)
peg = seen_loop(base, "display", (1233.3, 887), (1290, 877), (1325, 870), (1339, 867.8), (1351, 873), (1349, 881.5), (1331, 886.7), (1290, 897), (1247, 907.8), (1236, 905), left=True, r=.0015)
H.put("body", "alloy", base.raised(peg, .020, .0145, .0035, .008, 3), mirror=True)

# ================================================================ rear wheel with the motor in it
AX = A([0, RR, .6605])
at_hub = lambda m, flip=False: (m[0] * [-1 if flip else 1, 1, 1] + AX, m[1] * [-1 if flip else 1, 1, 1], m[2][:, ::-1] if flip else m[2])
for flip in (False, True):
    H.put("wheel-r", "rim", at_hub(ring_([(.1500, .012), (.1490, .0360), (.1455, .0400), (.1400, .0410), (.1290, .0415), (.1270, .0460), (.0900, .0545), (.0500, .0590), (.0490, .0001)], 72, False), flip))
    for k in range(5):
        a0 = 2 * np.pi * k / 5 + np.radians(88 + 36)
        turn_ = lambda q: np.c_[q[:, 0] * np.sin(a0) + q[:, 1] * np.cos(a0), q[:, 0] * np.cos(a0) - q[:, 1] * np.sin(a0)]          # (out, across) to (up, back)
        lift_ = lambda q, h: np.interp(q[:, 0], [.045, .125, .15], [.0600, .0475, .0440]) + np.reshape(h, -1)
        # Two bright edges and a double rib between each pair of windows.
        for s in (-1, 1):
            H.put("wheel-r", "rim", at_hub(plate(sg.LineString([(.052, s * .0185), (.128, s * .0265)]).buffer(.0036, 3), lambda q, h: np.c_[lift_(q, h) + .003, turn_(q)], .010, .0012, 1, .02), flip))
            H.put("wheel-r", "alloy", at_hub(plate(sg.LineString([(.056, s * .0075), (.139, s * .0085)]).buffer(.0013, 2), lambda q, h: np.c_[lift_(q, h) + .0026, turn_(q)], .008, .0004, 1, .02), flip))
        for j in range(3):
            b_ = a0 + 2 * np.pi / 15 * (j - 1)
            H.put("wheel-r", "metal", at_hub(bolt([.0405, np.sin(b_) * .1430, np.cos(b_) * .1430], [1, 0, 0], .0040, .0030), flip))
H.put("wheel-r", "rim", at_hub(ring_(rim_profile(.1655, .1480, .0420), 88)))
H.put("wheel-r", "rubber", at_hub(tyre(120, 70, 12, .084, OD=2 * RR, around=108, round_=.36)))
CUTS = [[(.06, .00), (.20, .50), (.46, 1.05), (.88, 1.45)], [(-.06, .50), (-.20, 1.0), (-.46, 1.55), (-.88, 1.95)], [(.62, .55), (.96, .85)], [(-.62, 1.05), (-.96, 1.35)]]
H.put("wheel-r", "groove", at_hub(grooves(120, 70, 12, CUTS, 22, OD=2 * RR, round_=.36, wide=.0050, turn=1)))
# Brake disc and caliper, on the right.
disc_x = .0780
disc_ = sg.Point(0, 0).buffer(.0950, 64).difference(sg.Point(0, 0).buffer(.0560, 40))
H.put("wheel-r", "disc", plate(disc_.simplify(.0002), lambda q, h: AX + np.c_[disc_x + np.reshape(h, -1), q[:, 0], q[:, 1]], .0036, .0005, 1), plate(disc_.simplify(.0002), lambda q, h: AX + np.c_[disc_x - .0036 - np.reshape(h, -1), q[:, 0], q[:, 1]], .0001, 0, 1))
H.put("wheel-r", "rim", lathe(AX + [.045, 0, 0], AX + [.0745, 0, 0], [(0, .060), (.0285, .060), (.0295, .030)], 40))
for k in range(24):
    a_ = 2 * np.pi * k / 24
    H.put("wheel-r", "groove", face(plate(sg.Point(np.cos(a_) * (.0875, .0760)[k % 2], np.sin(a_) * (.0875, .0760)[k % 2]).buffer(.0036, 3), lambda q, h: AX + np.c_[np.full(len(q), disc_x + .0003), q[:, 0], q[:, 1]], .00001, 0, 1), (9, .2, .7)))
cal = melt([limb([[.0850, .3080, .6900], [.0850, .2930, .7130]], [(.0200, .0180), (.0200, .0190)], 2.6, up=(1, 0, 0)), limb([[.0850, .2850, .7230], [.0850, .2700, .7420]], [(.0195, .0185), (.0190, .0170)], 2.6, up=(1, 0, 0))], .004)
H.put("arm", "metal", skinned(cal, [.055, .245, .655], [.115, .335, .775], .0042, half=False), lathe([.103, .2945, .7130], [.1075, .2945, .7130], [(0, .0125), (.003, .0125), (.0035, .010), (.002, .0001)], 18))
H.put("arm", "alloy", plate(sg.Polygon(ZY((.572, .270), (.590, .300), (.620, .318), (.650, .318), (.700, .328), (.720, .318), (.7350, .282), (.7450, .255), (.715, .235), (.660, .222), (.610, .240))).buffer(-.003).buffer(.003), lambda q, h: np.c_[.0980 + np.reshape(h, -1) + 0 * q[:, 0], q[:, 1], q[:, 0]], .008, .0012, 1, .03))
for z, y in ((.7320, .2490), (.7120, .3280), (.6170, .2950), (.6850, .3350)): H.put("arm", "metal", bolt([.0985, y, z], [1, 0, 0], .0075, .0055))
H.put("arm", "black", tube(line([.092, .302, .745], [.098, .303, .700], [.102, .3085, .640], [.104, .3050, .560], [.104, .2920, .500], [.098, .280, .455], n=26), .0065, 8))

# ================================================================ covers of the arm, which rides with the wheel. Drawn from the side; how far out they lie comes from two photographs
ARM = ZY((.7050, .2620), (.6980, .2680), (.6800, .2715), (.6200, .2750), (.5500, .2790), (.5000, .2800), (.4500, .2790), (.4000, .2720), (.3650, .2600), (.3400, .2480), (.3290, .2350), (.3260, .2200), (.3310, .2040), (.3440, .1890), (.3620, .1780), (.3850, .1710), (.4120, .1690), (.5000, .1760), (.6000, .1840), (.6860, .1905), (.6990, .1985), (.7060, .2120), (.7080, .2400))
arm_ = panels.rnd(sg.Polygon(ARM), .003)
arm_x = lambda z: np.interp(z, [.33, .36, .42, .55, .70], [.1900, .1965, .1985, .1990, .1960])


def arm_at(q, h):
    """Its face: a flat middle, and slants above and below that fall away inwards."""
    mid = np.interp(q[:, 0], [.33, .45, .70], [.2130, .2230, .2290])
    up, dn = np.interp(q[:, 0], [.33, .45, .70], [.012, .024, .016]), np.interp(q[:, 0], [.33, .45, .70], [.012, .020, .018])
    fall = np.maximum(q[:, 1] - mid - up, 0) * .62 + np.maximum(mid - dn - q[:, 1], 0) * .55
    return np.c_[arm_x(q[:, 0]) - fall + np.reshape(h, -1), q[:, 1], q[:, 0]]


H.put("arm", "silver", plate(arm_.simplify(.0003), arm_at, .085, .0045, 3, .010), mirror=True)
panel_ = panels.rnd(sg.Polygon(ZY((.7000, .2600), (.6300, .2640), (.5750, .2600), (.5550, .2460), (.5500, .2300), (.5620, .2060), (.5800, .1950), (.6300, .1935), (.6950, .1980), (.7020, .2150), (.7030, .2400))), .006)
H.put("arm", "groove", plate(panels.big(panel_.buffer(.0008).difference(panel_.buffer(-.0008))), lambda q, h: arm_at(q, h) + [.0005, 0, 0], .0010, .0001, 1, .02), mirror=True)
for z0, z1, y in ((.6120, .6900, .2495), (.6060, .6870, .2160)): H.put("arm", "groove", tube([arm_at(A([[z, y]]), 0)[0] + [.0002, 0, 0] for z in (z0, (z0 + z1) / 2, z1)], .0011, 5), mirror=True)
for a, b in (((.6120, .2495), (.6060, .2160)), ((.6430, .2495), (.6300, .2160)), ((.6640, .2495), (.6510, .2160))): H.put("arm", "groove", tube([arm_at(A([p]), 0)[0] + [.0002, 0, 0] for p in (a, b)], .0010, 5), mirror=True)
CAP = A([.1945, .2170, .3570])
H.put("arm", "black", lathe(CAP, CAP + [1, 0, 0], [(-.004, .0190), (.0030, .0190), (.0042, .0175), (.0036, .0120), (.0030, .0001)], 28), mirror=True)
H.put("arm", "metal", tube([[-.11, *AX[1:]], [.11, *AX[1:]]], .0085, 10), tube([[-.155, .217, .357], [.155, .217, .357]], .012, 12))
swing = limb([[.120, .2170, .357], [.120, .2200, .48], [.112, .2330, .60], [.106, .2358, .665]], [(.016, .022), (.013, .020), (.012, .020), (.012, .022)], 3)
H.put("arm", "black", skinned(swing, [.09, .18, .33], [.145, .27, .70], .0070, half=False), mirror=True)
# Springs, seen between the body and the arm.
a, b = A([.1300, .4050, .5550]), A([.1300, .2850, .6050])
d = nrm(b - a)
H.put("arm", "chrome", spring(a + d * .004, b - d * .020, 6.0, .0205, .0040, 11, 5), mirror=True)
H.put("arm", "black", lathe(a, b, [(-.004, .0001), (-.004, .022), (.006, .0235), (.008, .010)], 16), lathe(b - d * .024, b, [(0, .022), (.004, .022), (.006, .013), (.018, .012), (.020, .0001)], 16), tube([a, b], .0060, 8), mirror=True)
H.put("arm", "silver", plate(sg.Polygon(ZY((.5820, .2700), (.5930, .3060), (.6060, .3100), (.6170, .3040), (.6420, .2700))).buffer(.002), lambda q, h: np.c_[.1470 + np.reshape(h, -1) + 0 * q[:, 0], q[:, 1], q[:, 0]], .005, .001, 1), mirror=True)
H.put("arm", "metal", bolt([.1470, .2930, .6050], [1, 0, 0], .0085, .006), mirror=True)

# ================================================================ rear flap in two blades, reflector, number plate
FL_A, FL_B = A([.8640, .4600]), A([.9720, .2550])             # z, y of the outer blade's ends
slant_ = nrm(FL_B - FL_A)
along = float(np.linalg.norm(FL_B - FL_A))
out_ = A([-slant_[1], slant_[0]]) * (1 if -slant_[1] > 0 else -1)      # away from the wheel


def flap(q, h):
    """(across, down) on the outer blade."""
    p = FL_A + q[:, 1:2] * slant_ + (np.reshape(h, (-1, 1))) * out_
    return np.c_[q[:, 0], p[:, 1], p[:, 0]]


shape = sg.Polygon([(-.083, -.012), (.083, -.012), (.082, .060), (.070, .150), (.056, along - .018), (.040, along - .003), (-.040, along - .003), (-.056, along - .018), (-.070, .150), (-.082, .060)]).buffer(.003)
H.put("body", "black", plate(shape, flap, .0040, .0015, 2, .02))
# The inner blade: the mudguard proper, round the tyre.
a = np.radians(np.linspace(62, 4, 22))
rad = np.interp(np.degrees(a), [4, 13, 30, 62], [.303, .277, .251, .245])
arc_ = np.c_[0 * a, AX[1] + rad * np.sin(a), AX[2] + rad * np.cos(a)]
half = np.interp(np.degrees(a), [4, 15, 40, 62], [.040, .062, .078, .085])
n_ = nrm(arc_ - AX)
xs = np.linspace(-1, 1, 13)
S_G = np.stack([arc_ + np.c_[half * s, 0 * a, 0 * a] - n_ * (.030 * abs(s) ** 4) for s in xs], 1)
H.put("body", "black", face(grid(S_G), (0, .9, 3)))
v, n, f = face(grid(S_G - n_[:, None] * .003), (0, .9, 3))
H.put("body", "black", (v, -n, f[:, ::-1]))
REF = lambda up: (lambda q, h: np.c_[q[:, 0], .4305 + q[:, 1], .8940 + up + np.reshape(h, -1)])
H.put("body", "black", plate(sg.box(-.052, -.019, .052, .019).buffer(.002), REF(-.002), .022, .0015, 1))
H.put("body", "reflector", plate(sg.box(-.042, -.0145, .042, .0145).buffer(.0015), REF(.0012), .006, .0010, 2, .02))
for s in (-1, 1): H.put("body", "black", plate(sg.box(-.007, -.012, .007, .012).buffer(.002), lambda q, h: flap(np.c_[q[:, 0] + s * .062, q[:, 1] + .115], h), .010, .002, 1))
PL = .118                                                   # how far down the blade the plate's middle lies
back3 = A([0, out_[1], out_[0]])
MIDP = flap(A([[0, PL]]), .0080)[0]
H.put("body", "black", plate(sg.box(-.090, -.066, .090, .066).buffer(.004), lambda q, h: flap(np.c_[q[:, 0], q[:, 1] + PL], np.reshape(h, -1) + .0070), .0060, .001, 1, .05))

# ================================================================ stands
LEAN = float(np.arctan2(.0400, .2350))
P0 = A([-.1480, .1730, .0490])                               # pivot of the side stand: drawn from the left. How far out: beside the lower body
toe = A([-.2350, .0400, .0400])                              # its foot, drawn; so far out that both tyres stand when the bike leans 9.7 degrees
length = float(np.linalg.norm(toe - P0)) - .0118          # the foot is a plate, and its middle stands so much over the ground
rest_way, free_way = nrm(A([-.22, .03, 1.0])), nrm(toe - P0)
turn_axis, turn = nrm(np.cross(rest_way, free_way)), float(np.arccos(rest_way @ free_way))
S1 = P0 + rest_way * length
H.put("stand", "black", tube(line(P0 + rest_way * .008, lerp(P0, S1, .5) + [0, -.003, 0], S1, n=14), .0092, 10), bar(np.stack([S1 + [-.004, .010, -.028], S1 + [0, 0, .012]]), oval(.0045, .015, 10, 4), up=(0, 1, 0)),
      tube(line(lerp(P0, S1, .62), lerp(P0, S1, .74) + [-.030, .004, .006], lerp(P0, S1, .84) + [-.050, .010, .010], n=12), .0052, 7), lathe(P0 + [.013, 0, 0], P0 + [-.013, 0, 0], [(0, .0165), (.024, .0165), (.026, .013)], 16))
H.put("stand", "metal", bolt(P0 + [-.013, 0, 0], [-1, 0, 0], .0100, .005), spring(P0 + [-.014, .026, .0], P0 + rest_way * .085 + [-.012, .012, 0], 13, .0064, .0014, 8, 4))
# On the left the lower body is open over the stand: a dark bay with a bright bracket.
bay = panels.rnd(sg.Polygon(ZY((-.018, .1460), (.006, .1840), (.022, .1895), (.110, .1890), (.176, .1900), (.176, .1450))), .004)
flat_bay = panels.big(sg.Polygon(BAND.on(np.c_[np.full(80, .200), even(A(bay.exterior.coords), 80, False)[:, [1, 0]]])).buffer(0))
v, n, f = BAND.raised(flat_bay, .0012, 0, .0002, .02, 1)
H.put("body", "groove", (v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))
H.put("body", "silver", plate(sg.Polygon(ZY((.018, .1840), (.078, .1840), (.078, .1720), (.064, .1700), (.060, .1450), (.026, .1450), (.020, .1660))).buffer(.0015), lambda q, h: np.c_[-.2020 - np.reshape(h, -1) + (.18 - q[:, 1]) * .55, q[:, 1], q[:, 0]], .006, .001, 1))
# The main stand, folded up under the arm.
PM = A([.1050, .1500, .3450])
F1 = PM + nrm(A([.10, -.030, 1.0])) * .185
H.put("body", "black", tube(line(PM, lerp(PM, F1, .5), F1, n=8), .0115, 9), bar(A([F1 + [0, -.004, -.012], F1 + [.004, .012, .010]]), oval(.013, .004, 8, 4), up=(1, 0, 0)), mirror=True)
H.put("body", "black", tube([PM * [-1, 1, 1], PM], .0125, 10), tube([lerp(PM, F1, .45) * [-1, 1, 1], lerp(PM, F1, .45)], .0095, 8))
k_ = F1 * [-1, 1, 1]
H.put("body", "black", tube(line(lerp(PM, F1, .5) * [-1, 1, 1], [-.150, .143, .455], [-.182, .147, .500], [-.196, .150, .560], n=16), .0070, 8), lathe([-.196, .150, .552], [-.197, .150, .580], [(0, .0088), (.020, .0088), (.024, .006)], 10))
for s in (1,): H.put("body", "metal", spring([.128, .158, .395], [.122, .138, .505], 13, .0085, .0018, 7, 4))
H.put("body", "black", plate(sg.Polygon(ZY((.322, .158), (.366, .158), (.360, .118), (.330, .118))).buffer(.002), lambda q, h: np.c_[.1180 + np.reshape(h, -1) + 0 * q[:, 0], q[:, 1], q[:, 0]], .005, .001, 1), mirror=True)
# Tray of the battery under the floor.
tray = sg.box(-.118, -.150, .118, .213).buffer(.006)
H.put("body", "black", plate(tray, lambda q, h: np.c_[q[:, 0], .1355 - np.reshape(h, -1), q[:, 1]], .010, .003, 2, .05))

# ================================================================ what the eye meets through the openings
near = float(FLANK.F.pu[-1]) * .80
hole = full(FLANK).buffer(-.004).intersection(sg.box(-1, -1, near, 9)).difference(POCKET.buffer(.001))
dark = base.cut(panels.big(hole), gap=0, inset=.0160, radius=.0005, depth=.001, cell=.05, step=.03)
H.put("body", "black", (dark[0], -dark[1], dark[2][:, ::-1]), mirror=True)
H.put("body", "groove", base.cut(LID_ON.buffer(.010), gap=0, inset=.0140, radius=.0005, depth=.001, cell=.05, step=.02), mirror=True)
# The liner behind the front wheel, from the edge of the shield inwards.
E_ = even(np.vstack([BAND_FRONT[BAND_FRONT[:, 0] > .10][::-1], arch[::-1][arch[::-1][:, 0] > .09], [.045, .6172, -.6135]]), 50, False) + [-.0025, 0, .0025]
xs = np.linspace(-1, 1, 17)
deep = np.interp(E_[:, 1], [.15, .26, .40, .52, .60, .62], [.02, .035, .060, .085, .110, .080])
G = np.stack([np.c_[E_[:, 0] * s, E_[:, 1] + (1 - s * s) * np.interp(E_[:, 1], [.5, .62], [0, .012]), E_[:, 2] + deep * (1 - np.abs(s) ** 4)] for s in xs], 1)
H.put("body", "black", face(grid(G), (0, .35, -2)))
G = G[0]
low = even(np.vstack([BAND_FRONT[BAND_FRONT[:, 0] <= .102], (BAND_FRONT[BAND_FRONT[:, 0] <= .102] * [-1, 1, 1])[::-1]]), 17, False)
H.put("body", "black", face(grid(np.stack([G[::-1], low])), (0, .1, -2)))
H.put("body", "black", plate(sg.Polygon(ZY((.10, .16), (.33, .16), (.36, .27), (.42, .36), (.40, .56), (.10, .55))), lambda q, h: np.c_[.110 + np.reshape(h, -1) + 0 * q[:, 0], q[:, 1], q[:, 0]], .22, .002, 1))
# Over the wheel, and behind the seat's nose.
H.put("body", "black", plate(sg.Polygon(ZY((.40, .40), (.50, .455), (.62, .500), (.76, .515), (.86, .500), (.90, .490), (.90, .505), (.76, .530), (.60, .520), (.40, .43))), lambda q, h: np.c_[.095 + np.reshape(h, -1) + 0 * q[:, 0], q[:, 1], q[:, 0]], .19, .002, 1))

if __name__ == "__main__":
    pickle.dump(dict(H), open(WORK / "rest.pkl", "wb"))
    json.dump(dict(stand=dict(pivot=P0.tolist(), axis=turn_axis.tolist(), angle=turn, foot=toe.tolist(), lean=LEAN), plate=dict(center=(MIDP + back3 * .001).tolist(), tilt=-float(np.arctan2(back3[1], back3[2]))), arm=[0, .2170, .3570], wheel=AX.tolist()), open(WORK / "rest.json", "w"), indent=1)
    print(open(WORK / "rest.json").read().replace("\n", " "))
    print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
    for name in ("head", "body"):
        for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): H.setdefault(k, []).extend(v)
    for v in asked("d_right", "cover", "display", "red_right", "autocar", "black_rear", "grey_rear"): sketch(H, v, WORK / f"r_{v}.jpg", crop=CROP.get(v))
