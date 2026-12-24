"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import AXLE, HERE, SIDE, cameras, survey
K = cameras(); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
def near(n): p = X.get(n + "_r"); return p if p is not None else (X[n + "_l"] * [-1, 1, 1] if n + "_l" in X else X[n])
P = lambda *n: np.array([near(q) if isinstance(q, str) else q for q in n], float)
ring = lambda z, a, b, r=.33: np.array([(.79, .291 + r * np.sin(t), z - r * np.cos(t)) for t in np.radians(np.linspace(a, b, 30))])
# where to start: solved marks and places between them
PLAN = dict(arch_f=ring(-AXLE, -15, 190), arch_r=ring(AXLE, -10, 185), sill_hi=P("dA_lo", "dB_lo", (.78, .33, .80)), sill_lo=P((.76, .19, -.84), (.76, .20, .84)), dA=P("dA_hi", (.79, .80, -.80), (.79, .5, -.80), "dA_lo"), dB=P("dB_hi", (.79, .80, .22), "dB_lo"), dC=P("dC", (.72, 1.05, 1.24), (.79, .7, 1.03), (.78, .33, .80)),
    belt=P((.72, .92, -1.0), "dA_hi", "dB_hi", (.70, 1.07, .9), "dC"), dlo_top=P((.72, .92, -1.0), "pt", (.60, 1.30, -.4), (.56, 1.42, .1), (.56, 1.42, .7), "dC"), glass_side=P("gg", (.60, 1.2, 1.42), "tt"), glass_lo=P("tu", (.3, 1.03, 1.61), (0, 1.03, 1.63)), glass_up=P("gg", (.35, 1.36, 1.38), (0, 1.38, 1.42)), lip=P("gg", (.40, 1.41, 1.42), (0, 1.42, 1.48)),
    gate_lo=P("tl", (.30, .69, 1.64), (0, .69, 1.66)), qs=P("qs_hi", "qs_lo"), low_r=P((.78, .30, 1.50), (.62, .25, 1.60), (.48, .36, 1.66), (.30, .40, 1.67), (0, .37, 1.68)), lamp_ri=P("tt", "tu", (.60, .90, 1.56), "tl"), lamp_ro=P("tl", (.70, .80, 1.52), (.72, 1.0, 1.45), "tt"),
    lamp_fu=P("lt", (.60, .87, -1.50), "bc", "li"), lamp_fl=P("li", (.45, .64, -1.76), (.60, .68, -1.65), "fs_hi", "lt"), bon_front=P("bc", (.25, .82, -1.73), (0, .82, -1.74)), bon_side=P("lt", "bs"), pillar=P("ps", "pt"), fs=P("fs_hi", "fs_lo"), cowl=P("bs", (.35, 1.0, -1.20), (0, 1.0, -1.25)), ws_top=P("wu", (.3, 1.40, -.36), (0, 1.41, -.40)), ws_side=P("wu", (.62, 1.2, -.65), "ps", "bs"),
    slim_u=P("li", (.25, .76, -1.80), (0, .73, -1.82)), slim_l=P((.38, .65, -1.79), (.25, .62, -1.82), (0, .65, -1.84)), gr_u=P((.54, .36, -1.78), (.45, .50, -1.80), (.35, .56, -1.83), (0, .57, -1.86)), gr_l=P((.54, .36, -1.78), (.42, .22, -1.82), (0, .20, -1.87)), low_f=P((.77, .20, -1.48), (.55, .18, -1.72), (.40, .19, -1.80), (0, .19, -1.86)), vent=P((.70, .55, -1.62), (.67, .42, -1.68), (.70, .30, -1.64), (.74, .42, -1.56), (.70, .55, -1.62)))
