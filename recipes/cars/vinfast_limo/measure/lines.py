"""Every traced line in space, as the car's right side: measured/lines.json {line: {at, miss in mm of each view}}. `lines.py [NAME ...]`."""
import json, sys
import numpy as np
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); X = {n: np.array(p) for n, p in json.loads((HERE / "measured/points.json").read_text()).items()}
P = lambda *n: np.array([q if not isinstance(q, str) else X.get(q + "_r", X.get(q)) for q in n], float)
# where to start: a view laid on a plane of the car (axis, place), or a few solved marks
PLAN = dict(arch_f=("s1", 0, .92), arch_r=("s1", 0, .92), open_f=("s1", 0, .93), open_r=("s1", 0, .93), sill_hi=P("fe", "dA_lo", "dB_lo", "rs"), sill_lo=("s3", 0, .86), dA=P("dA_hi", (.90, .7, -.93), "dA_lo"), dB=P("dB_hi", (.92, .8, .15), "dB_lo"), dC=P("dC_hi", (.9, 1.0, 1.42), "dC_arch"),
 qs=P("tl", "qs"), fs=P("fs_hi", "ft", "fs_lo"), belt=("s1", 0, .80), dlo_top=("s1", 0, .68), ditch=P("wu", (.57, 1.68, .3), (.56, 1.66, 1.5), "gs"), ws_side=P("wu", "wl"), ws_top=P("wu", (.3, 1.57, -.38), (0, 1.58, -.42)), ws_low=P("wl", (.4, 1.13, -1.25), (0, 1.13, -1.32)),
 bonnet=P((.665, 1.144, -1.119), "fs_hi", (.62, .985, -1.95), (.45, .945, -2.08), (.2, .93, -2.17), (0, .93, -2.19)), nose_fold=("m1", 2, -2.32), lb_top=P("ft", (.6, .90, -2.1), (.3, .87, -2.24), (0, .86, -2.29)), lb_low=P("hb", (.6, .85, -2.12), (.25, .82, -2.26), (.08, .78, -2.29), "vf"), clad_f=P("fa", "fd", (.6, .55, -2.2), (.3, .6, -2.3), (0, .6, -2.33)), hl=("m1", 2, -2.0), gr_top=("m1", 2, -2.27), gr_low=("m1", 2, -2.3),
 tl_top=P((.2, 1.13, 2.39), "gt", "tu", "tl"), tl_low=P((.2, .97, 2.38), "gl", "tb", "tl"), gate_hi=P((.56, 1.60, 1.95), "gs", "gg", "gt"), gate_lo=P("gl", (.61, .8, 2.34), "gb"), gate_foot=P("gb", (.3, .66, 2.40), (0, .66, 2.42)), clad_r=P("gb", "rb", "ra"), rg_low=P("gg", (.3, 1.20, 2.27), (0, 1.19, 2.30)),
 spoil=P("gs", (.45, 1.60, 2.15), (.2, 1.62, 2.22), (0, 1.62, 2.23)), rv=("m2", 0, .84), rr=("m2", 2, 2.34), bump_r=("m2", 2, 2.36), fold_lo=("s3", 0, .90), fold_hi=("s3", 0, .91))
KNOTS = dict(dA=8, dB=11, dC=8, qs=6, fs=6, ws_side=7, ws_top=6, ws_low=7, ditch=9, sill_hi=8, sill_lo=7, gate_foot=7, rg_low=8, spoil=12, hl=24, rv=24, rr=14, belt=16, dlo_top=24, arch_f=18, arch_r=18, open_f=14, open_r=14, clad_f=20, lb_low=24, nose_fold=6, tl_low=18, tl_top=18, bonnet=20)
STIFF = dict(nose_fold=.2, ws_side=.1, ws_low=.1, ws_top=.1, ditch=.06, gate_foot=.06, sill_lo=.1)
SHUT = ("hl", "rv", "rr")
if __name__ == "__main__":
    f = HERE / "measured/lines.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in sys.argv[1:] or PLAN:
        tr = {v: np.array(p) for v, p in T[n].items()}; plan = PLAN[n]
        rough = survey.flat(K[plan[0]], tr[plan[0]], plan[1], plan[2], np.sign(K[plan[0]].place[0]), 40) if isinstance(plan, tuple) else plan
        L, miss = survey.fit(K, {v: p[:: max(1, len(p) // 150)] for v, p in tr.items()}, rough, knots=KNOTS.get(n, 14), stiff=STIFF.get(n, .02))
        out[n] = dict(at=np.round(L, 5).tolist(), miss={v: round(m * 1000, 1) for v, m in miss.items()}); print(f"{n:9}", out[n]["miss"], L[0].round(3), L[120].round(3), L[-1].round(3), flush=True)
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
