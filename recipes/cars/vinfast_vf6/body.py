"""The whole outside: panels cut from the skins along the measured lines, lamps, glass, trim and wheels. Writes WORK/body.pkl."""
from kit import *
import pickle

import shapely
import shapely.geometry as sg
import shapely.ops as so
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter
from shapely import affinity
from vehicles import panels, shapes, wheels
from vehicles.crease import Creased
from vehicles.shapes import face, join

import traces
from skins import ZE, S1, band, crisp, to_wall
from tops import CORNER, GAP as GATE_GAP, SPINE, ditch, edge, hood, rim, roof, side, tail

H = Heap()
L = LINES
soft = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def sights(view, piece, p):
    """Sight lines, mirrored to the car's right side where the photograph shows the left."""
    if not isinstance(piece, tuple):
        from measure.marks import V as PIECES
        piece = PIECES[view][piece][0]
    q = VIEWS[view]; p = A(p, float) * (piece[2] - piece[0]) / 1560 + piece[:2] + q["border"]; c = CAMS[view]; d = c.sight(p); o = c.place.copy()
    if view in ("fl4", "fl", "g577", "g575", "red", "han"): d = d * [-1, 1, 1]; o = o * [-1, 1, 1]
    return o, d


class Skin:
    """A sheet with its flat map, and traces laid on it."""

    def __init__(s, sheet): s.S, s.F = sheet, panels.Flat(sheet)

    @property
    def size(s): return s.F.pu[-1], s.F.pv[-1]

    def lay(s, view, piece, p):
        for i, q in enumerate(p):
            if isinstance(q, list): return np.vstack([s.lay(view, piece, p[:i]), s.lay("right", traces.RR, q), s.lay(view, piece, p[i + 1:])])
        return s.laid(view, piece, p)

    def laid(s, view, piece, p): return s.reach(A([panels.lay(o, [d], s.S, s.F)[0] for o, d in [(lambda q: (q[0], q[1][i]))(sights(view, piece, p)) for i in range(len(p))]]))

    def reach(s, q):
        """Clicks at the middle of the car go a little over it, so that both halves meet."""
        for x, c in s.F.sym:
            d = c > 0
            if x == 0: k = np.abs(q[:, 0] - c) < .014; q[k, 0] = c + (.02 if d else -.02)
        return q

    def loop(s, view, t, r=0.0, sharp=30): return panels.rnd(panels.big(sg.Polygon(panels.curve(s.lay(view, *t), sharp, closed=True)).buffer(0)), r)

    def line(s, view, t, sharp=30): return panels.curve(s.lay(view, *t), sharp)

    def on(s, P, ext=0.0): return panels.on(s.S, s.F, P, ext=ext)

    def at(s, q, out=0.0):
        u, v = s.F.back(np.atleast_2d(q)); return s.S.eval(u, v) + s.S.frame(u, v)[2] * np.reshape(out, (-1, 1))

    def poly(s, q): return sg.Polygon(q).buffer(0)

    def full(s): return sg.box(s.F.pu[0], s.F.pv[0], *s.size)


class Pressed(Creased):
    """A sheet with shapes pressed into it: rise(flat places) says how far each place stands out, on a grid of 3 mm."""

    def __init__(s, sheet, rise, step=.003, blur=2.2):
        s.base, s.flat0, s.step = sheet, panels.Flat(sheet), step; f = s.flat0; n, m = int(f.pu[-1] / step) + 2, int(f.pv[-1] / step) + 2
        g = np.stack(np.meshgrid(np.arange(n) * step, np.arange(m) * step, indexing="ij"), -1).reshape(-1, 2); s.field = spline_filter(gaussian_filter(rise(g).reshape(n, m), blur, mode="nearest"), order=3); s.grid()

    def rise(s, p): return map_coordinates(s.field, (np.asarray(p) / s.step).T, order=3, mode="nearest", prefilter=False)


def panel(k, part, finish, poly, dark="black", mirror=True, **o):
    """A panel of skin k on the heap, with the walls of its shut lines dark."""
    w = []
    for p in getattr(poly, "geoms", [poly]):
        if p.geom_type == "Polygon" and p.area > 4e-5: H.put(part, finish, panels.cut(k.S, k.F, p, walls=w, **o), mirror=mirror)
    for m in w: H.put(part, dark, m, mirror=mirror)


def flush(k, part, finish, poly, out=0.0, mirror=True, cell=.016, depth=.003, radius=.001, **o): panel(k, part, finish, poly, dark=finish, mirror=mirror, gap=0, inset=-out, cell=cell, depth=depth, radius=radius, **o)


