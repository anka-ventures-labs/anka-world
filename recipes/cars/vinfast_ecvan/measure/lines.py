"""Every line that two photographs show, in space, as the van's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
def near(n): p = X.get(n + "_r"); return p if p is not None else (X[n + "_l"] * [-1, 1, 1] if n + "_l" in X else X[n])
P = lambda *n: np.array([near(q) if isinstance(q, str) else q for q in n], float)
PLAN = dict(groove=P((.66, 1.62, -.45), (.70, 1.68, .3), "rg"), window=P("wa", (.75, 1.50, -.50), "wt", "wb"), belt=P("wa", "wb"), sill=P("fe", "rs"), arch_r=("v0", 0, .82), gate=P("tt", (.68, 1.3, 1.83), "tb"), gate_foot=P("tb", (0, .43, 1.92)), foot_side=P("tb", "cr", "ra"), field=("v7", 0, .78))
KNOTS = dict(groove=8, window=16, belt=6, sill=6, arch_r=14, gate=8, gate_foot=6, foot_side=8, field=14); STIFF = dict(groove=.05, belt=.08, sill=.1, gate=.05, gate_foot=.1, foot_side=.05)
SIDE = dict(v0=-1, v7=1, v11=-1)
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}; plan = PLAN[n]
        rough = survey.flat(K[plan[0]], tr[plan[0]], plan[1], plan[2], SIDE[plan[0]], 40) if isinstance(plan, tuple) else plan
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, rough, SIDE, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], *(L[i].round(3) for i in (0, 60, 120, 180, 239)), flush=True)
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
