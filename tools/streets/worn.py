"""The surface of one real road, read off an aerial photograph: its patches and trenches, the darker lanes, oil, lids, tyre marks and joins.

    python3 -m tools.streets.worn plan.json OUT             OUT/worn.webp and OUT/worn.json, for addons/anka_world/streets/worn.gd
    python3 -m tools.streets.worn plan.json OUT --look      also OUT/look-N.jpg: the photograph above, what was read below, metres along it

What stands or drives on the road is taken out, with its shadow, and so is the paint: a place draws its own, sharp. What lay under them is not known. It gets the
light of what is known around it and the grain of the same lane somewhere else, and worn.json says how much of the road was seen. The photograph is kept in OUT, laid out
straight, so that a second run needs no network.

plan.json, its files named from where the plan lies:
  photo    a plan of tools/measuring/aerial.py. Its area and step are not used
  line     [[x, z], ...], the middle of the road. Or `map`, `from`, `zero` as in tools/measuring/along.py
  span     [from, to], metres along the line. All of it without one
  wide     metres from the middle to each edge of the sheet, 12.8
  step     metres a pixel, 0.1. A photograph of half a metre a pixel wants 0.4 and gives the lanes and big patches only
  paint    metres left of the line where unbroken lines are painted, [9.3, 1.75, -1.75, -9.3]. The photograph is moved sideways until its own lines lie there
  hide     [[from, to, right, left], ...]: what has the colour of a road and is none, such as the bed of a lorry
  kerb     metres from the middle where the gutter begins, [right, left] or one number. Beyond it the photograph shows kerbs, bins and grass, so the sheet goes on as it is there
  lanes    [right, left]: between these it is measured how light the road is, [-9, 9]. That is 1 in the sheet

To the left is up, as in along.py. Use a photograph from which others may be made: NAIP and NOAA's are in the public domain. Shoulders in the shade of buildings all day are guessed all day:
one taken near noon in summer knows more. Needs numpy, scipy, shapely, rasterio and Pillow.
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage

if not __package__: sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.measuring.along import along, left_of, line_of

ROW, PAD = 2048, 24     # pixels of the sheet along the road in one layer, and how many of them at either end the next layer has as well
WEIGHTS = np.array([0.2126, 0.7152, 0.0722])


def linear(c):
    c = np.asarray(c, "f4") / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def pulled(plan, here):
    """The photograph beside the line, left side up, and the metres along it where it begins."""
    from tools.measuring.aerial import photograph
    shot = plan["photo"] if isinstance(plan["photo"], dict) else json.loads((here / plan["photo"]).read_text())
    line, step, wide = line_of(plan, here), plan.get("step", 0.1), plan.get("wide", 12.8)
    first, last = plan.get("span", [0, line.length])
    if not 0 <= first < last <= line.length + 0.01: raise SystemExit(f"The line is {line.length:.0f} m long, and the span asks for {first} to {last}")
    off = wide - (np.arange(round(2 * wide / step)) + 0.5) * step
    long = round((last - first) / step)

    def part(a):
        s = first + (np.arange(a, min(a + 1000, long)) + 0.5) * step
        at, way = along(line, s)
        p = at[None] + off[:, None, None] * left_of(way)[None]
        corner = np.floor(p.reshape(-1, 2).min(0)) - 1
        size = np.ceil(p.reshape(-1, 2).max(0)) + 1 - corner
        try: got = photograph(shot | {"area": {"at": corner.tolist(), "size": size.tolist()}, "step": step, "bands": shot.get("bands", [1, 2, 3])[:3]})
        except SystemExit as why: raise SystemExit(f"{s[0]:.0f} to {s[-1]:.0f} m along the road: {why}")
        back = [(p[..., 1] - corner[1]) / step - 0.5, (p[..., 0] - corner[0]) / step - 0.5]
        return np.stack([ndimage.map_coordinates(got[..., b], back, order=1, mode="nearest") for b in range(3)], -1)

    # The wait is for the network. A photograph that ends before the road does says so at once, not after the rest.
    parts = list(range(0, long, 1000))
    ends = {a: part(a) for a in {parts[0], parts[-1]}}
    with ThreadPoolExecutor(4) as pool: rest = dict(zip([a for a in parts if a not in ends], pool.map(part, [a for a in parts if a not in ends])))
    return np.concatenate([(ends | rest)[a] for a in parts], 1), first


def kept(plan, here, folder):
    """What was fetched before with the same words is there still, so that `hide` can be tried again and again."""
    if folder is None: return pulled(plan, here)
    words = {k: plan[k] for k in ("photo", "line", "map", "from", "zero", "span", "wide", "step") if k in plan}
    if isinstance(words["photo"], str): words["photo"] = json.loads((here / words["photo"]).read_text())
    file = folder / f"strip-{hashlib.sha256(json.dumps(words, sort_keys=True).encode()).hexdigest()[:12]}.npz"
    if file.exists():
        with np.load(file) as sheet: return sheet["colour"], float(sheet["first"])
    colour, first = pulled(plan, here)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(file, colour=colour, first=first)
    return colour, first


def smooth(field, known, sigma):
    """Mean of what is known around each point, and how much of it there is. A wide mean is taken on fewer points."""
    thin = [max(1, int(v / 4)) for v in sigma]
    if max(thin) > 1:
        high, long = (-(-n // t) for n, t in zip(field.shape, thin))
        pad = [(0, high * thin[0] - field.shape[0]), (0, long * thin[1] - field.shape[1])]
        cells = lambda v: np.pad(v.astype("f4"), pad).reshape(high, thin[0], long, thin[1]).mean((1, 3))
        weight, total = (ndimage.gaussian_filter(cells(v), [a / t for a, t in zip(sigma, thin)], mode="nearest") for v in (known, np.where(known, field, 0)))
        at = np.meshgrid(*((np.arange(n) + 0.5) / t - 0.5 for n, t in zip(field.shape, thin)), indexing="ij")
        weight, total = (ndimage.map_coordinates(v, at, order=1, mode="nearest") for v in (weight, total))
        return total / np.maximum(weight, 1e-6), weight
    weight = ndimage.gaussian_filter(known.astype("f4"), sigma, mode="nearest")
    return ndimage.gaussian_filter(np.where(known, field, 0).astype("f4"), sigma, mode="nearest") / np.maximum(weight, 1e-6), weight


def straightened(colour, plan, step, wide):
    """Moved sideways until the painted lines lie where the plan has them, by how much, and what of it still is photograph and not its repeated edge. An orthophoto bends a little where its sheets meet, and a map's line where it was drawn."""
    wanted = plan.get("paint")
    if not wanted: return colour, np.zeros(colour.shape[1]), np.ones(colour.shape[:2], bool)
    light = linear(colour) @ WEIGHTS
    # A line is lighter than the road a foot to either side of it. Yellow is less so than white, and counts by its colour as well.
    yellow = np.clip(colour[..., 0].astype("f4") - colour[..., 2] - 30, 0, 80) / 80
    beside = max(2, round(0.35 / step))
    # A road that is yellowish all over has no line in it either. A pair of yellow lines is half a metre broad.
    apart = max(2, round(0.7 / step))
    yellow = np.clip(yellow - np.maximum(np.roll(yellow, apart, 0), np.roll(yellow, -apart, 0)), 0, 1)
    ridge = np.clip(light - np.maximum(np.roll(light, beside, 0), np.roll(light, -beside, 0)), 0, 0.25) * 4 + yellow
    # What a roll brings in from the other edge is beside nothing.
    ridge[:apart] = ridge[-apart:] = 0
    # By the half metre along the road, every shift within reach. A line of dashes or a car on one of the lines says little, so the way of least change through all of them is taken.
    every, reach = max(1, round(0.5 / step)), round(plan.get("reach", 1.8) / step)
    cells = colour.shape[1] // every
    ridge = ridge[:, :cells * every].reshape(ridge.shape[0], cells, every).mean(2)
    rows = [(wide - at) / step - 0.5 for at in wanted]
    score = np.array([[np.minimum(ndimage.map_coordinates(ridge, [np.full(cells, r + d), np.arange(cells)], order=1, mode="constant"), 0.8) for r in rows] for d in range(-reach, reach + 1)])
    each, score = score, score.sum(1)
    change = 4.0 * (np.subtract.outer(np.arange(len(score)), np.arange(len(score))) * step) ** 2 + 0.6 * np.abs(np.subtract.outer(np.arange(len(score)), np.arange(len(score)))) * step
    total, back = score[:, 0].copy(), np.zeros((cells, len(score)), int)
    for i in range(1, cells):
        way = total[None] - change
        back[i] = way.argmax(1)
        total = way.max(1) + score[:, i]
    best = np.zeros(cells, int)
    best[-1] = total.argmax()
    for i in range(cells - 1, 0, -1): best[i - 1] = back[i, best[i]]
    # Every line has to be there along a quarter of the road. Cars and shade may hide the rest.
    there = (each[best, :, np.arange(cells)] > 0.15).mean(0)
    if there.min() < 0.25: raise SystemExit("These painted lines of the plan are not in this photograph: " + ", ".join(str(at) for at, share in zip(wanted, there) if share < 0.25))
    k = np.arange(colour.shape[1])
    moved = ndimage.gaussian_filter1d(np.interp(k, (np.arange(cells) + 0.5) * every, best - reach), 1.5 / step, mode="nearest")
    v = np.arange(colour.shape[0])[:, None] + moved[None]
    u = np.broadcast_to(k[None], v.shape)
    return np.stack([ndimage.map_coordinates(colour[..., b], [v, u], order=1, mode="nearest") for b in range(3)], -1), moved * step, (v >= 0) & (v <= colour.shape[0] - 1)