# ------------------------------------------------------------------------------------------------ the wall
_c = WORK / "band.pkl"
if os.environ.get("KEEP") and _c.exists(): base = pickle.load(open(_c, "rb"))      # for quick tries at what is cut from it
else: base, _ = band(); del base.g, base.F; pickle.dump(base, open(_c, "wb"))
B0 = Skin(base)
F = {n: B0.loop("front", t) if n not in ("bar_low", "v_ch", "clad_top", "clad_end") else B0.line("front", t) for n, t in traces.NOSE.items()}
R = {n: B0.loop("rear", t) if n not in ("ledge", "gate_low") else B0.line("rear", t) for n, t in traces.TAIL.items()}
U, V = B0.size
far = lambda p: shapely.points(p)
wide = sg.box(-1, -1, U + 1, V + 1)
above = lambda q: sg.Polygon([*q, (q[-1][0], V + 1), (q[0][0], V + 1)]).buffer(0)
below = lambda q: sg.Polygon([*q, (q[-1][0], -1), (q[0][0], -1)]).buffer(0)
if F["bar_low"][0, 0] > F["bar_low"][-1, 0]: F["bar_low"] = F["bar_low"][::-1]
BAR = sg.Polygon([(F["bar_low"][0, 0] + .004, V + .01), *F["bar_low"], (U + .1, F["bar_low"][-1, 1]), (U + .1, V + .01)]).buffer(0)
CHAMFER = above(np.vstack([F["v_ch"], [(U + .1, F["v_ch"][-1, 1])]]) if F["v_ch"][0, 0] < F["v_ch"][-1, 0] else np.vstack([[(U + .1, F["v_ch"][0, 1])], F["v_ch"]])).difference(BAR)
yof = lambda p: B0.S.eval(*B0.F.back(p))


def rise(p):
    """What is pressed into nose and tail beyond the sections in skins.py. Depths were read from the parallax between front, side and three-quarter views."""
    out = np.zeros(len(p)); q = far(p); w_ = np.nonzero(p[:, 0] < U * .35)[0]; y_ = to_wall(yof(p[w_])); out[w_] += crisp(y_[:, 0], y_[:, 1])
    n = p[:, 0] > U * .55; t = p[:, 0] < U * .35
    # Headlamp recess: level with the wall at the wheel arch, 40 mm deep at the inner end of the glass, with a slanted wall towards the nose.
    k = n & shapely.contains(F["panel"], q); arc = sg.LineString(B0.line("front", (traces.F1, traces.NOSE["panel"][1][2:9]))); outer = sg.LineString(B0.line("front", (traces.F1, traces.NOSE["panel"][1][-4:])))
    lampbox = F["lamp"]; low_edge = sg.LineString(B0.line("front", (traces.F1, traces.NOSE["lamp"][1][6:11])))
    deep = .042 * soft(.0, .16, shapely.distance(q[k], outer)) + .006; out[k] -= deep * soft(0, .030, shapely.distance(q[k], arc)) * (1 - soft(.0, .030, shapely.distance(q[k], low_edge)) * (~shapely.contains(lampbox.buffer(.002), q[k]) & (p[k, 1] < F["lamp"].centroid.y)))
    # The bar lies a little inside the skin, the V deeper, and a chamfer leads down to it.
    k = n & shapely.contains(CHAMFER, q); a = shapely.distance(q[k], BAR); b = shapely.distance(q[k], sg.LineString(F["v_ch"])); w = soft(U - .24, U - .12, p[k, 0]); out[k] -= (.006 + .012 * w) * b / (a + b + 1e-6)
    k = n & shapely.contains(BAR, q); w = soft(U - .24, U - .12, p[k, 0]); d = shapely.distance(q[k], sg.LineString(F["bar_low"])); out[k] -= (.006 + .012 * w) * (1 - soft(.02, .16, d))
    # Tail: the black V stands level with the bar above it and over the hollow below.
    k = t & shapely.contains(R["bar"], q) & (p[:, 0] < .30); y = yof(p[k])[:, 1]
    if k.any():
        z = np.hypot(*yof(p[k])[:, [0, 2]].T); c = to_wall(yof(p[k]))[:, 2] + ZE; want = np.interp(y, [.95, .99, 1.07, 1.12], [2.034, 2.044, 2.031, 2.025]) - .20 * p[k, 0] ** 2; out[k] += (want - c) * soft(1.09, 1.06, y)
    k = t & shapely.contains(R["lamp"], q); out[k] -= .004
    k = t & shapely.contains(R["facet"], q); out[k] -= .016 * soft(0, .06, shapely.distance(q[k], R["facet"].exterior))
    k = t & shapely.contains(R["pocket"], q); out[k] -= .004
    k = t & shapely.contains(R["pod"], q); out[k] += .022 * soft(0, .012, shapely.distance(q[k], R["pod"].exterior))
    k = t & shapely.contains(R["slot"], q); out[k] -= .008 * soft(0, .010, shapely.distance(q[k], R["slot"].exterior))
    k = shapely.contains(HANDS, q); out[k] -= .022 * soft(0, .034, shapely.distance(q[k], HANDS.boundary))
    return out


