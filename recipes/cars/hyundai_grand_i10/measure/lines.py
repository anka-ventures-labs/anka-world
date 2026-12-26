"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import AXLE, HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
def near(n): p = X.get(n + "_r"); return p if p is not None else (X[n + "_l"] * [-1, 1, 1] if n + "_l" in X else X[n])
P = lambda *n: np.array([near(q) if isinstance(q, str) else q for q in n], float)
ring = lambda z, a, b, r=.33: np.array([(.81, .285 + r * np.sin(t), z - r * np.cos(t)) for t in np.radians(np.linspace(a, b, 30))])
# where to start: solved marks and places between them
PLAN = dict(arch_f=ring(-AXLE, -15, 190), arch_r=ring(AXLE, -10, 195), sill_hi=P("dA_c", "dB_lo", (.80, .33, .85)), sill_lo=P((.76, .19, -.84), (.76, .19, .84)), dA=P("dA_hi", "dA_sh", (.82, .6, -.86), "dA_c"), dB=P("dB_hi", "dB_sh", (.82, .6, .20), "dB_lo"), dC=P("dC", (.70, 1.05, 1.24), (.80, .7, 1.03), (.80, .33, .82)),
    belt=P("bt", "dA_hi", "dB_hi", (.70, 1.06, .9), "dC"), dlo_top=P("bt", (.60, 1.25, -.5), (.56, 1.42, .1), (.56, 1.42, .7), "dC"), gate=P("rf", (.60, 1.38, 1.30), "gg", (.62, 1.2, 1.45), "gl"), glass_lo=P("gl", (.35, 1.06, 1.66), (0, 1.04, 1.72)), glass_up=P("gg", (.35, 1.37, 1.38), (0, 1.39, 1.42)), lip=P((.60, 1.34, 1.28), (.35, 1.42, 1.44), (0, 1.44, 1.50)),
    gate_lo=P("gb", (.52, .74, 1.72), (.30, .72, 1.77), (0, .72, 1.80)), roof_end=P("rf", (.25, 1.47, 1.30), (0, 1.48, 1.32)), groove=P("rf", (.55, 1.46, .5), (.52, 1.42, -.25)), qs=P("lb", "qs"), low_r=P((.78, .24, 1.58), (.5, .27, 1.72), (.15, .30, 1.78)),
    lamp_r=P("lf", (.70, 1.0, 1.45), "gt", "gi", "gb", "lb", "lf"), lamp_fu=P("lt", (.62, .86, -1.45), "bc", "li"), lamp_fl=P("li", (.55, .66, -1.72), "fs_hi", (.74, .80, -1.45), "lt"), bon_front=P("bc", (.25, .82, -1.74), (0, .83, -1.77)), bon_side=P("lt", "bs", "bt"), pillar=P("bs", "bs_hi"), fs=P("fs_hi", "fs_lo"),
    gr_u=P("go", (.36, .60, -1.86), (0, .62, -1.87)), gr_l=P("go", (.33, .35, -1.88), (0, .34, -1.90)), fog=P((.60, .48, -1.74), (.50, .42, -1.82), (.42, .31, -1.86), (.60, .31, -1.78), (.71, .33, -1.70), (.66, .45, -1.71), (.60, .48, -1.74)), low_f=P((.79, .20, -1.55), (.62, .20, -1.76), (.3, .22, -1.88), (0, .22, -1.89)), ridge=P((.62, 1.0, -1.10), (.56, .93, -1.40), (.48, .86, -1.60)), crease=P("dA_sh", "hF_f", "hF_r", "dB_sh", "hR_r", "lf"),
    cowl=P("bs_hi", (.35, 1.02, -1.15), (0, 1.02, -1.20)), ws_top=P("wu", (.3, 1.42, -.42), (0, 1.43, -.46)), ws_side=P("wu", (.63, 1.2, -.72), "bs_hi"))
KNOTS = dict(dA=9, dB=9, dC=14, qs=6, fs=5, sill_hi=7, sill_lo=6, glass_up=7, lip=7, glass_lo=8, belt=15, dlo_top=18, arch_f=14, arch_r=14, gate=12, gate_lo=14, roof_end=6, groove=7, lamp_r=24, low_r=10, bon_side=6, bon_front=6, lamp_fu=16, lamp_fl=18, gr_u=12, gr_l=12, fog=22, low_f=10, crease=8, ridge=6, ws_side=8, ws_top=6, cowl=8, pillar=6)
STIFF = dict(sill_hi=.08, sill_lo=.1, ws_side=.06, ws_top=.1, cowl=.08, bon_front=.08, bon_side=.06, fs=.08, qs=.06, dA=.02, dB=.01, roof_end=.1, groove=.1, glass_up=.08, lip=.06, glass_lo=.05, low_r=.05, lamp_r=.006, lamp_fu=.006, lamp_fl=.006, gr_u=.01, gr_l=.01, fog=.006, low_f=.03, crease=.1, ridge=.1, dC=.01)
SIDE = dict(s0=-1, s1=-1, w0=1, w1=1, o6=-1, g2=-1, o4=1, o5=1, b2=-1)
for v, p in T["lamp_f"].items():          # once round the headlamp, cut at its inner tip
    p = np.array(p); k = np.linalg.norm(p - K[v].project([near("li") * [SIDE[v], 1, 1]])[0], axis=1).argmin(); T.setdefault("lamp_fu", {})[v] = p[:k + 1].tolist(); T.setdefault("lamp_fl", {})[v] = p[k:].tolist()
for v in list(T["lamp_fu"]):
    if len(T["lamp_fu"][v]) < 3: raise SystemExit(v)
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, PLAN[n], SIDE, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], *(L[i].round(3).tolist() for i in (0, 60, 120, 180, 239)), flush=True)
    if not sys.argv[1:] or "lip" in sys.argv:      # the spoiler's edge: no two photographs hold its depth. The side view and the brake lamp's place have its middle at 1.45 m, its end is solved; laid on an even bow between them by the photograph behind on the right
        o, t, X = K["w1"].place, np.linspace(1.5, 4.5, 6000), []
        for q in K["w1"].sight(np.array(T["lip"]["w1"])): Y = o + q * t[:, None]; X.append(Y[np.abs(Y[:, 2] - 1.450 + .165 * (Y[:, 0] / .599) ** 2).argmin()])
        X = np.array(X); X = X[np.argsort(-X[:, 0])]; X = X[X[:, 0] > .02]; X = np.vstack([X, [0, X[-1][1], 1.450]]); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; X = np.stack([np.interp(np.linspace(0, s_[-1], 240), s_, X[:, k]) for k in range(3)], 1); miss = {}
        for v in ("s1", "o5"): r = K[v].project(X * [SIDE[v], 1, 1])[0]; miss[v] = round(float(np.median(np.linalg.norm(np.array(T["lip"][v])[:, None] - r[None], axis=2).min(1)) * np.linalg.norm(K[v].place - X[120] * [SIDE[v], 1, 1]) / K[v].focal * 1000), 1)
        out["lip"] = dict(at=np.round(X, 5).tolist(), miss=dict(w1=0, **miss)); print("lip laid on a bow", miss, X[::60].round(3).tolist())
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
