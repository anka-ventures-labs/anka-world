# Trees out of the points of a laser, in two invented places that have nothing in common: python3 tests/laser_trees.py [WORK]
#   bluff   a road below a slope of two in three, a metre a cell, in the northern hemisphere, a hazy photograph
#   park    level ground far from any sea on a grid that starts elsewhere, with a road across it the other way, half as many echoes
# In both stand palms, narrow cypresses, a hedge, a wood, round trees, one against a wall and one beside the road. Nothing here asks a server.
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE)]
from tools.landscape import growth, ways
from tools.landscape.colour import linear, shown
from tools.measuring import canopy

PALM, NARROW, ROUND = "palm", "narrow", "round"
LEAF, ROAD = np.array([0.045, 0.065, 0.022]), 0.12          # how much of the light crowns and the road reflect


class Place:
    def __init__(self, name):
        self.bluff = name == "bluff"
        self.at, self.size = ((-120, -90), (241, 181)) if self.bluff else ((1000, 400), (221, 201))       # across, down
        self.lon, self.lat = (-118.7, 34.04) if self.bluff else (20.1, -33.9)
        self.metres = [111320 * math.cos(math.radians(self.lat)), 110900]
        self.cloud = None
        self.dense = 14 if self.bluff else 7
        x, z = self.at
        self.road = [(x - 40, z + 150), (x + 300, z + 150)] if self.bluff else [(x + 40, z - 40), (x + 40, z + 300)]
        own = lambda rows: [(x + a, z + b, *more) for a, b, *more in rows]
        self.palms = own([(100, 40, 14.0), (112, 60, 9.0), (150, 30, 20.0)])
        self.narrow = own([(180, 40, 7.0), (188, 60, 6.0)])
        self.round = own([(100, 100, 9.0, 4.0), (130, 95, 16.0, 5.0), (170, 110, 7.0, 3.5)])
        self.hedge = own([(k, 120) for k in range(100, 160, 1)])        # as high everywhere, so nothing in it is the highest
        self.house = [(x + 190, z + 100), (x + 206, z + 100), (x + 206, z + 112), (x + 190, z + 112)]
        self.beside = own([(188.4, 106, 8.0, 4.0)])[0]                  # more than a third of its crown lies over the house
        self.lanes = (x + 120, z + 141.5, 8.0, 4.5) if self.bluff else (x + 48.5, z + 120, 8.0, 4.5)

    def ground(self, x, z):
        if not self.bluff: return 310 + 0.01 * (x - self.at[0])
        return 3 + 0.67 * np.clip(self.at[1] + 130 - z, 0, None)

    def grown(self, x, z):
        """How high whatever stands there is, over the ground at its own foot, and that foot."""
        up, foot = np.zeros(len(x)), self.ground(x, z)
        def put(there, high, base):
            better = there & (high > up)
            up[better], foot[better] = high[better], base
        for px, pz, tall in self.palms:
            d = np.hypot(x - px, z - pz)
            put(d < 1.7, tall - 0.3 * d, self.ground(px, pz))
        for px, pz, tall in self.narrow:
            d = np.hypot(x - px, z - pz)
            put(d < 1.4, tall * (1 - 0.3 * d), self.ground(px, pz))
        for px, pz, tall, wide in [*self.round, self.beside, self.lanes]:
            d = np.hypot(x - px, z - pz) / wide
            put(d < 1, tall * (1 - 0.6 * d ** 2), self.ground(px, pz))
        for px, pz in self.hedge:
            put(np.hypot(x - px, z - pz) < 1.5, np.full(len(x), 5.0), self.ground(px, pz))
        return up, foot

    def fetch(self, address, boxes):
        """What lidar.fetch would bring of it."""
        assert address == "invented"
        (w, s, e, n), (east, north) = boxes[0], self.metres
        if self.cloud is None: self.cloud = self.flown()
        x, z, y, kind = self.cloud
        near = (x >= self.at[0] + (w - self.lon) * east) & (x <= self.at[0] + (e - self.lon) * east) & (z >= self.at[1] - (n - self.lat) * north) & (z <= self.at[1] - (s - self.lat) * north)
        return {"lon": self.lon + (x[near] - self.at[0]) / east, "lat": self.lat - (z[near] - self.at[1]) / north, "z": y[near], "kind": kind[near]}

    def flown(self):
        """Every echo of the place and of 40 m around it."""
        x0, z0, x1, z1 = self.at[0] - 40, self.at[1] - 40, self.at[0] + self.size[0] + 40, self.at[1] + self.size[1] + 40
        dice = np.random.default_rng(3)
        many = int((x1 - x0) * (z1 - z0) * self.dense)
        x, z = dice.uniform(x0, x1, many), dice.uniform(z0, z1, many)
        up, foot = self.grown(x, z)
        inside = (x > self.house[0][0]) & (x < self.house[2][0]) & (z > self.house[0][1]) & (z < self.house[2][1])
        # One echo in three comes through the leaves to the ground.
        through = (up == 0) | (dice.random(many) < 0.33) & ~inside
        y = np.where(through, self.ground(x, z), foot + up * np.where(dice.random(many) < 0.85, 1, dice.uniform(0.7, 1, many)))
        roof = inside & (up < 6)
        y[roof], through[roof] = self.ground(self.house[0][0], self.house[0][1]) + 6, False
        kind = np.where(through, 2, 1)
        # A bird, and noise that the survey itself calls so.
        x, z, y, kind = np.append(x, [x0 + 55, x0 + 59]), np.append(z, [z0 + 55, z0 + 59]), np.append(y, [y.max() + 300, y.max() + 40]), np.append(kind, [1, 18])
        return x, z, y, kind

    def photograph(self, file):
        """From above, through air that is grey-blue and stretched for the eye: crowns, one of them much paler than the rest, on dry ground."""
        across, down = self.size
        gx, gz = np.meshgrid(self.at[0] + np.arange(across) * 1.0, self.at[1] + np.arange(down) * 1.0)
        up, _ = self.grown(gx.ravel(), gz.ravel())
        up = up.reshape(gx.shape)
        true = np.where((up > 0)[..., None], LEAF, np.array([0.2, 0.15, 0.1]))
        a, b = map(np.array, self.road)
        off = np.abs(gz - a[1]) if self.bluff else np.abs(gx - a[0])
        true[off < 5] = ROAD
        true[(off >= 5) & (off < 7)] = 0.004           # a deep shadow, black but for the air
        x, z, _, wide = self.round[1]
        true[np.hypot(gx - x, gz - z) < wide] *= 2.2
        seen = true * 1.5 + np.array([0.02, 0.045, 0.05])
        Image.fromarray(np.rint(np.dstack([shown(seen), up > 0]) * 255).clip(0, 255).astype("u1")).save(file)