HANDS = so.unary_union([B0.loop("right", traces.SIDE[n]) for n in ("bowl_f", "bowl_r")])
B = Skin(Pressed(base, rise)); B.F = B0.F      # one flat map for both, or their outlines would not meet
RIM = rim(B.S)
print("wall", B.S.P.min(0).round(3), B.S.P.max(0).round(3), "flat", U, V)
G = {n: (B0.loop if n[0] in "h" else B0.line)("right", t) for n, t in traces.SIDE.items() if not n.startswith("bowl")}
FLAP = B0.loop("fl4", traces.FLAP[1:], r=.004)
OPEN = so.unary_union([sg.Polygon(G["open_f"]).buffer(0), sg.Polygon(G["open_r"]).buffer(0)])
on = lambda n, ext=.0: B0.on(L[n], ext)
closed = lambda q: sg.Polygon([*q, (q[-1][0], -.5), (q[0][0], -.5)]).buffer(0)
flares = {"f": closed(on("arch_f")), "r": closed(on("arch_r"))}
clad, sill = on("clad", .05), on("sill", .05)
SIDE_LOW = below(clad if clad[0, 0] < clad[-1, 0] else clad[::-1]).intersection(sg.box(flares["r"].centroid.x, -1, flares["f"].centroid.x, V))
SILL = below(sill if sill[0, 0] < sill[-1, 0] else sill[::-1]).intersection(SIDE_LOW)
# Below the paint at both ends: from the middle outwards to the wheel arch.
tl = on("tail_low"); gl = R["gate_low"]; gl = gl[np.argsort(gl[:, 0])]; tl = tl[np.argsort(tl[:, 0])]; j = tl[tl[:, 0] > gl[-1, 0] + .004]
REAR_LOW = below(np.vstack([[(-.1, gl[0, 1])], gl[gl[:, 0] > 0], j, [(j[-1, 0] + .05, j[-1, 1] + .004)]])).intersection(sg.box(-1, -1, flares["r"].centroid.x, V))
ct = F["clad_top"]; ct = ct[np.argsort(ct[:, 0])]; pb = panels.curve(B0.lay("front", traces.F1, traces.NOSE["panel"][1][8:15] + traces.NOSE["clad_end"][1][1:])); pb = pb[np.argsort(pb[:, 0])]
FRONT_LOW = below(np.vstack([pb[pb[:, 0] < ct[0, 0] - .004], ct[ct[:, 0] < U], [(U + .1, ct[-1, 1])]])).intersection(sg.box(flares["f"].centroid.x, -1, U + 1, V))
LOW = so.unary_union([SIDE_LOW, flares["f"], flares["r"], REAR_LOW, FRONT_LOW]).intersection(B0.full())
HIGH = B0.full().difference(LOW)
polys = lambda a: [g for g in getattr(a, "geoms", [a]) if g.geom_type == "Polygon" and g.area > 1e-5]
split = lambda area, lines: [f for f in panels.faces([*[r.coords for g in polys(area) for r in (g.exterior, *g.interiors)], *lines]) if area.buffer(1e-6).contains(f.representative_point()) and f.area > 1.5e-4]
GAP = dict(gap=.004)
handles = so.unary_union([G["handle_f"], G["handle_r"]])
# Paint: everything above the trim, less what is black or lit, cut at the shut lines.
door_c = np.vstack([on("door_c", .03)])
cuts = [on("door_a", .04), on("door_b", .04), door_c, on("gap_q", .03), on("gap_f", .03), on("gate", .04), R["ledge"][R["ledge"][:, 0] > -1]]
black = so.unary_union([BAR, R["bar"], R["lamp"], F["lamp"], R["pocket"]]).intersection(B0.full())
painted = HIGH.difference(black)
def one_side(k, left, finish, polys_, **o):
    """Panels of one side only: the charging flap is on the left, the covers of the towing eyes are on the right."""
    global H
    keep, H = H, Heap()
    for f in polys_: panel(k, "body", finish, f, mirror=False, **o)
    for (part, fin), ms in H.items():
        for v, n, t in ms: keep.put(part, fin, (v * [-1, 1, 1], n * [-1, 1, 1], t[:, ::-1]) if left else (v, n, t), mirror=False)
    H = keep


shared = [*cuts, F["blank"].exterior.coords, F["panel"].exterior.coords]
for left, extra in ((False, F["tow"]), (True, FLAP)):
    for f in split(painted, [*shared, extra.exterior.coords]): one_side(B, left, "paint", [f], cell=.006 if f.representative_point().x < 1.25 else .008 if f.representative_point().x > U - 1.5 else .018, **GAP)
# Trim: arches a little proud of the paint, door trim, sills, bumpers.
for k, f in flares.items():
    ring = f.difference(OPEN).difference(REAR_LOW if k == "r" else FRONT_LOW).difference(SIDE_LOW.buffer(-.0) if k == "f" else sg.Polygon()).intersection(B0.full())
    for g in split(ring, [G["door_c2"]] if k == "r" else []): panel(B, "body", "trim", g, inset=-.004, gap=.003, depth=.030, radius=.004)
mid = SIDE_LOW.difference(flares["r"]).difference(OPEN).intersection(B0.full())
for g in split(mid.difference(SILL), [on("door_a", .06), on("door_b", .06)]): panel(B, "body", "trim", g, inset=-.003, gap=.003, radius=.004)
panel(B, "body", "trim", SILL.intersection(mid), inset=.004, gap=.002)
MESH = F["grille"].intersection(B0.full())
panel(B, "body", "trim", FRONT_LOW.difference(flares["f"].intersection(OPEN)).difference(OPEN).difference(MESH).intersection(B0.full()), gap=.002, cell=.012, depth=.030, radius=.003)
rear_holes = so.unary_union([R["reflector"], R["insert"]]).intersection(B0.full())
for left in (False, True): one_side(B, left, "trim", split(REAR_LOW.difference(OPEN).difference(rear_holes).intersection(B0.full()), [G["bump_r"]] + ([] if left else [R["tow"].exterior.coords])), gap=.002, cell=.010, radius=.003)
panel(B, "body", "paint", R["insert"].difference(R["pod"]).difference(R["slot"]).intersection(B0.full()), gap=.002, cell=.010)
flush(B, "body", "trim", R["pod"], cell=.010); flush(B, "body", "black", R["slot"].intersection(B0.full()), cell=.010)
flush(B, "body", "black", R["pocket"].intersection(B0.full()))
# Behind every gap a black board; behind the grille its mesh and a dark depth.
for g in polys(B0.full().difference(OPEN.buffer(.012)).difference(MESH.buffer(.01)).difference(F["lamp"].buffer(.012))): flush(B0, "body", "black", g, out=-.050, cell=.05, step=.03)
flush(B0, "body", "black", MESH.buffer(.02).intersection(B0.full()), out=-.055, cell=.03)
flush(B0, "body", "trim", F["radar"].intersection(B0.full()), out=-.014, depth=.03, radius=.004)


