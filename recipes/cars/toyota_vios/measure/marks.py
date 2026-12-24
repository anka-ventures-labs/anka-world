"""The marks as clicked, on enlarged pieces of the photographs, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json.
_r is the car's right side (+x), _l its left; a name without either lies on the centre plane. z below are rough places to start from.
wf, wr: middle of the wheel's cap. sf: lowest front corner of the black triangle behind the mirror. dA_lo: front door's front seam at the sill. dB: between the doors, hi at the moulding, lo at the
sill. dC: rear door's rear seam, hi at the moulding, arch where it meets the wheel arch, lo at the sill. qt: rear tip of the side windows. fh, rh: front and rear door's handle, front and rear end.
hl_t, hl_i: headlamp's rear and inner tip. bcr: bonnet's rear corner. fs_hi, fs_lo: seam between wing and bumper, at the lamp and at the arch. fog: middle of the fog lamp. ef, er: middle of the
maker's sign, front and rear. tl_t, tl_i: tail lamp's front and inner tip. ts_hi, ts_lo: boot lid's seam at the lamp's upper and lower edge. bg: boot lid's seam at the rear window. rr_o, rr_i: rear
reflector's outer and inner end. re: end of the roof's gap at the rear window. qb: where rear wing, bumper and lamp meet. rb: the same seam at the arch."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.550 / 2
R = dict(wf=(.76, .295, -1.275), wr=(.76, .295, 1.275), sf=(.78, .97, -.75), dA_lo=(.84, .30, -.80), dB_hi=(.84, .97, .15), dB_lo=(.82, .30, .15), dC_hi=(.82, 1.02, .85), dC_arch=(.85, .70, .95), dC_lo=(.82, .32, .75), qt=(.75, 1.07, 1.15),
    fh_f=(.86, .87, -.10), fh_r=(.86, .87, .08), rh_f=(.87, .90, .70), rh_r=(.87, .91, .88), hl_t=(.80, .82, -1.35), hl_i=(.45, .67, -1.98), bcr=(.70, .95, -.95), fs_hi=(.82, .70, -1.50), fs_lo=(.85, .62, -1.58), fog=(.68, .33, -1.95),
    tl_t=(.84, .93, 1.45), tl_i=(.38, .82, 2.05), ts_hi=(.62, .98, 1.88), ts_lo=(.62, .77, 1.95), bg=(.58, 1.06, 1.42), rr_o=(.72, .30, 1.95), rr_i=(.48, .29, 2.05), re=(.52, 1.40, .75), qb=(.80, .76, 1.65), rb=(.84, .66, 1.45), ef=(0, .70, -2.13), er=(0, .93, 2.08))
# piece: (scale, x, y) of what was clicked on; then the places in it
P = dict(wf=(1, 0, 60), mf=(1, 0, 60), lf=(1, 0, 60), jf=(.95, 0, 0), br=(1, 0, 60), er=(1, 0, 60), mr=(1, 0, 80), xr=(1, 0, 60), s7=(1.08, 100, 360), s23=(1.05, 80, 380), b2=(1, 360, 120))
V = dict(
 wf=dict(wf_r=(698,825), wr_r=(113,578), sf_r=(652,395), dA_lo_r=(556,825), dB_hi_r=(307,303), fh_f_r=(350,413), fh_r_r=(287,398), rh_f_r=(172,350), hl_t_r=(798,455), hl_i_r=(1345,625), bcr_r=(746,291), fs_hi_r=(884,567), fs_lo_r=(745,675), fog_r=(985,906), ef=(1578,637), hl_i_l=(1710,585)),
 mf=dict(wf_r=(930,716), wr_r=(200,567), sf_r=(853,317), dA_lo_r=(765,690), dB_hi_r=(458,245), dB_lo_r=(440,615), dC_hi_r=(252,206), qt_r=(229,184), fh_f_r=(516,355), fh_r_r=(440,345), rh_f_r=(282,315), rh_r_r=(223,304), hl_t_r=(1017,350), hl_i_r=(1478,464), bcr_r=(940,213), fs_hi_r=(1115,437), fs_lo_r=(990,531), fog_r=(1215,701), ef=(1643,475)),
 lf=dict(wf_l=(1158,802), wr_l=(1745,545), sf_l=(1253,283), dB_hi_l=(1567,250), fh_f_l=(1525,375), fh_r_l=(1588,357), rh_f_l=(1706,312), rh_r_l=(1747,300), hl_t_l=(1065,408), hl_i_l=(535,552), bcr_l=(1134,248), fs_hi_l=(972,515), fs_lo_l=(1100,602), fog_l=(862,829), ef=(337,560)),
 jf=dict(wf_l=(1218,855), wr_l=(1708,677), hl_t_l=(1137,470), hl_i_l=(667,581), hl_i_r=(285,563), bcr_l=(1164,357), fog_l=(991,847), ef=(439,612)),
 br=dict(wr_r=(1223,860), wf_r=(1808,632), dC_hi_r=(1207,284), dC_lo_r=(1362,787), dB_hi_r=(1503,303), dB_lo_r=(1513,735), qt_r=(1141,250), rh_r_r=(1289,434), rh_f_r=(1376,428), fh_r_r=(1545,408), fh_f_r=(1611,400), tl_t_r=(1105,421), tl_i_r=(549,478), tl_i_l=(229,434), ts_hi_r=(820,399), ts_lo_r=(775,522), bg_r=(943,298), rr_o_r=(912,893), rr_i_r=(657,878), er=(378,390), re_r=(1113,103), qb_r=(1001,505), rb_r=(1195,653)),
 er=dict(wr_r=(1173,842), wf_r=(1788,487), dC_hi_r=(1143,268), dC_lo_r=(1340,733), dB_hi_r=(1494,250), dB_lo_r=(1508,642), qt_r=(1053,245), rh_r_r=(1229,412), rh_f_r=(1332,388), fh_r_r=(1534,363), fh_f_r=(1593,342), tl_t_r=(978,427), tl_i_r=(343,503), ts_hi_r=(602,452), bg_r=(787,305), rr_o_r=(738,947), rr_i_r=(476,943), er=(208,357), re_r=(1055,85), qb_r=(833,537), rb_r=(1100,650)),
 mr=dict(wr_r=(1024,673), wf_r=(1748,516), dC_hi_r=(1001,200), dC_lo_r=(1198,632), dB_hi_r=(1345,221), dB_lo_r=(1370,598), qt_r=(929,170), rh_r_r=(1077,320), rh_f_r=(1177,315), fh_r_r=(1388,311), fh_f_r=(1464,309), tl_t_r=(863,300), tl_i_r=(385,343), tl_i_l=(180,336), ts_hi_r=(583,283), ts_lo_r=(553,381), bg_r=(723,199), er=(272,290), re_r=(935,51), qb_r=(752,368), rb_r=(962,497)),
 xr=dict(wr_l=(560,921), wf_l=(128,558), dC_hi_l=(556,297), dB_hi_l=(320,290), qt_l=(633,251), tl_t_l=(667,458), tl_i_l=(1352,539), tl_i_r=(1701,469), ts_hi_l=(1018,455), ts_lo_l=(1079,628), bg_l=(858,310), rr_o_l=(900,1045), rr_i_l=(1212,1037), er=(1545,427), re_l=(640,75), qb_l=(790,608)),
 s7=dict(wf_l=(305.5,592), wr_l=(1449,600), fh_f_l=(834,359), fh_r_l=(952,356), rh_f_l=(1269,341), rh_r_l=(1394,337), tl_t_l=(1642,297), hl_t_l=(236,322), qt_l=(1500,200)),
 s23=dict(wf_l=(346,473), wr_l=(1501,472), fh_f_l=(901,234), fh_r_l=(1022,230), rh_f_l=(1340,214), rh_r_l=(1460,209), tl_t_l=(1702,173), hl_t_l=(262,194), dB_hi_l=(1049,158)),
 b2=dict(tl_i_l=(440,456), tl_i_r=(1036,456), er=(735,370), ts_hi_l=(134,331), ts_hi_r=(1358,326), ts_lo_l=(158,480), ts_lo_r=(1334,477)),
)
SIZE = dict(wf=1280, mf=996, lf=1166, jf=1280, br=1234, er=1153, mr=975, xr=1320, s7=1440, s23=1440, b2=1440); W = 1920
# read again in larger pieces, in the photographs' own pixels; None: not to be seen there
E = {("wf", "wf_r"): (698, 943), ("wf", "wr_r"): None, ("wf", "dB_hi_r"): None, ("lf", "sf_l"): None, ("er", "er"): (200, 478), ("br", "wf_r"): (1805, 681), ("er", "re_r"): None, ("s23", "dB_hi_l"): None, ("xr", "dB_hi_l"): None,
    ("wf", "bcr_r"): (745, 409), ("mf", "bcr_r"): (940, 333), ("lf", "bcr_l"): (1130, 367), ("jf", "bcr_l"): (1223, 375), ("jf", "hl_t_l"): None, ("mf", "dB_hi_r"): None, ("er", "ts_hi_r"): (596, 500), ("br", "tl_i_r"): (546, 530), ("jf", "hl_i_l"): (699, 622), ("lf", "dB_hi_l"): (1565, 322), ("xr", "rr_o_l"): (899, 1112), ("er", "rr_o_r"): (733, 1015),
    ("er", "fh_f_r"): None, ("er", "fh_r_r"): None, ("er", "rh_f_r"): None, ("er", "rh_r_r"): None}      # that car's handles have no bright cover
front, back = (0, .7, -.4), (0, .7, .4)
PLAN = dict(wf=(4, 1.7, -6, front, 2300), mf=(5, 1.6, -6, front, 2600), lf=(-3.5, 1.8, -6, front, 2000), jf=(-3, 1.6, -7, front, 2400), br=(4, 1.7, 6.5, back, 2400), er=(3, 1.8, 5, back, 1700), mr=(5, 1.7, 7, back, 2800), xr=(-3, 1.8, 5, back, 1700),
    s7=(-5, 1.5, 0, (0, .6, 0), 1500), s23=(-4.6, 1.5, .1, (0, .6, 0), 1500), b2=(0, 1.5, 5, back, 1500))
VIEWS = {v: dict(size=(W, SIZE[v]), focal=p[4], at=p[:3], to=p[3], cropped=v not in ("s7", "s23", "b2")) for v, p in PLAN.items()}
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
LENGTHS = [("wf_r", "wr_r", 2 * AXLE, .001), ("wf_l", "wr_l", 2 * AXLE, .001)]
HELD = [(w + s, k, d, e) for w, z in (("wf", -AXLE), ("wr", AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .295, .008), (2, z, .002))]
# Across the car the photographs alone say 2 percent too much. The published 1.730 m is the car's widest place; the wing's edge over the front wheel lies a centimetre inside it.
HELD += [(n + s, 0, x * w, e) for s, w in (("_r", 1), ("_l", -1)) for n, x, e in (("fs_lo", .856, .005), ("wf", .818, .012), ("wr", .803, .012))]
if __name__ == "__main__":
    f = HERE / "measured/cameras.json"; old = survey.load(f) if "old" in sys.argv else None
    K, X, miss = survey.solve(marks(), VIEWS, LENGTHS, HELD, old); survey.told(K, X, miss)
    print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    f.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