def check(name, work):
    place = Place(name)
    x0, z0 = place.at
    plan = {"survey": "invented", "frame": {"at": [place.lon, place.lat], "is": list(place.at), "metres": place.metres}, "grid": {"at": list(place.at), "step": 1, "size": list(place.size)}}
    height, ground, echoes = canopy.measure(plan, place.fetch)
    gx, gz = np.meshgrid(x0 + np.arange(place.size[0]) * 1.0, z0 + np.arange(place.size[1]) * 1.0)
    # The ground is the ground, also below trees, and what stands on it is measured from there: no seam between two squares, and no wood out of a bluff.
    assert np.isfinite(ground).all() and np.abs(ground - place.ground(gx, gz))[2:-2, 2:-2].max() < (1.4 if place.bluff else 0.2), ("the ground lies elsewhere", np.nanmax(np.abs(ground - place.ground(gx, gz))))
    up, _ = place.grown(gx.ravel(), gz.ravel())
    house = (gx > place.house[0][0] - 2) & (gx < place.house[2][0] + 2) & (gz > place.house[0][1] - 2) & (gz < place.house[2][1] + 2)
    near = np.zeros(gx.shape, bool)
    for px, pz, *more in [*place.palms, *place.narrow, *place.round, place.beside, place.lanes, *place.hedge]: near |= np.hypot(gx - px, gz - pz) < 7
    bird = height > 25
    assert height[~near & ~house].max() < 1.0 and not bird.any(), ("something stands on bare ground", height[~near & ~house].max(), int(bird.sum()))
    for px, pz, tall, *_ in [*place.palms, *place.round]:
        got = height[round(pz - z0) - 1:round(pz - z0) + 2, round(px - x0) - 1:round(px - x0) + 2].max()
        assert abs(got - tall) < 1.2 + (0.67 * 1.5 if place.bluff else 0), ("not as high as it is", px - x0, tall, got)
    assert echoes[round(place.round[0][1] - z0), round(place.round[0][0] - x0)] >= 1, "no echoes in a crown"
    # Only near a line, and the rest knows nothing.
    some = canopy.squares({**plan, "grid": {**plan["grid"], "size": [1000, 1000]}, "near": [[x0, z0], [x0 + 100, z0]], "reach": 50})
    assert len(some) == 1 and len(canopy.squares({**plan, "grid": {**plan["grid"], "size": [1000, 1000]}})) == 25, some

    np.savez(work / "high.npz", height=height, at=np.array(place.at, float), step=1.0)
    yes, no = work / "ground.npz", work / "map"
    np.savez(yes, height=place.ground(gx, gz), at=np.array(place.at, float), step=1.0)
    ways.drawn(no, yes, [place.house], [("primary", place.road)])
    place.photograph(work / "seen.png")
    grow = {"high": str(work / "high.npz"), "colour": str(work / "seen.png"), "area": {"at": [x0 - 0.5, z0 - 0.5]}, "pixel": 1, "map": str(work / "map"), "water": -9.0, "from": 3.2, "green": 0.12, "free": {"primary": 6}, "cliff": 4, "closed": True, "walls": 0.8,
            "trees": [{"kind": NARROW, "below": 8, "slender": 0.42, "keeps": True}, {"kind": PALM, "over": 8, "slender": 0.42, "keeps": True}, {"kind": "tall", "over": 12}, {"kind": "low"}]}
    sheet, packed, trees, low, _ = growth.growth(grow)
    assert sheet["columns"] == sheet["rows"] == 0 and sheet["scrub"] == [] and len(packed) == 24 * len(trees), "scrub where nobody asked for any"
    at = lambda px, pz, plan=trees: plan[np.hypot(plan[:, 0] - px, plan[:, 1] - pz).argmin()]
    for kind, rows in ((1, place.palms), (0, place.narrow)):
        for px, pz, tall in rows:
            one = at(px, pz)
            assert math.dist(one[:2], (px, pz)) < 1.6 and one[4] == kind and one[3] == 0 and one[5] == -1, ("not the tree that stands there", kind, tall, one)
    assert (trees[:, 4] == 1).sum() == len(place.palms) and (trees[:, 4] == 0).sum() == len(place.narrow), ("a piece of a wood is a palm", trees[trees[:, 4] < 2])
    for px, pz, tall, wide in place.round:
        one, mine = at(px, pz), (np.hypot(trees[:, 0] - px, trees[:, 1] - pz) < wide).sum()
        assert math.dist(one[:2], (px, pz)) < 2.3 and one[4] == (2 if tall > 12 else 3) and mine == 1, ("one tree is several, or another", tall, one, mine)
    # Along a hedge that is as high everywhere there are trees all the way, and none without the word.
    in_ = lambda t: t[(np.abs(t[:, 1] - z0 - 120) < 2.5) & (t[:, 0] > x0 + 99) & (t[:, 0] < x0 + 161)]
    hedge = np.sort(in_(trees)[:, 0])
    assert len(hedge) >= 8 and np.diff(hedge).max() < 12, ("holes in the hedge", hedge - x0)
    plain = growth.growth({**grow, "closed": False})[2]
    assert len(in_(plain)) < len(hedge), ("`closed` does nothing", len(in_(plain)), len(hedge))
    # A crown ends at the wall and before the lanes, or it is a pole.
    for free, off in ((False, 0.8), (True, None)):
        one = at(*(place.beside if not free else place.lanes)[:2])
        room = place.house[0][0] - one[0] + 0.8 + 1.0 if not free else abs(one[1] - z0 - 150 if place.bluff else one[0] - x0 - 40) - 6 + 1.2 + 1.0
        assert one[3] / 2 <= max(room, 0.12 * one[2]), ("a crown stands in a wall or over the lanes", free, one, room)
    assert at(*place.beside[:2], growth.growth({k: v for k, v in grow.items() if k != "walls"})[2])[3] > at(*place.beside[:2])[3] + 0.5, "`walls` does nothing"
    # Steep ground bears trees only where one says that it may.
    if place.bluff: assert len(growth.growth({**grow, "cliff": 0.5})[2]) < len(trees) / 2, "`cliff` does nothing"
    # A lot takes its share, always the same ones, whatever else changes.
    many = np.arange(4000.0)
    for share in (0.3, 0.7): assert abs((growth.lot(many, many * 3.1, 2) < share).mean() - share) < 0.03, "not that share"
    shared = growth.growth({**grow, "trees": [{"kind": "other", "share": 0.5}, *grow["trees"]]})[2]
    fewer = growth.growth({**grow, "trees": [{"kind": "other", "share": 0.5}, *grow["trees"]], "bare": [[*place.palms[0][:2], 4]]})[2]
    left = {tuple(r[:2]): r[4] for r in shared}
    assert 0 < (shared[:, 4] == 0).sum() < len(shared) and all(left[tuple(r[:2])] == r[4] for r in fewer if tuple(r[:2]) in left), "a tree changes its kind when another goes"
    # A crown is as bright and as green as it is, by the road beside it, and a pale one half as much paler. Without the word it is as the photograph has it.
    tone = lambda r: linear(np.array([int(r[5]) >> 16, int(r[5]) >> 8 & 255, int(r[5]) & 255]) / 255)
    lows = lambda rows: np.median([tone(r) for r in rows if r[5] >= 0 and r[4] == 3], 0)
    true = growth.growth({**grow, "asphalt": {"primary": ROAD}})[2]
    assert np.abs(lows(true) / LEAF - 1).max() < 0.35 and (true[:, :5] == trees[:, :5]).all(), ("crowns of another green", lows(true), LEAF)
    assert (lows(trees) / LEAF).min() > 1.7, ("the photograph is not hazy, so this tests nothing", lows(trees))
    pale = tone(at(*place.round[1][:2], true)) / lows(true)
    assert 1.2 < pale.mean() < 1.9, ("the pale one is like the rest, or paler than it is", pale)
    assert (true[true[:, 5] < 0][:, 4] < 2).all(), "a palm took the colour of the ground"
    # A road that is not there says nothing, and neither does a photograph without a shadow, in which the darkest are the trees themselves.
    bright = np.asarray(Image.open(work / "seen.png")).copy()
    bright[..., :3] = np.maximum(bright[..., :3], np.median(bright[bright[..., 3] > 0][:, :3], 0).astype("u1"))
    Image.fromarray(bright).save(work / "bright.png")
    for wrong, why in (({"asphalt": {"motorway": ROAD}}, "does not show"), ({"asphalt": {"primary": ROAD}, "colour": str(work / "bright.png")}, "no shadow")):
        try: growth.growth({**grow, **wrong})
        except SystemExit as no: assert why in str(no), no
        else: raise AssertionError(("trees took a colour from nothing", wrong))
    print(f"{name}: {len(trees)} trees where they stand, {len(hedge)} of them a hedge")


