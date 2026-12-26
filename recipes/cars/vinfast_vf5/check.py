"""How far the finished car is from what was traced, view by view.

    python check.py ASSET [OUT]      OUT: pictures of the finishes with the traces over them

The model is drawn through each solved camera, nearest triangle at each pixel, each finish in its own colour. For every traced point the distance to the
nearest border between finishes, or to the outline for `sil*`, is told in millimetres at the car's distance there. A photograph's own trace is off by
1 to 2 pixels, 3 to 5 mm. Points where nothing of the model was meant to be (reflections, the dealer's plate), and seams between two panels of one finish, which are narrower than a pixel here are left out."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent.parent / "tools")]
from lines import CAMS
from scipy.ndimage import distance_transform_edt
from traces import T
from vehicles.far import rows

SKIP = ("scoop", "shoulder", "flare", "badge", "tow", "sild", "silback", "intake", "mid", "pad", "wiper", "vf5", "clear", "plinth", "lip", "tray", "wsup", "frame", "mirsplit", "rim", "well", "sillow", "hoodfront", "hoodback", "scut", "handR", "archback", "cham", "spomid", "spolo", "spobot", "glass", "corner", "bump", "door", "spoil", "qseam", "sill", "hand", "clad2", "edgeR", "edgeL", "fin")


def paint(asset, view):
    c = CAMS[view]
    w, h = c.size
    tri, col, far, names = [], [], [], []
    for part, finish, v, n, f, _ in rows(Path(asset) / "body.glb.bin"):
        if finish in ("lens",):
            continue
        f = np.asarray(f).reshape(-1, 3)
        q, z = c.project(v)
        names.append(finish)
        ok = (z[f] > .1).all(1)
        out = ((c.place - v[f[:, 0]]) * np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])).sum(1) > 0
        f = f[ok & out]
        tri.append(q[f])
        far.append(z[f])
        col.append(np.full(len(f), len(names)))
    tri, zs, col = np.concatenate(tri), np.concatenate(far), np.concatenate(col)
    im = np.zeros((h // 2, w // 2), np.uint8)  # at half size, nearest triangle at each pixel
    deep = np.full(im.shape, 9e9)
    tri = tri / 2
    lo, hi = np.maximum(np.floor(tri.min(1)).astype(int), 0), np.minimum(np.ceil(tri.max(1)).astype(int) + 1, [w // 2, h // 2])
    a, e, g = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    det = e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]
    for k in np.nonzero((hi > lo).all(1) & (np.abs(det) > 1e-9))[0]:
        x, y = np.arange(lo[k, 0], hi[k, 0]) + .5 - a[k, 0], (np.arange(lo[k, 1], hi[k, 1]) + .5 - a[k, 1])[:, None]
        s = (x * g[k, 1] - y * g[k, 0]) / det[k]
        t = (e[k, 0] * y - e[k, 1] * x) / det[k]
        z = 1 / ((1 - s - t) / zs[k, 0] + s / zs[k, 1] + t / zs[k, 2])
        box = np.s_[lo[k, 1]:hi[k, 1], lo[k, 0]:hi[k, 0]]
        on = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6) & (z < deep[box])
        deep[box][on] = z[on]
        im[box][on] = col[k]
    im = cv2.resize(im, (w, h), interpolation=cv2.INTER_NEAREST)
    return im, names


def main(asset, out=None):
    allm = []
    for view in T:
        im, names = paint(asset, view)
        kind = im.copy()
        for i, n in enumerate(names, 1):  # what looks the same in a photograph
            kind[im == i] = {"skid": 100, "trim": 100, "pillar": 101, "black": 102, "within": 102, "liner": 102, "tint": 102, "windscreen": 102, "rearscreen": 102}.get(n, 0 if n in ("paint",) else i) or 1
        edge = lambda a: (cv2.morphologyEx(a, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0)
        any_, rim = distance_transform_edt(~edge(im)), distance_transform_edt(~edge((im > 0).astype(np.uint8)))
        c = CAMS[view]
        said = []
        for name, p in T[view].items():
            if name.startswith(SKIP):
                continue
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            q = np.stack([np.interp(np.linspace(0, s[-1], 60), s, p[:, k]) for k in (0, 1)], 1)
            q = q[(q[:, 0] > 2) & (q[:, 1] > 2) & (q[:, 0] < c.size[0] - 3) & (q[:, 1] < c.size[1] - 3)]
            if not len(q):
                continue
            d = (rim if name.startswith("sil") else any_)[q[:, 1].astype(int), q[:, 0].astype(int)]
            mm = d * (np.linalg.norm(c.place) - 1.6) / c.focal * 1000
            said.append((name, np.median(mm), np.quantile(mm, .9)))
            allm.append((name, view, np.median(mm)))
        said.sort(key=lambda a: -a[1])
        print(view, "median of", len(said), "lines", round(float(np.median([a[1] for a in said])), 1), "mm;", " ".join(f"{a}:{b:.0f}/{e:.0f}" for a, b, e in said[:12]))
        if out:
            rng = np.random.default_rng(4)
            lut = np.zeros((256, 3), np.uint8)
            for i, n in enumerate(names, 1):
                lut[i] = {"paint": (40, 120, 220), "trim": (70, 70, 70), "skid": (110, 110, 110), "pillar": (90, 80, 60), "black": (20, 20, 20), "tint": (120, 60, 30), "windscreen": (120, 60, 30), "rearscreen": (120, 60, 30), "rubber": (30, 30, 30), "liner": (10, 10, 40)}.get(n, rng.integers(120, 255, 3))
            pic = lut[im]
            for name, p in T[view].items():
                cv2.polylines(pic, [np.int32(p * 8)], False, (90, 255, 90) if not name.startswith(SKIP) else (90, 160, 160), 1, cv2.LINE_AA, 3)
            cv2.imwrite(str(Path(out) / f"check_{view}.jpg"), pic, [1, 85])


if __name__ == "__main__":
    main(*sys.argv[1:])
