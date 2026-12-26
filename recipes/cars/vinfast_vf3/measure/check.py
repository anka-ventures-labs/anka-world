"""How far the finished meshes' outline lies from the outline of the car traced in each photograph, in millimetres. Writes measured/outlines.json."""
import pickle, sys
import numpy as np, cv2
from kit import *
from cams import load
from see import raster
import ctypes
def mask(H, cam, size, skip=("mirror",)):
    w, h = size; tri = []
    for (part, fin), ms in H.items():
        if fin in skip: continue
        for v, n, f in ms: q, z = cam.project(v); tri.append(np.dstack([q[f], (1 / np.maximum(z, .1))[f][..., None]]))
    p = np.ascontiguousarray(np.concatenate(tri).astype(np.float32)); z = np.zeros((h, w), np.float32); im = np.zeros((h, w, 3), np.uint8); c = np.full((len(p), 3), 255, np.uint8)
    raster().draw(len(p), p.ctypes.data_as(ctypes.c_void_p), c.ctypes.data_as(ctypes.c_void_p), w, h, z.ctypes.data_as(ctypes.c_void_p), im.ctypes.data_as(ctypes.c_void_p)); return im[..., 0] > 0
if __name__ == "__main__":
    H = pickle.load(open(WORK / "body.pkl", "rb")); K = load(); T = measured("traces"); out = {}
    H = {k: [m for m in v if not (k[1] == "gloss" and m[0][:, 1].min() > 1.56)] for k, v in H.items()}  # no aerial
    for n, side in (("over_side", "roof"), ("over_nose", "bonnet")):
        for v, p in T[n].items():
            m = mask(H, K[v], K[v].size); inside = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5); beyond = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
            x, y = np.round(np.array(p)).astype(int).T; d = (inside - beyond)[np.clip(y, 0, m.shape[0] - 1), np.clip(x, 0, m.shape[1] - 1)]; mm = d / K[v].focal * float(np.linalg.norm(K[v].place - [0, 1.2, 0])) * 1000  # + the model stands out
            out[f"{side} {v}"] = dict(median=round(float(np.median(mm)), 1), worst95=round(float(np.percentile(abs(mm), 95)), 1)); print(side, v, out[f"{side} {v}"])
    (MEASURED / "outlines.json").write_text(json.dumps(out, indent=0))
