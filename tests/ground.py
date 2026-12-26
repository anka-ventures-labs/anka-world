"""tools/measuring/ground.py on an invented coast: a beach that falls one in ten to the south, with a pool behind it."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.measuring import ground  # noqa: E402


def refuses(what, call):
    try:
        call()
    except ValueError as wrong:
        assert what in str(wrong), wrong
        return
    raise AssertionError("took " + what)


grid = {"at": [100, -40], "step": 4, "size": [31, 41]}
x, z = ground.points(grid)
assert (x[0], x[-1], z[0], z[-1]) == (100, 220, -40, 120)
fx, fz = ground.points(grid, 4)
assert np.allclose(fx[::4], x) and np.allclose(fz[::4], z)
# Water stands where z is over 40. The pool lies on land.
height = np.repeat(4 - fz[:, None] / 10, len(fx), 1)
height[(fz > -20) & (fz < -10)] = -3
d = ground.shore(height, 0.0, 1.0)
assert abs(d[fz == 100] - 60).max() < 0.6 and abs(d[fz == 0] + 40).max() < 0.6 and d[fz == -15].max() < -54, "the pool is land"
refuses("below the water", lambda: ground.shore(height + 90, 0.0, 1.0))
refuses("above the water", lambda: ground.shore(height - 90, 0.0, 1.0))
refuses("two points", lambda: ground.points({**grid, "size": [1, 5]}))
print("GROUND OK, the edge of the water")

# Two models of one hill. The second knows all of it, half a metre too low and a little askew.
gx, gz = np.meshgrid(np.arange(0, 400, 2.0), np.arange(0, 300, 2.0))
hill = 30 * np.exp(-((gx - 220) ** 2 + (gz - 150) ** 2) / 9000)
first = np.where(gx < 200, hill, np.nan)
second = hill - 0.5 + gz * 0.001
got, told = ground.join([first, second], 2.0)
assert (got[gx < 200] == hill[gx < 200]).all(), "the better model stays as it is"
assert abs((got - hill)[(gx >= 200) & (gx < 206)]).max() < 0.05, "no step at the seam"
assert abs((got - second)[gx > 265]).max() < 1e-9, "far from it the second is itself"
assert abs(np.diff(got - hill, axis=1)).max() < 0.04, "and nothing sudden between"
assert 0.45 < told[0]["filled"] < 0.55 and 0.3 < told[0]["seam"] < 0.55, told
refuses("same datum", lambda: ground.join([first, hill - 40], 2.0))
refuses("no data in the models", lambda: ground.join([first, np.where(gx < 300, hill, np.nan)], 2.0))
refuses("meets none", lambda: ground.join([first, np.where(gx > 250, hill, np.nan)], 2.0))
assert (ground.join([hill], 2.0)[0] == hill).all()
print("GROUND OK, one ground out of two models")

try:
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.warp import transform
except ImportError:
    print("SKIP height model: rasterio is not installed")
    sys.exit()

# The same beach as a map of one metre in UTM. North is up there, and 1 degree is not as wide as it is high.
frame = {"at": [-118.6, 34.03], "is": [160, 40], "metres": [92270, 110920]}
with tempfile.TemporaryDirectory() as work:
    e, n = (v[0] for v in transform("EPSG:4326", "EPSG:26911", [-118.6], [34.03]))
    across = np.arange(400)
    down = np.arange(400)[:, None]
    model = Path(work) / "model.tif"

    def write(data):
        with rasterio.open(model, "w", driver="GTiff", width=400, height=400, count=1, dtype="float32", crs="EPSG:26911", nodata=-9999,
                           transform=from_origin(e - 200, n + 200, 1, 1)) as out:
            out.write(data.astype("f4"), 1)

    # Its row 200 is z = 40, where the water stands. It rises to the east a little.
    whole = 0.05 * (across - 200) - (down - 200) / 10 + 0.8
    write(np.broadcast_to(whole, (400, 400)))
    plan = Path(work) / "plan.json"
    said = {"model": str(model), "frame": frame, "grid": grid, "water": 0.8}
    plan.write_text(json.dumps(said))
    out = Path(work) / "out.npz"
    subprocess.run([sys.executable, ROOT / "tools/measuring/ground.py", plan, out], check=True)
    got = np.load(out)
    assert got["height"].shape == got["shore"].shape == (41, 31)
    # UTM is turned against north by a degree or so here, and its metre is a little short.
    want = 0.8 + 0.05 * (x[None] - 160) - (z[:, None] - 40) / 10
    assert abs(got["height"] - want).max() < 0.35, abs(got["height"] - want).max()
    edge = got["shore"][:, 15]
    assert np.sign(edge[z < 36]).max() == -1 and np.sign(edge[z > 44]).min() == 1, edge
    refuses("out of the model", lambda: ground.ground({**said, "grid": {**grid, "at": [900, 0]}}))
    hole = np.array(np.broadcast_to(whole, (400, 400)))
    hole[190:210, 190:210] = -9999
    write(hole)
    refuses("no data", lambda: ground.ground(said))
    # The same hole, and a second model that knows what is there.
    other = Path(work) / "other.tif"
    first_model, model = model, other
    write(np.broadcast_to(whole + 0.3, (400, 400)))
    model = first_model
    mended = ground.ground({**said, "model": [str(model), str(other)]})
    # Ten metres into the hole the second model has a little of its own height back.
    assert abs(mended["height"] - got["height"]).max() < 0.04, abs(mended["height"] - got["height"]).max()

    # Plants are no ground: sheets that say different things about one place are laid down as they are, and what none of them knows is bare. Ground still has to fit.
    write(hole)
    far = Path(work) / "far.tif"
    first_model, model = model, far
    high = np.array(np.broadcast_to(whole + 18, (400, 400)))
    high[195:205, 195:205] = -9999
    write(high)
    model = first_model
    two = {**said, "model": [str(model), str(far)], "else": 0}
    refuses("off at the seam", lambda: ground.ground(two))
    laid = ground.ground({"model": two["model"], "frame": frame, "grid": grid, "fit": False, "else": 0})
    # Who saw what: a hole in the first is filled by the second, and beyond both nobody knows.
    assert set(np.unique(laid["source"])) == {-1, 0, 1} and (laid["height"][laid["source"] < 0] == 0).all(), np.unique(laid["source"])
    laid = laid["height"]
    assert laid[20, 15] == 0 and abs(laid[19, 13] - got["height"][19, 13] - 18) < 0.4 and abs(laid[5, 5] - got["height"][5, 5]) < 0.01, (laid[20, 15], laid[19, 13])
    # A sheet that knows nothing here changes nothing, first or last.
    write(np.full((400, 400), -9999.0))
    model, empty = Path(work) / "empty.tif", model
    empty.rename(model)
    model = first_model
    write(hole)
    one = ground.ground({**said, "else": 0})["height"]
    for order in ([model, Path(work) / "empty.tif"], [Path(work) / "empty.tif", model]):
        assert np.array_equal(ground.ground({**said, "model": [str(m) for m in order], "else": 0})["height"], one)
    refuses("no data", lambda: ground.ground({"model": two["model"], "frame": frame, "grid": grid, "fit": False}))

    # A photograph whose pixels are counted in degrees.
    from tools.measuring import aerial
    shot = Path(work) / "shot.tif"
    with rasterio.open(shot, "w", driver="GTiff", width=64, height=64, count=3, dtype="uint8", crs="EPSG:4326", transform=from_origin(-118.6 - 32 / 92270, 34.03 + 32 / 110920, 1 / 92270, 1 / 110920)) as d:
        d.write(np.stack([np.tile(np.arange(64) * 3 + 20, (64, 1))] * 3).astype("u1"))
    seen = aerial.photograph({"photo": str(shot), "frame": frame, "area": {"at": [152, 32], "size": [16, 16]}, "step": 2})
    assert seen.shape == (8, 8, 3) and np.abs(seen[4, :, 0] - (20 + 3 * (np.arange(8) * 2 + 24.5))).max() <= 1, seen[4, :, 0]

    # The open sea has no photograph. It takes the colour of the water beside it, and land without one is refused: with a sea in the east, and in the south.
    def coast(out_, across, land):
        """A photograph that ends 32 m from the middle, water from 20 m on, and a heights file that says so, or that what lies outside is land."""
        far_ = np.arange(-32, 32) + 0.5
        tone = np.where(far_ > 20, 40, 200) + (np.arange(64) == 58) * 90
        tone = np.tile(tone, (64, 1)) if across else np.tile(tone[:, None], (1, 64))
        with rasterio.open(out_ / "coast.tif", "w", driver="GTiff", width=64, height=64, count=3, dtype="uint8", crs="EPSG:4326", transform=from_origin(-118.6 - 32 / 92270, 34.03 + 32 / 110920, 1 / 92270, 1 / 110920)) as d:
            d.write(np.stack([tone, tone + 5, tone + 10]).astype("u1"))
        gx, gz = np.meshgrid(np.arange(-40, 81, 2.0), np.arange(-40, 81, 2.0))
        high = np.where((gx if across else gz) > 20, -3.0, 4.0)
        if land: high[45:, 45:] = 9
        np.savez(out_ / "coast.npz", height=high, at=np.array([160.0 - 40, 40.0 - 40]), step=2.0)
        return {"photo": str(out_ / "coast.tif"), "frame": frame, "area": {"at": [140, 20], "size": [72, 40] if across else [40, 72]}, "step": 1, "sea": {"heights": str(out_ / "coast.npz"), "water": 0.5}}

    def unknown(plan):
        try: aerial.photograph(plan)
        except SystemExit as wrong: assert "No photograph knows" in str(wrong)
        else: raise AssertionError("ground that nobody photographed was made up")
    for east_ in (True, False):
        plan = coast(Path(work), east_, False)
        got_ = aerial.photograph(plan)
        got_ = got_ if east_ else got_.swapaxes(0, 1)
        assert (got_[:, 56:] == (40, 45, 50)).all() and (got_[:, 2:36, 0] == 200).all(), "the open sea has another colour than the water beside it"
        unknown({k: v for k, v in plan.items() if k != "sea"})
        # Land in one corner outside of the photograph.
        unknown({**coast(Path(work), east_, True), "area": {"at": [140, 20], "size": [72, 72]}})

    # Archives in the network drop a call now and then. Heights and photographs are asked for again, and where none ever comes the error stands.
    from shutil import copy
    from tools.measuring import network
    network.WAIT, network.NETWORK["GDAL_HTTP_RETRY_DELAY"] = 0.05, "0.05"
    copy(model, Path(work) / "heights.tif")
    copy(shot, Path(work) / "never.tif")
    with subprocess.Popen([sys.executable, ROOT / "tests/moody.py", work, "sign.json=2", "shot.tif=2", "heights.tif=2", "never.tif=1000"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
        there = f"http://127.0.0.1:{int(server.stdout.readline())}/"
        ask = {"photo": there + "shot.tif", "frame": frame, "area": {"at": [152, 32], "size": [16, 16]}, "step": 2}
        # The key to an archive is asked for over the same network.
        (Path(work) / "sign.json").write_text(json.dumps({"token": "sesame=1"}))
        assert np.array_equal(aerial.photograph({**ask, "sign": there + "sign.json"}), seen), "a dropped call changed the photograph"
        assert np.array_equal(ground.ground({**said, "else": 0, "model": "/vsicurl/" + there + "heights.tif"})["height"], one), "a dropped call changed the heights"
        try: aerial.photograph({**ask, "photo": there + "never.tif"})
        except OSError: pass
        else: raise AssertionError("a photograph that never came was taken")
        server.stdin.close()
    tried = []

    def gone():
        tried.append(1)
        raise OSError("no such file")
    try: network.patiently(gone, "/here/gone.tif")
    except OSError: assert len(tried) == 1, "it waits for a file of this computer"

    # What a model says about itself: a scale, a unit, a mask in a file beside it.
    from rasterio.enums import MaskFlags

    few = {"at": [130, 10], "step": 1, "size": [30, 30]}
    fx, fz = ground.points(few)
    plain = Path(work) / "plain.tif"

    def model_of(data, path=plain, nodata=None, mask=None, dtype="float32", **about):
        with rasterio.open(path, "w", driver="GTiff", width=400, height=400, count=1, dtype=dtype, crs="EPSG:26911", nodata=nodata,
                           transform=from_origin(e - 200, n + 200, 1, 1)) as out:
            out.write(np.broadcast_to(data, (400, 400)).astype(dtype), 1)
            for name, value in about.items():
                setattr(out, name, (value,))
            if mask is not None:
                out.write_mask(mask)
        return str(path)

    assert np.allclose(ground.sample(model_of(10, scales=0.1, offsets=-2.0), frame, fx, fz), -1)
    assert np.allclose(ground.sample(model_of(10, units="ft"), frame, fx, fz), 3.048)
    refuses("heights in", lambda: ground.sample(model_of(10, units="fathom"), frame, fx, fz))
    holed = np.full((400, 400), 255, "u1")
    holed[180:205, 180:205] = 0
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=False):
        beside = model_of(np.where(holed, 5, 9999), Path(work) / "beside.tif", mask=holed)
    assert Path(beside + ".msk").exists()
    with rasterio.open(beside) as d:
        assert MaskFlags.per_dataset in d.mask_flag_enums[0]
    refuses("no data", lambda: ground.sample(beside, frame, fx, fz))

    # A grid far coarser than the model, on a slope: no shift anywhere, and a hole under a point is seen.
    wide = {"at": [10, -100], "step": 20, "size": [15, 14]}
    wx, wz = ground.points(wide)
    slope = across + 0.5
    col = [transform("EPSG:4326", "EPSG:26911", [-118.6 + (v - 160) / 92270], [34.03 - (wz[0] - 40) / 110920])[0][0] - e + 200 for v in wx]
    got = ground.sample(model_of(slope), frame, wx, wz)
    assert abs(got[0] - col).max() < 0.02, got[0] - col
    gap = np.array(np.broadcast_to(slope, (400, 400)))
    gap[190:215, 190:215] = -9999
    refuses("no data", lambda: ground.sample(model_of(gap, nodata=-9999), frame, wx, wz))
    # Of every 16 pixels one is there: too little, however the model says so. Twelve are enough, and their mean is of them alone.
    for some, enough in ((1, False), (12, True)):
        here = np.zeros((4, 4), bool)
        here.flat[:some] = True
        here = np.tile(here, (100, 100))
        with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=False):
            ways = [model_of(np.where(here, 7, -9999), nodata=-9999), model_of(np.where(here, 7, np.nan)),
                    model_of(np.where(here, 7, 500), Path(work) / f"few{some}.tif", mask=here.astype("u1") * 255),
                    model_of(np.where(here, 7, 500), Path(work) / f"ones{some}.tif", mask=here.astype("u1"))]
        for way in ways:
            if enough:
                assert np.allclose(ground.sample(way, frame, wx, wz), 7), way
            else:
                refuses("no data", lambda: ground.sample(way, frame, wx, wz))
    whole_numbers = ground.sample(model_of(across, dtype="int16"), frame, wx, wz)
    assert abs(whole_numbers[0] - (np.array(col) - 0.5)).max() < 0.02, whole_numbers[0] - col
    # Near the edge a coarse grid is right or refused, never shifted.
    right = 0
    for shift in range(0, 60, 3):
        near = np.arange(12) * 20.0 + 160 - 200 - 6 + shift
        try:
            got = ground.sample(model_of(slope), frame, near, wz)
        except ValueError as wrong:
            assert "out of the model" in str(wrong), wrong
            continue
        want = [transform("EPSG:4326", "EPSG:26911", [-118.6 + (v - 160) / 92270], [34.03 - (wz[0] - 40) / 110920])[0][0] - e + 200 for v in near]
        assert abs(got[0] - want).max() < 0.02, (shift, got[0] - want)
        right += 1
    assert 10 < right < 20, right
    # Up to the edge of the model, and not over it.
    rows = np.array([20.0, 21.0])
    first = transform("EPSG:4326", "EPSG:26911", [-118.6 - 199 / 92270] * 2, [34.03 + 20 / 110920, 34.03 + 19 / 110920])[0]
    first = 160 - 199 - (min(first) - e + 200) + 0.1  # a tenth of a metre inside the model, nearer than the middle of its first cell
    assert abs(ground.sample(model_of(7), frame, first + np.arange(3), rows) - 7).max() < 1e-6
    refuses("out of the model", lambda: ground.sample(model_of(7), frame, first - 0.5 + np.arange(3), rows))
# A road built anew since the survey, cut into a hill that rises by one in two. North and south of it, on another scale of degrees, and drawn either way.
for at, (east, north), turn in (((-121.5, 36.0), (90164.0, 110959.0), 1), ((9.0, 61.2), (53700.0, 111400.0), -1)):
    frame = {"at": list(at), "is": [40, -20], "metres": [east, north]}
    x, z = np.arange(-200, 201, 2.0), np.arange(-200, 201, 2.0)
    hill = lambda x, z: 100 + 0.5 * np.maximum(z, 0) - 0.8 * np.maximum(-z, 0) + 0.05 * x
    gx, gz = np.meshgrid(x, z)
    # Its middle lies 30 m up the old hill, at the height the old road has beside it.
    line = [[at[0] + (v - 40) / east, at[1] - (30 + 20) / north, 100 + 0.05 * v] for v in (-100, 0, 100)][::turn]
    far_off = {"line": [[a + 1, b, y] for a, b, y in line], "cut": 1.0}
    new = ground.dug(hill(gx, gz), x, z, frame, [{"line": line, "half": 8, "cut": 0.75, "reach": 150}, far_off])
    on = lambda v, w: float(new[np.searchsorted(z, w), np.searchsorted(x, v)])
    for v in (-80, 0, 80):
        assert abs(on(v, 30) - 100 - 0.05 * v) < 0.01 and abs(on(v, 24) - 100 - 0.05 * v) < 0.01, "the new road is not as low as told"
        assert abs(on(v, 48) - (100 + 0.05 * v + 0.75 * 10)) < 0.01, "its slope is not as steep as told"
        assert on(v, -40) == hill(v, -40) and on(v, 160) == hill(v, 160) and on(v, 0) == hill(v, 0), "ground is gone that nobody touched"
    assert (new <= hill(gx, gz)).all() and new[0, 0] == hill(-200, -200) and np.abs(np.diff(new, axis=0)).max() < 4, "a step where the new slope ends"
    refuses("does not meet the old hill", lambda: ground.dug(hill(gx, gz), x, z, frame, [{"line": line, "half": 8, "cut": 0.4, "reach": 60}]))
# A road that turns back 40 m above itself: its lower arm cuts into the slope of the upper one, whichever comes first in the line, and both lie as told.
frame, (gx, gz) = {"at": [0.0, 0.0], "is": [0, 0], "metres": [100000.0, 100000.0]}, np.meshgrid(x, z)
bend = [[u / 1e5, -v / 1e5, y] for u, v, y in ((-100, 0, 100), (100, 0, 112), (100, 40, 114), (-100, 40, 124))]
low, high = (ground.dug(np.full(gx.shape, 130.0), x, z, frame, [{"line": line, "half": 8, "cut": 0.75}]) for line in (bend, bend[::-1]))
assert np.abs(low - high).max() < 1e-6, "which arm is dug first makes another hill"
# Nor does rounding, where a point of the grid lies just at the edge of the bed.
edge = [[a / 1e5, -b / 1e5, y] for a, b, y in ((-98, -36, 100), (62, 84, 115), (80, 60, 117), (-80, -60, 132))]
u, v = np.arange(-160.0, 161, 2), np.arange(-160.0, 161, 2)
one, two = (ground.dug(np.full((len(v), len(u)), 140.0), u, v, frame, [{"line": some, "half": 8, "cut": 0.75}]) for some in (edge, edge[::-1]))
assert np.abs(one - two).max() < 1e-6, ("rounding makes another hill", np.abs(one - two).max())
on = lambda v, w: float(low[np.searchsorted(z, w), np.searchsorted(x, v)])
for v in (-60, 0, 60): assert abs(on(v, 0) - 106 - 0.06 * v) < 0.01 and abs(on(v, 40) - 119 + 0.05 * v) < 0.01, ("a road above another one is gone", v, on(v, 0), on(v, 40))
assert np.abs(np.diff(low[(z > 8) & (z < 32)], axis=0)).max() < 1.6 and abs(on(0, 20) - (106 + 0.75 * 12)) < 0.1, "a cliff between two arms of one road"
print("GROUND OK, a height model")
