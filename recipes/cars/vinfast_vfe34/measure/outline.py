"""How far the finished body's outline lies from that of VinFast's drawings, in millimetres:  python outline.py  (needs WORK/body.pkl and the drawings).
Left out: call-outs drawn over the car, the plate's bracket and underbody that the model has not got, and wheels where a drawing lets them hang."""
import pickle, os, sys
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial import cKDTree
from space import VIEW
import shot
H = pickle.load(open(Path(os.environ.get("WORK", ".")) / "body.pkl", "rb"))
# view: the parts of the drawing that count, as boxes in its pixels
USE = dict(S=[(30, 60, 1500, 740), (1500, 60, 1890, 300), (1990, 300, 2425, 480), (20, 560, 280, 770), (1700, 740, 1770, 830), (2190, 745, 2480, 815), (300, 780, 690, 950), (1790, 780, 2165, 950)],
           F=[(60, 50, 480, 640), (690, 200, 830, 640), (5, 195, 135, 290)], R=[(60, 60, 400, 575), (640, 200, 720, 575), (10, 200, 110, 285)], T=[(60, 55, 545, 840), (545, 0, 660, 90), (660, 50, 1830, 840)])
for v, boxes in USE.items():
    c = VIEW[v]
    im = shot.photo(v)
    a = (im.astype(int).sum(2) < 735).astype(np.uint8)
    b = np.zeros_like(a)
    for (p, f), L in H.items():
        for m in L:
            q, d = c.project(m[0])
            q = np.int32(np.round(c.pix(q, True) * 16))
            for t in q[m[2]]: cv2.fillConvexPoly(b, t, 1, shift=4)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    con = lambda m: np.concatenate([k[:, 0] for k in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(k) > 60]).astype(float)
    ca, cb = con(a), con(b)
    k = np.zeros(len(ca), bool)
    for x0, y0, x1, y1 in boxes: k |= (ca[:, 0] > x0) & (ca[:, 0] < x1) & (ca[:, 1] > y0) & (ca[:, 1] < y1)
    ca = ca[k]
    mm = cKDTree(cb).query(ca)[0] / c.focal * np.linalg.norm(c.place - [0, .8, 0]) * 1000
    print(v, "outline mm: median %.1f, 75%% %.1f, 90%% %.1f, worst %.0f" % (*np.percentile(mm, [50, 75, 90]), mm.max()), "worst at", [tuple(int(x) for x in ca[i]) for i in np.argsort(-mm)[:400:60]])
    o = im.copy(); o[cb[:, 1].astype(int), cb[:, 0].astype(int)] = (0, 0, 255)
    cv2.imwrite(str(Path(os.environ.get("WORK", ".")) / f"outline_{v}.png"), o)
