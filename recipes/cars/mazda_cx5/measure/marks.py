"""The marks as clicked, on enlarged pieces of the photographs, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json.
_r is the car's right side (+x), _l its left; a name without either lies on the centre plane. z below are rough places to start from.
wf, wr: middle of the wheel's cap. dA: front door's front seam, hi at the moulding, lo at the sill's trim. dB: between the doors. dC: rear door's rear seam, hi at the moulding, arch where it meets
the cladding. fh, rh: front and rear door's handle, front and rear end. qt: upper end of the bright trim behind the windows. hl_t: headlamp's rear tip. bcr: bonnet's rear corner. fs_hi, fs_lo: seam between
wing and bumper, at the lamp and at the cladding. ef, er: middle of the maker's sign, front and rear. gv: lowest place of the grille's bright V. wu: windscreen's upper corner. tl_t, tl_i: tail lamp's
front and inner tip. ts_hi, ts_lo: tailgate's seam at the lamp's upper and lower edge. gg: the same seam at the rear window's lower corner. rr_o, rr_i: rear reflector's outer and inner end. ex: middle of
the exhaust. jp, de: corners of a Japanese number plate, 330 by 165 mm, and a German one, 520 by 110, t and b for top and bottom."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.700 / 2
R = dict(wf=(.82, .355, -1.35), wr=(.82, .355, 1.35), dA_hi=(.82, 1.05, -.75), dA_lo=(.86, .40, -.85), dB_hi=(.82, 1.08, .25), dB_lo=(.86, .40, .20), dC_hi=(.80, 1.12, 1.15), dC_arch=(.86, .80, 1.05), fh_f=(.90, .95, -.05), fh_r=(.90, .96, .15), rh_f=(.90, 1.0, .85), rh_r=(.90, 1.0, 1.05),
    qt=(.70, 1.32, 1.50), hl_t=(.82, .88, -1.60), bcr=(.68, 1.05, -.95), fs_hi=(.86, .80, -1.70), fs_lo=(.88, .74, -1.65), ef=(0, .80, -2.22), gv=(0, .55, -2.25), wu=(.56, 1.58, -.15), tl_t=(.84, 1.02, 1.85), tl_i=(.38, .99, 2.25), ts_hi=(.72, 1.04, 2.10), ts_lo=(.66, .90, 2.18), gg=(.70, 1.14, 2.05),
    rr_o=(.80, .47, 2.05), rr_i=(.62, .48, 2.20), ex=(.58, .36, 2.20), er=(0, 1.02, 2.28), jpt=(.165, .88, 2.25), jpb=(.165, .715, 2.27), det=(.26, .86, 2.25), deb=(.26, .75, 2.26))
# piece: (scale, x, y) of what was clicked on; then the places in it
P = dict(uk1=(1, 40, 60), uk2=(1, 0, 40), jp1=(1.08, 100, 130), jp2=(1.08, 130, 90), ge2=(1, 0, 60), sd=(1, 60, 360), rv=(1.2, 380, 280), gt1=(1, 0, 40))
V = dict(
 uk1=dict(wf_r=(912,701), wr_r=(128,607), dA_hi_r=(741,278), dA_lo_r=(717,662), dB_hi_r=(437,243), dB_lo_r=(413,617), fh_f_r=(484,347), fh_r_r=(417,329), rh_f_r=(232,295), rh_r_r=(168,289), qt_r=(188,126), hl_t_r=(1037,404), bcr_r=(873,263), ef=(1616,496), gv=(1614,612), wu_r=(680,57)),
 uk2=dict(wr_r=(1013,791), wf_r=(1748,734), dB_hi_r=(1310,335), dB_lo_r=(1369,737), dC_hi_r=(1020,303), dC_arch_r=(1078,490), rh_r_r=(1073,397), rh_f_r=(1146,404), fh_r_r=(1366,436), fh_f_r=(1437,440), qt_r=(899,193), tl_t_r=(880,324), tl_i_r=(553,336), ts_hi_r=(761,320), ts_lo_r=(676,397), gg_r=(762,252), rr_o_r=(818,743), rr_i_r=(646,723), ex_r=(615,791), er=(320,336)),
 jp1=dict(wf_l=(869,673), wr_l=(1701,625), dA_hi_l=(1060,286), dA_lo_l=(1062,656), dB_hi_l=(1382,262), dB_lo_l=(1386,627), fh_f_l=(1320,354), fh_r_l=(1393,351), rh_f_l=(1600,320), rh_r_l=(1670,317), qt_l=(1673,159), hl_t_l=(745,393), bcr_l=(958,268), fs_hi_l=(722,421), fs_lo_l=(774,468), ef=(215,457), gv=(222,575), wu_l=(1156,80)),
 jp2=dict(wr_r=(838,714), wf_r=(1686,652), dB_hi_r=(1192,297), dB_lo_r=(1250,664), dC_hi_r=(857,269), dC_arch_r=(903,446), rh_r_r=(904,355), rh_f_r=(988,361), fh_r_r=(1245,385), fh_f_r=(1322,387), qt_r=(735,168), tl_t_r=(692,291), tl_i_r=(384,303), ts_hi_r=(568,290), ts_lo_r=(486,360), gg_r=(583,229), rr_o_r=(616,680), rr_i_r=(456,658), ex_r=(435,720), er=(199,297),
  jpt_l=(168,367), jpt_r=(283,376), jpb_r=(272,461), jpb_l=(159,452)),
 ge2=dict(wr_l=(868,786), wf_l=(191,647), dB_hi_l=(575,296), dB_lo_l=(516,693), fh_f_l=(455,398), fh_r_l=(514,390), rh_f_l=(731,383), rh_r_l=(801,376), qt_l=(975,169), tl_t_l=(1001,318), tl_i_l=(1358,331), ts_hi_l=(1130,316), ts_lo_l=(1222,393), gg_l=(1124,243), rr_o_l=(1073,762), rr_i_l=(1255,741), ex_l=(1283,807), er=(1585,315)),
 sd=dict(wf_r=(1478,657), wr_r=(309,657), dA_hi_r=(1193,311), dB_hi_r=(738,304), dB_lo_r=(782,636), dC_hi_r=(355,292), fh_r_r=(763,387), fh_f_r=(866,387), rh_r_r=(349,368), rh_f_r=(449,368), qt_r=(271,215), tl_t_r=(155,317), hl_t_r=(1652,404)),
 rv=dict(tl_i_l=(412,404), tl_i_r=(1199,429), er=(825,428), ts_lo_l=(212,475), rr_i_l=(229,955), ex_l=(289,1050), ex_r=(1223,1045)),
 gt1=dict(wf_l=(1121,797), wr_l=(1767,636), dA_hi_l=(1257,313), dA_lo_l=(1291,733), dB_hi_l=(1515,274), dB_lo_l=(1549,669), fh_f_l=(1487,374), fh_r_l=(1541,366), rh_f_l=(1686,322), rh_r_l=(1737,313), qt_l=(1697,151), hl_t_l=(994,465), bcr_l=(1125,303), fs_hi_l=(975,505), fs_lo_l=(1031,556), ef=(323,576), gv=(327,714), wu_l=(1283,77)),
)
# read again in larger pieces, in the photographs' own pixels; None: not to be seen there
E = {("uk1", "bcr_r"): None, ("uk1", "fh_f_r"): None}
SIZE = dict(uk1=990, uk2=1075, jp1=975, jp2=969, ge2=1097, sd=1440, rv=1440, gt1=1154); W = 1920
front, back = (0, .8, -.4), (0, .8, .4)
PLAN = dict(uk1=(5, 1.6, -5.5, front, 2400), uk2=(4.5, 1.7, 6, back, 2300), jp1=(-6, 1.6, -7, front, 3000), jp2=(5.5, 1.7, 7, back, 3000), ge2=(-4, 1.7, 5.5, back, 2100), sd=(5.5, 1.6, 0, (0, .7, 0), 1600), rv=(0, 1.6, 5, back, 1500), gt1=(-3.5, 1.7, -5.5, front, 2100))
VIEWS = {v: dict(size=(W, SIZE[v]), focal=p[4], at=p[:3], to=p[3], cropped=v not in ("sd", "rv")) for v, p in PLAN.items()}
def marks():
    out = {}
    for v, row in V.items():
        s, x0, y0 = P[v]
        for n, p in row.items():
            q = E.get((v, n), (p[0] / s + x0, p[1] / s + y0))
            if q is None: continue
            base, side = (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") and n[:-2] in R else (n, "")
            x, y, z = R[base]; out.setdefault(n, dict(at=[-x if side == "l" else x, y, z], seen={}))["seen"][v] = list(q)
    return out
LENGTHS = [("wf_r", "wr_r", 2 * AXLE, .001), ("wf_l", "wr_l", 2 * AXLE, .001), ("jpt_l", "jpt_r", .330, .003), ("jpb_l", "jpb_r", .330, .003), ("jpt_l", "jpb_l", .165, .003), ("jpt_r", "jpb_r", .165, .003)]
HELD = [(w + s, k, d, e) for w, z in (("wf", -AXLE), ("wr", AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .355, .008), (2, z, .002))]
# Across the car the photographs alone say some percent too much. The published 1.840 m is the width over the cladding of the arches; the paint's edge in front of the front wheel lies two centimetres inside it.
HELD += [(n + s, 0, x * w, e) for s, w in (("_r", 1), ("_l", -1)) for n, x, e in (("fs_lo", .900, .005), ("wf", .865, .012), ("wr", .865, .012))]
if __name__ == "__main__":
    f = HERE / "measured/cameras.json"; old = survey.load(f) if "old" in sys.argv else None
    K, X, miss = survey.solve(marks(), VIEWS, LENGTHS, HELD, old); survey.told(K, X, miss)
    print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    f.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
