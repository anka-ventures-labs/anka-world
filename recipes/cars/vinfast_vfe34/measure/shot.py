"""A quick look at meshes through a solved camera, in a second or two and without a renderer: triangles are strewn with points and the nearest wins.
    shot([(vertices, normals, triangles, colour), ...], "p64", scale) -> picture;  beside(picture, "p64") lays the photograph next to it"""
import os
import sys
from pathlib import Path
import cv2
import numpy as np
from space import VIEW
import crop
FILES = dict(p64="64", p11="11", p58="58", p53="53", p62="62", p63="63")
CAD = os.environ["WORK"] + "/"      # the folder with the drawings, outside the repository


def shot(rows, view, scale=0.5, dots=2.5, zebra=False, cam=None, size=None):
    c = cam or VIEW[view]
    w, h = size or c.picture
    W, H = int(w * scale), int(h * scale)
    z, rgb = np.full(W * H, np.inf), np.full((W * H, 3), 255, np.uint8)
    dice = np.random.default_rng(1)
    sun = np.array([.35, .8, -.45]); sun /= np.linalg.norm(sun)
    for v, n, f, col in rows:
        p, d = c.project(v)
        p = (c.pix(p, True) if hasattr(c, "pix") else p) * scale
        a = p[f]
        on = (d[f] > .05).all(1) & (a[..., 0].max(1) > 0) & (a[..., 0].min(1) < W) & (a[..., 1].max(1) > 0) & (a[..., 1].min(1) < H)
        a, f = a[on], f[on]
        if not len(f): continue
        e1, e2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
        area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
        area = np.where((d[f] > .05).all(1), np.minimum(area, 4e5), 0)
        k = np.ceil(area * dots + 1).astype(int)
        t = np.repeat(np.arange(len(f)), k)
        r, s = dice.random((2, len(t)))
        r, s = np.where(r + s > 1, 1 - r, r), np.where(r + s > 1, 1 - s, s)
        g = np.stack([1 - r - s, r, s], 1)[..., None]
        X, N, D = (v[f[t]] * g).sum(1), (n[f[t]] * g).sum(1), (d[f[t]] * g[..., 0]).sum(1)
        q, _ = c.project(X)
        q = (c.pix(q, True) if hasattr(c, "pix") else q) * scale
        i, j = q[:, 0].astype(int), q[:, 1].astype(int)
        ok = (i >= 0) & (i < W) & (j >= 0) & (j < H) & (D > .05)
        N, X, D, key = N[ok], X[ok], D[ok], (j * W + i)[ok]
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        e = X - c.place
        e /= np.linalg.norm(e, axis=1)[:, None]
        R = e - 2 * (e * N).sum(1)[:, None] * N
        back = (e * N).sum(1) > .05
        if zebra:
            l = np.where(np.sin(R[:, 1] * 22 + R[:, 0] * 4) > 0, .95, .35)
        else:
            sky = np.where(R[:, 1] > 0, .55 + .45 * np.clip(1 - np.abs(R[:, 1] - .25) * 1.6, 0, 1), .16 + .1 * np.clip(-R[:, 1], 0, 1))
            fr = .05 + .95 * (1 - np.clip(np.abs((e * N).sum(1)), 0, 1)) ** 5
            l = .28 + .30 * np.clip(N @ sun, 0, 1) + .35 * (N[:, 1] * .5 + .5)
        shade = np.array(col)[None, ::-1] * l[:, None]
        if not zebra: shade = shade * (1 - fr[:, None]) + (sky * (fr * 1.6 + .05))[:, None]
        shade = np.clip(shade * 255, 0, 255)
        shade[back] = (200, 0, 255)
        o = np.lexsort((-D, key))
        key, D, shade = key[o], D[o], shade[o]
        last = np.r_[key[1:] != key[:-1], True] if len(key) else np.zeros(0, bool)
        key, D, shade = key[last], D[last], shade[last]
        m = D < z[key]
        z[key[m]], rgb[key[m]] = D[m], shade[m]
    return rgb.reshape(H, W, 3)


def photo(view):
    return crop.load(FILES[view]) if view in FILES else cv2.imread(CAD + VIEW[view].photo)


def beside(im, view, box=None, mix=False):
    a = cv2.resize(photo(view), im.shape[1::-1], interpolation=cv2.INTER_AREA)
    if mix:
        g = cv2.Canny(im, 60, 160)
        a = a.copy(); a[g > 0] = (0, 0, 255)
    out = np.hstack([a, im]) if box is None else np.hstack([q[box[1]:box[3], box[0]:box[2]] for q in (a, im)])
    return out
