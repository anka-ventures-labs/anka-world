"""The marks as clicked, in the pixels of each photograph's file, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json.
_r is the van's right side (+x), _l its left; a name without either lies on the centre plane. z below are rough places to start from.
wf, wr: middle of the rim's edge. dA_lo, dB_lo: ends of the seam under the door, front and rear. dA: that seam's front edge under the window. fh: ends of the door handle, front and rear. wt, wb: upper and lower rear corner of the window, wa its lower front one.
rg: the roof's groove at the tailgate's seam, tt: that seam's upper end, tb: the tailgate's lower corner. li, lj, lm: tail lamp's inner edge, top, bottom, and the red band in it; lo: its upper outer corner. bt, bf: badge, tips and foot. ht, hb: the black bar over the plate, upper and lower corner.
pt, pb: corners of a number plate of 330 by 165 mm. key: the lock. ro, ri: reflector, outer and inner end. cr: lowest place of the paint above the rear bumper. ra, rs: feet of the rear arch, behind and before the wheel, fe: behind the front wheel, fa: before it.
gl, gu: windscreen's lower and upper corner. nl: outer end of the bright line through the front lamp. pc: upper corner of the front bumper's dark panel. vb: middle of the front badge."""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.520 / 2
R = dict(wf=(.80, .318, -AXLE), wr=(.80, .318, AXLE), dA_lo=(.80, .35, -.75), dB_lo=(.80, .36, .15), dA=(.80, 1.05, -.80), fh_f=(.82, .95, .02), fh_r=(.82, .96, .14), wt=(.70, 1.55, .15), wb=(.78, 1.12, .15), wa=(.78, 1.08, -.70), rg=(.68, 1.65, 1.80), tt=(.62, 1.76, 1.75), tb=(.72, .45, 1.90), li=(.74, 1.15, 1.88), lj=(.75, .80, 1.90), lm=(.75, .90, 1.90), lo=(.80, 1.15, 1.75),
    bt=(.05, 1.10, 1.90), bf=(0, 1.0, 1.91), ht=(.52, .95, 1.92), hb=(.52, .88, 1.92), pt=(.165, .86, 1.93), pb=(.165, .69, 1.93), key=(0, .60, 1.92), ro=(.62, .34, 1.93), ri=(.40, .34, 1.95), cr=(.80, .38, 1.80), ra=(.82, .40, 1.65), rs=(.80, .24, .90), fe=(.80, .24, -.85), fa=(.80, .50, -1.62),
    gl=(.70, 1.10, -1.10), gu=(.60, 1.58, -.55), nl=(.72, .85, -1.72), pc=(.62, .55, -1.80), vb=(0, .82, -1.85))
