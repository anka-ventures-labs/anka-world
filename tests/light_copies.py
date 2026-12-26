"""Checks the light copies of tools/vehicles/far.py on made-up shapes with known answers. They are small, so a tenth of the points that a vehicle is asked at is enough, but the skins are as fine as a
car's: that takes minutes, and is a part of the suite by itself."""

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import shapely
import shapely.geometry as sg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from vehicles import far as light_copy
from vehicles import pack, shapes, variant


# A light copy for the distance: what is shut in goes, the outside stays where it is.
def ball(radius, at, n=60):
    a, b = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n), indexing="ij")
    way = np.stack([np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3)
    k = (np.arange(n - 1)[:, None] * 2 * n + np.arange(2 * n - 1)).ravel()
    return way * radius + at, way, np.r_[np.c_[k, k + 1, k + 2 * n], np.c_[k + 1, k + 2 * n + 1, k + 2 * n]]


with tempfile.TemporaryDirectory() as folder:
    lay_ = lambda part, finish, radius, at: (part, finish, *ball(radius, at), None, np.ones(7200, np.float32), None)
    pack.glb([lay_("body", "paint", 0.8, (0, 1, 0)), lay_("body", "engine", 0.4, (0, 1, 0)), lay_("body", "cover", 0.95, (0, 1, 0)), lay_("ball", "trim", 0.1, (0, 0.1, 1.5))], str(Path(folder) / "body.glb.bin"))
    looks = {"paint": {"kind": "paint"}, "engine": {"kind": "trim"}, "cover": {"kind": "glass", "lamp": True}, "trim": {"kind": "trim"}}
    (Path(folder) / "sheet.json").write_text(json.dumps({"finishes": looks, "size": [10, 2, 2]}))      # as large as a bus, for its grid is the coarsest
    with contextlib.redirect_stdout(io.StringIO()):
        light_copy.main(folder, dict(mid=9000, far=2000), fine=0.1)
    for level, most in (("mid", 9000), ("far", 2000)):
        left = {r[1]: r for r in light_copy.rows(Path(folder) / f"{level}.glb.bin")}
        assert set(left) == {"paint", "trim"} and {r[0] for r in left.values()} == {"far"}, f"what nobody sees is gone, and the clear cover: {set(left)}"
        t = left["paint"][2][left["paint"][4]]
        shown_ = t.mean(1)[:, 1] > 0.6      # nobody sees it from below
        off = np.abs(np.linalg.norm(t.mean(1) - (0, 1, 0), axis=1) - 0.8).max()
        # What is drawn in the middle of a triangle looks away from the ball's own middle, as the ball itself does there.
        turned_ = np.degrees(np.arccos(np.clip((shapes.nrm(left["paint"][3][left["paint"][4]].sum(1)) * shapes.nrm(t.mean(1) - (0, 1, 0))).sum(1), -1, 1)))[shown_]
        assert off < 0.02 and sum(len(r[4]) for r in left.values()) <= most and np.percentile(turned_, 90) < 2, f"{level}: {off:.3f} m off, turned by {np.percentile(turned_, [50, 90])}"

    # What mirrors gets the triangles: of two balls alike the painted one gets most, and is even for it, for the clear coat shows every triangle that leans its own way.
    pack.glb([lay_("body", "paint", 0.8, (-1, 1, 0)), lay_("body", "trim", 0.8, (1, 1, 0))], str(Path(folder) / "body.glb.bin"))
    told = []
    light_copy.main(folder, dict(mid=3000, far=1000), fine=0.1, said=lambda line, flush: told.append(line))
    left = {r[1]: r for r in light_copy.rows(Path(folder) / "mid.glb.bin")}
    assert len(left["paint"][4]) > 1.5 * len(left["trim"][4]), f"paint {len(left['paint'][4])}, trim {len(left['trim'][4])}"
    jump = float(told[0].split("jumps by ")[1].split()[0])
    assert 0.05 < jump < 0.5, told
    # A block whose top folds by 14 degrees along its middle: thinned, what is drawn a few centimetres beside the fold still looks the way its own side does.
    def grid(at, way, turned=False, nu=50, nv=50):
        s, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
        k = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)).ravel()
        f = np.r_[np.c_[k, k + nv, k + nv + 1], np.c_[k, k + nv + 1, k + 1]]
        return "body", "paint", np.stack(np.broadcast_arrays(*at(s, t)), -1).reshape(-1, 3), np.tile(np.array(way, float), (nu * nv, 1)), f[:, ::-1] if turned else f, None, np.ones(nu * nv, np.float32), None

    lean = np.radians(7)
    top_ = lambda x: 1 - np.abs(x) * np.tan(lean)
    block = [grid(lambda s, t, q=q: (q * 0.9 * t, top_(0.9 * t), 3 * s - 1.5), (q * np.sin(lean), np.cos(lean), 0), q < 0) for q in (1, -1)]
    block += [grid(lambda s, t, q=q: (q * 0.9, t * top_(0.9), 3 * s - 1.5), (q, 0, 0), q > 0) for q in (1, -1)]
    block += [grid(lambda s, t, q=q: (1.8 * s - 0.9, t * top_(1.8 * s - 0.9), q * 1.5), (0, 0, q), q < 0) for q in (1, -1)]
    for one in block: assert (np.cross(one[2][one[4][:, 1]] - one[2][one[4][:, 0]], one[2][one[4][:, 2]] - one[2][one[4][:, 0]]) @ one[3][0]).min() > -1e-9
    pack.glb(block, str(Path(folder) / "body.glb.bin"))
    light_copy.main(folder, dict(mid=2000, far=1000), fine=0.1, said=lambda line, flush: None)
    _, _, v, n, f, _ = next(light_copy.rows(Path(folder) / "mid.glb.bin"))
    w = np.random.default_rng(0).dirichlet((1, 1, 1), 40)
    at, drawn = np.einsum("ki,tij->tkj", w, v[f]).reshape(-1, 3), shapes.nrm(np.einsum("ki,tij->tkj", w, n[f]).reshape(-1, 3))
    near = (np.abs(at[:, 0]) > 0.03) & (np.abs(at[:, 0]) < 0.15) & (at[:, 1] > 0.95) & (np.abs(at[:, 2]) < 1.4) & (drawn[:, 1] > 0.9)
    off = np.abs(np.degrees(np.arcsin(drawn[near, 0])) - 7 * np.sign(at[near, 0]))
    assert near.sum() > 100 and np.percentile(off, 90) < 1.5, f"beside a fold the copy looks {np.percentile(off, [50, 90])} degrees another way"

    # Wheels, doors and panes keep their names, for whoever wrecks it: a block with a door in its side, two panes with a gap of 6 mm between them, and a tyre under it.
    flat = lambda part, finish, z0, z1, y0, y1, x: (part, finish, *grid(lambda s, t: (x, y0 + (y1 - y0) * t, z0 + (z1 - z0) * s), (1, 0, 0), True, 24, 24)[2:])
    pack.glb([
        ("body", "trim", *[np.concatenate(q) if k != 2 else np.concatenate([f + 2500 * i for i, f in enumerate(q)]) for k, q in enumerate(zip(*[one[2:5] for one in block]))], None, np.ones(2500 * len(block), np.float32), None),
        flat("body", "paint", -1.4, -0.4, 0.2, 0.5, 0.92), flat("door-r", "paint", -0.39, 0.5, 0.2, 0.5, 0.92),
        flat("body", "tint", -1.2, -0.403, 0.55, 0.8, 0.92), flat("body", "tint", -0.397, 0.5, 0.55, 0.8, 0.92),
        ("wheel-r", *lay_("", "rubber", 0.3, (1.3, 0.3, 1.0))[1:]),
    ], str(Path(folder) / "body.glb.bin"))
    (Path(folder) / "sheet.json").write_text(json.dumps({"finishes": {"trim": {"kind": "trim"}, "paint": {"kind": "paint"}, "tint": {"kind": "glass"}, "rubber": {"kind": "trim"}}, "size": [4, 2, 2], "parts": {"door-r": {"role": "door"}, "wheel-r": {"role": "wheel"}}}))
    light_copy.main(folder, dict(mid=3000, far=1200), fine=0.1, said=lambda line, flush: None)
    for level in ("mid", "far"):
        left = {f"{r[0]}_{r[1]}": r for r in light_copy.rows(Path(folder) / f"{level}.glb.bin")}
        assert set(left) - {"far_rubber"} == {"far_trim", "far_paint", "door-r_paint", "far_tint", "far-2_tint", "wheel-r_rubber"}, f"{level}: {set(left)}"
        away = left["door-r_paint"][2]
        tyre = left["wheel-r_rubber"][2]
        assert away[:, 2].min() > -0.6 and tyre[:, 1].min() < 0.05 and tyre[:, 0].min() > 0.9, f"{level}: a door from {away[:, 2].min():.2f} m on, a tyre from {tyre[:, 0].min():.2f}"
    raw = (Path(folder) / "far.glb.bin").read_bytes()
    said = json.loads(raw[20 : 20 + int.from_bytes(raw[12:16], "little")])["asset"]["extras"]["box"]
    assert np.allclose(said, [[-0.9, 0, -1.5], [0.92, 1, 1.5]], atol=0.01), said

    # A box of two panels with a gap of 8 mm between them, dark in the gap and on its walls, a stripe laid on one, and a dark block that fills them. Afterwards it is one flat top in plain
    # light: no gap, no dark spread out from it, the stripe a finish of the skin, and nothing from below.
    def slab(x0, x1, finish="paint", top=1.0, z=1.0, foot=0.4):
        rim = 0.004
        x = np.r_[x0, x0, x0 + rim, np.linspace(x0 + 0.01, x1 - 0.01, 12), x1 - rim, x1, x1]
        y = np.r_[foot, top - rim, top, np.full(12, top), top, top - rim, foot]
        way = shapes.nrm(np.r_[[(-1, 0), (-1, 0.4), (-0.4, 1)], np.tile([(0, 1)], (12, 1)), [(0.4, 1), (1, 0.4), (1, 0)]].astype(float))
        dark = np.r_[0.05, 0.1, 0.3, np.ones(12), 0.3, 0.1, 0.05]
        zs = np.linspace(-z, z, 21)
        v = np.array([(a, b, c) for a, b in zip(x, y) for c in zs])
        n = np.repeat(np.c_[way, np.zeros(18)], 21, 0)
        f = np.array([q for i in range(17) for j in range(20) for a in [i * 21 + j] for q in ((a, a + 1, a + 22), (a, a + 22, a + 21))])
        return "body", finish, v, n, f, None, np.repeat(dark, 21).astype(np.float32), None

    looks = {"paint": {"kind": "paint"}, "stripe": {"kind": "trim"}, "within": {"kind": "trim", "pigment": "#000000"}}
    (Path(folder) / "sheet.json").write_text(json.dumps({"finishes": looks}))
    stripe_ = list(slab(0.2, 0.5, "stripe", 1.001, 0.6, 1.0005))
    stripe_[6] = np.ones(len(stripe_[2]), np.float32)
    ends_ = np.array([(x, y, z) for x in (-0.89, 0.89) for y in (0.4, 0.98) for z in (-0.99, 0.99)])
    sides_ = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ways_ = np.repeat([(-1.0, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1)], 4, 0)
    core_ = "body", "within", ends_[sides_.ravel()], ways_, np.array([(k, k + 1, k + 2, k, k + 2, k + 3) for k in range(0, 24, 4)]).reshape(-1, 3), None, np.ones(24, np.float32), None
    pack.glb([slab(-0.9, -0.004), ("door", *slab(0.004, 0.9)[1:]), tuple(stripe_), core_], str(Path(folder) / "body.glb.bin"))
    with contextlib.redirect_stdout(io.StringIO()): light_copy.main(folder, dict(mid=800, far=400), fine=0.1)
    for level in ("mid", "far"):
        left = list(light_copy.rows(Path(folder) / f"{level}.glb.bin"))
        flat_, stripes, poor, all_ = [], [], 0.0, 0.0
        for _, finish, v, n, f, seen in left:
            t = v[f]
            g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            up = (g[:, 1] > 0.9 * np.linalg.norm(g, axis=1)) & (t[:, :, 1].min(1) > 0.96)
            polygons = [sg.Polygon(q[:, [0, 2]]).buffer(1e-4) for q in t[up]]
            flat_ += polygons
            if finish == "stripe": stripes += polygons
            inner = (np.abs(t[up].mean(1)[:, 0]) < 0.8) & (np.abs(t[up].mean(1)[:, 2]) < 0.9)
            size_ = np.linalg.norm(g[up][inner], axis=1)
            all_ += size_.sum()
            poor += size_[(shapes.nrm(n[f][up][inner].sum(1))[:, 1] < np.cos(np.radians(6))) | (seen[f][up][inner].mean(1) < 0.85)].sum()
        top_ = shapely.union_all(flat_)
        assert top_.area > 1.7 * 1.9 and top_.intersection(sg.box(-0.02, -0.9, 0.02, 0.9)).area > 0.98 * 0.04 * 1.8, f"{level}: the gap is closed: {top_.area:.2f}"
        assert not any((np.abs(r[2][r[4]].mean(1) / (0.9, 1, 1) - (0, 1, 0)) < (0.95, 0.1, 0.95)).all(1).any() for r in left if r[1] == "within") and abs(shapely.union_all(stripes).area / (0.3 * 1.2) - 1) < 0.12, f"{level}: a stripe in the skin of {shapely.union_all(stripes).area:.2f} m2, and nothing from below"
        assert poor < 0.02 * all_, f"{level}: flat and light beside the gap too, but for {poor / all_:.1%}"
