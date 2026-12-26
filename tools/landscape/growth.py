"""What grows on open ground, out of a survey and a photograph: python3 -m tools.landscape.growth PLAN.json OUT

A laser that flew over a hill saw the tops of its plants as well as the ground between them. Every crown that stands out becomes a tree of its real height in its
real place. Scrub, too fine for that, becomes a map of how high it stands, and planting/thicket.gd grows a bush in each cell of it. Both take their tone from the photograph.

  high     how high plants stand, made by tools/measuring/canopy.py out of the points of a survey, or by tools/measuring/ground.py from a "3dep-lidar-hag" sheet: the .npz with its `at` and `step`. Put right by crags.py, or the tips of rocks bear trees
  colour   the picture made by tools/landscape/colour.py, with `area` and `pixel` metres
  map      the folder of the streets, with heights.npz and changes.json. Nothing grows on a road, a bridge or in a house
  water    height of still water
  cliff    how steep, as rise over run, a place is where nothing higher than a bush is believed, 1.0. Heights from tools/measuring/canopy.py are measured from the ground right below, so 3 or more is right for them
  free     metres beside the middle of each kind of road where nothing grows, {"primary": 5.0}, and 3 beside others
  bridges  metres beside the middle of a bridge, 14: a laser takes its deck for the tops of trees
  green    how green a place has to be in the photograph for a plant to stand there, 0.12
  closed   true: trees also where crowns stand closed and none is the highest, such as along a hedge. A crown far broader than high with a flat top passes for several. Else there are only those with a top of their own, false
  walls    metres that crowns may reach over a house, 1.5. Without this word they reach as far as the laser saw them, through its walls as well
  trimmed  metres that crowns and bushes may reach into what `free` keeps beside a road, 1.2. A tree that stands there is drawn as narrow as that, since somebody cuts what hangs over the lanes
  falls    a file of falls.py. No plant stands in the water, nor where it lands and runs off
  beaches  true: what the map calls a beach has no scrub and no floor of a wood, though crowns may hang over it. false
  bare     [[x, z, metres], ...]: round places where no plant stands, though the laser says so. It takes a pole for a tree, and a tree may be gone
  galleries  files of streets/gallery.py. No plant stands on such a roof or in what is below it, which a laser takes for a wood
  fill     metres that plants stand high where the photograph is as green as `lush` (0.3) and the laser saw none: it does not tell a knee-high plant from the ground. 0 for none
  from     the height at which a plant is a tree, 3 metres
  trees    kinds, the first whose rule holds: [{"kind": "redwood", "over": 15}, {"kind": "cypress", "shore": 300, "dark": 0.3}, {"kind": "alder"}]
           `over` metres high, `below` so many, `shore` metres from the water at most, `dark` in the photograph. `lifted`: its boughs begin so high that it may hang over a road.
           `slender`: 0.4 for one that is seen past at 0.2 of its height from the stem to three sides of four, as a palm is, or a narrow cypress. A piece of a wood is not, however small. It wants a `step` of 1.
           `share`: that much of all that the rule holds for, by lot, but always the same ones. For kinds that nothing here tells apart: how many of each there are is known to whoever counts them.
           `keeps`: true for a kind whose breadth and green are its own. A palm is as broad as palms are, and from above a photograph shows the ground through it
           `litter`: [0.53, 0.40, 0.27], the colour in even light of what lies below it, from a photograph of such a wood. Without it the ground there is like that around
  asphalt  {"primary": 0.12}: how much of all light the lanes of such roads reflect, 0.10 to 0.15 for old asphalt. A photograph was taken through kilometres of air and stretched for the eye: crowns are twice
           as bright in it as they are, and grey. The darkest that is in it is the air, and the road says how bright the rest is. Of what crowns still differ, half is light and shade, which a game has of its
           own. For photographs as they come. What colour.py made is right already. Only trees take it
  scrub    [{"kind": "coyote"}, {"kind": "sage"}]: the second where the photograph is grey. Without this word only the trees are written, for a place whose scrub comes from elsewhere
  under    {"kinds": ["fern"], "share": 0.4, "high": [0.4, 0.9]}: what grows below the trees, on that share of the ground there, in drifts, and more of it where a slope looks north
           (`south`: true turns that round). Neither laser nor photograph sees through a wood, so where they stand is a guess. Which plants do is known to whoever counts them: SOURCES.md

A photograph shows a wood from above: dark crowns, and their shadows beside them. A game that draws the trees would have both twice, and the ground beneath would be black. So `floor.webp`,
beside OUT, says what the ground is like there: alpha is how much of it crowns and their shadows hide, and its colour that of the open ground around, for nobody has seen it.

OUT.json names the files and says how to read them. OUT.bin, deflated: one byte a cell for the scrub, in steps of 2 cm, 0 where none is; then for every second cell
red, green and blue as the photograph has them and the share of the second kind; then the trees as float32 x, z, height, breadth as it is drawn, number of the kind, tone.
With `under` one byte for every second cell follows: how much of it is covered. In files of version 1 the breadth was that seen from above, and the game made it broader.
Needs numpy, scipy, shapely and Pillow.
"""
import json
import math
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from ..polyhaven import told
from ..streets.build import surveyed
from ..streets.gallery import stands
from ..streets.ground import Slope
from .colour import linear, shown
from .ways import beyond, bridged, under

