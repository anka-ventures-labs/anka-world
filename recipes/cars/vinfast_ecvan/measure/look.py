"""look.py OUT VIEW [x0 y0 x1 y1 SCALE] [stripes]: the surfaces, or WORK/body.pkl if `body` is named, through a photograph's camera, beside it. Own views: side, front, back, over, tail, nose."""
import pickle, sys
import cv2, numpy as np
import shape as Sh
from traces import photo
from vehicles import glance, survey
TINT = dict(paint=(200, 190, 185), roof=(200, 190, 185), windscreen=(120, 100, 80), tint=(90, 70, 55), hatch=(90, 70, 55), rearscreen=(90, 70, 55), black=(28, 26, 26), gloss=(28, 26, 26), trim=(70, 68, 66), within=(30, 30, 30), rubber=(48, 46, 44), rim=(205, 205, 205), rimdark=(45, 45, 45), chrome=(220, 215, 210), mirror=(215, 200, 180), drl=(255, 250, 245), beam=(200, 200, 200), tail=(40, 30, 200), brake=(50, 40, 230), reverse=(230, 230, 230), reflector=(40, 30, 170), silver=(190, 190, 190), smoke=(50, 45, 60), grille=(40, 40, 40), metal=(120, 120, 120), steel=(38, 38, 40), decal=(230, 230, 230), band=(60, 160, 215), lime=(70, 170, 150), dark=(60, 50, 40))
TINT.update({"turn-" + k: (60, 150, 235) for k in ("fl", "fr", "rl", "rr")})
OWN = dict(side=((11, 1.0, 0), (0, .8, 0)), front=((0, 1.2, -13), (0, .8, 0)), back=((0, 1.2, 13), (0, .8, 0)), over=((5, 6, -9), (0, .7, 0)), tail=((4.2, 1.8, 6), (0, .8, .2)), nose=((4.2, 1.6, -6), (0, .8, -.2)))
def sheets():
    out = {}
    for k, s in Sh.load().items():
        nu, nv = s.shape; i = np.arange(nu * nv).reshape(nu, nv); q = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)])
        P, N = s.P, s.N; g = np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]]); q = np.where((np.einsum("ij,ij->i", g, N[q[:, 0]]) < 0)[:, None], q[:, ::-1], q)
        if k == "hull": q = q[(P[q][:, :, 1] > .24).all(1) & ~((P[q][:, :, 1] > 1.02) & (P[q][:, :, 2] < -.95)).any(1) & ~((P[q][:, :, 1] > 1.18) & (P[q][:, :, 2] < -.45)).any(1) & (P[q][:, :, 1] < 1.64).all(1)]
        if k == "roof": q = q[(P[q][:, :, 0] < .74).all(1) & (P[q][:, :, 2] > -.5).all(1) & (P[q][:, :, 2] < 1.80).all(1)]
        if k == "bonnet": q = q[(P[q][:, :, 0] < .74).all(1) & (P[q][:, :, 2] > -1.70).all(1) & (P[q][:, :, 2] < -.95).all(1)]
        if k == "screen": q = q[(P[q][:, :, 0] < .70).all(1)]
        if k == "hatch": q = q[(P[q][:, :, 0] < .66 - (P[q][:, :, 1] - 1.22) * .25).all(1) & (P[q][:, :, 1] < 1.52).all(1) & (P[q][:, :, 1] > 1.2).all(1)]
        fin = dict(hull="paint", bonnet="paint", roof="paint", screen="windscreen", hatch="hatch")[k]; out["body", fin] = out.get(("body", fin), []) + [(P, N, q), (P * [-1, 1, 1], N * [-1, 1, 1], q[:, ::-1])]
    return out
if __name__ == "__main__":
    a = sys.argv[1:]; stripes = "stripes" in a; body = "body" in a; a = [q for q in a if q not in ("stripes", "body")]; b = [float(q) for q in a[2:]]
    H = pickle.load(open(Sh.WORK / "body.pkl", "rb")) if body else sheets()
    if a[1] in OWN: im = glance.paint(H, survey.Camera.rough(*OWN[a[1]], 4300, (1700, 800)), (1700, 800), TINT, stripes=("paint", "roof") if stripes else False)
    else: im = glance.beside(H, Sh.K[a[1]], photo(a[1]), TINT, b[:4] or None, b[4] if len(b) > 4 else .5, stripes=("paint", "roof") if stripes else False)
    cv2.imwrite(a[0], im, [1, 88])