a, b, c, d = (lambda x0, y0, s: lambda x, y: (x0 + x / s, y0 + y / s)), None, None, None
q1, q2, q3, q4, q5, q6, q7, q8 = a(560, 1180, 3), a(1120, 1180, 3), a(290, 180, 2.8), a(740, 180, 2.8), a(170, 680, 2.4), a(790, 640, 1.9), a(150, 1380, 2.2), a(830, 1380, 2)      # enlarged pieces: where they start, and how much larger
V = dict(
 v0=dict(wf_l=q1(1130, 1665), wr_l=q2(1433, 1413), dA_lo_l=q1(1570, 1578), dB_lo_l=q2(640, 1450), fh_f_l=q2(470, 895), fh_r_l=q2(605, 828), wt_l=q2(505, 250), wb_l=q2(505, 645), wa_l=q1(1530, 740), lo_l=q2(1710, 545), ra_l=q2(1655, 1325), rs_l=q2(1160, 1465), fe_l=q1(1455, 1670), fa_l=q1(855, 1400),
  gl_l=q1(1385, 752), gl_r=q1(712, 765), gu_l=q1(1590, 250), gu_r=q1(965, 335), nl_l=q1(685, 1048), pc_l=q1(612, 1388), pc_r=q1(75, 1325), vb=q1(270, 1095)),
 v7=dict(wr_r=q4(408, 1550), dA_r=q4(1025, 680), dA_lo_r=q4(1000, 1235), dB_lo_r=q4(805, 1325), fh_f_r=q4(858, 835), fh_r_r=q4(810, 832), wt_r=q4(785, 345), wb_r=q4(818, 655), rg_r=q3(1255, 203), rg_l=q3(112, 208), tt_r=q3(1240, 90), tt_l=q3(140, 95), tb_r=q3(1282, 1560), tb_l=q3(75, 1397),
  li_r=q3(1285, 690), li_l=q3(62, 628), lj_r=q3(1285, 1035), lj_l=q3(57, 930), lm_r=q3(1285, 910), lm_l=q3(57, 820), lo_r=q4(178, 690), bt_l=q3(545, 742), bt_r=q3(630, 747), bf=q3(587, 853), ht_l=q3(178, 888), ht_r=q3(1075, 957), hb_l=q3(178, 940), hb_r=q3(1075, 1017), pt_l=q3(452, 980), pt_r=q3(742, 1005), pb_l=q3(432, 1150), pb_r=q3(722, 1193),
  key=q3(593, 1273), ro_r=q3(1160, 1665), ri_r=q3(957, 1645), ro_l=q3(145, 1520), ri_l=q3(273, 1540), cr_r=q4(190, 1632), ra_r=q4(258, 1612), rs_r=q4(545, 1508)),
 v11=dict(wr_l=q7(958, 933), dA_lo_l=q7(270, 290), dB_lo_l=q7(500, 480), fh_f_l=q5(438, 1310), fh_r_l=q5(490, 1310), wt_l=q5(550, 405), wb_l=q5(495, 985), rg_l=q6(243, 245), tt_l=q6(268, 62), tb_l=q8(32, 935), li_l=q6(155, 1010), lj_l=q7(1567, 150), lm_l=q5(1650, 1605), lo_l=q5(1385, 1140), bt_l=q6(1137, 1167), bt_r=q6(1265, 1175), bf=q6(1192, 1333),
  ht_l=q8(400, 38), hb_l=q8(395, 127), pt_l=q8(875, 137), pt_r=q8(1330, 133), pb_l=q8(870, 410), pb_r=q8(1322, 397), key=q8(1110, 550), ro_l=q8(210, 1090), ri_l=q8(518, 1075), ri_r=q8(1553, 953), cr_l=q7(1265, 1122), ra_l=q7(1155, 1075), rs_l=q7(803, 828), fe_l=q7(250, 335)),
)
# 35 mm equivalents from the pictures' own data, meant along the frame's diagonal. The third one's says 0 mm.
f = lambda mm, w, h: mm / 43.27 * float(np.hypot(w, h))
VIEWS = dict(v7=dict(size=(1920, 1080), focal=f(25, 1920, 1080), sure=True, at=(2.4, 1.7, 5.2), to=(.3, .9, .8)), v11=dict(size=(1920, 3413), focal=f(25, 1920, 3413), at=(-1.8, 1.7, 5.6), to=(-.2, .9, 1.0)), v0=dict(size=(1920, 3413), focal=f(25, 1920, 3413), sure=True, at=(-6.5, 1.6, -5.5), to=(0, .5, 0)))
def marks():
    out = {}
    for v, row in V.items():
        for n, p in row.items():
            base, side = (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") and n[:-2] in R else (n, "")
            x, y, z = R[base]; out.setdefault(n, dict(at=[-x if side == "l" else x, y, z], seen={}))["seen"][v] = [float(q) for q in p]
    return out
LENGTHS = [("pt_l", "pt_r", .334, .004), ("pb_l", "pb_r", .334, .004), ("pt_l", "pb_l", .168, .004), ("pt_r", "pb_r", .168, .004), ("wf_l", "wr_l", 2 * AXLE, .003)]
HELD = [(w + s, k, d, e) for w, z in (("wf", -AXLE), ("wr", AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .315, .02), (2, z, .003))]
# The door at its handle is about the widest place: half the published width. The nose from the published length, less what the bumper stands out (some 4 cm on either end, by eye).
HELD += [("fh_r_r", 0, .838, .004), ("fh_f_r", 0, .840, .004), ("vb", 2, -1.79, .02)]
if __name__ == "__main__":
    q = HERE / "measured/cameras.json"; old = survey.load(q) if "old" in sys.argv else None; M = marks()
    K, X, miss = survey.solve(M, VIEWS, LENGTHS, [h for h in HELD if h[0] in M], old); survey.told(K, X, miss, 10)
    print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    q.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
