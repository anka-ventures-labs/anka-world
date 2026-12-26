"""Corners of the cabin, clicked in four pictures from inside, and their cameras: measured/cabin_cameras.json, cabin_points.json. `python cabin_marks.py`.
cabf is VinFast's own straight-on picture, cabr a wide one from the back seat, cabin one through the driver's door, cabs one of the middle of the dash.
The dash is symmetrical: a name with _r mirrors the one with _l, and `mid` lies on the centre plane. `anchor` ties the inside to the measured body, within a centimetre.
s: screen. n: knobs of the middle vent. vt, vb: ends and lower corners of its frame. b: volume knob. e: ends of the key row. k: three round knobs. p: corners of their panel.
pad: where the soft pad's lower edge bends. w: knob, top and bottom of the outer vents' openings. r: rail over the shelf. c: top of the console, m: mouth of its tray (not in cabf, which shows an earlier one).
v: the wheel's badge. a: outer upper corners of its spokes. f: corners of the windscreen's black print. top: the highest place of the wheel's rim.
The screen and the rim are also seen through the windscreen in the head-on photograph of the outside, whose camera is known: that ties height and scale to the body."""
import json, sys
import numpy as np
from scipy.optimize import least_squares
from cams import HERE, Cam, Camera, load
from vehicles.photos import _calm
SIZE = dict(cabf=(1200, 795), cabr=(2048, 1536), cabin=(1920, 1440), cabs=(1024, 768))
FOC = dict(cabf=1000., cabr=900., cabin=26 / 43.27 * 2400, cabs=760.)
START = dict(cabf=((-.05, 1.12, .35), (-.02, .95, -.7)), cabr=((0, 1.22, .75), (0, .98, -.7)), cabin=((-.75, 1.25, -.1), (-.05, .92, -.75)), cabs=((-.05, 1.18, 0), (0, .95, -.7)))
V = dict(
 cabf=dict(top=(244,111), s_tl=(480.4,138.8), s_tr=(740,138.8), s_br=(736.7,306.7), s_bl=(482.5,305.4), n_l=(536,358), n_r=(682,358), vb_r=(746,390), vt_r=(791,339.6), vb_l=(475.4,390), b=(608.8,416.7), e_l=(529.6,411.7), e_r=(692,412.5), k_l=(543,477), k=(608,477), k_r=(673.8,477),
  p_r=(740,453), p_l=(477.5,453), pad_r=(806.7,297), wk_r=(1153.8,309.6), wt_r=(1149,254), wb_r=(1146,374), rt_r=(1038,336.7), rb_r=(1017,382.5), vl=(182.5,277), vr=(242.5,277), vf=(206,331), a_l=(37.5,278), a_r=(420,278), f_r=(1123,182.5), f_l=(97,164)),
 front=dict(s_tl=(708,237), s_tr=(636,239.5), top=(751,229)),
 cabr=dict(top=(627.5,497.5), s_tl=(906,507), s_tr=(1201,506), s_br=(1194,694), s_bl=(911,694), n_l=(973.5,750), n_r=(1133,750), vb_r=(1184,780), vt_r=(1237,729), vb_l=(923.5,780), b=(1051,813), e_l=(957,809.5), e_r=(1143.5,807), k_l=(983,883.5), k=(1052.6,882.6), k_r=(1122,881), p_r=(1192,854), p_l=(911,855.6), pad_r=(1284,683.5),
  wk_r=(1640,692), wt_r=(1644,626), wb_r=(1626,765), rt_r=(1506,723), rb_r=(1482,767), c_l=(989,914), c_r=(1153,914), m_l=(1026,1137), m_r=(1137,1137), vl=(562,717.5), vr=(640,720), vf=(597,790), a_l=(375,719.6), a_r=(849,726.7), ft_r=(1779,118), ft_l=(307,105)),
 cabin=dict(s_tl=(996.5,322.6), s_tr=(1331,283.5), s_br=(1332.6,530.4), s_bl=(1009,577), n_r=(1264,631), vt_r=(1364,574), vb_r=(1327,653), k_r=(1300,801.7), p_r=(1355,746.5), pad_r=(1394,503), wk_r=(1705,441), wt_r=(1687,390), wb_r=(1686,535), rt_r=(1556.5,511.7), rb_r=(1542,585.6), wk_l=(273,773), wt_l=(243,648), wb_l=(297,898.7), vl=(925,713), vr=(1025,688), vf=(1005,808), a_l=(580,798.7), a_r=(1237,633), f_r=(1522.6,281)),
 cabs=dict(s_tl=(214,38), s_tr=(793,46.7), s_br=(760,398), s_bl=(244,403), n_l=(366.7,490), n_r=(625,483), vt_r=(841.7,451), vb_r=(753,538), vb_l=(261,550), vt_l=(153,465.6), b=(508,603), e_l=(360,584.4), e_r=(649,582), k_l=(385,734.4), k=(510,728), k_r=(632,724.4), p_r=(751,669), p_l=(258,686), pad_r=(911,365.6)))
