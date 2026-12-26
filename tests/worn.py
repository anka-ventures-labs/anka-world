"""tools/streets/worn.py on two invented roads: a bend with two lanes each way, cars, shadows, a slab and paint that lies 0.7 m beside the map's line;
and a narrow straight road without paint, photographed at 0.4 m a pixel, below the equator."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.measuring.along import along, left_of  # noqa: E402
from tools.streets import worn  # noqa: E402
from shapely.geometry import LineString  # noqa: E402

DICE = np.random.default_rng(3)


def srgb(light):
    light = np.clip(light, 0, 1)
    return np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055) * 255


def photographed(file, line, frame, step, draw, width):
    """A picture of the ground, north up, with the road that `draw(s, off)` says: light and warmth by the metre. Grass beyond."""
    (lon, lat), (fx, fz), (east, north) = frame["at"], frame["is"], frame["metres"]
    line = LineString(line)
    x0, z0, x1, z1 = line.bounds
    x0, z0, x1, z1 = x0 - 30, z0 - 30, x1 + 30, z1 + 30
    x, z = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(z0, z1, step) + step / 2)
    s = np.arange(0, line.length, 0.5)
    at, way = along(line, s)
    from scipy.spatial import cKDTree
    _, near = cKDTree(at).query(np.c_[x.ravel(), z.ravel()])
    d = np.c_[x.ravel(), z.ravel()] - at[near]
    along_ = (s[near] + (d * way[near]).sum(1)).reshape(x.shape)
    off = (d * left_of(way[near])).sum(1).reshape(x.shape)
    light, warm = draw(along_, off)
    grass = np.abs(off) > width
    rgb = np.stack([light * np.exp(warm / 2), light, light * np.exp(-warm / 2)], -1)
    rgb[grass] = np.array([0.1, 0.16, 0.05])
    rgb = np.clip(np.rint(srgb(rgb)), 1, 255).astype("u1")
    with rasterio.open(file, "w", driver="GTiff", width=x.shape[1], height=x.shape[0], count=3, dtype="uint8", crs="EPSG:4326", transform=from_origin(lon + (x0 - fx) / east, lat - (z0 - fz) / north, step / east, step / north)) as d:
        d.write(np.moveaxis(rgb, -1, 0))


def grain(shape): return ndimage.gaussian_filter(DICE.normal(0, 1, shape), 1.0) * 0.12


SHIFT = 0.7


def highway(s, off):
    """Tones against the lanes. The paint and all else lie SHIFT metres to the right of the map's line."""
    u = off + SHIFT
    tone = 1.0 + 0.0 * s
    tone[np.abs(u) > 9.4] = 1.2                                       # shoulders
    tone[(np.abs(np.abs(u) - 3.7) < 1.2)] = 0.86                      # the dark lanes
    tone[(np.abs(s - 80) < 2.5) & (np.abs(u - 6.5) < 1.2)] = 0.6      # a patch on the left
    tone[(np.abs(s - 150) < 0.5) & (u < -2.5) & (u > -8.5)] = 0.62    # a trench on the right
    tone[(np.abs(s - 200) < 9) & (u < -9.8)] = 1.6                    # a slab of concrete at the kerb
    tone *= np.exp(grain(s.shape))
    warm = np.zeros_like(tone)
    line = np.any([np.abs(u - k) < 0.08 for k in (9.2, -9.2)], 0) | (np.abs(np.abs(u) - 5.5) < 0.07) & (s % 14.6 < 3.7) | (np.abs(s - 60) < 0.25)
    tone[line] = 2.6
    yellow = np.abs(np.abs(u) - 1.9) < 0.12
    tone[yellow], warm[yellow] = 1.9, 1.3
    sheltered = (np.abs(s - 110) < 14) & (u < -4.5)                   # the shade of a house, over a trench of its own
    tone[(np.abs(s - 112) < 0.5) & (u < -5)] *= 0.72
    tone[sheltered] *= 0.1
    warm[sheltered] = -1.2
    for a, b in ((100, 7.3), (170, 11), (176.5, 11), (230, -3.7)):    # cars, each with a shadow to its right
        shade = (np.abs(s - a - 0.6) < 2.4) & (np.abs(u - b + 1.3) < 1.1)
        tone[shade], warm[shade] = tone[shade] * 0.1, -1.2
        car = (np.abs(s - a) < 2.3) & (np.abs(u - b) < 0.95)
        tone[car], warm[car] = 2.5, 0
        glass = (np.abs(s - a - 0.8) < 0.5) & (np.abs(u - b) < 0.8)
        tone[glass], warm[glass] = 0.2, -0.3
    return 0.3 * tone, warm


