"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}."""
import json, sys
import numpy as np
from cams import HERE, load
from scipy.interpolate import BSpline
K = load(); T = json.loads((HERE / "measured/traces.json").read_text())
def side_of(view, p):
    """Which side of the car a trace starts on. Lines across the car start on the near side, and run over the middle."""
    return np.sign(K[view].place[0]) if view != "front" else np.sign(K[view].sight(p[0])[0, 0])
def rough(name, view, axis, at):
    """The trace of one view on a plane of the car."""
    p = np.array(T[name][view], float); d = K[view].sight(p); o = K[view].place
    s = side_of(view, p); k = (at * (s if axis == 0 else 1) - o[axis]) / d[:, axis]; return (o + d * k[:, None])[:: max(1, len(p) // 24)] * [s, 1, 1]
PLAN = dict(spoil=("studr", 2, 1.36), tail_tip=("studr", 2, 1.4), strip=("t", 0, .5), ws_top=("front", 2, -.42), sill_mid=("side", 0, .8), sill_low=("side", 0, .79), nose_fold=("front", 2, -1.57), open_f2=("side", 0, .82), bump_f_low=("front", 2, -1.6), arch_f=("side", 0, .78), arch_r=("side", 0, .78), belt=("side", 0, .74), door_f=("side", 0, .78), door_r=("side", 0, .78), door_lo=("side", 0, .75), roof_lo=("side", 0, .63), pillar=("side", 0, .65),
 glass_lo=("studr", 2, 1.42), tail_top=("studr", 2, 1.5), tail_lo=("studr", 2, 1.53), gate_hi=("studr", 2, 1.45), gate_lo=("studr", 2, 1.53), gate_foot=("studr", 2, 1.55), clad_r=("studr", 2, 1.5), clad_f=("front", 2, -1.53), grille_top=("front", 2, -1.5), grille_lo=("front", 2, -1.5),
 bonnet=("l2", 0, .62), scuttle=None, open_f=("side", 0, .82), fold_f=("side", 0, .83), open_r=("side", 0, .82), fold_r=("side", 0, .83))
BAD = dict(clad_f=("top",), grille_lo=())
def fit(traces, rough, knots=12, n=240, stiff=.02, rounds=40, ends=.05):
    """photos.line, by Gauss-Newton: each click pulls the line square to itself in its picture. Seconds instead of minutes."""
    t = np.r_[[0] * 3, np.linspace(0, 1, knots - 2), [1] * 3]; g = np.linspace(0, 1, n); B = BSpline(t, np.eye(knots), 3)(g)
    r = np.array(rough, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))]
    q = np.linalg.lstsq(B, np.stack([np.interp(g * s[-1], s, r[:, i]) for i in range(3)], 1), rcond=None)[0]; q0 = q.copy()
    D = np.diff(np.eye(knots), 3, axis=0); E = np.diff(np.eye(knots), 1, axis=0); step = s[-1] / (knots - 1); tr = {}
    for v, p in traces.items():
        side = side_of(v, p); tr[v] = (np.array(p, float), side)
    def project(v, X, side): return K[v].project(X * [side, 1, 1])[0]
    for turn in range(rounds):
        A, b, miss, C = [], [], {}, B @ q
        for v, (p, side) in tr.items():
            c = project(v, C, side); mm = np.linalg.norm(K[v].place - C.mean(0) * [side, 1, 1]) / K[v].focal
            if turn == 0 and np.linalg.norm(c[0] - p[0]) + np.linalg.norm(c[-1] - p[-1]) > np.linalg.norm(c[0] - p[-1]) + np.linalg.norm(c[-1] - p[0]): p = p[::-1]; tr[v] = (p, side)
            d = np.linalg.norm(p[:, None] - c[None], axis=2); i = np.maximum.accumulate(d.argmin(1)) if turn > 3 else d.argmin(1); i = np.clip(i, 1, n - 2)
            T_ = c[i + 1] - c[i - 1]; T_ /= np.linalg.norm(T_, axis=1)[:, None] + 1e-9; N = np.c_[-T_[:, 1], T_[:, 0]]
            e = ((p - c[i]) * N).sum(1) * mm; out = np.abs(((p - c[i]) * T_).sum(1)) * mm > .02; w = 1 / (1 + (e / (.03 if turn < 8 else .006)) ** 2) * ~out
            J = np.stack([(project(v, C[i] + h * 1e-4, side) - c[i]) / 1e-4 for h in np.eye(3)], 1)  # [m, axis, pixel]
            a = (J * N[:, None]).sum(2) * mm; W = np.sqrt(w)[:, None] / np.sqrt(len(p)) * 8
            A.append((a[:, :, None] * B[i][:, None, :]).reshape(len(p), -1) * W); b.append(e * W[:, 0]); miss[v] = float(np.sqrt((w * e ** 2).sum() / max(w.sum(), 1)))
        k = stiff if turn > 5 else .3
        for ax in range(3):
            for M, wt, now in ((D, k, D @ q[:, ax]), (E[1:] - E[:-1], k * .1, (E[1:] - E[:-1]) @ q[:, ax]), (np.eye(knots) * .02, 1, .02 * (q - q0)[:, ax]), (np.eye(knots)[[0, -1]] * .1, 1, .1 * (q - q0)[[0, -1], ax])):
                Z = np.zeros((len(M), 3 * knots)); Z[:, ax * knots:(ax + 1) * knots] = M * wt; A.append(Z); b.append(-now * wt)
        x = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)[0]; q = q + np.clip(x.reshape(3, knots).T, -.05, .05)
    return B @ q, miss
def main(only=()):
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n, plan in PLAN.items():
        if not plan or (only and n not in only): continue
        tr = {v: np.array(p) for v, p in T[n].items() if v not in BAD.get(n, ())}
        if n == "strip": r = np.array([[.576, 1.512, -.379], [.57, 1.57, -.28], [.52, 1.6, .4], [.466, 1.521, 1.219]])
        elif n == "bonnet": r = np.linspace([.641, .956, -1.484], [.62, 1.05, -.8], 12)
        else: r = rough(n, *plan)
        L, miss = fit({v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, r, 9 if n in ("door_f", "door_r", "door_lo", "belt", "bonnet", "gate_hi", "gate_lo") else 22, stiff=.1 if n in ("bonnet", "gate_hi", "gate_lo") else .02)
        mm = {v: round(m * 1000, 1) for v, m in miss.items()}
        out[n] = dict(at=np.round(L, 5).tolist(), miss=mm); print(n, mm, L[0].round(3), L[120].round(3), L[-1].round(3), flush=True); f.write_text(json.dumps(out, separators=(",", ":")).replace('}},', '}},\n').replace('},"', '},\n"'))
if __name__ == "__main__": main(sys.argv[1:])
