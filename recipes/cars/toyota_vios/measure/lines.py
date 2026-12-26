"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
P = lambda *n: np.array([q if not isinstance(q, str) else X.get(q + "_r", X.get(q)) for q in n], float)
# where to start: a view laid on a plane of the car (axis, place), or a few solved marks
PLAN = dict(deck=P((.605, 1.06, 1.97), (.3, 1.07, 2.12), (0, 1.07, 2.15), (-.3, 1.07, 2.12), (-.55, 1.06, 2.0)), arch_f=("mf", 0, .86), arch_r=("mr", 0, .84), dA=P((.80, .93, -.75), (.83, .70, -.86), (.84, .5, -.87), "dA_lo"), dB=P("dB_hi", (.83, .75, .27), (.83, .5, .25), "dB_lo"), dC=P("dC_hi", (.80, .85, 1.08), (.83, .6, .9), "dC_lo"), sill_hi=P("dA_lo", "dB_lo", "dC_lo"), sill_lo=P((.80, .22, -.9), (.79, .22, 0), (.79, .23, .85)),
 belt=P((.76, .98, -.55), "dB_hi", "dC_hi", "qt"), sail=P("sf", (.76, .95, -.8), (.77, .965, -.6)), dlo_top=P("sf", (.66, 1.2, -.5), (.58, 1.37, 0), (.57, 1.40, .5), (.60, 1.3, 1.0), "qt"), ws_side=P((.478, 1.392, -.215), (.58, 1.24, -.6), (.66, 1.08, -.95), "bcr"), ws_top=P((.54, 1.40, -.15), (.3, 1.43, -.22), (-.3, 1.43, -.22)),
 ditch=P((.54, 1.40, -.15), (.53, 1.44, .3), (.53, 1.43, .8), "re"), rg_side=P("re", (.58, 1.24, 1.5), "bg"), rg_top=P("re", (.3, 1.39, 1.20), (0, 1.40, 1.21)), rg_low=P("bg", (.4, 1.12, 1.83), (0, 1.12, 1.86)), bs1=P("bg", (.62, 1.07, 1.95), "ts_hi"), bs2=P("ts_lo", (.52, .68, 2.17), (.42, .62, 2.20), (0, .61, 2.24)),
 lid=P("tl_i", (0, .90, 2.21)), tl_top=P("tl_t", (.74, .99, 1.8), "ts_hi", (.4, .97, 2.14), "tl_i"), tl_low=P("tl_t", "qb", "ts_lo", (.42, .885, 2.14), "tl_i"), qs=P("qb", (.80, .72, 1.75), "rb"), rb_low=P((.80, .27, 1.72), (.70, .28, 2.0), (.45, .30, 2.17), (0, .34, 2.23)),
 fs=P("fs_hi", "fs_lo"), bonnet=P("bcr", (.70, .97, -1.25), "hl_t", (.60, .86, -1.75), (.33, .80, -2.03), (0, .78, -2.09)), hl_low=P("hl_t", (.77, .85, -1.5), "fs_hi", (.62, .69, -1.88), (.42, .68, -2.0), "hl_i"), mouth=P((.45, .67, -2.02), (.40, .62, -2.06), (.5, .45, -2.06), (.62, .28, -2.0)),
 fold_hi=P((.80, .96, .75), (.80, .95, .3), (.82, .88, -.4), (.83, .78, -.86)), fold_lo=P((.82, .42, .75), (.83, .41, .25), (.83, .38, -.8)))
KNOTS = dict(lip=7, deck=7, arch_f=14, arch_r=18, dA=9, dB=11, dC=11, sill_hi=6, sill_lo=5, belt=12, sail=5, dlo_top=20, ws_side=7, ws_top=6, ditch=7, rg_side=6, rg_top=6, rg_low=8, bs1=11, bs2=14, lid=6, tl_top=16, tl_low=16, qs=9, rb_low=10, fs=6, bonnet=22, hl_low=18, mouth=10, fold_hi=7, fold_lo=6)
STIFF = dict(mouth=.04, lip=.2, deck=.2, ditch=.1, sill_lo=.2, rb_low=.1, ws_top=.1, rg_top=.1, fold_hi=.2, fold_lo=.2)
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}; plan = PLAN[n]
        rough = survey.flat(K[plan[0]], tr[plan[0]], plan[1], plan[2], np.sign(K[plan[0]].place[0]), 40) if isinstance(plan, tuple) else plan
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, rough, sides={"b2": 1.}, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], L[0].round(3), L[80].round(3), L[160].round(3), L[-1].round(3), flush=True)
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