ROUGH = dict(s_t=(.125, 1.06, -.66), s_b=(.123, .90, -.63), n=(.07, .85, -.62), vb=(.13, .82, -.6), vt=(.17, .87, -.62), b=(0, .79, -.58), e=(.08, .795, -.58), k=(.065, .73, -.56), p=(.13, .75, -.58), pad=(.2, .91, -.64), wk=(.56, .88, -.55), wt=(.56, .94, -.56), wb=(.55, .82, -.54), rt=(.44, .86, -.6), rb=(.42, .82, -.58), c=(.08, .67, -.58), m=(.045, .48, -.45),
 top=(-.37, 1.12, -.42), vl=(-.40, .94, -.34), vr=(-.34, .94, -.34), vf=(-.37, .88, -.32), a_l=(-.54, .94, -.35), a_r=(-.20, .94, -.35))
FREE = {"top", "vl", "vr", "vf", "a_l", "a_r"}  # the wheel has no counterpart on the other side
def anchors():
    from sheets import house
    from kit import Skin, A
    hs = house(); at = lambda x, y: hs.at(hs.beam([x, y, -9], (0, 0, 1)))[0]
    lo, hi = at(.610, 1.098), at(.553, 1.476); return {"f_r": lo, "f_l": lo * [-1, 1, 1], "ft_r": hi, "ft_l": hi * [-1, 1, 1]}
def rough(n, F):
    if n in F: return F[n]
    if n in FREE: return ROUGH[n]
    b, s = (n[:-1], n[-1]) if n[:2] == "s_" else (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") else (n, "")
    x, y, z = ROUGH[b]; return ((-x if s == "l" else 0 if s == "" else x), y, z)
def solve(rounds=3):
    F = anchors(); names = sorted({n for r in V.values() for n in r}); at = {n: i for i, n in enumerate(names)}; order = [v for v in V if v != "front"]; out = load()["front"]; X0 = np.array([rough(n, F) for n in names], float)
    idx = {v: np.array([at[n] for n in V[v]]) for v in order}; px = {v: np.array(list(V[v].values()), float) for v in order}; nc = len(order)
    C0 = np.array([np.r_[Camera.rough(*START[v], FOC[v], SIZE[v]).c, 0, 0] for v in order])
    pairs = [(at[n], at[n[:-1] + "r"]) for n in names if n.endswith("l") and n[:-1] + "r" in at and n not in FREE and n[:-1] + "r" not in FREE]
    def res(p):
        X = p[11 * nc:].reshape(-1, 3); r = []
        for v, c in zip(order, p[:11 * nc].reshape(-1, 11)):
            q, z = Cam(c[:9], SIZE[v], c[9:] * 1000).project(X[idx[v]]); r += [_calm((q - px[v]) / (2.0 * SIZE[v][0] / 1500)).ravel(), np.minimum(z - .05, 0) * 100]
            sure = v == "cabin"; r += [[(c[6] - np.log(FOC[v])) / (.04 if sure else .35)], c[7:9] / ([.05, .02] if v in ("cabin", "cabr") else [.01, .003]), c[9:] / (.012 if v != "cabf" else .15)]
        r.append((out.project(X[[at[n] for n in V["front"]]])[0] - list(V["front"].values())).ravel() / .8)
        r += [(X[a] * [-1, 1, 1] - X[b]) / .004 for a, b in pairs] + [[X[at[n], 0] / .003] for n in ("b", "k")]
        r += [(X[at[n]] - F[n]) / .015 for n in F if n in at] + [((X - X0) / .4).ravel()]
        return np.concatenate([np.ravel(q) for q in r])
    p = np.r_[C0.ravel(), X0.ravel()]
    for k in range(nc):
        f = lambda c: res(np.r_[p[:11 * k], c, p[11 * (k + 1):]]); p[11 * k:11 * (k + 1)] = least_squares(f, p[11 * k:11 * (k + 1)], x_scale="jac", max_nfev=300).x
    for _ in range(rounds): p = least_squares(res, p, x_scale="jac", max_nfev=300).x
    K = {v: Cam(c[:9], SIZE[v], c[9:] * 1000) for v, c in zip(order, p[:11 * nc].reshape(-1, 11))}; X = dict(zip(names, p[11 * nc:].reshape(-1, 3)))
    K["front"] = out; return K, X
if __name__ == "__main__":
    K, X = solve()
    for v in V:
        mm = {n: float(np.linalg.norm(K[v].project([X[n]])[0][0] - q) / K[v].focal * np.linalg.norm(K[v].place - X[n]) * 1000) for n, q in V[v].items()}
        print(f"{v:6} at {K[v].place.round(3)} f {K[v].focal:.0f} k {K[v].c[7:9].round(3)} mid {K[v].mid.round()} median {np.median(list(mm.values())):.1f} mm worst", [(n, round(d, 1)) for n, d in sorted(mm.items(), key=lambda a: -a[1])[:6]])
    print({n: x.round(3).tolist() for n, x in X.items()})
    (HERE / "measured/cabin_cameras.json").write_text(json.dumps({k: c.save(k) for k, c in K.items() if k != "front"}, indent=0)); (HERE / "measured/cabin_points.json").write_text(json.dumps({n: x.round(4).tolist() for n, x in X.items()}, indent=0))
