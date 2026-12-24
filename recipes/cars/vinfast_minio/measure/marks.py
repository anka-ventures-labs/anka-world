"""The marks as clicked, in the pixels of each photograph's file, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json.
_r is the car's right side (+x), _l its left; a name without either lies on the centre plane. z below are rough places to start from. g3 and k3 were read in enlarged pieces of their pictures.
hf, hr: hub nuts. wr, wf: middle of the rim's edge. dA: door's front seam, dB: its rear seam, hi at the moulding, lo at the sill. fe, rs: paint's lower corner behind the front and before the rear wheel, fa: before the
front wheel. cr: lowest corner of the paint beside the rear bumper. qs: seam from the tail lamp to the rear arch. gs: notch where the tailgate's seam leaves the roof, gg: where it meets the glass. fs: wing and bumper
seam. tr: front tip of the black triangle before the door. bl: bonnet's outer corner at the lamp, bb: at the windscreen. fh: ends of the door handle. pb: front edge of the painted post, lower and upper end, pr: top of its rear edge.
fin: tip of the aerial. tvt, tvb: rear badge. tc: outer end of the tail's chrome bar, tl: lower corner of the lamp's panel. rr: reflector, outer and inner end. pl: corners of a number plate of 330 by 165 mm. vt, vb: front badge.
fc: outer end of the front chrome bar, ff: its inner foot. hl: middle of the lamp's ring. sd: the wing's widest place, as an outline; its distance from the middle is half the published width. wu, wl: windscreen's upper and lower corner. hm: middle of its upper edge, which stands against the sky in the side views."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.065 / 2
def back(m):
    """From a piece of a picture to the whole one."""
    m = np.array(m); return lambda p: tuple(m[:, :2] @ np.array(p, float) + m[:, 2])
G3, K3 = back([[.7934, -.02, 145.9547], [.02, .7934, 791.4526]]), back([[.7935, -.0139, 209.125], [.0139, .7935, 608.2205]])
R = dict(sd=(.745, .55, -1.10), hf=(.68, .275, -AXLE), hr=(.68, .275, AXLE), wf=(.70, .275, -AXLE), wr=(.70, .275, AXLE), dA_hi=(.72, .98, -.62), dA_lo=(.72, .30, -.60), dB_hi=(.72, .99, .42), dB_lo=(.72, .30, .42), fe=(.72, .30, -.68), rs=(.72, .30, .65), fa=(.68, .35, -1.38), cr=(.66, .33, 1.35), qs_hi=(.68, .75, 1.40), qs_lo=(.73, .50, 1.20), gs=(.55, 1.58, 1.20),
    gg=(.60, 1.38, 1.30), fs_hi=(.60, .68, -1.45), fs_lo=(.70, .53, -1.25), tr=(.70, .98, -.80), bl=(.60, .82, -1.42), bb=(.68, .97, -.95), fh_f=(.75, .80, .18), fh_r=(.75, .82, .33), pb_lo=(.71, 1.0, .20), pb_hi=(.58, 1.45, .20), pr_hi=(.57, 1.48, .40), fin=(0, 1.68, 1.05), tvt=(.05, .90, 1.52), tvb=(0, .83, 1.53),
    tc=(.45, .88, 1.48), tl=(.45, .72, 1.52), rr_o=(.55, .42, 1.50), rr_i=(.33, .42, 1.54), pl_t=(.165, .50, 1.56), pl_b=(.165, .34, 1.56), vt=(.05, .75, -1.53), vb=(0, .65, -1.54), fc=(.46, .76, -1.48), ff=(.035, .65, -1.53), hl=(.56, .74, -1.43), wu=(.50, 1.50, -.25), wl=(.62, 1.0, -.95), hm=(0, 1.50, -.45))
W = 1920
V = dict(
 g3={k: G3(p) for k, p in dict(wr_r=(607.9,946.3), wf_r=(1647.9,826.8), dB_hi_r=(863.2,425.3), dB_lo_r=(878.9,889.5), dA_hi_r=(1487.4,425.8), dA_lo_r=(1483.2,827.4), rs_r=(803.7,899.5), cr_r=(303.7,916.3), fe_r=(1525.3,823.7), fa_r=(1786.8,766.8), qs_hi_r=(296.8,540), qs_lo_r=(511,775.3), gs_r=(386.8,108.4), gg_r=(377.4,213.7),
  fh_r_r=(906.3,535.3), fh_f_r=(1006.8,553.7), tr_r=(1530.6,423.1), bl_r=(1744.7,490.5), fs_lo_r=(1736.8,664.2), pb_lo_r=(938.4,415.8), pb_hi_r=(911.6,168.4), pr_hi_r=(838.4,155.8), fin=(354.8,63.7)).items()},
 k5=dict(hf_l=(276.3,1241), hr_l=(1474.7,1193.7), dA_hi_l=(499.5,779.5), dB_hi_l=(1228.4,742), gs_l=(1568.4,457.4), gg_l=(1625.8,545.8), qs_lo_l=(1574.7,1030), bl_l=(92,878), fs_hi_l=(99,943.7), fs_lo_l=(170,1075.3), tr_l=(411.4,778.5), fh_f_l=(1102.6,866.8), fh_r_l=(1201,853.7), pb_lo_l=(1143.2,735.3), pb_hi_l=(1143.2,506.3), pr_hi_l=(1215.3,493.2), fin=(1451,413.2), hm=(731,501.6)),
 k6=dict(dA_hi_l=(575.4,783.8), dB_hi_l=(1151.8,769.5), gs_l=(1423.2,557.3), gg_l=(1465.5,621.8), qs_lo_l=(1420.9,1002.7), bl_l=(247.3,851.9), fs_hi_l=(253,905.8), fs_lo_l=(303.5,1010.8), fh_f_l=(1049,873.2), fh_r_l=(1129,857.3), pb_lo_l=(1085.5,765), pb_hi_l=(1091.4,585.5), pr_hi_l=(1145.9,575.5), fin=(1333.6,516.4), hm=(760,567)),
 k3={k: K3(p) for k, p in dict(vt_r=(862,1015), vt_l=(963,1015), vb=(912,1115), fc_r=(423,995), fc_l=(1418,987), ff_r=(875,1118), ff_l=(948,1118), hl_r=(317,995), hl_l=(1540,995), wu_r=(552,202), wu_l=(1382,195), wl_r=(382,660), wl_l=(1530,655), bl_r=(210,928), bl_l=(1660,910), sd_l=(1723,1330), hm=(967,190)).items()},
 g1=dict(qs_hi_l=(721.3,1292), tvt_l=(1091.3,1243.3), tvt_r=(1146.7,1241.3), tvb=(1121.3,1300), tc_l=(828.7,1257.3), tc_r=(1378,1235.3), tl_l=(831.3,1354.7), tl_r=(1378,1323.3), rr_o_l=(733.3,1613.3), rr_i_l=(866.7,1610.7), rr_i_r=(1371.3,1567), rr_o_r=(1464,1553.3), pl_t_l=(1016.7,1550), pl_t_r=(1224.7,1534.7), pl_b_l=(1018.7,1662), pl_b_r=(1229.3,1644),
  cr_l=(692,1665.3), cr_r=(1488,1593.3), gs_l=(798.7,845.3), gs_r=(1321.3,849.3), gg_l=(713.3,956.7), gg_r=(1410,954.7), fin=(1056.7,792)),
 g2=dict(tvt_l=(1134.7,1292), tvt_r=(1184.7,1288.7), tvb=(1164.7,1340), tc_l=(902.7,1318), tc_r=(1384.7,1274.7), tl_l=(904.7,1404), tl_r=(1384.7,1358), rr_o_l=(828.7,1650.7), rr_i_l=(952,1637.3), rr_i_r=(1394.7,1574.7), rr_o_r=(1471.3,1556.7), pl_t_l=(1078.7,1577.3), pl_t_r=(1264,1553.3), pl_b_l=(1087.3,1680), pl_b_r=(1272.7,1651.3),
  cr_l=(785.3,1701.3), cr_r=(1496.7,1593), gs_l=(848,942.7), gg_l=(780,1044.7), qs_hi_l=(804.7,1353.3), dB_hi_l=(632,1218), dB_lo_l=(632.7,1598), rs_l=(646,1618.7), fh_f_l=(582.7,1308), fh_r_l=(600.7,1306.7), wr_l=(681.3,1676.7), fin=(1072,885.3)),
)
# 35 mm equivalents from the pictures' own data, meant along the frame's diagonal.
f = lambda mm, w, h: mm / 43.27 * float(np.hypot(w, h))
VIEWS = dict(g3=dict(size=(W, 2560), focal=f(28, W, 2560), sure=True, at=(3.6, 1.35, 1.6), to=(.3, .8, .1)), k5=dict(size=(W, 1440), focal=f(32, W, 1440), sure=True, at=(-4.0, 1.6, 0), to=(0, .8, 0)), k6=dict(size=(W, 1440), focal=f(25, W, 1440), sure=True, at=(-4.0, 1.6, 0), to=(0, .8, 0)),
    k3=dict(size=(W, 2560), focal=f(23, W, 2560), sure=True, at=(.1, 1.6, -4), to=(0, .9, -.5)), g1=dict(size=(W, 2560), focal=f(28, W, 2560), sure=True, at=(-.8, 1.4, 5), to=(0, .9, 1.4)), g2=dict(size=(W, 2560), focal=f(28, W, 2560), sure=True, at=(-1.4, 1.5, 4.8), to=(0, .9, 1.2)))
def marks():
    out = {}
    for v, row in V.items():
        for n, p in row.items():
            base, side = (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") and n[:-2] in R else (n, "")
            x, y, z = R[base]; out.setdefault(n, dict(at=[-x if side == "l" else x, y, z], seen={}))["seen"][v] = [float(q) for q in p]
    return out
LENGTHS = [("pl_t_l", "pl_t_r", .330, .003), ("pl_b_l", "pl_b_r", .330, .003), ("pl_t_l", "pl_b_l", .165, .003), ("pl_t_r", "pl_b_r", .165, .003), ("hf_l", "hr_l", 2 * AXLE, .003)]
HELD = [(w + s, k, d, e) for w, z in (("hf", -AXLE), ("hr", AXLE), ("wr", AXLE), ("wf", -AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .275, .02), (2, z, .003))]
# The head-on picture knows depth badly. The nose's place comes from the side views' outline (k5, k6: 1.48 m before the middle at .55 m out, which its curve carries to 1.54).
# Hub nuts lie 5 cm inside the width, the rims' edges 3 cm: without that the show stand's two side views turn the car a little.
HELD += [("hf_l", 0, -.698, .010), ("hr_l", 0, -.702, .010), ("wf_r", 0, .718, .010), ("wr_r", 0, .722, .010), ("sd_l", 0, -.746, .004), ("sd_l", 2, -1.24, .05), ("wu_r", 2, -.42, .03), ("vb", 2, -1.515, .015), ("pl_b_r", 2, 1.545, .01)]
if __name__ == "__main__":
    q = HERE / "measured/cameras.json"; old = survey.load(q) if "old" in sys.argv else None; M = marks()
    K, X, miss = survey.solve(M, VIEWS, LENGTHS, [h for h in HELD if h[0] in M], old); survey.told(K, X, miss)
    print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    q.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
