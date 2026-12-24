"""look.py OUT VIEW [x0 y0 x1 y1 SCALE] [stripes] [body]: the surfaces, or WORK/body.pkl, through a photograph's camera, beside it. Own views: side, front, back, over, tail, nose."""
import pickle, sys
import cv2, numpy as np
import shape as Sh
from traces import photo
from vehicles import glance, survey
TINT = dict(paint=(200, 190, 185), roof=(200, 190, 185), windscreen=(120, 100, 80), tint=(90, 70, 55), rearscreen=(90, 70, 55), black=(28, 26, 26), gloss=(28, 26, 26), trim=(70, 68, 66), within=(30, 30, 30), rubber=(48, 46, 44), rim=(205, 205, 205), rimdark=(45, 45, 45), chrome=(220, 215, 210), mirror=(215, 205, 200), grille=(45, 44, 44), silver=(190, 190, 190), lens=(150, 145, 140),
    drl=(250, 250, 250), beam=(170, 165, 160), tail=(40, 30, 200), brake=(40, 30, 200), taillens=(50, 40, 170), reverse=(225, 225, 225), reflector=(40, 30, 190), plate=(235, 235, 235))
TINT.update({"turn-" + k: (60, 150, 235) for k in ("fl", "fr", "rl", "rr")})
OWN = dict(side=((14, 1.1, 0), (0, .70, 0)), front=((0, 1.0, -13), (0, .7, 0)), back=((0, 1.0, 13), (0, .7, 0)), over=((5, 6, -9), (0, .6, 0)), tail=((6, 2.2, 9), (0, .7, .2)), nose=((6, 2.0, -9), (0, .7, -.2)))
def sheets():
    out = {}
    for k, s in Sh.load().items():
        nu, nv = s.shape; i = np.arange(nu * nv).reshape(nu, nv); q = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        P, N = s.P, s.N; g = np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]]); q = np.where((np.einsum("ij,ij->i", g, N[q[:, 0]]) < 0)[:, None], q[:, ::-1], q); X = P[q]
        if k == "hull": q = q[(X[:, :, 1] < 1.455).all(1) & ~((X[:, :, 1] > .80 + .25 * (X[:, :, 0] > .5)) & (X[:, :, 2] < -1.1)).any(1) & ~((X[:, :, 1] > 1.085) & (X[:, :, 2] > 1.80)).any(1)]
        if k == "roof": q = q[(X[:, :, 0] < .53).all(1) & (X[:, :, 2] > -.22).all(1) & (X[:, :, 2] < 1.2).all(1)]
        if k == "bonnet": q = q[(X[:, :, 0] < .70).all(1) & (X[:, :, 2] > -2.09 + .3 * X[:, :, 0] ** 2).all(1) & (X[:, :, 2] < -1.1).all(1)]
        if k == "screen": q = q[(X[:, :, 0] < .66 - (X[:, :, 1] - 1.02) * .40).all(1) & (X[:, :, 1] < 1.40).all(1)]
        if k == "glass": q = q[(X[:, :, 0] < .60 - (X[:, :, 1] - 1.12) * .25).all(1) & (X[:, :, 1] > 1.11).all(1) & (X[:, :, 1] < 1.37).all(1)]
        if k == "deck": q = q[(X[:, :, 0] < .60).all(1) & (X[:, :, 2] > 1.80).all(1) & (X[:, :, 2] < 2.18 - .7 * X[:, :, 0] ** 2).all(1)]
        fin = dict(screen="windscreen", glass="tint").get(k, "paint"); out["body", fin] = out.get(("body", fin), []) + [(P, N, q), (P * [-1, 1, 1], N * [-1, 1, 1], q[:, ::-1])]
    return out
if __name__ == "__main__":
    a = sys.argv[1:]; stripes = "stripes" in a; body = "body" in a; a = [q for q in a if q not in ("stripes", "body")]; b = [float(q) for q in a[2:]]
    H = pickle.load(open(Sh.WORK / "body.pkl", "rb")) if body else sheets(); st = ("paint",) if stripes else False; R = []
    for v in a[1].split(","):
        R.append(glance.paint(H, survey.Camera.rough(*OWN[v], 5200, (1700, 800)), (1700, 800), TINT, stripes=st) if v in OWN else glance.beside(H, Sh.K[v], photo(v), TINT, b[:4] or None, b[4] if len(b) > 4 else .5, stripes=st))
    w = max(i.shape[1] for i in R); cv2.imwrite(a[0], np.vstack([np.pad(i, ((0, 0), (0, w - i.shape[1]), (0, 0))) for i in R]), [1, 88])