def disc(metres, step):
    r = max(1, round(metres / step))
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r + 0.5


def bare(colour, inside, plan, step, wide, first):
    """Light of the road against its own lanes, and where the road can be seen. Only `inside` is photograph."""
    red, green, blue = np.moveaxis(linear(colour), -1, 0)
    light = red * 0.2126 + green * 0.7152 + blue * 0.0722
    off = wide - (np.arange(light.shape[0]) + 0.5) * step
    low, high = plan.get("lanes", [-0.7 * wide, 0.7 * wide])
    lanes = (off >= low) & (off <= high)
    # How light the lanes are, by the stretch: a flight has more than one exposure.
    some = light[lanes][:, ::max(1, round(0.5 / step))]
    neutral = np.abs(np.log(np.maximum(red, 1e-4) / np.maximum(blue, 1e-4)))[lanes][:, ::max(1, round(0.5 / step))] < 0.45
    if (neutral & (some > 0.08)).mean() < 0.05: raise SystemExit("There is no road in the light between these `lanes`: the photograph is too dark, or it shows something else")
    middle = np.median(some[neutral & (some > 0.08)])
    held = np.where(neutral & (some > 0.45 * middle) & (some < 1.7 * middle), some, np.nan)
    wide_of = round(20 / 0.5)
    level = np.array([np.nanmedian(held[:, max(0, i - wide_of):i + wide_of]) if np.isfinite(held[:, max(0, i - wide_of):i + wide_of]).any() else middle for i in range(0, held.shape[1], 10)])
    level = np.interp(np.arange(light.shape[1]), np.arange(len(level)) * 10 * max(1, round(0.5 / step)), ndimage.gaussian_filter1d(level, 2, mode="nearest"))
    tone = light / level
    warm = np.log(np.maximum(red, 1e-4) / np.maximum(blue, 1e-4))
    usual = np.median(warm[lanes][(tone[lanes] > 0.6) & (tone[lanes] < 1.3)])
    # In the shade there is only the sky: a tenth of the light, and blue. The thin shadow of a post is half of each.
    dark = tone < 0.36
    shade = dark | (tone < 0.8) & (warm - usual < -0.1) | (tone < 0.55) & (warm - usual < -0.05)
    # Against its own strip of the road, for a shoulder is lighter than a lane without being paint. The strip is a metre and a half broad, so that a line does not become its own measure.
    fair = np.where((tone > 0.5) & (tone < 1.75) & ~shade, tone, np.nan)
    strip = strip_light(fair, step)
    bright = tone > 1.3 * strip
    if wide / step > 60:
        # A slab of concrete is lighter than tar as well. It is broad, and no car's roof is so dull.
        slab, broad = (ndimage.gaussian_filter(tone, 0.25 / step) > 1.2 * strip) & (tone < 2.1) & (np.abs(warm - usual) < 0.3), (round(1.6 / step) | 1, round(6.0 / step) | 1)
        for f in (ndimage.minimum_filter1d, ndimage.maximum_filter1d):
            for axis in (0, 1): slab = f(slab.astype("u1"), broad[axis], axis=axis, mode="constant")
        slab = slab > 0
        slab = ndimage.binary_dilation(slab, disc(0.5, step)) & (tone < 2.1)
        bright &= ~slab
    dyed = ((np.abs(warm - usual) > 0.55) | (np.log(np.maximum(green, 1e-4) / np.maximum(red, 1e-4)) > 0.3)) & ~shade
    odd = shade | bright | dyed
    # A car is dark glass, bright paint and what lies between them. What only lines enclose is road.
    shut = ndimage.binary_closing(np.pad(odd, 12), disc(0.45, step))[12:-12, 12:-12]
    whole = shut | small(~shut, 6.0, step)
    seen = ~(ndimage.binary_dilation(whole, disc(0.25, step)) | ndimage.binary_dilation(whole & ~small(whole, 2.0, step), disc(0.45, step)))
    # Crumbs of light between leaves are no road to go by.
    seen &= ~small(ndimage.binary_opening(seen, disc(0.25, step)), 3.0, step) & ndimage.binary_opening(seen, disc(0.25, step))
    # Deep in a shadow the road can still be read, by what it is against the shade around it: which patch, which join. Not how light the whole of it is.
    deep = ndimage.binary_erosion(dark & ~bright, disc(0.5, step))
    # Where the plan has a line the paint may be worn thin, but it is there.
    for at in plan.get("paint", []):
        for what in (seen, deep): what[np.abs(off - at) < 0.3] = False
    for a, b, right, left in plan.get("hide", []):
        i, j = (max(0, round((v - first) / step)) for v in (a, b))
        for what in (seen, deep): what[(off > right) & (off < left), i:j] = False
    right, left = gutters(plan, wide)
    for what in (seen, deep): what[(off < -right) | (off > left)] = False; what &= inside
    return tone, seen, deep


