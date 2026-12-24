"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
def near(n): p = X.get(n + "_r"); return p if p is not None else (X[n + "_l"] * [-1, 1, 1] if n + "_l" in X else X[n])
P = lambda *n: np.array([near(q) if isinstance(q, str) else q for q in n], float)
# where to start: a view laid on a plane of the car (axis, place), or a few solved marks
PLAN = dict(arch_f=("g3", 0, .735), arch_r=("g3", 0, .735), sill_hi=P("fe", "dA_lo", "dB_lo", "rs"), sill_lo=("g3", 0, .70), dA=P("dA_hi", (.745, .7, -.70), "dA_lo"), dB=P("dB_hi", (.745, .7, .60), "dB_lo"), qs=P("qs_hi", "qs_lo"), fs=P("fs_hi", "fs_lo"), belt=("g3", 0, .69), dlo_top=("g3", 0, .60),
    gate_hi=P("gs", (.50, 1.46, 1.30), "gg"), tail=P("gg", (.60, 1.1, 1.42), "qs_hi", (.50, .80, 1.48), (.30, .76, 1.52), (0, .75, 1.54)), spoil=P("gg", (.45, 1.47, 1.42), (.25, 1.50, 1.47), (0, 1.50, 1.48)), bump_r=P("cr", (.60, .52, 1.52), (.45, .58, 1.54), (0, .60, 1.56)), lamp_r=("g2", 2, 1.46), lamp_seam=("g2", 2, 1.46),
    bon_side=P((.57, .99, -.86), (.62, .93, -1.05), (.52, .86, -1.42)), bon_front=P("bl", (.40, .83, -1.48), (0, .85, -1.54)), band=P((.40, .70, -1.48), (0, .72, -1.55)), lamp_f=("k3", 2, -1.44), bump_f=P((.60, .42, -1.42), (.40, .47, -1.52), (0, .48, -1.56)), ws_side=P("wl", "wu"), ws_top=P("wu", "hm"), ws_low=P("wl", (0, 1.0, -1.05)))
KNOTS = dict(dA=7, dB=7, qs=6, fs=5, sill_hi=7, sill_lo=6, gate_hi=6, spoil=9, belt=15, dlo_top=18, arch_f=14, arch_r=14, tail=18, bump_r=14, lamp_r=18, lamp_seam=10, bon_side=6, bon_front=10, band=6, lamp_f=14, bump_f=10, ws_side=6, ws_top=6, ws_low=6)
STIFF = dict(bon_side=.15, sill_hi=.08, sill_lo=.1, spoil=.06, tail=.04, bump_r=.05, ws_side=.1, ws_top=.1, ws_low=.1, bon_front=.08, band=.1, fs=.08, qs=.04, dA=.03, dB=.03)
SIDE = dict(k3=-1, g1=-1, g2=-1, k5=-1, k6=-1, g3=1)
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}; plan = PLAN[n]
        rough = survey.flat(K[plan[0]], tr[plan[0]], plan[1], plan[2] if plan[1] else plan[2] * SIDE[plan[0]], SIDE[plan[0]], 40) if isinstance(plan, tuple) else plan
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, rough, SIDE, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], *(L[i].round(3) for i in (0, 60, 120, 180, 239)), flush=True)
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
