"""Checking only: a photograph with a sheet's grid (thin) and the traces of that view (green) over it."""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageOps

import names
from lines import CAMS
from traces import T


def over(view, sheets, out, extra=(), wide=1500, box=None, step=(10, 6), trace=True):
    im = np.array(ImageOps.exif_transpose(Image.open(names.P + names.N[view])).convert("RGB"))[..., ::-1]
    im = (im * .75).astype(np.uint8).copy()
    c = CAMS[view]
    for S, col in sheets:
        G, N = S.P.reshape(*S.shape, 3), S.N.reshape(*S.shape, 3)
        for s in (1, -1):
            f = A = np.array([s, 1, 1])
            q, z = c.project((G * f).reshape(-1, 3))
            q = q.reshape(*S.shape, 2)
            see = (((c.place - G * f) * (N * f)).sum(-1) > 0) & (z.reshape(S.shape) > .1)
            for ln, vis in [(q[i], see[i]) for i in range(0, S.shape[0], step[0])] + [(q[:, j], see[:, j]) for j in range(0, S.shape[1], step[1])]:
                for a, b, v in zip(ln[:-1], ln[1:], vis[:-1] & vis[1:]):
                    if v and abs(a).max() < 5000 and abs(b).max() < 5000:
                        cv2.line(im, tuple(int(t * 8) for t in a), tuple(int(t * 8) for t in b), col, 1, cv2.LINE_AA, 3)
    if trace:
        for p in T[view].values():
            cv2.polylines(im, [np.int32(p * 8)], False, (90, 255, 90), 1, cv2.LINE_AA, 3)
    for P, col in extra:
        q, z = c.project(np.asarray(P))
        cv2.polylines(im, [np.int32(q * 8)], False, col, 1, cv2.LINE_AA, 3)
    if box:
        im = im[box[1]:box[3], box[0]:box[2]]
    k = wide / im.shape[1]
    cv2.imwrite(out, cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 85])