def honeycomb(area, a=.0225, wire=.0028):
    """Lying hexagons as in the photographs: a cell 40 mm across the corners along, 26 mm high."""
    out = []; x0, y0, x1, y1 = area.bounds; W, T = .046, .0265
    for i in range(int((x1 - x0) / (W * .75)) + 3):
        for j in range(int((y1 - y0) / T) + 3):
            c = (x1 - i * W * .75, y0 + j * T + (i % 2) * T / 2); hexa = sg.Polygon([(c[0] + W / 2 * px, c[1] + T / 2 * py) for px, py in ((1, 0), (.42, 1), (-.42, 1), (-1, 0), (-.42, -1), (.42, -1))]); out.append(hexa.buffer(-wire / 2))
    return area.difference(so.unary_union(out))


net = honeycomb(MESH.difference(F["radar"]))
for g in polys(net): H.put("body", "net", panels.cut(B0.S, B0.F, g, gap=0, inset=.016, cell=.02, step=.008, radius=.0008, depth=.010))

# ------------------------------------------------------------------------------------------------ lamps and marks
flush(B, "body", "black", BAR.intersection(B0.full()), cell=.007, depth=.012, radius=.002)
flush(B, "body", "drl", F["led"], out=.0040, cell=.007, depth=.006)
flush(B, "body", "black", R["bar"].intersection(B0.full()), cell=.006, depth=.012, radius=.002)
for n in ("red1", "red2"): flush(B, "body", "tail", R[n], out=.0045, cell=.006, depth=.006)


for q in (F["badge"], R["badge"]): flush(B, "body", "chrome", q.intersection(B0.full()), out=.0100, cell=.005, radius=.002, depth=.010)      # VinFast's V as a plain shape
for q in (F["badge_low"], R["badge_low"]): flush(B, "body", "rim", q.intersection(B0.full()), out=.0080, cell=.005, depth=.010)
flush(B, "body", "tail", R["lamp_a"], out=.003, cell=.007); flush(B, "body", "tail", R["lamp_c"], out=.003, cell=.007)
flush(B, "body", "black", R["lamp"], out=-.006, cell=.012, depth=.004)
turn = R["lamp"].buffer(-.006).difference(so.unary_union([R["lamp_a"], R["lamp_c"]]).buffer(.0025)); flush(B, "body", "turn-rr", turn, out=.0005, cell=.01)
flush(B, "body", "smoke", R["lamp"].buffer(-.002), out=.005, cell=.012)
flush(B, "body", "brake", R["reflector"].intersection(B0.full()), out=-.004, cell=.01)
flush(B, "body", "black", F["lamp"], out=-.034, cell=.012)
flush(B, "body", "chrome", F["beam"].buffer(.003).difference(F["beam"].buffer(-.0045)), out=-.014, cell=.01, depth=.014)
flush(B, "body", "beam", F["beam"].buffer(-.016).buffer(.004), out=-.018, cell=.008)
flush(B, "body", "turn-fr", F["day1"].buffer(.0015), out=-.012, cell=.008); flush(B, "body", "drl", F["day2"].buffer(.0015), out=-.012, cell=.008)
lb = F["lamp"].bounds; shelf = [sg.LineString([(lb[0] - .1, y), (lb[2] + .1, y)]).buffer(.0035).intersection(F["lamp"].buffer(-.008)) for y in np.interp([.47, .10], [0, 1], [lb[1], lb[3]])]
for g in shelf: flush(B, "body", "reflector", g, out=-.020, cell=.01, depth=.012)
flush(B, "body", "lens", F["lamp"].buffer(-.002), out=.000, cell=.012)
def letters(k, box, out=.003):
    """VF6 in plain strokes, leaning as on the car. box: its lower left and upper right in flat metres, read right to left along the skin."""
    s = lambda *p, w=.17: sg.LineString(p).buffer(w / 2, cap_style="flat", join_style="mitre"); one = [s((.0, 1), (.38, .02), (.80, 1)), s((1.05, 0), (1.22, .86), (1.95, .92)), s((1.14, .48), (1.72, .48)), s((2.95, .92), (2.45, .90), (2.22, .25), (2.35, .08), (2.72, .08), (2.85, .48), (2.36, .48))]
    a, b = A(box, float); w = so.unary_union(one); w = affinity.affine_transform(w, [(b[0] - a[0]) / 2.95, 0, 0, (b[1] - a[1]) / 1.0, a[0], a[1]]); flush(k, "body", "chrome", w, out=out, cell=.01, mirror=False)