def seams():
    """Two squares know the same of the ground between them as one that holds both, however few echoes came from it."""
    dice = np.random.default_rng(4)
    # Ground was seen in patches up to 30 m apart, on a slope, with a wood over all of it.
    x, z = dice.uniform(-60, 460, 90000), dice.uniform(-60, 260, 90000)
    seen = (np.sin(x / 4.7) + np.sin(z / 5.3 + 1) > 1.35)
    y = 0.4 * x + np.where(seen, 0, 9 + 3 * np.sin(x / 7) * np.cos(z / 9))
    plan = lambda at, size: {"survey": "", "frame": {"at": [0, 0], "is": [0, 0], "metres": [1e5, 1e5]}, "grid": {"at": at, "step": 1, "size": size}}
    def fetch(_, boxes):
        w, s, e, n = (v * 1e5 for v in boxes[0])
        near = (x >= w) & (x <= e) & (-z >= s) & (-z <= n)
        return {"lon": x[near] / 1e5, "lat": -z[near] / 1e5, "z": y[near], "kind": np.where(seen[near], 2, 1)}
    whole, square = canopy.measure(plan([0, 0], [400, 200]), fetch), canopy.SQUARE
    canopy.SQUARE = 400.0
    try: one = canopy.measure(plan([0, 0], [400, 200]), fetch)
    finally: canopy.SQUARE = square
    assert len(canopy.squares(plan([0, 0], [400, 200]))) == 2 and (~np.isfinite(one[1])).mean() < 0.5
    assert all(np.array_equal(a, b, equal_nan=True) for a, b in zip(whole, one)), ("a seam", np.nanmax(np.abs(whole[0] - one[0])))
    # An echo right between two cells goes to the same one from either side, also where a square has an odd number of them.
    x, z, y, seen = np.array([201.0, 199.5, 198.0]), np.zeros(3), np.array([0.0, 10.0, 0.0]), np.array([True, False, True])
    wide = {**plan([0, 0], [134, 1]), "grid": {"at": [0, 0], "step": 3, "size": [134, 1]}}
    two = canopy.measure(wide, fetch)
    assert len(canopy.squares(wide)) == 2 and (two[0] > 5).sum() == 1, ("one echo in two cells", two[0][0, 64:69])


