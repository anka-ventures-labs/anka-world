"""flat.py OUT VIEW plane:x|y|z at a0 a1 b0 b1 SCALE: a photograph laid flat on a plane of the car, with a grid in metres (10 cm). x: z across, y up; z: x across, y up; y: z across, x up."""
import sys, numpy as np, cv2
from cams import HERE, load
from crop import photo
def flat(v, plane, at, a0, a1, b0, b1, s, bulge=None):
    K = {**load(), **(load(HERE / "measured/cabin_cameras.json") if (HERE / "measured/cabin_cameras.json").exists() else {})}[v]; a, b = np.meshgrid(np.arange(a0, a1, 1 / s), np.arange(b1, b0, -1 / s)); c = np.full_like(a, at) if bulge is None else at + bulge(a, b)
    X = {"x": (c, b, a), "z": (a, b, c), "y": (b, c, a)}[plane]; q, z = K.project(np.stack([k.ravel() for k in X], 1)); q = q.reshape(*a.shape, 2).astype(np.float32)
    return cv2.remap(photo(v), q[..., 0], q[..., 1], cv2.INTER_CUBIC)
def grid(im, a0, b1, s, d=.1):
    h, w = im.shape[:2]
    for g in np.arange(np.ceil(a0 / d) * d, a0 + w / s, d): x = int((g - a0) * s); cv2.line(im, (x, 0), (x, h), (0, 255, 255), 1); cv2.putText(im, f"{g:.2f}", (x + 2, 11), 0, .38, (0, 0, 255), 1)
    for g in np.arange(np.ceil((b1 - h / s) / d) * d, b1, d): y = int((b1 - g) * s); cv2.line(im, (0, y), (w, y), (0, 255, 255), 1); cv2.putText(im, f"{g:.2f}", (2, y - 2), 0, .38, (0, 0, 255), 1)
    return im
if __name__ == "__main__":
    o, v, pl, *r = sys.argv[1:]; at, a0, a1, b0, b1, s = map(float, r[:6]); d = float(r[6]) if len(r) > 6 else .1
    im = flat(v, pl, at, a0, a1, b0, b1, s); cv2.imwrite(o, grid(im, a0, b1, s, d), [1, 90])