lt = B0.lay("rear", traces.RE, [(564, 1458), (736, 1417)]); letters(B, [(lt[0][0], lt[0][1]), (lt[1][0], lt[1][1])])

# ------------------------------------------------------------------------------------------------ handles, flap is a panel
for n in ("handle_f", "handle_r"):
    p = panels.rnd(G[n], .004); d = lambda q, p=p: -.006 - .012 * np.sqrt(np.clip(shapely.distance(far(q), p.exterior) / .013, 0, 1)); H.put("body", "paint", panels.cut(B0.S, B0.F, p, gap=0, inset=d, cell=.006, step=.005, radius=.001, depth=.010))

# ------------------------------------------------------------------------------------------------ bonnet, roof, glass
_h = Skin(hood(RIM)); ridge = _h.on(A([(.40, 1.080, -1.18), (.34, 1.050, -1.38), (.27, 1.000, -1.64), (.18, .915, -1.90), (.125, .850, -2.01), (.10, .80, -2.07)])); HD = Skin(Creased(_h.S, [dict(line=ridge, high=np.interp(np.linspace(0, 1, len(ridge)), np.linspace(0, 1, 6), [0, .005, .008, .008, .005, 0]), wide=(.17, .11), sharp=.035)])); HD.F = _h.F
panel(HD, "body", "paint", HD.full(), cell=.014, **GAP)
flush(HD, "body", "black", HD.full().buffer(-.01), out=-.03, cell=.06)
T = Skin(roof()); tu, tv = T.size
ws = T.on(L["ws_s"], .06); ws = ws[np.argsort(ws[:, 0])]; jo = T.on(ditch()[-7:], .0); jo = jo[np.argsort(jo[:, 0])]; hd = T.on(np.vstack([[(0, 1.488, -.415)], [(.30, 1.482, -.385)], L["ws_s"][:1]]), .02); hd = hd[np.argsort(hd[:, 1])]
screen = sg.Polygon([(-.2, -.1), (-.2, ws[0, 1]), *ws[ws[:, 0] < hd[-3, 0]], *hd[::-1], (hd[0, 0], -.1)]).buffer(0).intersection(T.full())
rest = T.full().difference(screen)
gg = T.on(GATE_GAP, .03); mid_ = T.on(A([(0, 1.529, 1.367), (.02, 1.529, 1.367)]))[:, 0].mean(); lip = T.on(A([GATE_GAP[1], (.585, 1.408, 1.54), (.543, 1.424, 1.636)]), .03)
roofs = split(rest, [np.vstack([hd[-1:], jo[jo[:, 0] < gg[8, 0]], gg[6:7]]), np.vstack([[(mid_, -.1), (mid_, gg[0, 1] * .5)], gg[6:]]), lip])
fins = lambda f: f.representative_point().x > np.interp(f.representative_point().y, *(gg[np.argsort(gg[:, 1])].T[::-1])) and f.representative_point().y > np.interp(f.representative_point().x, *lip[np.argsort(lip[:, 0])].T)
for f in roofs: panel(T, "body", "black" if fins(f) else "paint", f, gap=.003, cell=.02)
flush(T, "body", "windscreen", screen, out=-.003, cell=.03, depth=.006)
band_ = screen.difference(screen.buffer(-.045)).intersection(sg.box(-1, -1, 9, 9)); band_ = band_.difference(sg.box(-1, -.1, hd[0, 0] - .055, .04)); flush(T, "body", "black", band_, out=-.0045, cell=.03, depth=.002)
flush(T, "body", "black", rest.intersection(sg.box(-1, -1, tu * .93, tv * .86)), out=-.03, cell=.08)
W = Skin(side(RIM)); wu, wv = W.size      # u runs up, v along
X = {n: np.vstack([W.lay("right", *p) for p in (t if isinstance(t[0][0], tuple) else (t,))]) for n, t in traces.GLASS.items()}
vs = np.linspace(W.S.gv[0], W.S.gv[-1], 400); foot, head = W.S.eval(np.zeros(400), vs), W.S.eval(np.ones(400), vs); tall = np.maximum(np.linalg.norm(head - foot, axis=1), .004)
lo = W.F.to(np.clip(np.interp(foot[:, 2], *A(traces.CHROME_LOW).T) / tall, 0, .5), vs); hi = W.F.to(1 - np.clip(np.interp(head[:, 2], *A(traces.CHROME_TOP).T) / tall, 0, .5), vs)
inner = lambda: sg.Polygon([*lo, *hi[::-1]]).buffer(0)
clear = inner()
W0 = W.full()
strip = lambda a, b: sg.Polygon([*a, *b[::-1]]).buffer(0)
sa, sb, rb, fb = (X[n] for n in ("strip_a", "strip_b", "rear_b", "front_b"))
vline = lambda q: float(np.median(q[:, 1]))
edge_b = lambda q, side_: sg.Polygon([*(q if q[0][0] < q[-1][0] else q[::-1]), (9, 9 * side_ if side_ > 0 else -9), (-9, 9 * side_ if side_ > 0 else -9)]).buffer(0)
front_of = lambda q: edge_b(q, -1); behind = lambda q: edge_b(q, 1)
DOORS = {"front": clear.intersection(front_of(fb)), "rear": clear.intersection(behind(rb)).intersection(front_of(sb))}
sail = DOORS["front"].intersection(front_of(X["sail"])); DOORS["front"] = DOORS["front"].difference(sail)
for g in DOORS.values(): flush(W, "body", "tint", g, out=-.004, cell=.03)
quarter = W0.intersection(behind(sa)); chrome = W0.difference(clear).difference(sg.box(-1, -1, 9, .001)).difference(quarter.intersection(sg.box(-1, -1, 9, 9)))
flush(W, "body", "black", clear.difference(so.unary_union([*DOORS.values()])).difference(behind(sa)), out=-.0015, cell=.03, depth=.006)
for g in polys(chrome):
    if g.area > 1e-4: H.put("body", "chrome", panels.cut(W.S, W.F, g, gap=0, inset=lambda q, g=g: -.0055 - .0045 * np.sqrt(np.clip(shapely.distance(far(q), g.exterior) / .006, 0, 1)), cell=.012, step=.010, radius=.0006, depth=.005))
