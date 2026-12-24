"""The marks as clicked, in enlarged pieces of the photographs, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json. All photographs show one car.
_r is the car's right side (+x), _l its left; a name without either lies on the centre plane. The third number of a place is only where to start.
hf, hr: wheel caps. dA: front door's front seam at the black corner (hi) and at its lower corner (lo). dB: seam between the doors under the window and at the sill. dC: corner of the rear door where the window ends.
bs: where the bonnet's side seam meets the windscreen, lt: rear upper tip of the headlamp, li: its inner corner at the grille, bc: bonnet's front seam at the lamp. ps, pt: seam across the pillar's foot, at the windscreen and at the black corner.
fs: seam of wing and bumper at lamp and arch. fog: fog lamp's bulb. wu: upper corner of the windscreen. hF, hR: door handles, front and rear end. bf, br: badges. fuel: middle of the flap, on the left alone.
tu, tl: tail lamp's inner corners at glass and bumper, tt: its top. gg: outer upper corner of the rear glass. qs: bumper seam at lamp and arch. ro, ri: reflector, outer lower and inner lower corner. p, q: number plates of 520 by 110 mm."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.400 / 2
PIECE = dict(a1=("k6", 60, 320, 1.6), a2=("k6", 860, 320, 1.55), b1=("k3", 120, 180, 1.35), b2=("k3", 860, 180, 1.35), c1=("k12", 120, 230, 1.35), c2=("k12", 900, 230, 1.35), d1=("k14", 220, 120, 1.35), d2=("k14", 900, 120, 1.35), e1=("k8", 320, 230, 1.35), e2=("k8", 900, 230, 1.35))
R = dict(hf=(.77, .291, -AXLE), hr=(.77, .291, AXLE), dA_hi=(.77, .93, -.75), dA_lo=(.78, .27, -.65), dB_hi=(.75, .98, .25), dB_lo=(.78, .28, .25), dC=(.68, 1.12, 1.15), bs=(.62, .98, -1.05), lt=(.66, .88, -1.15), li=(.38, .70, -1.70), bc=(.45, .80, -1.60), ps=(.62, 1.05, -.90), pt=(.70, .98, -.85), fs_hi=(.72, .68, -1.45), fs_lo=(.78, .60, -1.38), fog=(.50, .33, -1.70),
    wu=(.52, 1.42, -.25), hF_f=(.80, .84, .0), hF_r=(.80, .85, .2), hR_f=(.79, .90, .90), hR_r=(.78, .91, 1.10), bf=(0, .77, -1.76), br=(0, .92, 1.72), fuel=(.78, .78, 1.40), tu=(.52, 1.02, 1.62), tl=(.48, .76, 1.70), tt=(.60, 1.07, 1.52), gg=(.52, 1.38, 1.42), qs_hi=(.74, .80, 1.55), qs_lo=(.79, .62, 1.42), ro=(.66, .60, 1.68), ri=(.40, .60, 1.76),
    p_t=(.26, .52, -1.80), p_b=(.26, .41, -1.80), q_t=(.26, .56, 1.78), q_b=(.26, .45, 1.78))
C = dict(a1=dict(hf_l=(1303,1103), bs_l=(1245,420), lt_l=(1200,490), li_l=(655,645), bc_l=(745,600), ps_l=(1415,365), fs_hi_l=(1020,682), fs_lo_l=(1196,820), bf=(399,624), fog_l=(618,1092), p_t_r=(190,884), p_t_l=(477,898), p_b_l=(474,1007), p_b_r=(190,987)),
 a2=dict(hr_l=(1351,975), dA_hi_l=(231,500), dA_lo_l=(318,1063), dB_hi_l=(843,415), dB_lo_l=(874,1003), dC_l=(1262,338), pt_l=(183,402), hF_f_l=(720,537), hF_r_l=(842,527), hR_f_l=(1187,490), hR_r_l=(1290,485), fuel_l=(1400,588), wu_l=(442,98)),
 b1=dict(li_l=(823,793), bc_l=(915,749), bc_r=(203,684), li_r=(218,735), bf=(487,748), fog_l=(805,1243), fog_r=(162,1152), p_t_r=(243,1005), p_b_r=(243,1102), p_b_l=(637,1158), p_t_l=(637,1052)),
 b2=dict(hf_l=(404,1211), hr_l=(1213,944), dA_hi_l=(527,617), dA_lo_l=(583,1160), dB_hi_l=(910,472), dB_lo_l=(932,1030), dC_l=(1140,355), bs_l=(317,533), lt_l=(309,620), ps_l=(440,470), pt_l=(490,520), fs_hi_l=(190,830), fs_lo_l=(348,955), hF_f_l=(850,606), hF_r_l=(928,582), hR_f_l=(1126,512), hR_r_l=(1186,494), wu_l=(598,175)),
 e1=dict(lt_r=(122,533), bc_r=(292,658), li_r=(378,712), fog_r=(342,1270), p_t_r=(541,1052), p_b_r=(541,1187), wu_r=(352,115)), e2=dict(lt_l=(820,540), bc_l=(651,660), li_l=(575,715), fog_l=(605,1277), bf=(83,694), p_t_l=(408,1056), p_b_l=(405,1187), wu_l=(572,105)),
 c1=dict(br=(606,537), tu_l=(200,468), tl_l=(222,755), ri_r=(940,925), ri_l=(268,908), ro_l=(62,905), q_t_l=(395,915), q_t_r=(822,930), q_b_r=(816,1030), q_b_l=(388,1022)),
 c2=dict(hr_r=(461,1179), hf_r=(1165,995), dC_r=(358,347), dB_hi_r=(735,467), dB_lo_r=(792,1081), qs_lo_r=(393,885), qs_hi_r=(275,672), tu_r=(70,447), tl_r=(30,760), tt_r=(178,393), gg_r=(205,182), hR_r_r=(468,535), hR_f_r=(567,543), hF_r_r=(807,580), hF_f_r=(878,592), ro_r=(190,930)),
 d1=dict(tu_l=(311,497), tl_l=(356,872), tt_l=(212,437), gg_l=(318,193), ro_l=(118,1070), ri_l=(487,1077), q_t_l=(666,1083), q_b_l=(660,1218)), d2=dict(br=(83,593), tu_r=(768,508), tl_r=(717,882), tt_r=(860,452), gg_r=(757,208), ri_r=(585,1084), ro_r=(950,1083), q_t_r=(402,1089), q_b_r=(400,1220)))
V = {}
for k, row in C.items(): v, x, y, s = PIECE[k]; V.setdefault(v, {}).update({n: (p[0] / s + x, p[1] / s + y) for n, p in row.items()})
# 69 mm on the full frame of 4000 by 3000, says every picture's own data; the makers' cuts are given by the widths.
f = lambda wide: 69 / 43.27 * 5000 * 1920 / wide
VIEWS = {v: dict(size=(1920, 1440), focal=f(w), sure=True, cropped=w < 4000, at=a, to=(0, .7, 0)) for v, w, a in (("k6", 4000, (-6.8, 1.5, -5.2)), ("k3", 4000, (-4.4, 1.6, -7.0)), ("k8", 3820, (0, 1.6, -8.0)), ("k12", 3930, (4.4, 1.6, 7.0)), ("k14", 3808, (0, 1.6, 8.0)))}
# Three photographs show both sides of the car. A line on the other side is traced under a name of its own, with an s.
SIDE = dict(k3=-1, k6=-1, k8=-1, k8s=1, k12=1, k12s=-1, k14=1, k14s=-1)
def cameras(): K = survey.load(HERE / "measured/cameras.json"); return {v: K[v.rstrip("s")] for v in SIDE}
def marks():
    out = {}
    for v, row in V.items():
        for n, p in row.items():
            base, side = (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") and n[:-2] in R else (n, "")
            x, y, z = R[base]; out.setdefault(n, dict(at=[-x if side == "l" else x, y, z], seen={}))["seen"][v] = [float(q) for q in p]
    return out
LENGTHS = [(f"{p}_{h}_l", f"{p}_{h}_r", .520, .004) for p in "pq" for h in "tb"] + [(f"{p}_t_{s}", f"{p}_b_{s}", .110, .004) for p in "pq" for s in "lr"] + [("hf_l", "hr_l", 2 * AXLE, .003)]
HELD = [(w + s, k, d, e) for w, z in (("hf", -AXLE), ("hr", AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .291, .012), (2, z, .004))]
if __name__ == "__main__":
    q = HERE / "measured/cameras.json"; old = survey.load(q) if "old" in sys.argv else None; M = marks()
    K, X, miss = survey.solve(M, VIEWS, LENGTHS, [h for h in HELD if h[0] in M], old)
    survey.told(K, X, miss, 9); print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    q.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
