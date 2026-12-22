"""Surface maps for a scanned or painted character, from its own textures.

A character usually arrives as a few atlases that mix skin, hair, cloth and
eyes. One material cannot light them all. This reads the colour, normal and
gloss sources of one atlas and writes what people/person.gdshaderinc needs:

  NAME_surface.webp  R gloss, G skin share, B hair share
  NAME_flow.webp     strand direction, as cos and sin of twice its angle in
                     RG, and how clearly strands run that way in B
  NAME_normal.webp   the source normal map at the size asked for
  NAME_color.webp    the colour at the size asked for. A cutout atlas has
                     its hair colour spread under the transparent texels, so
                     filtering at an edge blends hair with hair

Usage: python3 tools/person_maps.py SPEC.json SOURCE_DIR OUT_DIR
Needs numpy and Pillow, and numpy 2.3 or newer on Python 3.14. The same inputs give the same bytes with the same
Pillow. SPEC.json lists atlases:
  {"atlases": [{"name": "ada_head", "color": "ada_head_color.tga",
    "normal": "ada_head_normal.tga", "gloss": "ada_head_specular.tga",
    "size": {"color": 2048, "normal": 1024, "surface": 1024, "flow": 512},
    "skin": {"without": [[x0, y0, x1, y1]]},
    "hair": {"areas": [[0, 0, 1, 0.5]], "without": [], "light": [60, 110]},
    "cutout": false, "tint": "repainted.webp"}]}
Areas are shares of the atlas, y down: rects or outlines of points.
"within" limits the skin search, "without" leaves areas out. "tint" takes the large-scale colour
from another picture of the same layout and the detail from the source,
"untinted" repairs skin that picture left alone and "mend" closes small flaws.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# Python 3.14 counts references differently. Older numpy then takes named
# arrays for spare ones and writes over them, which empties the masks.
if sys.version_info >= (3, 14) and tuple(int(x) for x in np.__version__.split(".")[:2]) < (2, 3):
    sys.exit(f"person_maps.py needs numpy 2.3 or newer on Python {sys.version.split()[0]}, not {np.__version__}")



def luma(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def step(x, lo, hi):
    u = np.clip((x - lo) / (hi - lo), 0, 1)
    return u * u * (3 - 2 * u)


def load(path, size, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode).resize((size, size), Image.LANCZOS)).astype(np.float64)


def blur(a, radius):
    """Gaussian blur of a plane or a stack of planes."""
    if a.ndim == 3:
        return np.stack([blur(a[..., i], radius) for i in range(a.shape[2])], -1)
    n = int(np.ceil(radius * 3))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / radius) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (n, n)
        # Repeated 1-D convolution through the transform, for wide kernels.
        p = np.pad(a, pad, mode="edge")
        size = p.shape[axis]
        f = np.fft.rfft(p, size, axis=axis)
        shape = [1, 1]
        shape[axis] = -1
        kernel = np.zeros(size)
        kernel[: 2 * n + 1] = k
        out = np.fft.irfft(f * np.fft.rfft(kernel).reshape(shape), size, axis=axis)
        a = np.take(out, range(2 * n, size), axis=axis)
    return a


def inside(areas, size):
    """Areas of the atlas: rects [x0, y0, x1, y1] or outlines [[x, y], ...]."""
    m = Image.new("L", (size, size))
    draw = ImageDraw.Draw(m)
    for area in areas:
        if isinstance(area[0], (int, float)):
            x0, y0, x1, y1 = area
            area = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
        draw.polygon([(x * size, y * size) for x, y in area], fill=255)
    return np.asarray(m) / 255.0


def skin_share(rgb, spec):
    """Skin of any depth keeps to one narrow band of hue, from pink to
    amber. Cloth of the same hue has to be left out by rect."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    top, low = rgb.max(-1), rgb.min(-1)
    chroma = np.maximum(top - low, 1e-6)
    hue = np.where(top == r, ((g - b) / chroma) * 60, 180)
    m = step(hue, -12, 0) * (1 - step(hue, 36, 46))
    m *= step(chroma / np.maximum(top, 1), 0.14, 0.24)
    m *= step(luma(rgb), *spec.get("light", [45, 80]))
    if "within" in spec:
        m *= inside(spec["within"], len(m))
    m *= 1 - blur(inside(spec.get("without", []), len(m)), len(m) / 256)
    # Pores, moles and brows are still skin.
    m = blur(m, len(m) / 512)
    return step(m, 0.35, 0.75)


def flow(light, size):
    """Strand direction from the structure tensor of the picture itself."""
    n = len(light)
    gy, gx = np.gradient(blur(light, n / 1024))
    r = n / 170
    xx, yy, xy = blur(gx * gx, r), blur(gy * gy, r), blur(gx * gy, r)
    # The gradient crosses a strand, so its own direction is a quarter turn on.
    c, s = yy - xx, -2 * xy
    m = np.hypot(c, s)
    sure = m / np.maximum(xx + yy, 1e-6)
    out = np.stack([c / np.maximum(m, 1e-9), s / np.maximum(m, 1e-9), sure], -1)
    out = np.stack([np.asarray(Image.fromarray(out[..., i].astype(np.float32)).resize((size, size), Image.BOX)) for i in range(3)], -1)
    return np.stack([out[..., 0] * 0.5 + 0.5, out[..., 1] * 0.5 + 0.5, np.clip(out[..., 2], 0, 1)], -1) * 255


