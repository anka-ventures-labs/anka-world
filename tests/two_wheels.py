"""tools/vehicles/twowheel.py and what else two wheels need of the tools, on invented shapes with known answers: python3 tests/two_wheels.py WORK"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.vehicles import far, pack, photos, twowheel as t
from tools.vehicles.photos import Camera


def closed(m, cell=1e-5):
    """Whether every edge has two triangles, and the volume, positive with the outside out."""
    v, n, f = m[:3]
    _, at = np.unique(np.round(v / cell), axis=0, return_inverse=True)
    q = at.ravel()[f]
    q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]
    edges = np.sort(np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]), 1)
    _, count = np.unique(edges, axis=0, return_counts=True)
    p = v[f]
    return (count == 2).all(), (np.cross(p[:, 0], p[:, 1]) * p[:, 2]).sum() / 6


def loose():
    """A picture cut out of a larger one: its lens axis is found, and held in the middle it is not."""
    dice = np.random.default_rng(4)
    at = {f"m{i}": dice.uniform([-.4, 0, -.9], [.4, 1.2, .9]) for i in range(16)}
    true = {"a": Camera.rough((-2.6, 1.1, -3.0), (0, .6, 0), 2100, (1500, 1100)), "b": Camera.rough((3.2, 1.5, -1.5), (0, .5, 0), 1900, (1500, 1100)), "c": Camera.rough((.8, 1.7, 3.4), (0, .6, .1), 2000, (1500, 1100))}
    cut = np.array([330.0, -140.0])
    marks = {n: (p + dice.normal(0, .02, 3), {v: tuple(c.project([p])[0][0] - (cut if v == "b" else 0)) for v, c in true.items()}) for n, p in at.items()}
    guess = {v: Camera(np.r_[c.c[:3] + .02, c.c[3:6] * 1.05, c.c[6:]], c.size) for v, c in true.items()}
    known = {n: at[n] for n in ("m0", "m1", "m2")}
    cameras, points, miss = photos.solve(marks, guess, known=known, loose=["b"])
    off = max(np.linalg.norm(points[n] - p) for n, p in at.items())
    axis = np.array(cameras["b"].size) / 2
    assert off < .004 and np.linalg.norm(axis - (np.array([750, 550]) - cut)) < 25, (off, axis)
    _, stiff, _ = photos.solve(marks, guess, known=known)
    assert max(np.linalg.norm(stiff[n] - p) for n, p in at.items()) > off * 3


def steers():
    way = np.array([np.cos(np.radians(27)), np.sin(np.radians(27))])                # up and back, y and z
    axle = np.array([.24, -.65])
    leg = axle + way * .02
    axis, up, rake, trail = t.steering(leg + way * .3, leg, axle + way * .7 + np.array([-way[1], way[0]]) * .04, axle, .24)
    assert abs(np.degrees(rake) - 27) < .01 and abs(up @ [0, way[0], way[1]] - 1) < 1e-9
    # The usual formula for a fork that carries its axle 40 mm ahead of its axis.
    assert abs(trail - (.24 * np.sin(rake) - .04) / np.cos(rake)) < .002, trail


def lofts():
    turn = np.linspace(-.6, np.pi / 2, 241)
    side = lambda w, y: np.c_[w * np.cos(turn), y + 0 * turn, .5 * np.sin(turn)]
    low, mid, top = side(.18, .3), side(.22, .5), side(.12, .8)
    a = t.walk(mid, [(0, 0), (.5, mid[60]), (1, 1)])
    assert np.linalg.norm(a[120] - mid[60]) < .006, "an anchor does not fall on its share"
    sheet = t.loft([low, mid, top], knots=(14, 7))
    miss = sheet.foot(np.vstack([low, mid, top]))[2]
    assert np.median(miss) < .002 and (sheet.N[:, 0] > -.05).all(), (np.median(miss), sheet.N[:, 0].min())
    skin = t.Skin(sheet)
    import shapely.geometry as sg
    whole = sg.box(skin.F.pu[0], skin.F.pv[0], skin.F.pu[-1], skin.F.pv[-1])
    v, n, f = skin.cut(whole, gap=.004, middle=True)
    # Its back end lies on the middle plane and runs through to it. The front does not, and stands back by the gap.
    assert abs(v[f][:, :, 0].min()) < .001 and v[f][:, :, 1].min() > .296 and v[f][:, :, 2].min() > -.5 * np.sin(.6) + .001, v[f].reshape(-1, 3).min(0)


def melts():
    two = t.melt([t.ball((0, 0, 0), .05), t.ball((.06, 0, 0), .04)], .006)
    ok, volume = closed(t.skinned(two, (-.08, -.08, -.08), (.13, .08, .08), .004, half=False))
    assert ok and 4.2e-4 < volume < 8e-4, (ok, volume)
    ok, volume = closed(t.skinned(t.ball((0, .5, 0), (.06, .05, .04)), (0, .4, -.1), (.1, .6, .1), .004))
    assert ok and abs(volume / (4 / 3 * np.pi * .06 * .05 * .04) - 1) < .03, (ok, volume)
    ok, volume = closed(t.tube([(0, 0, 0), (0, .3, 0)], .01, 24))
    assert abs(volume / (np.pi * 1e-4 * .3) - 1) < .03, volume


def tyres():
    v, n, f = t.tyre(90, 90, 12, .057)
    r = np.hypot(v[:, 1], v[:, 2])
    assert abs(r.max() - (.1524 + .081)) < .001 and abs(np.ptp(v[:, 0]) - .09) < .004, (r.max(), np.ptp(v[:, 0]))
    tread = np.abs(v[:, 0]) > .036
    assert r[tread].max() < r.max() - .012, "a motorcycle's tyre is round, so that it can lean"
    g = t.grooves(90, 90, 12, [[(.1, 0), (.5, .3)]], 8)
    assert np.hypot(g[0][:, 1], g[0][:, 2]).max() < r.max() + .002
    assert len(t.word("VINFAST", .01)) == 7
    # A plate's face looks out on either side, however the outline is turned round.
    import shapely.geometry as sg
    for side in (1, -1):
        v, n, f = t.plate(sg.box(-.1, -.05, .1, .05), lambda q, h: np.c_[side * (.2 + np.reshape(h, -1)), q[:, 1], q[:, 0]], .01, h=.02)
        face = np.abs(v[:, 0]) > .1999
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        assert (n[face][:, 0] * side > .7).all() and ((g * n[f].sum(1)).sum(1) > -1e-12).all(), side


def mirrors():
    """Bowls under a lens: all of the outline is filled, on either side, below the lens and with their faces to it."""
    import shapely.geometry as sg
    shape = sg.Polygon([(0, 0), (.11, .02), (.13, .05), (.02, .035)])
    for side in (1, -1):
        v, n, f = t.reflector(shape, lambda q, h: np.c_[side * (.2 + np.reshape(h, -1)), q[:, 1], q[:, 0]], deep=.010, pitch=(.014, .012), bowl=.6)
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        assert abs(np.abs(g[:, 0]).sum() / 2 / shape.area - 1) < .03, "bowls leave holes or overlap"
        assert (g[:, 0] * side > 0).all() and (n[:, 0] * side > .5).all(), side
        depth = np.abs(v[:, 0])
        assert abs(depth.min() - .190) < 3e-4 and .191 < depth.max() < .197, (depth.min(), depth.max())
    assert len(t.reflector(shape, lambda q, h: np.c_[q, h], pitch=(.02, .05))[2]) < len(f)


def prints(work):
    """A printed patch reads from the left to the right for who stands before it, on either side of a bike, and its picture is the right way up."""
    import shapely.geometry as sg
    from PIL import Image
    from tools.vehicles import printed
    for side in (1, -1):
        v, n, f, uv = printed.patch(lambda q, h: np.c_[side * (.2 + np.reshape(h, -1)), .5 + q[:, 1], -side * q[:, 0]], (.09, .02))
        g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        assert (g[:, 0] * side > 0).all() and (n[:, 0] * side > .9).all(), side
        left, top = v[uv[:, 0] == 0], v[uv[:, 1] == 0]
        assert np.allclose(left[:, 2], side * .045) and np.allclose(top[:, 1], .51)
    Path(work).mkdir(parents=True, exist_ok=True)
    file = Path(work) / "name.webp.bin"
    printed.picture(file, [sg.box(-.044, .002, -.020, .009)], (.09, .02), "#ffffff", "#000000")
    img = np.asarray(Image.open(file).convert("L"), float)
    assert img.shape == (160, 720) and img[:80, :240].mean() > 90 and img[90:].max() < 12 and img[:, 300:].max() < 12


def wires():
    """Spokes run from hub to rim, evenly apart there, half to each side; a guard hugs its pipe on the side that was asked for; ribs stay within their bar."""
    w, e = t.laced(.07, .20, (.03, .025), 36, 2)
    r = np.hypot(w[0][:, 1], w[0][:, 2])
    assert abs(r.max() - .20) < .002 and abs(r.min() - .07) < .003, (r.min(), r.max())
    assert .029 < w[0][:, 0].max() < .036 and -.031 < w[0][:, 0].min() < -.024
    k = len(e[0]) // 36
    a = np.sort(np.mod([np.arctan2(*q.mean(0)[[2, 1]]) for q in e[0].reshape(36, k, 3)], 2 * np.pi))
    assert np.allclose(np.diff(a), np.pi / 18, atol=.02), np.degrees(np.diff(a))
    from tools.vehicles.shapes import oval
    P = np.c_[np.zeros(5), np.linspace(0, .1, 5), np.linspace(0, .5, 5)]
    g = t.guard(P, oval(.04, .05, 24), (-.8, .8), out=.004, thick=.002)
    whole, volume = closed(g, 1e-7)
    assert whole and volume > 0, (whole, volume)
    off = np.linalg.norm(np.cross(g[0], [0, .1, .5]), axis=1) / np.hypot(.1, .5)
    assert .040 < off.min() and off.max() < .055 and abs(abs(g[0][:, 0]).max() - .044) < 5e-4 and (g[0][:, 0].min() > .015 or g[0][:, 0].max() < -.015), (off.min(), off.max())
    q = t.ribbed([.1, 0, 0], [.2, 0, 0], .012, .010)
    assert np.allclose([q[0][:, 0].min(), q[0][:, 0].max()], [.1, .2]) and abs(np.ptp(q[0][:, 1:], axis=0).max() - .024) < 1e-3
    whole, volume = closed(q, 1e-7)
    assert whole and volume > 0, (whole, volume)


def turnings():
    """A rim's section turned round is closed and has the volume that Pappus says; a disc's dots look away from it on both sides."""
    whole, volume = closed(t.turned([(.10, -.01), (.12, -.01), (.12, .01), (.10, .01)], 128), 1e-7)
    assert whole and abs(volume / (np.pi * (.12**2 - .10**2) * .02) - 1) < .002, (whole, volume)
    disc, dots, bolts = t.brake_disc(.10, .04)
    assert abs(disc[0][:, 0].max()) < 1e-6 and abs(disc[0][:, 0].min() + .004) < 2e-5
    p = disc[0][disc[2]]
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])[:, 0] / 2
    assert face[face > 0].sum() > .015 and abs(face[face > 0].sum() / -face[face < 0].sum() - 1) < .03, "a side is missing"
    g = np.cross(dots[0][dots[2][:, 1]] - dots[0][dots[2][:, 0]], dots[0][dots[2][:, 2]] - dots[0][dots[2][:, 0]])[:, 0]
    front = dots[0][dots[2][:, 0], 0] > -.002
    assert (g[front] > 0).all() and (g[~front] < 0).all() and front.any() and (~front).any()


def fars(work):
    """A wheel keeps its holes and its place, a lamp stays however small, and loose bolts cost next to nothing."""
    folder = Path(work) / "far"
    folder.mkdir(parents=True, exist_ok=True)
    import shapely
    import shapely.geometry as sg
    from tools.vehicles.shapes import plate
    flat = lambda q, h: np.c_[q[:, 0], q[:, 1] + .3, np.reshape(h, -1) * np.ones(len(q))]
    spokes = sg.Point(0, 0).buffer(.2, 32).difference(sg.MultiPoint([(np.cos(a) * .12, np.sin(a) * .12) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]).buffer(.025))
    bolts = [t.bolt((x, .3, .02), (0, 0, 1), .006) for x in np.linspace(-.1, .1, 9)]
    G = {("body", "rim"): [plate(spokes, flat, .02, h=.01), *bolts], ("body", "disc"): [plate(sg.Point(0, 0).buffer(.1), lambda q, h: flat(q, h) + [0, 0, .1], .004)], ("body", "tail"): [t.bolt((0, .6, 0), (0, 0, 1), .008)], ("body", "paint"): [t.skinned(t.ball((0, .8, 0), .1), (0, .6, -.2), (.2, 1, .2), .008)]}
    looks = {"rim": {"kind": "trim"}, "disc": {"kind": "trim"}, "tail": {"kind": "lamp"}, "paint": {"kind": "paint"}}
    (folder / "sheet.json").write_text(json.dumps({"finishes": looks, "rider": {}}))
    rows = [(g, m, *pack.join(L)[:3], None, None, None) for (g, m), L in G.items()]
    pack.glb(rows, str(folder / "body.glb.bin"))
    far.main(folder, dict(mid=1500, far=500))
    for level, most in (("mid", 1500), ("far", 500)):
        made = {r[1]: r for r in far.rows(folder / f"{level}.glb.bin")}
        assert {"rim", "tail", "paint"} <= set(made) and sum(len(r[4]) for r in made.values()) <= most, {k: len(r[4]) for k, r in made.items()}
        v, f = made["rim"][2], made["rim"][4]
        assert np.abs(v[:, 2]).max() < .032 and abs(v[:, 0].max() - .2) < .012, (np.abs(v[:, 2]).max(), v[:, 0].max())
        face = shapely.union_all([sg.Polygon(q) for q in v[f][:, :, :2]])
        holes = [face.intersection(sg.Point(np.cos(a) * .12, np.sin(a) * .12 + .3).buffer(.015)).area / (np.pi * .015**2) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
        assert level == "far" or np.median(holes) < .3, f"holes that are closed: {np.round(holes, 2)}"


loose()
steers()
lofts()
melts()
tyres()
mirrors()
prints(sys.argv[1])
wires()
turnings()
fars(sys.argv[1])
print("PASS two wheels: a cut picture's lens axis, steering, lofts, melted shapes, tyres, lamps, print, wire wheels, guards, far copies")
