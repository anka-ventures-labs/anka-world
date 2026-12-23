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
print("GROUND OK, a height model")
