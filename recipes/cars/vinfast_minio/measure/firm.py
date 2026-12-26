"""Lines whose depth the photographs do not hold, laid on simple surfaces instead. After lines.py; changes measured/lines.json.
Wheel arches, sill and the door's front seam lie where the published width puts them. The side windows lean in by 23 cm a metre: door seams, painted post and windscreen, seen from both sides, say so. The nose is a bow seen
from above and leans back as the side views' outline does. The spoiler is a bow from the solved corner of the tailgate to the end of the car."""
import json
import numpy as np
from scipy.interpolate import PchipInterpolator as Smooth
from marks import HERE, survey
K = survey.load(HERE / "measured/cameras.json"); T = json.loads((HERE / "measured/traces.json").read_text()); f = HERE / "measured/lines.json"; out = json.loads(f.read_text()); A = np.array
at = lambda x, *k: np.interp(x, *k)
def meet(view, px, dist, near=1., far=7.):
    """Where sight lines first come through the surface dist(points) = 0, positive outside. The left side's are mirrored."""
    side = -1. if K[view].place[0] < 0 else 1.; d, o = K[view].sight(A(px, float)) * [side, 1, 1], K[view].place * [side, 1, 1]; t = np.linspace(near, far, 1200); out = []
    for q in d:
        p = o + q * t[:, None]; g = dist(p); i = np.nonzero((g[:-1] > 0) & (g[1:] <= 0))[0]
        if not len(i): continue
        i = i[0]; out.append(p[i] + (p[i + 1] - p[i]) * g[i] / (g[i] - g[i + 1]))
    return A(out)
BELT = ([-.83, -.74, -.634, -.2, .2, .595, .9, 1.19], [.578, .630, .668, .684, .684, .680, .674, .664])
pane = lambda p: p[:, 0] - (at(p[:, 2], *BELT) - at(p[:, 2], [-.7, -.2, .3], [.33, .28, .23]) * (p[:, 1] - 1.05))
_x = np.linspace(0, .748, 400); arch_f = lambda p: p[:, 0] - np.clip(at(p[:, 2] - back(p[:, 1]), np.r_[-9, bow(_x)], np.r_[0, _x]), .69, .742); arch_r = lambda p: p[:, 0] - (.744 - .25 * np.clip(p[:, 2] - 1.16, 0, 9) ** 1.4); sill = lambda p: p[:, 0] - .705
PLAN = ([0, .22, .40, .54, .64, .70, .735, .748], [-1.545, -1.531, -1.494, -1.450, -1.405, -1.345, -1.220, -1.060]); LEAN = ([.26, .36, .47, .55, .63, .71, .79, .87], [-.019, -.019, -.007, .010, .034, .076, .094, .070])      # from bow.py, a little smoothed: the bow from above, and how far it stands back at each height
_p, _l = Smooth(*PLAN), Smooth(*LEAN); bow = lambda x: _p(np.minimum(np.abs(x), .748)); back = lambda y: _l(np.clip(y, .26, .87))
nose = lambda p: bow(p[:, 0]) + back(p[:, 1]) - p[:, 2]
ws = lambda p: at(p[:, 1], [1.017, 1.2, 1.272, 1.328, 1.4, 1.475], [-.869, -.679, -.574, -.473, -.354, -.262]) - at(p[:, 1], [1.02, 1.48], [.20, .012]) * (1 - (np.abs(p[:, 0]) / .60) ** 2) - p[:, 2]      # the windscreen: its side edge is solved from two photographs; how far its middle stands before it, from where the bonnet's outline meets the head-on sight of its foot, and above from its outline against the sky
flank = lambda p: p[:, 0] - at(p[:, 1], [.31, .43, .55, .72, .875, .97, 1.05], [.735, .743, .746, .747, .741, .717, .690])      # the door at its front seam has the section of its rear seam, which four photographs solve, 12 mm farther out: that makes the published width
over = lambda p: nose(p) - .022 * np.clip((.56 - np.abs(p[:, 0])) / .14, .1, 1)      # the bonnet stands 22 mm out over the bright bar, and meets the wing at its corner
lip = lambda p: p[:, 2] - (1.487 - .163 * (np.abs(p[:, 0]) / .56) ** 2.6)
if __name__ == "__main__":
    for n, v, s in (("arch_f", "g3", arch_f), ("arch_r", "g3", arch_r), ("sill_lo", "g3", sill), ("dA", "g3", flank), ("belt", "g3", pane), ("dlo_top", "g3", pane), ("bon_front", "k3", over), ("band", "k3", nose), ("lamp_f", "k3", nose),  ("bump_f", "k3", nose), ("spoil", "g1", lip), ("ws_side", "k3", ws), ("ws_top", "k3", ws), ("ws_low", "k3", ws)):
        t = A(T[n][v]); t = t[np.linspace(0, len(t) - 1, 240).astype(int)]; p = meet(v, t, s); miss = {}
        for w, q in T[n].items():
            if w == v: continue
            side = -1. if K[w].place[0] < 0 else 1.; r = K[w].project(p * [side, 1, 1])[0]; e = np.linalg.norm(r[:, None] - A(q)[None], axis=2).min(0); miss[w] = round(float(np.median(e) * np.linalg.norm(K[w].place - p.mean(0) * [side, 1, 1]) / K[w].focal * 1000), 1)
        print(n, len(p), miss, p[[0, len(p) // 3, 2 * len(p) // 3, -1]].round(3).tolist()); s_ = np.linspace(0, len(p) - 1, 240); p = np.stack([np.interp(s_, np.arange(len(p)), p[:, k]) for k in range(3)], 1); out[n] = dict(at=np.round(p, 5).tolist(), miss={v: 0, **miss})
    # The seam beside the bonnet from the taxi's side view and the head-on one alone, which stand widest apart: the show car's side views put its rear end up to 9 cm farther back, and why is not known.
    d, o, S_ = K["g3"].sight(A(T["bon_side"]["g3"])[::3]), K["g3"].place, A(T["bon_side"]["k3"]); pts = []
    for q in d:
        X = o + q * np.linspace(4, 6.2, 3000)[:, None]; e = np.linalg.norm(K["k3"].project(X * [-1, 1, 1])[0][:, None] - S_[None, ::2], axis=2).min(1); k = e.argmin()
        if e[k] < 5: pts.append(X[k])
    front = A(out["bon_front"]["at"]); pts = A(pts); pts = np.vstack([pts[:-1], front[np.linalg.norm(front[:, :2] - pts[-1, :2], axis=1).argmin()]]); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; t = np.linspace(0, 1, 240); q = np.stack([np.polyval(np.polyfit(s_ / s_[-1], pts[:, k], 5), t) for k in range(3)], 1); out["bon_side"] = dict(at=np.round(q, 5).tolist(), miss=dict(g3=0, k3=0)); print("bon_side", len(pts), q[::48].round(3).tolist(), "off its points", np.abs(np.linalg.norm(pts[:, None] - q[None], axis=2).min(1)).max().round(4))
    f.write_text(json.dumps(out, separators=(",", ":")).replace("}},", "}},\n").replace('},"', '},\n"'))