def lane(s, off):
    tone = np.exp(grain(s.shape)) * np.where(np.abs(off) < 1.2, 0.85, 1.05)
    tone[(np.abs(s - 60) < 5) & (off > 0)] = 0.6
    car = (np.abs(s - 30) < 2.3) & (np.abs(off + 1.5) < 0.95)
    tone[car] = 2.6
    return 0.25 * tone, np.zeros_like(tone)


def tones(folder):
    from PIL import Image
    facts = json.loads((folder / "worn.json").read_text())
    whole = np.asarray(Image.open(folder / "worn.webp").convert("L")).astype(float) / 128
    layers = whole.reshape(facts["layers"], -1, whole.shape[1])
    own = whole.shape[1] - 2 * facts["pad"]
    flat = np.concatenate([one[:, facts["pad"]:facts["pad"] + own] for one in layers], 1)[:, :round(facts["long"] / facts["step"])]

    def mean(a, b, right, left):
        rows = [round((facts["wide"] - v) / facts["step"]) for v in (left, right)]
        return flat[rows[0]:rows[1], round((a - facts["from"]) / facts["step"]):round((b - facts["from"]) / facts["step"])].mean()
    return facts, layers, flat, mean


def run(plan, folder, good=True):
    (folder / "plan.json").write_text(json.dumps(plan))
    done = subprocess.run([sys.executable, "-m", "tools.streets.worn", str(folder / "plan.json"), str(folder / "out")], cwd=ROOT, capture_output=True, text=True)
    assert (done.returncode == 0) == good, done.stdout + done.stderr
    return done.stdout + done.stderr