# Behind the doors: gloss black, with the chrome's tail along its upper edge.
vs_ = W.F.to(np.ones(400), vs)[:, 1]; up = hi[hi[:, 1] > vline(sa) - .12]; tip = W.lay("right", traces.RA, [(395, 237)])[0]
tc = quarter.intersection(sg.Polygon([*up, tip, (9, tip[1]), (9, up[0][1])]).buffer(0)).intersection(sg.box(-1, -1, 9, float(np.interp(1.484, *(lambda z: (z[np.argsort(z)], vs_[np.argsort(z)]))(head[:, 2]))))); H.put("body", "chrome", *[panels.cut(W.S, W.F, g, gap=0, inset=-.003, cell=.012, step=.010, radius=.001, depth=.005) for g in getattr(tc, "geoms", [tc]) if g.area > 1e-4])
zq = np.linspace(1.03, 1.645, 70); lo3 = np.stack([np.interp(zq, foot[:, 2], foot[:, i]) for i in range(3)], 1); ed = edge(); hi3 = np.stack([np.interp(zq, ed[:, 2], ed[:, i]) for i in range(3)], 1)
H.put("body", "black", face(shapes.grid(np.stack([lo3 * (1 - t) + hi3 * t + np.clip((hi3 - lo3)[:, 1:2] / .3, 0, 1) * 4 * t * (1 - t) * A([.012, .003, 0]) for t in np.linspace(0, 1, 9)])), (5, 1.4, 1.3)))
flush(W, "body", "black", quarter.difference(tc).intersection(sg.box(-1, -1, 9, float(np.interp(1.12, foot[:, 2], vs_)))), out=.0005, cell=.03, depth=.008)
k = (RIM[:, 2] > 1.38) & (RIM[:, 2] < 1.72) & (RIM[:, 0] > .5); r1 = panels.resample(RIM[k] + [-.006, -.004, 0], 24)[::-1]; r2 = panels.resample(A([(.640, 1.310, 1.38), (.632, 1.300, 1.47), (.622, 1.300, 1.56), (.606, 1.310, 1.63), (.596, 1.320, 1.665)]), 24); H.put("body", "black", face(shapes.skin([r1, r2], [4]), (3, 1.4, 2.4)))      # behind the corner where pillar, fin and wall meet
# The pillar's foot: paint between the screen's corner and the wing.
k = (RIM[:, 2] < -.80) & (RIM[:, 2] > -1.13) & (RIM[:, 0] > .6); f1 = panels.resample(RIM[k], 30); f2 = panels.resample(T.at(np.c_[np.full(40, 0.0), np.linspace(tv, tv * .80, 40)]), 30); H.put("body", "paint", face(shapes.skin([f1, f2], [4]), (.8, 3, -1)))
K = Skin(tail(RIM)); ku, kv = K.size; fin = kv
flush(K, "body", "rearscreen", sg.box(0, 0, ku, fin).intersection(K.full()), cell=.03)
frame = sg.box(ku - .11, 0, ku, fin); flush(K, "body", "black", so.unary_union([frame, sg.box(0, fin - .045, ku, fin)]).intersection(K.full()), out=-.002, cell=.03)
hb = K.on(A([(0, 1.436, 1.67), (.225, 1.434, 1.667)])); y = ku - .020; flush(K, "body", "brake", sg.box(y - .008, -.01, y + .008, .222).intersection(K.full()), out=.012, cell=.02, depth=.012)

# ------------------------------------------------------------------------------------------------ spoiler's underside and small things
a = panels.resample(T.at(np.c_[np.full(80, tu), np.linspace(0, tv, 80)]), 60); b = panels.resample(np.vstack([K.at(np.c_[np.full(40, ku), np.linspace(0, kv, 40)]), K.at(np.c_[np.linspace(ku, 0, 30)[1:], np.full(29, kv)])]), 60)
H.put("body", "black", face(shapes.skin([a, (a + b) / 2 + [.002, -.003, .003], b], [3, 3]), (1, .9, 4)))