# Half as broad as it is high at most: growth.gd, scrub(), with the highest and the broadest of its dice.
BUSH = 0.5 * 1.25 * 1.5 * 1.25
LEAST = 0.5 * 1.25 * 2.1       # metres. No bush is drawn narrower than that to either side, with the broadest of its dice
JITTER = 0.475                 # of a cell, to either side of its middle


def greens(picture, colour, lanes, reflects):
    """Colours of crowns, as bytes of one number, as bright as they are: beside lanes that reflect so much of all light, in a photograph (red, green, blue, 0 to 1) with air in it."""
    if not len(colour): return colour
    if lanes.sum() < 20: raise SystemExit("`asphalt` names roads that the picture does not show")
    seen = linear(np.stack([colour // 65536, colour // 256 % 256, colour % 256], 1) / 255)
    air = np.percentile(linear(picture[::3, ::3].reshape(-1, 3)), 0.5, axis=0)
    road = np.median(linear(picture[lanes]), axis=0) - air
    if road.min() < 0.02: raise SystemExit("Those roads are as dark as the darkest there is: no asphalt, or in the shade")
    if (np.median(seen, axis=0) - air < 0.05 * road).any(): raise SystemExit("The photograph has no shadow in it that is darker than the trees, so nothing says how much of it is air")
    seen = np.maximum(seen - air, 1e-4) * reflects / road
    seen = np.sqrt(seen * np.median(seen, axis=0))
    return np.rint(np.clip(shown(seen), 0, 1) * 255) @ [65536, 256, 1]


REACH = ((0, 6, 2.0), (6, 12, 2.8), (12, 20, 3.6), (20, 1e9, 4.6))     # metres from a top of such a height to such a one in which no other counts


def between(smooth, found, step, least):
    """More tops where crowns stand closed and none of them is the highest: along a hedge that climbs, or on the flank of a wood. Well outside the crown of any that is found, or the rim of
    a single tree would grow others."""
    # All of a level hedge is its top. One cell of it stands for a tree, and the rest is still to be filled.
    names, many = ndimage.label(found, np.ones((3, 3)))
    if many:
        rows, columns = np.nonzero(found)
        mine = names[rows, columns]
        middle = np.array(ndimage.center_of_mass(found, names, range(1, many + 1)))[mine - 1]
        order = np.lexsort((np.hypot(rows - middle[:, 0], columns - middle[:, 1]), mine))
        first = order[np.unique(mine[order], return_index=True)[1]]
        found = np.zeros(found.shape, bool)
        found[rows[first], columns[first]] = True
    reach = np.select([(smooth >= low) & (smooth < top) for low, top, _ in REACH], [r for _, _, r in REACH], 0.0)
    # Each time round every place that is left gets one within some metres, so it ends.
    while True:
        left = smooth >= least
        if found.any():
            off, near = ndimage.distance_transform_edt(~found, return_indices=True)
            left &= off * step > np.maximum(1.8 * reach, 0.45 * smooth[tuple(near)])
            # What is lower than that top is its rim, unless it is farther off than a crown is broad.
            left &= (smooth > 0.9 * smooth[tuple(near)]) | (off * step > 1.2 * smooth[tuple(near)])
        if not left.any(): break
        # A step of nothing by place, or two that are as high would both stand there.
        rows, columns = np.indices(smooth.shape)
        rank = np.where(left, smooth + 1e-7 * (rows * 7919 + columns * 104729 & 1023), -1)
        r = max(1, round(REACH[-1][2] * 1.8 / step))
        found = found | (left & (rank == ndimage.maximum_filter(rank, footprint=np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + 0.3)))
    return found


def crowns(high, step, least, closed=False):
    """Rows and columns of the tops, and the breadth in metres that each has. A tall tree is broad, so tops near a taller one belong to it."""
    smooth = ndimage.gaussian_filter(high, 0.8 / step)
    order, found = [], np.zeros(high.shape, bool)
    for low, top, reach in REACH:
        r = max(1, round(reach / step))
        disc = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + 0.3
        low = max(low, least)
        found |= (smooth == ndimage.maximum_filter(smooth, footprint=disc)) & (smooth >= low) & (smooth < top)
    if closed: found = between(smooth, found, step, least)
    # A flat top has several highest cells.
    names, many = ndimage.label(found, np.ones((3, 3)))
    order = np.array(ndimage.center_of_mass(found, names, range(1, many + 1))).reshape(-1, 2)
    if not len(order): return order.astype(int), np.zeros(0), np.zeros(0)
    at = np.rint(order).astype(int)
    # As broad as its share of the ground that crowns cover.
    seed = np.zeros(high.shape, int)
    seed[tuple(at.T)] = np.arange(1, len(at) + 1)
    far, near = ndimage.distance_transform_edt(seed == 0, return_indices=True)
    whose = np.where((high >= least * 0.6) & (far * step < 6), seed[tuple(near)], 0)
    cells = np.bincount(whose.ravel(), minlength=len(at) + 1)[1:]
    tall = ndimage.maximum_filter(high, 3)[tuple(at.T)]
    return at, 2 * np.sqrt(np.maximum(cells, 1) * step * step / np.pi), tall


def slim(high, step, at, tall, share):
    """Whether one sees past each of these at so much of its height from the stem, to three sides of four: nothing there is half as high."""
    if not len(at): return np.zeros(0, bool)
    turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    # Where a palm leans its top is not where most of it is, so its own cell and those beside it count as the stem.
    far = np.maximum(tall * share / 2, 1.5 * step) / step
    i, j = (np.rint(at[:, k, None] + far[:, None] * way(turn)).astype(int) for k, way in ((0, np.sin), (1, np.cos)))
    inside = (i >= 0) & (j >= 0) & (i < high.shape[0]) & (j < high.shape[1])
    there = np.where(inside, high[i.clip(0, high.shape[0] - 1), j.clip(0, high.shape[1] - 1)], 0)
    return (there < tall[:, None] / 2).mean(1) >= 0.75


def lot(x, z, k):
    """A number from 0 to 1 for each place, which stays the same when others come or go."""
    a = np.sin(np.round(x, 2) * 12.9898 + np.round(z, 2) * 78.233 + k * 37.719) * 43758.5453
    return a - np.floor(a)


def sound(high, step):
    """Without the echoes of birds and of nothing: columns that rise 40 metres out of all that is round them and are less than 8 metres wide. No tree is that."""
    r = max(1, round(4 / step))
    disc = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r + 0.3
    broad = ndimage.grey_opening(high, footprint=disc)
    # Its foot goes as well.
    spike = ndimage.binary_dilation(high - broad > 40, iterations=2)
    return np.where(spike, np.minimum(high, broad), high)


def open_ground(tone, bare, step):
    """The colour of bare ground, carried on to where there is none: from close by if it can be, else from further away."""
    out = np.broadcast_to(tone[bare].mean(0) if bare.any() else tone.mean((0, 1)), tone.shape).copy()
    for reach in (240, 60, 15, 4):
        weigh = lambda v: ndimage.gaussian_filter(v, reach / step, truncate=2.5)
        have = weigh(bare.astype("f4"))
        near = np.stack([weigh(np.where(bare, tone[..., k], 0).astype("f4")) for k in range(3)], -1) / np.maximum(have, 1e-4)[..., None]
        out += (near - out) * np.clip(have / 0.2, 0, 1)[..., None]
    return out


def floor(tone, high, dry, step, least, at, broad, fallen=None):
    """What lies below the crowns of these trees, red, green and blue as a picture has them, and how much they hide of it. Their shadows lie beside them, as dark places.
    `fallen`: for each tree the colour of what it has dropped, or NaN."""
    seen = linear(tone[..., :3])
    if not len(at): return np.dstack([shown(open_ground(seen, dry & (high < 0.3), step)), np.zeros(high.shape)])
    # High scrub is no crown, and what no tree stands for is not drawn as one.
    seed, wide = np.ones(high.shape, bool), np.zeros(high.shape)
    seed[tuple(at.T)], wide[tuple(at.T)] = False, broad
    off, near = ndimage.distance_transform_edt(seed, return_indices=True)
    crown = ndimage.binary_dilation((high >= least * 0.8) & (off * step < np.maximum(wide[tuple(near)] / 2, 4) + 2), np.ones((3, 3)))
    away = ndimage.distance_transform_edt(~crown) * step
    bare = dry & (high < 0.3)
    light = lambda v: v @ [0.3, 0.6, 0.1]
    dark = (away < 14) & (light(seen) < 0.6 * light(open_ground(seen, bare & (away > 8), step)))
    # With the soft edge of a shadow.
    hidden = crown | ndimage.binary_dilation(dark, np.ones((3, 3)))
    out = open_ground(seen, bare & ~hidden, step)
    if fallen is not None and np.isfinite(fallen).any():
        whose = np.zeros(high.shape, int)
        whose[tuple(at.T)] = np.arange(len(at))
        lies = fallen[whose[tuple(near)]]
        share = (crown & np.isfinite(lies[..., 0])).astype("f4")
        # It thins out at the edge of a crown, and two kinds that stand together have theirs mixed.
        weigh = lambda v: ndimage.gaussian_filter(v, 3 / step)
        much = weigh(share)
        mixed = np.stack([weigh(np.where(share > 0, linear(np.nan_to_num(lies[..., k])), 0).astype("f4")) for k in range(3)], -1) / np.maximum(much, 1e-4)[..., None]
        out += (mixed - out) * np.clip(1.5 * much, 0, 1)[..., None]
    return np.dstack([shown(out), ndimage.gaussian_filter(hidden.astype("f4"), 0.7)])


def below_trees(wood, up, step, under):
    """How much of every second cell is covered by what grows in a `wood`, 0 to 255."""
    dice = np.random.default_rng(11).normal(size=wood.shape)
    # Drifts of some metres within larger ones.
    drift = sum(share * v / v.std() for share, v in ((0.6, ndimage.gaussian_filter(dice, 1.6 / step)), (0.8, ndimage.gaussian_filter(dice[::-1], 9 / step))))
    # z points south.
    drift += (1 if under.get("south") else -1) * 1.6 * up[..., 2]
    if not wood.any(): cover = np.zeros(wood.shape)
    else: cover = np.where(wood, np.clip((drift - np.quantile(drift[wood], 1 - under.get("share", 0.4))) / 0.5 + 0.5, 0, 1), 0)
    rows, columns = wood.shape
    four = lambda v: v[: rows // 2 * 2, : columns // 2 * 2].reshape(rows // 2, 2, columns // 2, 2)
    # Not where one of the four is a road. In sixteen steps: a file is half as large for it.
    return np.rint(np.where(four(wood).all((1, 3)), four(cover).mean((1, 3)), 0) * 15).astype("u1") * 17


def wet(falls, more=0.0):
    """Round places that cover all water of these, as `bare` has them, with `more` metres around."""
    out = []
    for fall in falls:
        # A bush is broader than its place.
        out += [[x, z, wide / 2 + BUSH + more] for x, _, z, _, wide, _ in fall["path"]]
        out.append([fall["path"][-1][0], fall["path"][-1][2], fall["pool"] + BUSH + more])
        out += [[x, z, 0.8 * fall["pool"] + BUSH + more] for x, _, z in fall["run"][::2]]
    return out


def around(circles, at, step, size, more=0.0):
    """True for every cell whose middle lies in one of these round places, or `more` metres beside it."""
    out = np.zeros(size, bool)
    for x, z, far in circles:
        far += more
        i0, j0 = (max(math.floor((v - far - a) / step), 0) for v, a in ((x, at[0]), (z, at[1])))
        i1, j1 = (min(math.ceil((v + far - a) / step) + 1, n) for v, a, n in ((x, at[0], size[1]), (z, at[1], size[0])))
        if i0 >= i1 or j0 >= j1: continue
        u, v = np.meshgrid(at[0] + np.arange(i0, i1) * step, at[1] + np.arange(j0, j1) * step)
        out[j0:j1, i0:i1] |= np.hypot(u - x, v - z) < far
    return out


def growth(plan):
    read = np.load(plan["high"])
    high, (x0, z0), step = read["height"].astype(float), read["at"], float(read["step"])
    high = sound(high, step)
    rows, columns = high.shape
    folder, water, least = Path(plan["map"]), plan.get("water", 0.0), plan.get("from", 3.0)
    x, z = np.meshgrid(x0 + np.arange(columns) * step, z0 + np.arange(rows) * step)
    ground = Slope(surveyed(folder))
    y, up = ground(x, z), ground.up(x, z)
    picture = Image.open(plan["colour"]).convert("RGBA")
    (px, pz), pixel = plan["area"]["at"], plan["pixel"]
    # A cell is as wide as a step around the point that was surveyed, and takes the mean of what the picture has there. Beyond its edge the picture goes on as it ends.
    k, left, top = step / pixel, (x0 - step / 2 - px) / pixel, (z0 - step / 2 - pz) / pixel
    more = max(0, *(int(np.ceil(v)) for v in (-left, -top, left + columns * k - picture.width, top + rows * k - picture.height)))
    full = np.pad(np.asarray(picture), ((more, more), (more, more), (0, 0)), "edge")
    box = (left + more, top + more, left + more + columns * k, top + more + rows * k)
    cells = lambda what: np.asarray(Image.fromarray(what).resize((columns, rows), Image.BOX, box), "f4") / 255
    tone = cells(full)
    green, light = tone[..., 3], tone[..., :3] @ [0.3, 0.6, 0.1]
    # What a laser calls high on a cliff is mostly the cliff.
    steep = np.hypot(up[..., 0], up[..., 2]) / np.maximum(up[..., 1], 1e-3)
    high = np.where(steep > plan.get("cliff", 1.0), np.minimum(high, 1.4), high)
    if plan.get("fill"):
        # In drifts, not as a lawn.
        dice = ndimage.gaussian_filter(np.random.default_rng(7).normal(size=high.shape), 2.5)
        drift = plan["fill"] * np.clip(1 + 0.35 * dice / dice.std(), 0.4, 1.8)
        high = np.where((high < 0.3) & (green > plan.get("lush", 0.3) - 0.03 * dice / dice.std()) & (steep < 1.3), drift, high)
    high[(y < water + 1.0) | (green < plan.get("green", 0.12))] = 0
    beside = lambda tags: plan.get("free", {}).get(tags["highway"], 3.0) if not bridged(tags) else plan.get("bridges", 14.0)
    road = under(folder, high.shape, (x0, z0), step, beside)
    built = under(folder, high.shape, (x0, z0), step, lambda tags: 0, houses=True)
    # As the laser saw it, with the houses, for whoever asks what is beside a tree.
    whole = high.copy()
    high[road | built] = 0
    # A bush stands anywhere in its cell, up to so far from the middle of it.
    reach = JITTER * step * math.sqrt(2)
    bare = list(plan.get("bare", []))
    if plan.get("falls"): bare += wet(json.loads(Path(plan["falls"]).read_text())["falls"], reach)
    for one in plan.get("galleries", []): bare += stands(json.loads(Path(one).read_text()), folder)
    high[around(bare, (x0, z0), step, high.shape)] = 0
    sandy = lambda more: under(folder, high.shape, (x0, z0), step, lambda tags: 0, also=lambda tags: more if tags.get("natural") == "beach" else None) if plan.get("beaches") else np.zeros(high.shape, bool)
    at, broad, tall = crowns(high, step, least, bool(plan.get("closed")))
    # A crown beside a bare spot may have its middle in it.
    clear = np.ones(len(at), bool)
    for bx, bz, far in bare: clear &= np.hypot(x0 + at[:, 1] * step - bx, z0 + at[:, 0] * step - bz) >= far
    at, broad, tall = at[clear], broad[clear], tall[clear]
    shore = ndimage.distance_transform_edt(y > water) * step
    kinds, trees = [k["kind"] for k in plan["trees"]], np.zeros((0, 6), "f4")
    if len(at):
        i = tuple(at.T)
        which = np.full(len(at), -1)
        dark = ndimage.uniform_filter(light, 3)
        for k, rule in enumerate(plan["trees"]):
            fits = (tall >= rule.get("over", 0)) & (tall < rule.get("below", np.inf)) & (shore[i] <= rule.get("shore", np.inf)) & (dark[i] <= rule.get("dark", 1))
            if "slender" in rule: fits &= slim(whole, step, at, tall, rule["slender"])
            if "share" in rule: fits &= lot(x[i], z[i], k) < rule["share"]
            which[(which < 0) & fits] = k
        room = 2 * ((ndimage.distance_transform_edt(~road)[i] - 0.5) * step + plan.get("trimmed", 1.2)) if road.any() else np.full(len(at), np.inf)
        # What is counted from above ends where a crown gets lower than its neighbours, and no tree is a pole.
        wide = np.maximum(1.15 * broad, 0.22 * tall)
        wide = np.where(np.array([bool(rule.get("lifted")) for rule in plan["trees"]] + [False])[which], wide, np.minimum(wide, room))
        if "walls" in plan and built.any(): wide = np.minimum(wide, np.maximum(2 * ((ndimage.distance_transform_edt(~built)[i] - 0.5) * step + plan["walls"]), 0.12 * tall))
        colour = np.rint(np.clip(np.stack([ndimage.uniform_filter(tone[..., b], 3)[i] for b in range(3)], 1), 0, 1) * 255) @ [65536, 256, 1]
        if plan.get("asphalt"):
            (kind, reflects), = plan["asphalt"].items()
            # Pillow weighs colours by alpha, so without it: a road is not green at all.
            colour = greens(cells(np.ascontiguousarray(full[..., :3])), colour, under(folder, high.shape, (x0, z0), step, lambda tags: 2.0 if tags["highway"] == kind and not bridged(tags) else 0), reflects)
        # 0 and -1 are "as it is made", for growth.gd.
        keeps = np.array([bool(rule.get("keeps")) for rule in plan["trees"]] + [False])[which]
        wide, colour = np.where(keeps, 0, wide), np.where(keeps, -1, colour)
        trees = np.column_stack([x[i], z[i], tall, wide, which, colour]).astype("f4")[which >= 0]
    # Pillow weighs colours by alpha, which is good for plants and makes sand black.
    drawn = at[which >= 0] if len(at) else at
    fallen = np.array([rule.get("litter", [np.nan] * 3) for rule in plan["trees"]], float).reshape(-1, 3)
    below = floor(cells(np.ascontiguousarray(full[..., :3])), high, y > water + 1.0, step, least, drawn, broad[which >= 0] if len(at) else broad, fallen[which[which >= 0]] if len(at) else None)
    below[sandy(0.0), 3] = 0
    # Under crowns stands little, and nobody sees it.
    low = np.where(ndimage.maximum_filter(high, 3) >= least, np.where(high < least, high, 0), high)
    low = np.where(low < 0.3, 0, np.minimum(low, least))
    # A bush is broader than its cell and stands anywhere in it (growth.gd), so beside a road it is as low as makes it narrow enough, and where the narrowest has no room there is none.
    # A narrow road may pass between the middles of all cells.
    far = beyond(folder, high.shape, (x0, z0), step, beside, 12.0)
    room = far - JITTER * step + plan.get("trimmed", 1.2)
    low = np.where(far >= 12.0, low, np.where(room < LEAST, 0, np.minimum(low, room / BUSH)))
    low[(low < 0.3) | sandy(reach)] = 0
    grey = np.clip(1 - (tone[..., :3].max(-1) - tone[..., :3].min(-1)) / np.maximum(tone[..., :3].max(-1), 1e-3) * 3.6, 0, 1)
    two = np.dstack([tone[..., :3], grey])[: rows // 2 * 2, : columns // 2 * 2].reshape(rows // 2, 2, columns // 2, 2, 4).mean((1, 3))
    if not plan.get("scrub"):
        if plan.get("under", {}).get("kinds"): raise SystemExit("What grows below the trees wants the map of the scrub as well")
        sheet = {"version": 2, "at": [float(x0), float(z0)], "step": step, "columns": 0, "rows": 0, "bytes": trees.nbytes, "trees": len(trees), "kinds": kinds, "scrub": []}
        return sheet, trees.tobytes(), trees, low, below
    data = np.rint(low * 50).clip(0, 255).astype("u1").tobytes() + np.rint(two * 255).astype("u1").tobytes() + trees.tobytes()
    more = {}
    if plan.get("under", {}).get("kinds"):
        # Below the trees that are drawn, and as far as their crowns reach.
        seed, crown = np.ones(high.shape, bool), np.zeros(high.shape)
        if len(drawn): seed[tuple(drawn.T)], crown[tuple(drawn.T)] = False, np.maximum(broad[which >= 0] / 2, 3) + 1
        off, near = ndimage.distance_transform_edt(seed, return_indices=True)
        # They stand anywhere in a cell and reach out of it, so the whole cell keeps clear, and not only its middle.
        clear = 0.75 * step + 0.8
        roads = under(folder, high.shape, (x0, z0), step, lambda tags: beside(tags) + clear if beside(tags) > 0 else 0)
        houses = under(folder, high.shape, (x0, z0), step, lambda tags: 0, houses=True)
        shut = roads | ndimage.binary_dilation(houses, np.ones((3, 3)), iterations=math.ceil(clear / step)) | (y < water + 1.0) | (steep > 1.0) | sandy(clear) | around(bare, (x0, z0), step, high.shape, clear)
        data += below_trees((off * step < crown[tuple(near)]) & ~shut if len(drawn) else np.zeros(high.shape, bool), up, step, plan["under"]).tobytes()
        more = {"under": plan["under"]["kinds"], "under_high": plan["under"].get("high", [0.4, 0.9])}
    sheet = {"version": 2, "at": [float(x0), float(z0)], "step": step, "columns": columns, "rows": rows, "bytes": len(data), "trees": len(trees), "kinds": kinds, "scrub": [k["kind"] for k in plan["scrub"]], **more}
    return sheet, data, trees, low, below


def main(plan, out):
    home = Path(plan).parent
    plan = json.loads(Path(plan).read_text())
    for k in ("high", "colour", "map", "falls"):
        if k in plan: plan[k] = str(home / plan[k])
    if "galleries" in plan: plan["galleries"] = [str(home / one) for one in plan["galleries"]]
    sheet, data, trees, low, below = growth(plan)
    out = Path(out)
    sheet["file"] = out.name + ".bin"
    out.with_name(sheet["file"]).write_bytes(zlib.compress(data, 9))
    sheet["floor"] = "floor.webp"
    Image.fromarray(np.rint(np.clip(below, 0, 1) * 255).astype("u1")).save(out.with_name(sheet["floor"]), quality=85, alpha_quality=70, method=4, exact=True)
    told(out.with_name(sheet["floor"]), fine=True)
    out.with_name(out.name + ".json").write_text(json.dumps(sheet) + "\n")
    print(f"{len(trees)} trees, " + ", ".join(f"{int((trees[:, 4] == k).sum())} {n}" for k, n in enumerate(sheet["kinds"])) + f"; scrub on {(low > 0).mean():.0%} of the ground, {np.median(low[low > 0]):.1f} m high")


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(*sys.argv[1:])
