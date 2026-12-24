"""A quick look without a game engine: the heap painted back to front through a photograph's camera, beside it and as an outline over it.
see.py OUT VIEW [x0 y0 x1 y1 SCALE] : WORK/body.pkl; views are those of cameras.json or front, rear, side, top, three, back."""
import ctypes, pickle, subprocess, sys, tempfile
import numpy as np, cv2
from kit import *
from cams import load
from crop import photo
from vehicles.photos import Camera
TINT = dict(paint=(60, 190, 235), roof=(235, 235, 235), trim=(70, 68, 66), black=(25, 24, 24), rubber=(48, 46, 44), rim=(120, 120, 122), chrome=(215, 210, 205), windscreen=(120, 95, 70), tint=(105, 80, 55), lens=(200, 190, 180), drl=(240, 230, 220), beam=(225, 215, 205), tail=(40, 30, 200), brake=(40, 40, 230), grille=(45, 42, 40), within=(12, 12, 12), cap=(60, 58, 58), gloss=(28, 26, 26), silver=(205, 200, 195), metal=(190, 188, 185), mirror=(235, 220, 200), reverse=(210, 205, 200))
OWN = dict(front=((0, 1, -14), (0, .8, 0)), rear=((0, 1, 14), (0, .8, 0)), side=((14, 1, 0), (0, .8, 0)), top=((.01, 14, 0), (0, .8, 0)), three=((5, 2, -8), (0, .75, 0)), back=((5, 2.4, 8), (0, .75, 0)))
def paint(H, cam, size, s=1., x0=0, y0=0, flat=False):
    w, h = size; im = np.full((h, w, 3), 255, np.uint8); Q, D, C = [], [], []
    for (part, fin), ms in H.items():
        if fin == "lens": continue
        base = A(TINT.get(fin, TINT["drl"] if fin.startswith("turn-f") else TINT["tail"] if fin.startswith("turn-r") else (200, 0, 200)), float)
        for v, n, f in ms:
            q, z = cam.project(v)
            f = f[(z[f] > np.maximum(.05, .5 * np.linalg.norm(v[f] - cam.place, axis=2))).all(1)]
            if not len(f): continue
            t = v[f]; g = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); c = t.mean(1); k = ((cam.place - c) * g).sum(1) > 0; f, c = f[k], c[k]
            if not k.any(): continue
            m = n[f].mean(1); m /= np.linalg.norm(m, axis=1)[:, None] + 1e-9; e = cam.place - c; e /= np.linalg.norm(e, axis=1)[:, None]; r = 2 * (m * e).sum(1)[:, None] * m - e
            lit = .35 + .45 * np.clip(m @ A([.25, .85, -.3]), 0, 1) + .15 * np.clip(m @ e.mean(0), 0, 1) + (.35 if fin in ("paint", "roof", "tint", "windscreen", "black") else .1) * np.clip(r[:, 1] * 2.2, 0, 1)
            Q.append((q[f] - [x0, y0]) * s); D.append(z[f]); C.append(np.clip(base * lit[:, None], 0, 255))
    Q, D, C = np.concatenate(Q), np.concatenate(D), np.concatenate(C)
    p = np.ascontiguousarray(np.dstack([Q, 1 / D[..., None]]).astype(np.float32)); z = np.zeros((h, w), np.float32); im = np.ascontiguousarray(im)
    raster().draw(len(p), p.ctypes.data_as(ctypes.c_void_p), np.ascontiguousarray(C.astype(np.uint8)).ctypes.data_as(ctypes.c_void_p), w, h, z.ctypes.data_as(ctypes.c_void_p), im.ctypes.data_as(ctypes.c_void_p))
    return im
def raster():
    so = Path(tempfile.gettempdir()) / "vf3_ras.so"
    if not so.exists(): subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-o", so, HERE / "measure/ras.c", "-lm"], check=True)
    return ctypes.CDLL(str(so))
def views(): 
    K = load(); K.update({k + "_": Camera.rough(a, b, 5200, (1500, 900)) for k, (a, b) in OWN.items()}); return K
def beside(H, name, box=None, s=1.):
    c = views()[name]
    if name.endswith("_"): return paint(H, c, (1500, 900))
    x0, y0, x1, y1 = box or (0, 0, *c.size); size = (int((x1 - x0) * s), int((y1 - y0) * s)); a = cv2.warpAffine(photo(name), np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), size, flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    b = paint(H, c, size, s, x0, y0); g = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY).astype(float); e = np.hypot(*np.gradient(g)) > 16; o = a.copy(); o[e] = (30, 30, 255)
    return np.vstack([np.hstack([a, b])] + [np.hstack([o, cv2.addWeighted(a, .5, b, .5, 0)])])
if __name__ == "__main__":
    H = pickle.load(open(WORK / "body.pkl", "rb")); out, name, *b = sys.argv[1:]; b = [float(q) for q in b]
    cv2.imwrite(out, beside(H, name, b[:4] or None, b[4] if len(b) > 4 else (b[0] if len(b) == 1 else 1.)) if len(b) != 1 else beside(H, name, None, b[0]), [1, 88])