def mirror():
    """The door mirror, from its outline in the front and side views: 0.21 m wide, 0.14 m high, 0.18 m deep."""
    from vehicles.shapes import even, oval
    n = np.linspace(0, 1, 30); x = .815 + .217 * n; full = np.clip(1 - np.abs(2 * n - 1) ** 5, 0, 1) ** .5; lo = np.interp(n, [0, .3, .75, 1], [1.140, 1.128, 1.132, 1.150]); hi_ = np.interp(n, [0, .10, .5, 1], [1.226, 1.236, 1.236, 1.205]); z = -.592 + .025 * n
    sec = np.stack([oval(max(.088 * f * (1 - .18 * a), .002), max((h - l) / 2 * f, .002), 44, 3.0) for f, a, l, h in zip(full, n, lo, hi_)]); path = np.c_[x, (lo + hi_) / 2, z]
    H.put("body", "paint", outward(shapes.tube(path, sec, up=(0, 1, 0))))
    sec = np.stack([oval(max(.080 * f * (1 - .18 * a), .002), max(.026 * f, .002), 36, 2.6) for f, a in zip(full, n)]); path2 = np.c_[x + .002, lo - .012 + .010 * n, z]; H.put("body", "black", outward(shapes.tube(path2, sec, up=(0, 1, 0))))
    H.put("body", "black", outward(shapes.tube(even(A([(.755, 1.108, -.70), (.80, 1.112, -.67), (.87, 1.122, -.62)]), 12), oval(.050, .013, 24, 3), up=(0, 1, 0))))
    g = sg.box(-.066, -.026, .066, .026).buffer(.016); H.put("body", "mirror", shapes.plate(g, lambda p, h: np.c_[.925 - p[:, 0], 1.184 + p[:, 1], np.reshape(-.502 + h, -1) + 0 * p[:, 0]], .012, .002, 2))
    H.put("body", "turn-fr", outward(shapes.tube(even(A([(.905, 1.147, -.690), (.965, 1.150, -.678), (1.020, 1.158, -.640), (1.034, 1.166, -.595)]), 24), oval(.004, .0055, 12), up=(0, 1, 0))))


mirror()
fin_ = [(1.12, .001), (1.16, .012), (1.22, .038), (1.262, .058), (1.285, .062), (1.30, .056), (1.315, .030), (1.33, .010), (1.345, .001)]
top_y = lambda z: np.interp(z, [r[1] for r in SPINE], [r[0] for r in SPINE])
zz = A([f[0] for f in fin_]); hh = A([f[1] for f in fin_]); tt = np.linspace(0, 1, 9)
g = np.stack([np.c_[(.008 + .042 * (1 - t) ** 1.7) * np.sin(np.pi * np.clip((zz - 1.115) / .235, 0, 1)) ** .5, top_y(zz) - .003 + hh * t, zz] for t in tt]); H.put("body", "paint", face(shapes.grid(g), (3, 2.2, 1.25)))
up_ = np.linspace(0, ku, 60); hy = K.at(np.c_[up_, np.zeros(60)])[:, 1]; hu = lambda y: float(np.interp(y, hy, up_)); on_k = lambda x, y, out: K.at([[hu(y), abs(x)]], out)[0] * [np.sign(x) or 1, 1, 1]
H.put("body", "black", outward(shapes.tube(shapes.even(A([on_k(x, y, .016) for x, y in ((.0, 1.262), (.05, 1.266), (.14, 1.262), (.20, 1.254), (.29, 1.250))]), 24), np.stack([shapes.oval(.009 * k, .012 * k, 14) for k in np.interp(np.linspace(0, 1, 24), [0, .5, .7, 1], [1.7, 1.2, .8, .6])]), up=(0, 1, 0))), mirror=False)
for a, b in (((-.02, 1.104, -1.155), (-.62, 1.112, -1.02)), ((.42, 1.108, -1.105), (.02, 1.106, -1.150))): H.put("body", "black", outward(shapes.tube(shapes.even(A([a, b]), 12), shapes.oval(.009, .008, 10), up=(0, 1, 0))), mirror=False)

# ------------------------------------------------------------------------------------------------ wheels, wells, floor
R_RIM, LIP = .2575, .9035                 # face of the rim, and how far out its lip stands
at = lambda pts: [((x - 450) / 1666.7, (450 - y) / 1666.7) for x, y in pts]
SECTOR = dict(
    spoke=at([(398, 390), (433, 373), (408, 290), (388, 215), (382, 160), (402, 100), (436, 12), (366, 22), (346, 90), (339, 150), (330, 95), (334, 30), (246, 62), (278, 120), (300, 168), (292, 176), (330, 262)]),
    wedge=at([(113, 178), (205, 88), (252, 150), (292, 198), (281, 217), (200, 196)]),
)