def spread(rgba):
    """Fill transparent texels, and opaque ones nobody painted, with nearby
    hair colour."""
    w = step(rgba[..., 3], 90, 200) * step(blur(rgba[..., :3].max(-1), 1), 4, 10)
    total, weight = rgba[..., :3] * w[..., None], w.copy()
    out, have = total.copy(), weight.copy()
    for radius in (2, 6, 18, 60):
        near, share = blur(total, radius), blur(weight, radius)
        fill = np.clip(1 - have, 0, 1)
        ok = share > 1e-3
        out += np.where(ok[..., None], near / np.maximum(share, 1e-3)[..., None], 0) * fill[..., None] * ok[..., None]
        have += fill * ok
    mean = total.sum((0, 1)) / max(weight.sum(), 1)
    out += mean * np.clip(1 - have, 0, 1)[..., None]
    return np.concatenate([np.clip(out, 0, 255), rgba[..., 3:]], -1)


def trim(filled, rgba):
    """Cards often keep solid black where nobody painted hair, trusting other
    hair to hide it. Take that away instead of drawing a slab."""
    n = len(rgba)
    painted = step(blur(rgba[..., :3].max(-1), n / 400), 3, 8)
    filled[..., 3] *= painted
    return filled


def retone(color, base, tint, spec):
    """An earlier recolour skipped `area` to spare the mouth and eyes. Fit
    what it did to skin elsewhere and give it to the skin in there."""
    n = len(color)
    skin = skin_share(base, {})
    area, keep = inside([spec["area"]], n), inside(spec["keep"], n)
    learn = (skin > 0.9) & (area < 0.5)
    if not learn.any():
        return
    here = (skin * area * (1 - keep))[..., None]
    out = np.empty_like(color[..., :3])
    for c in range(3):
        x, y = np.log(base[..., c][learn] + 1), np.log(tint[..., c][learn] + 1)
        # A flat source can establish a tint shift but no contrast change.
        variance = x.var()
        slope = ((x - x.mean()) * (y - y.mean())).mean() / variance if variance > 1e-12 else 1.0
        shift = y.mean() - slope * x.mean()
        out[..., c] = np.exp(np.log(color[..., c] + 1) * slope + shift) - 1
    color[..., :3] += (out - color[..., :3]) * here


def mend(color, area):
    """Close a flaw with the skin around it, keeping the fine grain."""
    n = len(color)
    x0, y0, x1, y1 = (int(v * n) for v in area)
    r = max(x1 - x0, y1 - y0)
    window = np.s_[max(y0 - 2 * r, 0):y1 + 2 * r, max(x0 - 2 * r, 0):x1 + 2 * r]
    patch = color[window][..., :3]
    whole = np.zeros((n, n))
    whole[y0:y1, x0:x1] = 1
    hole = whole[window]
    good = (1 - hole) * skin_share(color[..., :3], {})[window] + 1e-5
    around = blur(patch * good[..., None], r / 2.5) / blur(good, r / 2.5)[..., None]
    grain = patch - blur(patch, n / 340)
    soft = blur(hole, n / 400)[..., None]
    patch += (around + grain * 0.7 - patch) * step(soft, 0.1, 0.6)
    color[window][..., :3] = patch


def save(a, path, quality):
    image = Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
    if quality is None:
        image.save(path, lossless=True, method=6, exact=True)
    else:
        image.save(path, quality=quality, method=6, exact=True, alpha_quality=100)
    return path.stat().st_size


def surface(spec, source, picture, out):
    n, h = spec["size"]["surface"], spec.get("hair", {})
    rgb = load(picture, n)
    skin = skin_share(rgb, spec.get("skin", {}))
    hair = inside(h.get("areas", []), n) * (1 - inside(h.get("without", []), n)) * (1 - skin)
    hair *= 1 - step(luma(rgb), *h.get("light", [150, 190]))
    gloss = load(Path(source) / spec["gloss"], n, "L") if "gloss" in spec else np.zeros((n, n))
    return save(np.stack([gloss, skin * 255, hair * 255], -1), out / f"{spec['name']}_surface.webp", 92)


def build(spec, source, out):
    name, sizes, sums = spec["name"], spec["size"], {}
    cutout = spec.get("cutout", False)
    mode = "RGBA" if cutout else "RGB"
    picture = Path(source) / spec["color"]
    if "color" in sizes:
        color = load(picture, sizes["color"], mode)
        if "tint" in spec:
            tint = load(Path(spec["_folder"]) / spec["tint"], 1024, mode)
            base = load(picture, 1024, mode)
            big = lambda a: np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((sizes["color"],) * 2, Image.BICUBIC)).clip(0) for i in range(3)], -1)
            color[..., :3] = np.clip(big(tint[..., :3]) + (color[..., :3] - big(base[..., :3])) * np.clip(big((blur(tint[..., :3], 4) + 4) / (blur(base[..., :3], 4) + 4)), 0, 2), 0, 255)
            if "untinted" in spec:
                retone(color, big(base[..., :3]), big(tint[..., :3]), spec["untinted"])
        for area in spec.get("mend", []):
            mend(color, area)
        if cutout:
            color = trim(spread(color), color)
        sums["color"] = save(color, out / f"{name}_color.webp", spec.get("quality", 90))
    if "normal" in sizes:
        sums["normal"] = save(load(Path(source) / spec["normal"], sizes["normal"]), out / f"{name}_normal.webp", 94)
    if "surface" in sizes:
        sums["surface"] = surface(spec, source, picture, out)
    if "flow" in sizes:
        light = luma(load(picture, 1024))
        if cutout:
            light = luma(spread(load(picture, 1024, "RGBA")))
        sums["flow"] = save(flow(np.sqrt(light), sizes["flow"]), out / f"{name}_flow.webp", None)
    return sums


if __name__ == "__main__":
    recipe, source, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    data = json.loads(recipe.read_text())
    only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    for spec in data["atlases"]:
        if only and spec["name"] not in only:
            continue
        spec["_folder"] = recipe.parent
        print(spec["name"], build(spec, source, out), flush=True)
