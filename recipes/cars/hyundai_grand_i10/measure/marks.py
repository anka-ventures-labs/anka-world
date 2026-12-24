"""The marks as clicked, in the pixels of each photograph's file, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json.
_r is the car's right side (+x), _l its left; a name without either lies on the centre plane. The third number of a place is only where to start.
hf, hr: wheel caps. dA: front door's front seam, at the black corner (hi), at the crease (sh), its lower corner (c), and where the sill's own seam begins (lo). dB: seam between the doors, under the moulding, at the crease, at the sill.
dC: upper corner of the rear door where the window ends. bt: front tip of the black corner. bs: where the seam across the pillar's foot meets the long seam, and its upper end. lt, li: headlamp's rear and inner tip. bc: bonnet's front seam at the lamp.
fs: seam of wing and bumper at lamp and arch. fog: middle of the fog lamp. go: outer corner of the grille. wu: upper corner of the windscreen. hF, hR: door handles, front and rear end. bf, br: badges.
gg: tailgate glass, outer upper corner; gl: where its seam leaves the glass; gt, gi, gb: seam in and out of the lamp and the lamp's inner corner; lb, lf: lamp's lower and front corner; rf: end of the roof's groove; qs: bumper seam at the rear arch.
ro, ri: reflector, outer upper and inner lower corner. fuel: middle of the flap, on the left alone. p: front number plate, 470 by 110 mm; q: rear one, 280 by 200 mm; n: a Philippine one, 390 by 140 mm. sd: the side's widest place, half the published width."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.425 / 2
R = dict(hf=(.79, .285, -AXLE), hr=(.79, .285, AXLE), dA_hi=(.80, .93, -.62), dA_sh=(.82, .83, -.65), dA_c=(.81, .28, -.52), dA_lo=(.80, .28, -.48), dB_hi=(.77, .98, .32), dB_sh=(.82, .90, .28), dB_lo=(.80, .28, .22), dC=(.72, 1.12, 1.20), bt=(.74, .93, -.85), bs=(.72, .92, -1.0), bs_hi=(.64, .99, -.95), lt=(.70, .88, -1.18), li=(.36, .66, -1.80), bc=(.44, .77, -1.68),
    fs_hi=(.72, .68, -1.52), fs_lo=(.80, .60, -1.42), fog=(.58, .37, -1.76), go=(.45, .48, -1.84), wu=(.52, 1.42, -.25), hF_f=(.82, .86, .02), hF_r=(.82, .87, .22), hR_f=(.81, .93, .90), hR_r=(.80, .95, 1.10), gg=(.52, 1.40, 1.55), gl=(.60, 1.06, 1.70), gt=(.60, .98, 1.72), gi=(.48, .95, 1.78), gb=(.52, .82, 1.80), lb=(.70, .78, 1.72), lf=(.76, .95, 1.42), rf=(.50, 1.48, 1.38), qs=(.80, .60, 1.50),
    ro=(.68, .55, 1.76), ri=(.50, .44, 1.82), fuel=(.80, .78, 1.38), bf=(0, .70, -1.86), br=(0, .90, 1.80), p_t=(.235, .55, -1.90), p_b=(.235, .44, -1.90), q_t=(.14, .60, 1.84), q_b=(.14, .40, 1.84), n_t=(.195, .55, -1.89), n_b=(.195, .41, -1.90))
V = dict(
 s0=dict(hf_l=(822.5,792), hr_l=(1764,710), dA_hi_l=(954,411), dA_sh_l=(972,455.6), dA_lo_l=(1034,774), dB_hi_l=(1366.7,334), dB_sh_l=(1392,393), dB_lo_l=(1399,727), dC_l=(1689,256), bt_l=(887,411), bs_l=(826.7,426.7), bs_hi_l=(824.6,358), lt_l=(748,451), li_l=(404,560), bc_l=(482.5,505), fs_hi_l=(639,541), fs_lo_l=(766,627.5), bf=(231,552.5),
  p_t_r=(111,654), p_t_l=(286,653), p_b_l=(286,721), p_b_r=(111,713), fog_l=(518.5,746.5), go_l=(410,675), wu_l=(1078,140), hF_f_l=(1268,411), hF_r_l=(1364.5,400), hR_f_l=(1614,363), hR_r_l=(1694.5,357), lb_l=(1842,431), fuel_l=(1783,433)),
 s1=dict(hf_l=(158,725), hr_l=(1089,812), dA_hi_l=(320,395), dA_sh_l=(291,442), dA_lo_l=(332,742), dB_hi_l=(720,352), dB_sh_l=(681,413), dB_lo_l=(671,757), dC_l=(1146.7,283), bt_l=(270,393), bs_l=(226,400), fs_lo_l=(103,570), fuel_l=(1151,498), lf_l=(1150,399.5), gt_l=(1356,377), gi_l=(1424.6,396), lb_l=(1268,500), gb_l=(1387,476), gg_l=(1217,183), gl_l=(1334,327), rf_l=(1242.6,123.6), br=(1676.4,420),
  ro_l=(1343.6,654), ri_l=(1436.4,730), qs_l=(1168,633), hF_f_l=(551.6,423), hF_r_l=(651.6,414), hR_f_l=(944,404.6), hR_r_l=(1059,396)),
 w0=dict(hf_r=(722,1202), hr_r=(95,763), dA_hi_r=(604.4,627.5), dA_sh_r=(578,704), dA_c_r=(572,1083), dC_r=(120.6,293), bt_r=(670,649), bs_r=(727.5,685), bs_hi_r=(747,575), lt_r=(810.6,746), li_r=(1308.7,928.7), bc_r=(1179,848.7), bc_l=(1780.6,697.5), fs_hi_r=(931,923.7), fs_lo_r=(775,1016), bf=(1587,860), p_t_r=(1493,1070), p_t_l=(1779,977), p_b_l=(1779,1060), p_b_r=(1487,1158),
  fog_r=(1106,1234), go_r=(1278,1130.6), go_l=(1861,940), wu_r=(530,215), hF_f_r=(342.5,574), hF_r_r=(278,521), hR_f_r=(133,442.5), hR_r_r=(92,406)),
 w1=dict(gg_r=(962,345.5), gl_r=(808,603), gt_r=(784,696), gi_r=(672.4,731.7), gb_r=(741.4,849), lb_r=(924.4,883.5), lf_r=(1073,687), rf_r=(909,249), qs_r=(1064.8,1057), ro_r=(821,1128), ri_r=(678,1211), q_t_l=(226,1003), q_t_r=(378,1054), q_b_r=(364,1223.5), q_b_l=(217,1157), br=(280.7,696), hr_r=(1140.7,1209), hf_r=(1789,713.8), dC_r=(1056,494), dB_hi_r=(1473,478), dB_sh_r=(1514.5,547), dB_lo_r=(1490,919),
  hR_r_r=(1175,652), hR_f_r=(1294,612), hF_r_r=(1536.5,540), hF_f_r=(1604,518)),
 o6=dict(hf_l=(447.7,905.8), hr_l=(1370.4,885.8), dA_hi_l=(590,657.7), dB_hi_l=(989.6,615.8), dB_lo_l=(985,880), dA_lo_l=(632.3,896.5), dC_l=(1350,559.6), bt_l=(527.7,657.7), bs_l=(479.6,665.4), lt_l=(413,682), fuel_l=(1408.8,686.5), hF_f_l=(854.6,663.5), hF_r_l=(955,655), hR_f_l=(1219.6,633.8), hR_r_l=(1319.6,627.3), gg_l=(1372.7,498.5), lb_l=(1487,686), lf_l=(1390.8,624), qs_l=(1442,773.5)),
 g2=dict(bf=(645.4,707.4), li_l=(927.8,741), li_r=(424.5,670), bc_l=(1028.7,666.9), bc_r=(410,596), lt_l=(1293,572.6), fs_hi_l=(1245.7,717), fs_lo_l=(1346.9,784.6), fog_l=(1118,990), fog_r=(313,847), n_t_r=(491,831.4), n_t_l=(747,870.3), n_b_l=(747,975.4), n_b_r=(499.7,929.7), go_l=(970,918), go_r=(351.7,814), wu_l=(1365.7,185.7), wu_r=(810,180)),
 o4=dict(hf_r=(900,1042.5), hr_r=(226,732), dA_hi_r=(765.6,590), dA_sh_r=(750,648), dA_c_r=(728,948), dB_lo_r=(431,810), dC_r=(241.9,383.8), bt_r=(837.5,598), bs_r=(902.7,624.5), bs_hi_r=(905,538), lt_r=(997,665.5), li_r=(1406,794), bc_r=(1317,737.7), bc_l=(1593.6,635.5), fs_hi_r=(1131,802.7), fs_lo_r=(976.8,883.6), bf=(1554.5,740), fog_r=(1277.7,1041), go_r=(1406,959.5), go_l=(1665,798),
  wu_r=(657.5,282.5), hF_r_r=(421.7,531.7), hR_f_r=(269,481.7), hR_r_r=(225,463.5)),
 o5=dict(hr_r=(770,1143), hf_r=(1688.9,747), gg_r=(570,370), gl_r=(384.7,586.7), gt_r=(346.7,666.7), gi_r=(266.7,686.7), gb_r=(320,800), lb_r=(465.3,838.7), lf_r=(651.3,670), qs_r=(628,1005), ro_r=(370,1043), ri_r=(296.7,1108), dC_r=(668,505), dB_hi_r=(1229.4,512), dB_sh_r=(1267.8,573), dB_lo_r=(1262,908), dA_sh_r=(1622,527.8), hR_r_r=(790,646.7), hR_f_r=(954.7,623.3), hF_r_r=(1298.9,568), hF_f_r=(1397,556.7)),
 b2=dict(gg_l=(779,160), gl_l=(885.8,392), gt_l=(897.4,469.7), gi_l=(998.7,498.7), gb_l=(938.7,624.5), lb_l=(764.5,652), lf_l=(666.5,479), fuel_l=(656.8,624.5), ro_l=(850,880.6), ri_l=(998.7,982.6), ro_r=(1807.7,750), ri_r=(1746.5,860.6), br=(1434.8,513.5), dC_l=(697.4,314.8), dB_sh_l=(362,424.5), dB_lo_l=(387,808), dA_lo_l=(240.6,710)),
)
# Focal lengths in pixels: from the pictures' own data where they have any. Several are cut out of a larger picture, so the axis need not be in the middle.
size = lambda v: dict(s0=(1920, 997), s1=(1920, 1027), w0=(1920, 1430), w1=(1920, 1500), g2=(1920, 1280), b2=(1920, 1216)).get(v, (1920, 1440))
VIEWS = {v: dict(size=size(v), focal=f, cropped=c, at=a, to=t) for v, f, c, a, t in (
    ("s0", 7650, True, (-9, 1.6, -9), (0, .75, 0)), ("s1", 7080, True, (-9, 1.6, 9), (0, .75, 0)), ("w0", 2840, True, (2.6, 2.0, -4.6), (0, .75, -.5)), ("w1", 2240, True, (2.2, 2.0, 4.4), (0, .8, .7)), ("o6", 1700, False, (-4.6, 1.3, .2), (0, .75, .1)),
    ("g2", 1900, True, (-1.2, 1.7, -4.4), (0, .8, -.8)), ("o4", 1700, False, (2.9, 1.7, -3.8), (.2, .7, -.4)), ("o5", 1700, False, (3.2, 1.7, 3.0), (.2, .7, .5)), ("b2", 2715, True, (-2.4, 1.8, 5.0), (0, .8, .8)))}
def marks():
    out = {}
    for v, row in V.items():
        for n, p in row.items():
            base, side = (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") and n[:-2] in R else (n, "")
            x, y, z = R[base]; out.setdefault(n, dict(at=[-x if side == "l" else x, y, z], seen={}))["seen"][v] = [float(q) for q in p]
    return out
LENGTHS = [("p_t_l", "p_t_r", .470, .004), ("p_b_l", "p_b_r", .470, .004), ("p_t_l", "p_b_l", .110, .003), ("p_t_r", "p_b_r", .110, .003), ("n_t_l", "n_t_r", .390, .006), ("n_t_l", "n_b_l", .140, .004), ("q_t_l", "q_t_r", .280, .008), ("q_t_l", "q_b_l", .200, .008), ("hf_l", "hr_l", 2 * AXLE, .003)]
HELD = [(w + s, k, d, e) for w, z in (("hf", -AXLE), ("hr", AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .285, .015), (2, z, .004), (0, .785 * (1 if s == "_r" else -1), .02))]
HELD += [("dB_lo" + s, 0, .800 * m, .015) for s, m in (("_l", -1), ("_r", 1))]
if __name__ == "__main__":
    q = HERE / "measured/cameras.json"; old = survey.load(q) if "old" in sys.argv else None; M = marks()
    K, X, miss = survey.solve(M, VIEWS, LENGTHS, [h for h in HELD if h[0] in M], old)
    survey.told(K, X, miss)
    print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    q.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