def shapes():
    """One broad crown is one tree, whichever its size, and a hedge that is as high everywhere is a row of them."""
    j, i = np.mgrid[0:120, 0:120]
    d = np.hypot(j - 60, i - 60)
    for tall, wide, rim in ((10, 8, 0.6), (10, 8, 0.9), (6, 5, 0.6), (18, 9, 0.6), (5, 4, 0.4), (25, 12, 0.7)):
        dome = np.where(d < wide, tall * (1 - rim * (d / wide) ** 2), 0)
        assert len(growth.crowns(dome, 1.0, 3.2, True)[0]) == 1, ("one tree is several", tall, wide, len(growth.crowns(dome, 1.0, 3.2, True)[0]))
    # Also one whose middle lies between four cells.
    d = np.hypot(j - 60.5, i - 60.5)
    for tall, wide, rim in ((9, 9, 0.6), (10, 8, 0.6), (7, 6, 0.5)): assert len(growth.crowns(np.where(d < wide, tall * (1 - rim * (d / wide) ** 2), 0), 1.0, 3.2, True)[0]) == 1, ("one tree is several", tall, wide)
    # A wood whose tops rise all the way to one end has trees everywhere.
    wood = np.where((np.abs(j - 60) <= 30) & (np.abs(i - 60) <= 30), 12 + 0.1 * (i - 60.0), 0)
    top = np.zeros(wood.shape, bool)
    top[tuple(growth.crowns(wood, 1.0, 3.2, True)[0].T)] = True
    far = growth.ndimage.distance_transform_edt(~top)[wood > 0]
    assert far.max() < 14 and (far > 8).mean() < 0.12, ("a clearing in a wood", far.max(), (far > 8).mean())
    for tall, broad in ((5, 3), (8, 4), (12, 5)):
        hedge = np.where((np.abs(j - 60) <= broad // 2) & (np.abs(i - 60) <= 30), float(tall), 0)
        at = growth.crowns(hedge, 1.0, 3.2, True)[0]
        gaps = np.diff(np.sort(np.concatenate([[30], at[:, 1], [90]])))
        assert len(at) >= 5 and gaps.max() < 12 and gaps[1:-1].min() >= 3 and (hedge[tuple(at.T)] > 0).all(), ("holes in a level hedge", tall, at[:, 1])
        assert len(growth.crowns(hedge, 1.0, 3.2)[0]) == 1, "without the word the old answer is another"


if __name__ == "__main__":
    seams()
    shapes()
    with tempfile.TemporaryDirectory() as own:
        for name in ("bluff", "park"):
            work = Path(sys.argv[1] if len(sys.argv) > 1 else own) / name
            work.mkdir(parents=True, exist_ok=True)
            check(name, work)
    print("LASER TREES OK")