KNOTS = dict(dA=10, dB=10, dC=14, qs=6, fs=5, sill_hi=7, sill_lo=6, glass_side=6, glass_up=9, glass_lo=6, lip=10, belt=15, dlo_top=18, arch_f=14, arch_r=14, gate_lo=9, lamp_ri=18, lamp_ro=14, low_r=18, bon_side=5, bon_front=6, lamp_fu=12, lamp_fl=16, ws_side=10, ws_top=6, cowl=7, pillar=5, slim_u=12, slim_l=12, gr_u=14, gr_l=12, low_f=12, vent=18)
STIFF = dict(sill_hi=.08, sill_lo=.1, ws_side=.04, ws_top=.1, cowl=.08, bon_front=.08, bon_side=.06, fs=.08, qs=.1, dA=.02, dB=.01, glass_side=.06, glass_up=.05, glass_lo=.08, lip=.04, low_r=.02, lamp_ri=.008, lamp_ro=.01, lamp_fu=.01, lamp_fl=.008, dC=.01, slim_u=.01, slim_l=.01, gr_u=.01, gr_l=.02, low_f=.03, vent=.01, pillar=.1)
T["vent"] = {v: p[:int(len(p) * .86)] for v, p in T["vent"].items()}      # a closed line has no beginning by which to tell its direction
for v, p in T["lamp_r"].items():          # once round the tail lamp, cut at its lower inner tip
    p = np.array(p); m = near("tl") * [SIDE[v], 1, 1]; c = np.linalg.norm(p - K[v].project([m])[0], axis=1).argmin(); T.setdefault("lamp_ri", {})[v] = p[:c + 1]; T.setdefault("lamp_ro", {})[v] = p[c:] if v == "k12" else p[c:c + int(.36 * (len(p) - c))]      # from straight behind the rest is the lamp's outline and not its edge
def bow(n, view, end, others, degree=2):
    """Lines across nose and tail: photographs that look nearly the same way do not hold their depth, and those lines waver. Each is laid on an even bow through its own depth in the mean, by one photograph.
    end: (depth at the middle, depth at the end, how far out the end is) where these are known better than the line itself."""
    way = 1 if view.startswith("k14") else -1; L_ = np.array(out[n]["at"]); p, o = np.array(T[n][view]), K[view].place * [SIDE[view], 1, 1]; d = K[view].sight(p) * [SIDE[view], 1, 1]; t = np.linspace(3.4, 6.9, 5000); X = []
    if end: at = lambda x: end[0] - (end[0] - end[1]) * (x / end[2]) ** 2
    else: E = [x ** (2 * k) for x in [L_[:, 0]] for k in range(degree + 1)]; c = np.linalg.lstsq(np.stack(E, 1), L_[:, 2], rcond=None)[0]; at = lambda x: sum(c[k] * x ** (2 * k) for k in range(degree + 1))
    for q in d[np.abs(p[:, 0] - K[view].project([(0, .5, 1.65 * way)])[0][0, 0]) > 4]: Y = o + q * t[:, None]; X.append(Y[np.abs(Y[:, 2] - at(Y[:, 0])).argmin()])
    X = np.array(X); X = X if X[0, 0] > X[-1, 0] else X[::-1]; X = np.vstack([X, [0, *X[-1][1:]]]) if X[-1, 0] > .003 else X; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; X = np.stack([np.interp(np.linspace(0, s_[-1], 240), s_, X[:, k]) for k in range(3)], 1); miss = {}
    for v in others:
        if v in T[n]: r = K[v].project(X * [SIDE[v], 1, 1])[0]; miss[v] = round(float(np.median(np.linalg.norm(np.array(T[n][v])[:, None] - r[None], axis=2).min(1)) * 6.5 / K[v].focal * 1000), 1)
    return dict(at=np.round(X, 5).tolist(), miss={view: 0, **miss})
BOWS = dict(glass_lo=("k14", (1.632, 1.551, .545)), glass_up=("k14", (1.424, 1.315, .572)), lip=("k14", (1.475, 1.320, .588)), gate_lo=("k14", None), slim_u=("k8s", None), slim_l=("k8s", None), gr_u=("k8s", None), gr_l=("k8s", None), bon_front=("k8s", None))
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, PLAN[n], SIDE, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], *(L[i].round(3).tolist() for i in (0, 60, 120, 180, 239)), flush=True)
    for n, a in BOWS.items():
        if not sys.argv[1:] or n in sys.argv: out[n] = bow(n, *a, ("k12", "k12s", "k3", "k6")); print(f"{n:9} laid on a bow", out[n]["miss"], np.round(out[n]["at"][::60], 3).tolist(), np.round(out[n]["at"][-1], 3).tolist())
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