with tempfile.TemporaryDirectory() as spare:
    work = Path(spare)
    turn = np.linspace(0, 0.9, 60)
    bend = [[300 * float(np.sin(t)), -300 * (1 - float(np.cos(t)))] for t in turn]
    frame = {"at": [-118.6, 34.0], "is": [0, 0], "metres": [92300, 110900]}
    # Two sheets edge to edge, as a survey hands them out.
    photographed(work / "whole.tif", bend, frame, 0.1, highway, 14)
    with rasterio.open(work / "whole.tif") as d:
        got, half = d.read(), d.width // 2
        for name, a, b in (("west.tif", 0, half), ("east.tif", half, d.width)):
            with rasterio.open(work / name, "w", driver="GTiff", width=b - a, height=d.height, count=3, dtype="uint8", crs=d.crs, transform=d.transform * rasterio.Affine.translation(a, 0)) as e: e.write(got[:, :, a:b])
    plan = {"about": "invented", "photo": {"photo": [str(work / "west.tif"), str(work / "east.tif")], "frame": frame}, "line": bend, "span": [5, 265], "wide": 12.8, "step": 0.1, "paint": [9.2, 1.9, -1.9, -9.2], "kerb": 12.4, "lanes": [-9, 9]}
    said = run(plan, work)
    facts, layers, flat, mean = tones(work / "out")
    assert facts["long"] == 260 and facts["from"] == 5 and facts["layers"] == 2 and 0.5 < facts["seen"] < 0.95, facts
    assert "sideways by up to 0.7" in said or "sideways by up to 0.8" in said, said
    lanes = mean(20, 55, 2.7, 4.7)
    assert mean(20, 55, -0.8, 0.8) > lanes * 1.1 and mean(20, 55, 9.8, 12) > lanes * 1.28, "the dark lanes and the light shoulder"
    assert mean(78.2, 81.8, 5.6, 7.4) < 0.72 * mean(86, 94, 5.6, 7.4), "the patch on the left has gone"
    assert mean(149.7, 150.3, -8.2, -2.8) < 0.76 * mean(140, 146, -8.2, -2.8), "the trench on the right has gone"
    assert mean(194, 206, -12, -10.4) > 1.2 * mean(170, 185, -12, -10.4), "the slab has gone"
    assert mean(111.8, 112.2, -8.4, -6) < 0.92 * mean(115, 119, -8.4, -6), "what lies in the shade cannot be read"
    # Neither paint nor car nor shadow: all that is left is as light as roads are.
    assert flat.min() > 0.4 and flat.max() < 1.9, (flat.min(), flat.max())
    for a, b in ((100, 7.3), (170, 11), (230, -3.7), (110, -7)):
        assert abs(mean(a - 2, a + 2, b - 0.8, b + 0.8) / mean(a - 14, a + 14, b - 0.8, b + 0.8) - 1) < 0.12, f"something is left of what stood at {a}"
    # Each layer holds the beginning of the next.
    assert np.abs(layers[0][:, -2 * facts["pad"]:] - layers[1][:, :2 * facts["pad"]]).mean() < 0.03, "the layers do not meet"
    # A second run needs no photograph.
    for name in ("west.tif", "east.tif"): (work / name).rename(work / (name + ".away"))
    again = run(plan | {"hide": [[95, 105, -9, 9]]}, work)
    assert "55%" not in again and json.loads((work / "out/worn.json").read_text())["seen"] < facts["seen"], "hide has no effect"
    (work / "east.tif.away").rename(work / "east.tif")
    assert "along the road" in run(plan | {"photo": {"photo": str(work / "east.tif"), "frame": frame}}, work, False), "a photograph that ends too early is taken"
    (work / "west.tif.away").rename(work / "west.tif")
    assert "11.2" in run(plan | {"paint": [6.9, -4.1, 11.2]}, work, False), "lines that are not there are found"
    # A road without a line in it, however yellow, and one that nobody can see.
    strip = np.full((256, 1200, 3), (250, 220, 207), "u1")
    for colour, words in (((250, 220, 207), {"paint": [3, -3]}), ((40, 40, 40), {})):
        try: worn.bare(*(lambda c, m, i: (c, i))(*worn.straightened(np.full_like(strip, colour), words, 0.1, 12.8)), words, 0.1, 12.8, 0)
        except SystemExit as why: assert "not in this photograph" in str(why) or "no road in the light" in str(why), why
        else: raise AssertionError(f"a sheet of {colour} is taken for a road with {words}")
    # What the shift brings in from beyond the photograph has not been seen.
    lined = np.full((256, 1200, 3), 120, "u1")
    for at in (3, -3): lined[round((12.8 - at + 1) / 0.1) - 1:round((12.8 - at + 1) / 0.1) + 1] = 250
    _, moved, inside = worn.straightened(lined, {"paint": [3, -3]}, 0.1, 12.8)
    assert abs(abs(moved[600]) - 1) < 0.11 and (~inside[:, 600]).sum() in (9, 10, 11), (moved[600], (~inside[:, 600]).sum())
    assert "The line is" in run(plan | {"span": [5, 900]}, work, False), "a span longer than the line"

    # Sheets that meet leave a hair, straight or aslant. A gap is a gap whichever way it runs.
    from tools.measuring.aerial import photograph
    here = {"at": [-118.6, 34.0], "is": [0, 0], "metres": [92300, 110900]}
    for wide_, aslant, good in ((1, 0, True), (2, 0, True), (3, 0, False), (1, 1, True), (4, 1, False)):
        ground = np.full((3, 64, 64), 90, "u1")
        for row in range(64): ground[:, row, 20 + aslant * row // 2:20 + aslant * row // 2 + wide_] = 0
        with rasterio.open(work / "gap.tif", "w", driver="GTiff", width=64, height=64, count=3, dtype="uint8", crs="EPSG:4326", transform=from_origin(-118.6, 34.0, 1 / 92300, 1 / 110900)) as d: d.write(ground)
        try: got = photograph({"photo": str(work / "gap.tif"), "frame": here, "area": {"at": [4, 4], "size": [52, 52]}, "step": 1, "bands": [1, 2, 3]})
        except SystemExit: got = None
        assert (got is not None) == good and (got is None or (got == 90).all()), f"a gap {wide_} wide, aslant {aslant}: {'taken' if got is not None else 'refused'}"

    south = {"at": [146.8, -41.4], "is": [500, 500], "metres": [83500, 111000]}
    straight = [[400, 520], [560, 450]]
    photographed(work / "lane.tif", straight, south, 0.4, lane, 4)
    run({"photo": {"photo": str(work / "lane.tif"), "frame": south}, "line": straight, "wide": 3.6, "step": 0.4, "lanes": [-3, 3]}, work)
    facts, layers, flat, mean = tones(work / "out")
    assert facts["layers"] == 1 and mean(57, 63, 0.6, 2.8) < 0.8 * mean(80, 120, 0.6, 2.8) and mean(29, 31, -2.2, -0.8) < 1.35, "the coarse photograph"
print("worn ok")