def wheel(part, x, z, hand):
    """The Plus car's 19 inch wheel: five machined spokes that split and turn, a wedge beside each, black blades between. The same casting
    is on both sides, so its turn is not mirrored. hand: 1 right, -1 left."""
    disc = sg.Point(0, 0).buffer(R_RIM, 160); ring = disc.difference(sg.Point(0, 0).buffer(R_RIM - .0065, 160)); five = lambda n: [affinity.rotate(sg.Polygon(SECTOR[n]).buffer(0), 72 * k, origin=(0, 0)) for k in range(5)]
    groove = [affinity.rotate(sg.LineString(at(g)).buffer(.0011), 72 * k, origin=(0, 0)) for k in range(5) for g in ([(410, 384), (386, 300), (345, 190)], [(424, 378), (399, 295), (366, 205), (356, 150)])]
    bright = so.unary_union([*five("spoke"), *five("wedge"), ring]).intersection(disc).buffer(.0012).buffer(-.0024).buffer(.0012).difference(so.unary_union(groove))
    hub = sg.Point(0, 0).buffer(.036, 60); hole = [sg.Point(.0572 * np.cos(a), .0572 * np.sin(a)).buffer(.0115, 20) for a in np.radians(74 + 72 * np.arange(5))]
    window = [affinity.rotate(sg.Polygon(at([(400, 215), (398, 160), (415, 105), (440, 62), (500, 60), (510, 150), (470, 215), (430, 262)])), 72 * k, origin=(0, 0)) for k in range(5)]
    dark = disc.buffer(-.004).difference(so.unary_union([*window, *hole]))
    dish = lambda r: -np.interp(r, [0, .05, .10, .17, .23, .26], [.020, .020, .014, .006, .001, 0]); sd, sk = wheels.inside_by(bright), wheels.inside_by(dark)
    put = lambda f, m: H.setdefault((part, f), []).append(turned(m))

    def turned(m):
        # Seen from outside, the trace's right is the car's front on its right side... and its back on the left: a turn, not a mirror.
        v, n, t = (np.asarray(q) for q in m); s = hand; k = A([s, 1, -s]); v, n = v[:, [0, 2, 1]] * k, n[:, [0, 2, 1]] * k; return v + [x, TYRE / 2, z], n, t
    for g in polys(bright):
        if g.area > 1e-5: put("rim", wheels.relief(g, lambda q: dish(np.hypot(*q.T)) + .0015 * (1 - np.exp(-np.maximum(sd(q), -.001) / .003)), wall=.012, cell=.007, step=.006))
    for g in polys(dark): put("rimdark", wheels.relief(g, lambda q: dish(np.hypot(*q.T)) - .011 - .006 * np.clip(np.sin(5 * np.arctan2(q[:, 1], q[:, 0]) + 1.0), 0, 1), wall=.030, cell=.012, step=.009))
    put("black", wheels.relief(hub, lambda q: np.full(len(q), -.013) + .003 * (1 - (np.hypot(*q.T) / .036) ** 2), wall=.008, cell=.008))
    put("rimdark", wheels.orient(wheels.barrel(R_RIM, .205), lambda V_: -np.c_[V_[:, 0] * 0, V_[:, 1:]])); put("rubber", wheels.orient(wheels.tyre(235, 45, 19, .19, -.106, pitches=40), lambda V_: np.c_[V_[:, 0] * 0, V_[:, 1:]])); put("metal", wheels.orient(wheels.disc(.158), lambda V_: np.c_[V_[:, 0] * 0 + 1, V_[:, 1:]]))


PIV = {}
for e, z in (("f", -AXLE), ("r", AXLE)):
    PIV[e] = [LIP - .106, TYRE / 2, z]
    for s, h in (("r", 1), ("l", -1)): wheel(f"wheel-{e}{s}", h * LIP, z, h)
m = wheels.caliper(r0=.095, r1=.172, a=-.075, t=.075, mid=np.pi / 2); H.put("hub-fr", "metal", (m[0][:, [0, 1, 2]] + [LIP, TYRE / 2, -AXLE], m[1], m[2]))
for z, r in ((-1.372, .447), (1.345, .442)):
    t = np.linspace(-.20, np.pi + .20, 44); ring = np.stack([np.c_[np.full(44, px), .345 + q * np.sin(t), z - .003 + q * np.cos(t)] for q, px in ((r, .872 if z < 0 else .835), (r + .006, .86 if z < 0 else .83), (r + .008, .60), (r - .02, .56), (.05, .555))]); H.put("body", "black", face(shapes.grid(ring), (.80, .33, z)))
floor = [(0, -2.08), (.45, -2.02), (.66, -1.88), (.555, -1.80), (.555, -.93), (.84, -.93), (.84, .93), (.555, .95), (.555, 1.80), (.66, 1.86), (.45, 1.99), (0, 2.02)]
v, t = shapes.fill(sg.Polygon(floor), .3); y = np.interp(np.abs(v[:, 1]), [0, 1.0, 1.8, 2.1], [.200, .205, .245, .262]); H.put("body", "black", face((np.c_[v[:, 0], y, v[:, 1]], np.tile([0, -1.0, 0], (len(v), 1)), t), (0, -300, 0)))

pickle.dump(dict(H), open(WORK / "body.pkl", "wb"))
P2 = lambda p: [round(float(x), 4) for x in p]
json.dump(dict(pivots=PIV, plates=[dict(center=P2(MARKS["bfb"] * [0, 0, 0] + [0, .500, -2.150]), size=[.52, .11], tilt=0.0, front=True), dict(center=[0, .800, 2.052], size=[.33, .165], tilt=0.0, front=False)]), open(WORK / "body.json", "w"))
lim = np.vstack([m[0] for ms in H.values() for m in ms]); print("size", lim.min(0).round(3), lim.max(0).round(3), "triangles", sum(len(m[2]) for ms in H.values() for m in ms))
