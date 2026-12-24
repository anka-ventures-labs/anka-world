"""The marks as clicked, in the pixels of each photograph's file, and the cameras solved from them: `python marks.py` writes measured/cameras.json and points.json.
_r is the car's right side (+x), _l its left; a name without either lies on the centre plane. z below are rough places to start from.
wf, wr: middle of the rim's edge. dA: front door's front seam, hi at the mirror's foot, lo at the sill. dB: between the doors, hi at the moulding, lo at the sill. dC: rear door's rear seam, hi at the
moulding, arch. fe: paint's lower corner behind the front wheel, fa: before it. rs: before the rear wheel, ra: behind it. fd: where the bumper's paint starts to rise. fs: wing and bumper seam, hi at the
bonnet's line, lo at the arch, ft: at the lamp's upper line. hb: outer tip of the front light bar. hl_t, hl_b: headlamp's highest and lowest place. vt, vb: badge, tips and foot; vf: foot of its dark pouch.
bc: bonnet's rear corner. wl, wu: windscreen's lower corner, and the end of the roof's gap at its upper corner. fh, rh: front and rear door's handle, rear and front end. tl, tu, tb: tail lamp's outer tip,
upper bend, lower corner. gt, gl, gb: tailgate seam at the lamp's upper and lower edge and at its foot; gg, gs: at the glass's lower corner and at the spoiler. qs: seam from the lamp down to the rear arch.
rb: lowest corner of the rear corner's paint. rv: vent in the rear corner. rr: rear reflector, inner and outer end. tvt, tvb: rear badge. pr: corners of a number plate of 330 by 165 mm."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import survey
AXLE = 2.840 / 2
R = dict(wf=(.80, .355, -1.42), wr=(.80, .355, 1.42), dA_hi=(.86, 1.02, -.75), dA_lo=(.86, .36, -.80), dB_hi=(.88, 1.03, .22), dB_lo=(.83, .40, .18), dC_hi=(.88, 1.10, 1.10), dC_arch=(.90, .78, 1.2), fe=(.88, .35, -.85), fa=(.84, .35, -1.90), rs=(.88, .37, .90), ra=(.86, .45, 1.90),
    fd=(.72, .33, -2.15), fs_hi=(.72, .93, -1.85), fs_lo=(.87, .73, -1.68), ft=(.80, .85, -1.85), hb=(.79, .85, -1.9), hl_t=(.78, .75, -2.05), hl_b=(.77, .45, -2.08), vt=(.04, .80, -2.33), vb=(0, .72, -2.34), vf=(0, .71, -2.34), bc=(.72, 1.03, -1.05), wl=(.75, 1.05, -.95), wu=(.58, 1.60, -.15),
    fh_r=(.91, .93, .10), fh_f=(.91, .92, -.10), rh_r=(.91, .98, 1.05), rh_f=(.91, .97, .85), tl=(.86, .95, 2.05), tu=(.86, 1.01, 2.02), tb=(.62, .85, 2.30), gt=(.60, 1.02, 2.28), gl=(.60, .85, 2.32), gb=(.60, .55, 2.30), gg=(.62, 1.10, 2.20), gs=(.58, 1.60, 2.05), qs=(.90, .75, 1.75),
    rb=(.78, .40, 2.15), rv_hi=(.80, .75, 2.20), rv_lo=(.80, .43, 2.20), rr_i=(.42, .47, 2.36), rr_o=(.66, .45, 2.30), tvt=(.035, .95, 2.36), tvb=(0, .88, 2.37), pr_t=(.165, .52, 2.33), pr_b=(.165, .355, 2.33))
V = dict(
 s1=dict(wf_r=(1120,749), wr_r=(232.9,646.7), dA_hi_r=(982.7,377), dA_lo_r=(933,724.2), dB_hi_r=(599.2,332), dB_lo_r=(589.2,672.7), dC_hi_r=(297.3,295.4), dC_arch_r=(250,435.8), rs_r=(358.5,651.5), fe_r=(948,729), fa_r=(1307.6,762.6), fd_r=(1406,760.4), ra_r=(116,583.8), tl_r=(136.5,345),
  fh_r_r=(604.6,385.8), fh_f_r=(687.7,398.5), rh_f_r=(359.6,365.4), hb_r=(1292,456.4), ft_r=(1280,452.4), fs_lo_r=(1212,519), hl_t_r=(1374.8,521), hl_b_r=(1362,697), vt_r=(1734.8,511), vt_l=(1762,510), vf=(1750,562.8), bc_r=(1085.4,351), wl_r=(1034.6,350.4), wl_l=(1464.8,350.8), wu_r=(840.4,152.3)),
 s2=dict(wr_r=(830,788.7), wf_r=(1744.6,733), dA_lo_r=(1602.8,740), dB_hi_r=(1241.5,389), dB_lo_r=(1253.8,746), dC_hi_r=(831,357.7), dC_arch_r=(886.5,530.8), rs_r=(1008.5,764.6), fe_r=(1620,740.8), ra_r=(649.6,732.7), rb_r=(499.6,731.5), tl_r=(642.7,427), tu_r=(603.5,393), tb_r=(418.8,460.8), gl_r=(386.2,459.6), gb_r=(368.8,633.8), gt_r=(425.8,385.4), gg_r=(449.6,335.4), gs_r=(511,185.4),
  tvt_l=(165.8,374), tvt_r=(190,375.8), tvb=(177.7,422.3), rv_hi_r=(507.3,535.4), rv_lo_r=(525.4,715.4), rr_o_r=(393.8,708.8), rr_i_r=(280,673), rh_r_r=(897,426), rh_f_r=(1002,443.5), fh_r_r=(1294,448), fh_f_r=(1386,464.8), qs_r=(732.7,572.3)),
 s3=dict(wf_l=(615.2,705.4), wr_l=(1651.5,628.7), dA_lo_l=(818,687.8), dA_hi_l=(783.7,371.5), dB_hi_l=(1222.6,331.9), dB_lo_l=(1221.1,648.5), dC_hi_l=(1600.4,290.8), dC_arch_l=(1626.5,430), rs_l=(1493.8,634.2), fe_l=(799.3,691.9), fa_l=(416.3,710), fd_l=(327.5,701.7), ra_l=(1802.3,574.2), tl_l=(1790,340.8), tu_l=(1805,315.4), qs_l=(1751.5,456.2),
  hb_l=(444,443.3), ft_l=(458,439.2), fs_hi_l=(420,405.8), fs_lo_l=(514.6,500), hl_t_l=(353.8,496.7), hl_b_l=(367,651.3), vf=(108.8,519.6), bc_l=(686.7,350), wl_l=(735.8,348.8), wu_l=(987.4,162.2), fh_r_l=(1204.4,375), fh_f_l=(1103,394.8), rh_r_l=(1592.7,343.5), rh_f_l=(1500.8,361.5)),
 red=dict(wf_l=(976,826.5), wr_l=(1811,641), dA_hi_l=(1166.7,335.8), dA_lo_l=(1205.4,775), dB_hi_l=(1540.7,309.6), dB_lo_l=(1542.6,681.9), dC_hi_l=(1767.4,291), dC_arch_l=(1824.8,436.3), rs_l=(1723.3,652.2), fe_l=(1191.7,782), fa_l=(718.5,874.2), fd_l=(562.7,867.7), ra_l=(1894.4,578), tl_l=(1885.6,352), ft_l=(781.3,418.8), hb_l=(760,422.3), fs_hi_l=(697,364), fs_lo_l=(868.8,514),
  hl_t_l=(623,515), hl_b_l=(639.6,780), vf=(162.7,545.4), vt_r=(155,473.5), vt_l=(177.3,476.5), vb=(162,537.7), bc_l=(1038.3,300.5), wl_l=(1100,300.8), wu_l=(1311.7,93.3), fh_r_l=(1547,365.2), fh_f_l=(1473,376.3), rh_r_l=(1794.4,347.4), rh_f_l=(1739.3,356)),
 m1=dict(dA_hi_r=(551,413.8), dB_hi_r=(318.3,331.7), dC_hi_r=(163.8,272), rs_r=(168.8,722.9), fs_lo_r=(665.8,634.6), fs_hi_r=(847.5,483.3), ft_r=(746,539.6), hb_r=(760.8,548), hl_t_r=(840,648), hl_b_r=(827.5,906.7), hl_t_l=(1863.2,573.6), hl_b_l=(1867,800), fa_r=(761.7,997), fd_r=(890,1002), vf=(1504.3,699), vt_r=(1475,621), vt_l=(1535.7,616.8), vb=(1507.9,691.4),
  wl_r=(618.8,373.3), wl_l=(1467,345.8), wu_r=(538.8,94.2), bc_r=(663.8,374), fh_r_r=(288.8,405.4), fh_f_r=(341.7,430.4), rh_r_r=(118,353.3), rh_f_r=(163,372), wf_r=(627,948), wr_r=(98,706)),
 m2=dict(wr_r=(1386,998), wf_r=(1836.5,657), gl_r=(876,639.2), gb_r=(852,924), gt_r=(932.8,518), gg_r=(950,418.8), gs_r=(970.5,154.3), tl_r=(1220,536.8), tu_r=(1180,490.8), tb_r=(942,640), dC_hi_r=(1329,382.6), dC_arch_r=(1438.3,630.9), dB_hi_r=(1599,364.3), dA_lo_r=(1791,692.6), qs_r=(1328,742), ra_r=(1254,1004.8), rb_r=(1088.8,1060),
  rv_hi_r=(1090,750), rv_lo_r=(1124.8,1026.8), rr_o_r=(910.6,1037.8), rr_i_r=(674.4,990.6), rr_i_l=(207.8,896), tvt_l=(368,494.8), tvt_r=(426.2,499.5), tvb=(402.4,572.4), rh_r_r=(1419.6,470.9), rh_f_r=(1492,473), fh_r_r=(1651.3,425), fh_f_r=(1701.7,427.4)),
 b1=dict(wr_r=(172.6,664.3), dC_hi_r=(219,282.6), dC_arch_r=(167.8,448), dB_hi_r=(478.7,322), dB_lo_r=(482.6,702.6), rs_r=(277.4,679.6), tl_r=(77.4,348), ra_r=(75.6,603.5), rh_r_r=(200.4,360), rh_f_r=(262.6,367), fh_r_r=(475.6,391.7), fh_f_r=(549.6,402), dA_lo_r=(793,773), wu_r=(711.3,125.2),
  hl_t_r=(1214,543), hl_b_r=(1205,748.7), vf=(1687,565.4), vt_r=(1666,505.8), vt_l=(1701.7,501.7), fd_r=(1264,821.7)),
 b2=dict(gs_r=(647.9,127.9), gg_r=(610.8,312), gt_r=(595.8,362), gl_r=(552.5,458.8), gb_r=(536.7,664), tvt_l=(226,371.7), tvt_r=(264.6,370.4), tvb=(248,425.4), rr_i_r=(420,716), rr_o_r=(577.5,749.6), rb_r=(700,770.4), rr_i_l=(113.8,679.6), dC_hi_r=(984,297.3), dC_arch_r=(1069.5,497.3), dB_hi_r=(1348,301), tl_r=(830,400),
  rh_r_r=(1061.8,369), rh_f_r=(1158,385), rs_r=(1168.6,751), ra_r=(860.5,754), qs_r=(933,561), wr_r=(1027,781)),
 g1=dict(gb_r=(1151.7,953.4), gb_l=(400,931.4), gl_r=(1167.6,719), gl_l=(364,717), gt_r=(1205.5,613.4), tl_r=(1346,620.3), rb_r=(1331,1051.4), rv_lo_r=(1353.8,1014), rv_lo_l=(324.8,969.3), rv_hi_r=(1324,794.8), rv_hi_l=(318.6,783), rr_i_r=(1000,1030.7), rr_i_l=(503.4,1008.6), rr_o_r=(1187.6,1041.7),
  pr_t_l=(649.7,1017.6), pr_t_r=(860,1027.9), pr_b_l=(650.3,1123.8), pr_b_r=(860,1134), tvt_l=(686.9,642.4), tvt_r=(746.9,641), tvb=(722,705.9), gg_r=(1197.9,543.1), gg_l=(375.9,558), gs_r=(1160.7,330.7)),
)
# 35 mm equivalents from the pictures' own data. Fuji's 75 mm lens is meant across a 36 mm wide frame, the telephones' along the diagonal. The red car's telephone says nothing.
big, W = 75 / 36 * 1920, 1920
VIEWS = dict(s1=dict(size=(W, 1080), focal=big, sure=True, at=(6, 1.5, -7), to=(0, .75, 0)), s2=dict(size=(W, 1080), focal=big, sure=True, at=(6, 1.5, 7), to=(0, .75, 0)), s3=dict(size=(W, 1080), focal=big, sure=True, at=(-8, 1.5, -5), to=(0, .75, 0)), red=dict(size=(W, 1125), focal=1500, cropped=True, at=(-3.2, 1.4, -4), to=(-.3, .7, 0)),
    b1=dict(size=(W, 1080), focal=big, sure=True, at=(5, 1.6, -7), to=(0, .75, 0)), b2=dict(size=(W, 1080), focal=big, sure=True, at=(5, 1.6, 7), to=(0, .75, 0)),
    m1=dict(size=(W, 1280), focal=big, sure=True, at=(3.5, 1.8, -7), to=(0, .7, -.5)), m2=dict(size=(W, 1280), focal=47 / 36 * 1920, sure=True, at=(3, 1.8, 5.5), to=(.2, .75, .5)), g1=dict(size=(W, 1440), focal=35 / 43.27 * 2400, cropped=True, at=(.8, 1.6, 5.5), to=(.1, .8, 1.5)))
def marks():
    out = {}
    for v, row in V.items():
        for n, p in row.items():
            base, side = (n[:-2], n[-1]) if n[-2:] in ("_l", "_r") and n[:-2] in R else (n, "")
            x, y, z = R[base]; out.setdefault(n, dict(at=[-x if side == "l" else x, y, z], seen={}))["seen"][v] = list(p)
    return out
LENGTHS = [("wf_r", "wr_r", 2 * AXLE, .001), ("wf_l", "wr_l", 2 * AXLE, .001), ("pr_t_l", "pr_t_r", .330, .003), ("pr_b_l", "pr_b_r", .330, .003), ("pr_t_l", "pr_b_l", .165, .003), ("pr_t_r", "pr_b_r", .165, .003)]
HELD = [(w + s, k, d, e) for w, z in (("wf", -AXLE), ("wr", AXLE)) for s in ("_l", "_r") for k, d, e in ((1, .352, .008), (2, z, .002))]
if __name__ == "__main__":
    f = HERE / "measured/cameras.json"; old = survey.load(f) if "old" in sys.argv else None
    K, X, miss = survey.solve(marks(), VIEWS, LENGTHS, HELD, old); survey.told(K, X, miss)
    print({n: x.round(3).tolist() for n, x in X.items() if not n.endswith("_l") or n[:-1] + "r" not in X})
    f.write_text(json.dumps({k: c.save(k) for k, c in K.items()}, indent=0)); (HERE / "measured/points.json").write_text(json.dumps({n: x.round(5).tolist() for n, x in X.items()}, indent=0))