print("PASS a light copy")

# A taxi made as a whole car, turned into a folder that brings its sign and its wheel covers and takes the rest from the plain one.
with tempfile.TemporaryDirectory() as shelf:
    shelf = Path(shelf)
    lay_ = lambda part, finish, radius, at: (part, finish, *ball(radius, at, 24), None, np.ones(1152, np.float32), None)
    body, rim, badge = lay_("body", "paint", 0.8, (0, 1, 0)), lay_("wheel-fl", "rim", 0.3, (-0.7, 0.3, -1.2)), lay_("body", "badge", 0.1, (0, 1, 0.8))
    sign, cover = lay_("body", "sign", 0.2, (0, 1.9, 0)), lay_("wheel-fl", "cover", 0.31, (-0.7, 0.3, -1.2))
    made = {"plain": [body, rim, badge], "full": [body, cover, sign]}
    looks = {"paint": {"kind": "paint"}, "rim": {"kind": "trim"}, "badge": {"kind": "trim"}}
    sheets = {"plain": dict(finishes=looks, share=1.0, size=[3, 2, 2], paints=["#ffffff"]), "full": dict(finishes={**looks, "sign": {"kind": "lamp"}, "cover": {"kind": "trim"}}, share=0.5, size=[3, 2, 2], paints=["#00b0b0"])}
    for name, parts in made.items():
        (shelf / name).mkdir()
        pack.glb(parts, str(shelf / name / "body.glb.bin"))
        (shelf / name / "sheet.json").write_text(json.dumps({"id": name, **sheets[name]}))

    def turned(*nodes, without=()):
        with contextlib.redirect_stdout(io.StringIO()):
            try: variant.main(shelf / "full", shelf / "plain", shelf / "taxi", nodes, without)
            except SystemExit as why: return str(why)

    assert "body_badge" in turned("body_sign", "wheel-*_cover", without=["wheel-*_rim"]), "a part that would come from the wrong car is told"
    assert "has no body_horn" in turned("body_horn")
    assert turned("body_sign", "wheel-*_cover", without=["wheel-*_rim", "body_badge"]) is None
    sheet = json.loads((shelf / "taxi/sheet.json").read_text())
    assert sheet == dict(version=1, id="taxi", base="plain", without=["wheel-*_rim", "body_badge"], finishes={"sign": {"kind": "lamp"}, "cover": {"kind": "trim"}}, share=0.5, paints=["#00b0b0"]), sheet
    assert {p.name for p in (shelf / "taxi").iterdir()} == {"sheet.json", "extra.glb.bin"}, "no body of its own"
    whole, together, own = light_copy.folder(shelf / "taxi")
    assert own == {"body_sign", "wheel-fl_cover"} and {r[0] + "_" + r[1] for r in whole} == own | {"body_paint"} and set(together["finishes"]) == {*looks, "sign", "cover"}
    sheet["size"] = [10, 2, 2]
    (shelf / "taxi/sheet.json").write_text(json.dumps(sheet))
    with contextlib.redirect_stdout(io.StringIO()): light_copy.main(shelf / "taxi", dict(mid=1500, far=600), fine=0.1)
    for level, most in (("mid", 1500), ("far", 600)):
        left = {r[1]: len(r[4]) for r in light_copy.rows(shelf / f"taxi/{level}.glb.bin")}
        assert set(left) == {"paint", "sign", "cover"} and sum(left.values()) <= most and not (shelf / f"plain/{level}.glb.bin").exists(), f"a whole copy of its own: {left}"
print("PASS a car that builds on another")
print("LIGHT COPIES OK")
