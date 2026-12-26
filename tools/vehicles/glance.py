"""A look at meshes in a second, without an engine: a heap {(part, finish): [(v, n, f), ...]} through a camera, beside the photograph that the camera
took, or mirroring level stripes, in which every wave of a panel shows.

    glance.paint(heap, camera, (w, h), colours, stripes=True) -> picture
    glance.beside(heap, camera, photo, colours, (x0, y0, x1, y1), scale)     photograph, model, model's edges on the photograph, half and half
"""

import ctypes
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

C = r"""
#include <math.h>
/* triangles of (x, y, 1/z) into a picture with a depth buffer; three values a corner are carried across */
void draw(int n, const float *p, const float *a, int w, int h, float *z, float *out) {
  for (int t = 0; t < n; t++, p += 9, a += 9) {
    float x0 = p[0], y0 = p[1], x1 = p[3], y1 = p[4], x2 = p[6], y2 = p[7], d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
    if (fabsf(d) < 1e-9f) continue;
    int l = (int)ceilf(fminf(x0, fminf(x1, x2))), r = (int)floorf(fmaxf(x0, fmaxf(x1, x2))), o = (int)ceilf(fminf(y0, fminf(y1, y2))), u = (int)floorf(fmaxf(y0, fmaxf(y1, y2)));
    if (l < 0) l = 0; if (o < 0) o = 0; if (r >= w) r = w - 1; if (u >= h) u = h - 1;
    for (int y = o; y <= u; y++) for (int x = l; x <= r; x++) {
      float b = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / d, c = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / d, q = 1 - b - c;
      if (b < -1e-5f || c < -1e-5f || q < -1e-5f) continue;
      float k = q * p[2] + b * p[5] + c * p[8]; int i = y * w + x;
      if (k <= z[i]) continue;
      z[i] = k; for (int e = 0; e < 3; e++) out[i * 3 + e] = q * a[e] + b * a[3 + e] + c * a[6 + e];
    }
  }
}"""
_lib = None


def _raster():
    global _lib
    if _lib is None:
        d = Path(tempfile.mkdtemp())
        (d / "r.c").write_text(C)
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", d / "r.so", d / "r.c", "-lm"], check=True)
        _lib = ctypes.CDLL(str(d / "r.so"))
    return _lib


def paint(heap, cam, size, colours={}, s=1.0, x0=0, y0=0, stripes=False, both=(), empty=255, skip=("lens",)):
    """colours {finish: (blue, green, red)}. both: finishes seen from behind as well. stripes: every finish named in `stripes`, or all with True."""
    w, h = size
    z, out = np.zeros((h, w), np.float32), np.full((h, w, 3), float(empty), np.float32)
    call = lambda *a: _raster().draw(*(x.ctypes.data_as(ctypes.c_void_p) if isinstance(x, np.ndarray) else x for x in a))
    for (part, finish), ms in heap.items():
        if finish in skip:
            continue
        base = np.array(colours.get(finish, (190, 60, 190)), float)
        for m in ms:
            v, n, f = (np.asarray(q) for q in m[:3])
            q, depth = cam.project(v)
            f = f[(depth[f] > 0.05).all(1)]
            if not len(f):
                continue
            t = v[f]
            g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            if finish not in both:
                f = f[((cam.place - t.mean(1)) * g).sum(1) > 0]
            if not len(f):
                continue
            e = cam.place - v
            e /= np.linalg.norm(e, axis=1)[:, None]
            r = 2 * (n * e).sum(1)[:, None] * n - e
            if stripes is True or (stripes and finish in stripes):
                k = np.clip(np.abs((np.degrees(np.arcsin(np.clip(r[:, 1], -1, 1))) / 7) % 2 - 1) * 6 - 2.5, 0, 1)
                c = np.repeat((40 + 200 * k)[:, None], 3, 1)
            else:
                lit = 0.40 + 0.40 * np.clip(n @ np.array([0.25, 0.85, -0.3]), 0, 1) + 0.15 * np.clip((n * e).sum(1), 0, 1) + 0.25 * np.clip(r[:, 1] * 3, 0, 1)
                c = base[None] * lit[:, None]
            p = np.dstack([(q[f] - [x0, y0]) * s, 1 / depth[f][..., None]]).astype(np.float32)
            call(len(f), np.ascontiguousarray(p), np.ascontiguousarray(c[f].astype(np.float32)), w, h, z, out)
    return np.clip(out, 0, 255).astype(np.uint8)


def beside(heap, cam, photo, colours={}, box=None, s=1.0, **k):
    x0, y0, x1, y1 = box or (0, 0, photo.shape[1], photo.shape[0])
    size = (int((x1 - x0) * s), int((y1 - y0) * s))
    a = cv2.warpAffine(photo, np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), size, flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    b = paint(heap, cam, size, colours, s, x0, y0, **k)
    g = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(float)
    o = a.copy()
    o[np.hypot(*np.gradient(g)) > 16] = (30, 30, 255)
    return np.vstack([np.hstack([a, b]), np.hstack([o, cv2.addWeighted(a, 0.5, b, 0.5, 0)])])
