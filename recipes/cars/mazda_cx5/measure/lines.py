"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
right = lambda q: X[q + "_r"] if q + "_r" in X else X[q + "_l"] * [-1, 1, 1] if q + "_l" in X else X[q]
P = lambda *n: np.array([right(q) if isinstance(q, str) else q for q in n], float)
# where to start: a view laid on a plane of the car (axis, place), or a few solved marks
PLAN = dict(arch_f=("sd", 0, .90), arch_r=("sd", 0, .90), dA=P((.83, 1.04, -.82), (.89, .75, -.86), "dA_lo"), dB=P("dB_hi", (.88, .85, .22), (.89, .6, .20), "dB_lo"), dC=P("dC_hi", (.86, 1.05, 1.24), "dC_arch"), sill_hi=P("dA_lo", "dB_lo", (.89, .43, .85)), sill_lo=P((.85, .27, -.8), (.85, .28, .2), (.85, .29, .85)),
 belt=P((.81, 1.10, -.74), "dB_hi", "dC_hi", (.72, 1.30, 1.40), "qt"), dlo_top=P((.80, 1.11, -.74), (.68, 1.36, -.30), (.62, 1.50, .2), (.62, 1.51, .8), (.65, 1.45, 1.25), "qt"), ws_side=P("wu", (.65, 1.35, -.55), (.71, 1.18, -.86)), ws_top=P("wu", (.3, 1.57, -.26), (0, 1.58, -.30), (-.3, 1.57, -.26)),
 gate_a=P((.599, 1.579, 1.553), (.615, 1.55, 1.51), (.613, 1.492, 1.513)), gate_b=P((.613, 1.492, 1.513), (.64, 1.39, 1.68), "gg"), gate_c=P("gg", (.70, 1.23, 1.90), "ts_hi"), gate_lo=P("ts_lo", (.65, .80, 2.16), (.58, .67, 2.20), (0, .66, 2.27)), tl_top=P("tl_t", "ts_hi", "tl_i"), tl_low=P("tl_t", (.74, 1.06, 1.98), "ts_lo", "tl_i"), lid=P("tl_i", (.2, 1.13, 2.21), (.06, 1.13, 2.22)),
 rg_low=P("gg", (.5, 1.25, 1.98), (0, 1.23, 2.05)), spoil=P((.613, 1.492, 1.513), (.56, 1.53, 1.70), (.3, 1.58, 1.90), (-.3, 1.58, 1.90)), qs=P((.80, 1.06, 1.85), (.87, .90, 1.72), (.90, .80, 1.65)), clad_r=P((.89, .50, 1.75), "rr_o", "rr_i", (.4, .55, 2.20), (0, .57, 2.26)),
 fs=P("fs_hi", "fs_lo"), bonnet=P("bcr", (.72, 1.08, -1.05), (.78, .98, -1.55), (.70, .91, -1.85), (.45, .89, -2.03), (.2, .91, -2.13), (.05, .92, -2.15)), brow=P((.47, .84, -2.10), (.3, .87, -2.17), (.08, .88, -2.20)), hl_low=P("hl_t", "fs_hi", (.75, .77, -1.92), (.55, .75, -2.07)), vee=P((.55, .75, -2.07), (.40, .60, -2.15), (.2, .54, -2.20), (.05, .52, -2.22)), clad_f=P((.88, .42, -1.80), (.70, .40, -2.05), (.50, .40, -2.17), (.42, .47, -2.18)))
KNOTS = dict(arch_f=14, arch_r=14, dA=8, dB=10, dC=8, sill_hi=6, sill_lo=5, belt=16, dlo_top=18, ws_side=7, ws_top=6, gate_a=6, gate_b=6, gate_c=6, gate_lo=13, tl_top=7, tl_low=12, lid=5, rg_low=8, spoil=10, qs=6, clad_r=10, fs=5, bonnet=20, brow=9, hl_low=12, vee=9, clad_f=12)
STIFF = dict(sill_lo=.2, sill_hi=.05, clad_r=.05, ws_top=.1, lid=.1, spoil=.05)
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}; plan = PLAN[n]
        rough = survey.flat(K[plan[0]], tr[plan[0]], plan[1], plan[2], np.sign(K[plan[0]].place[0]), 40) if isinstance(plan, tuple) else plan
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, rough, sides={"rv": -1.}, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], L[0].round(3), L[80].round(3), L[160].round(3), L[-1].round(3), flush=True)
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