def gutters(plan, wide):
    kerb = plan.get("kerb", wide)
    return kerb if isinstance(kerb, list) else [kerb, kerb]


def strip_light(fair, step):
    """How light each strip of the road is, by the stretch of 40 m. What is not known there is 1."""
    import warnings
    high, long = max(1, round(0.3 / step)), max(1, round(8 / step))
    cells = np.full((-(-fair.shape[0] // high), -(-fair.shape[1] // long)), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for i in range(cells.shape[0]):
            for j in range(cells.shape[1]):
                part = fair[i * high:(i + 1) * high, max(0, (j - 2) * long):(j + 3) * long:3]
                if np.isfinite(part).mean() > 0.15: cells[i, j] = np.nanmedian(part)
    cells = np.where(np.isfinite(cells), cells, 1.0)
    cells = np.clip(ndimage.median_filter(cells, (5, 3), mode="nearest"), 0.8, 1.45)
    v, u = np.meshgrid((np.arange(fair.shape[0]) + 0.5) / high - 0.5, (np.arange(fair.shape[1]) + 0.5) / long - 0.5, indexing="ij")
    return ndimage.map_coordinates(cells, [v, u], order=1, mode="nearest").astype("f4")


def small(mask, metres, step):
    """The parts of it that cover less than so many square metres."""
    label, many = ndimage.label(mask)
    return (np.bincount(label.ravel(), minlength=many + 1) * step * step < metres)[label] & mask


def dim(tone, deep, step):
    """The grain of the road in the shade, and where it can be told."""
    field = ndimage.gaussian_filter(np.log(np.clip(tone, 0.004, 4)), 0.1 / step)
    told = deep.copy()
    for _ in range(2):
        # A car, a line or a person in the shade differs from it far more than any patch does.
        near, weight = smooth(field, told, (0.7 / step, 3 / step))
        grain = field - near
        odd = ndimage.binary_dilation(ndimage.binary_opening(np.abs(grain) > 0.45, disc(0.1, step)) & deep, disc(0.35, step))
        told = deep & ~odd & (weight > 0.1)
    return np.clip(grain, -0.45, 0.45), told


def filled(tone, seen, deep, step):
    """What was hidden: the light around it, with the grain of the same strip of the road where it is seen."""
    field, broad = np.log(np.clip(tone, 0.05, 4)), None
    for along_, across in ((0.8, 0.15), (3, 0.3), (10, 0.5), (40, 0.9), (200, 2.5)):
        mean, weight = smooth(field, seen, (across / step, along_ / step))
        if broad is None: broad = mean; have = weight > 0.12; near = mean; continue
        take = ~have & (weight > (0.04 if along_ < 200 else 1e-4))
        broad = np.where(take, mean, broad); have |= take
    if seen.mean() < 0.15 or not have.all(): raise SystemExit(f"Only {seen.mean():.0%} of this road can be seen: name another photograph, or a narrower road")
    # The edges of what was filled from further away melt into what was seen beside them.
    soft = ndimage.gaussian_filter(broad, (0.15 / step, 0.8 / step), mode="nearest")
    base = np.where(seen, near, soft)
    grain = np.where(seen, field - near, 0)
    shaded, told = dim(tone, deep & ~seen, step)
    out, long, cell = np.where(seen, field, np.where(told, base + shaded * ndimage.gaussian_filter(told.astype("f4"), 0.25 / step), base)), seen.shape[1], round(6 / step)
    dice = np.random.default_rng(7)
    # Grain is only taken from well within what was seen, so that no rim of a shadow is copied.
    open_ = ndimage.binary_erosion(seen, disc(0.3, step), border_value=1)
    grain = np.where(open_, grain, 0)
    lost_at = ~(seen | told)
    for i in range(0, long, cell):
        j = min(i + cell, long)
        for a in range(0, seen.shape[0], max(1, round(1.6 / step))):
            part = slice(a, a + max(1, round(1.6 / step)))
            lost = lost_at[part, i:j]
            if not lost.any(): continue
            best = None
            for turn in range(24):
                d = int(dice.integers(cell, round(140 / step))) * (1 if turn % 2 else -1)
                if i + d < 0 or j + d > long: continue
                miss = (lost & ~open_[part, i + d:j + d]).sum()
                if best is None or miss < best[0]: best = (miss, d)
                if not miss: break
            if best: out[part, i:j][lost] += grain[part, i + best[1]:j + best[1]][lost]
    return np.exp(out), told


def sheet(tone):
    """In layers of ROW pixels along the road, each beginning PAD pixels before its own part. 1 is written as 128."""
    use, rows = ROW - 2 * PAD, []
    padded = np.pad(tone, ((0, 0), (PAD, ROW)), mode="reflect" if tone.shape[1] > ROW + PAD else "edge")
    for a in range(0, tone.shape[1], use): rows.append(padded[:, a:a + ROW])
    return np.concatenate(rows), len(rows)


def read(plan, here, folder=None):
    step, wide = plan.get("step", 0.1), plan.get("wide", 12.8)
    colour, first = kept(plan, here, folder)
    colour, moved, inside = straightened(colour, plan, step, wide)
    tone, seen, deep = bare(colour, inside, plan, step, wide, first)
    whole, told = filled(tone, seen, deep, step)
    off = wide - (np.arange(len(whole)) + 0.5) * step
    right, left = gutters(plan, wide)
    whole = whole[np.clip(np.arange(len(whole)), np.flatnonzero(off <= left)[0], np.flatnonzero(off >= -right)[-1])]
    whole = whole / np.median(whole[:, ::7])
    if not np.isfinite(whole).all(): raise SystemExit("This photograph gives no surface")
    return colour, seen, told, whole, first, moved


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(words) != 2: raise SystemExit(__doc__)
    here, out = Path(words[0]).parent, Path(words[1])
    plan = json.loads(Path(words[0]).read_text())
    colour, seen, told, tone, first, moved = read(plan, here, out)
    step, wide = plan.get("step", 0.1), plan.get("wide", 12.8)
    out.mkdir(parents=True, exist_ok=True)
    layers, many = sheet(tone)
    Image.fromarray(np.clip(np.rint(layers * 128), 0, 255).astype("u1")).save(out / "worn.webp", quality=plan.get("quality", 88), method=6)
    (out / "worn.json").write_text(json.dumps({"about": plan.get("about", ""), "from": first, "long": round(tone.shape[1] * step, 3), "wide": wide, "step": step, "layers": many, "pad": PAD, "seen": round(float(seen.mean()), 3), "in shade": round(float(told.mean()), 3)}, indent=1) + "\n")
    print(f"{tone.shape[1] * step:.0f} m of road, {seen.mean():.0%} of it seen and {told.mean():.0%} read in the shade, moved sideways by up to {np.abs(moved).max():.2f} m, light {np.percentile(tone, 1):.2f} to {np.percentile(tone, 99):.2f}, {many} layers")
    if "--look" in sys.argv:
        row = round(100 / step)
        for n, a in enumerate(range(0, tone.shape[1], row * 3)):
            parts = []
            for b in range(a, min(a + row * 3, tone.shape[1]), row):
                over = Image.new("RGB", (row, 2 * tone.shape[0] + 6))
                over.paste(Image.fromarray(colour[:, b:b + row]), (0, 0))
                over.paste(Image.fromarray(np.clip(255 * (tone[:, b:b + row] * 0.35) ** (1 / 2.2), 0, 255).astype("u1")), (0, tone.shape[0] + 3))
                ImageDraw.Draw(over).text((3, 3), str(round(first + b * step)), fill=(255, 0, 0))
                parts.append(np.asarray(over))
            Image.fromarray(np.concatenate(parts)).save(out / f"look-{n}.jpg", quality=88)
