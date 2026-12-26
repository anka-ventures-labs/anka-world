"""The nose as one bow seen from above that stands back differently at each height: fitted to its outline in four photographs. Prints what stands in firm.py as PLAN and LEAN, and the miss of each click in mm."""
import json
import numpy as np
from scipy.interpolate import PchipInterpolator as Smooth
from scipy.optimize import least_squares
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); A = np.array
X, Y = A([0, .22, .40, .54, .64, .70, .735, .748]), A([.26, .36, .47, .55, .63, .71, .79, .87]); xs, ys = Smooth(range(8), X)(np.linspace(0, 7, 300)), np.linspace(.26, .87, 50)
ROWS = [(v, side, sgn, A(T["over_front"][v])) for v, side, sgn in (("g3", 1, 1), ("k5", -1, -1), ("k6", -1, -1), ("k3", -1, 1))]; ROWS = [(v, s, g, t[np.linspace(2, len(t) - 3, 24).astype(int)]) for v, s, g, t in ROWS]      # the side of the car it shows, and which way is out in the picture
Q0 = A([-1.538, -1.53, -1.49, -1.42, -1.34, -1.26, -1.17, -1.05, -.02, -.01, 0, .02, .06, .09, .095, .09])
def res(q, apart=False):
    z = Smooth(X, q[:8])(xs) + Smooth(Y, q[8:])(ys)[:, None]; G = np.stack([np.broadcast_to(xs, z.shape), np.broadcast_to(ys[:, None], z.shape), z], -1); out = []
    for v, side, sgn, t in ROWS:
        h = K[v].project((G * [side, 1, 1]).reshape(-1, 3))[0].reshape(*z.shape, 2); far = (h[..., 0] * sgn).argmax(1); edge = h[np.arange(len(ys)), far]; o = np.argsort(edge[:, 1]); out.append((np.interp(t[:, 1], edge[o, 1], edge[o, 0]) - t[:, 0]) * 3 / K[v].focal)
    if apart: return out
    return np.concatenate([*out, (q - Q0) * .05, np.diff(q[:8], 2) * .05, np.diff(q[8:], 2) * .15, [(q[0] + 1.54) * 2]])
if __name__ == "__main__":
    s = least_squares(res, Q0, loss="soft_l1", f_scale=.008, diff_step=1e-4); print("PLAN", X.tolist(), s.x[:8].round(3).tolist()); print("LEAN", Y.tolist(), s.x[8:].round(3).tolist()); print([(e * 1000).round().astype(int).tolist() for e in res(s.x, True)])
