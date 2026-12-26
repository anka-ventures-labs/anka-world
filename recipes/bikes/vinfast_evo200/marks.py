"""The same corners in four of VinFast's own pictures of an Evo200 and three photographs from the street, and the cameras that took them.

    python3 marks.py            writes measured/cameras.json and measured/marks.json

Pictures are named as in photographs.json. Pixels are of the sizes in SIZE. A name ending in L is on the rider's left, R on the right, and
others lie on the centre plane or have no twin. The frame is set by the axles: y = 0 on the ground, z = 0 midway between them.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import photos
from vehicles.photos import Camera

AXLES, RADIUS = 1.280, 0.2334        # published, and 12 inch rim with 90/90 tyres
SIZE = {"left": (3367, 2525), "right": (3551, 2663), "quarter": (2400, 1800), "cover": (6000, 3500), "white": (1920, 1440), "yellow": (1920, 1440), "green": (1920, 1440)}
# name: rough x, y, z of the left or only one, then pixels in left, right, quarter, cover (R marks first in right and cover)
PAIRS = {
    "turn_top": ((.17, .85, -.35), (1066, 957), (2461, 1009), (1192, 603), (3229, 2134)),
    "turn_low": ((.17, .70, -.46), (903, 1206), (2632, 1272), (1151, 799), (3364, 2327)),
    "mat_tip": ((.17, .33, .07), (1791, 1778), (1689, 1879), (1480, 1157), (2920, 2802)),
    "strip_top": ((.17, .57, -.42), (957, 1394), (2573, 1471), None, (3321, 2500)),
    "seam_front": ((.15, .35, -.40), (976, 1762), (2553, 1858), (1173, 1216), None),
    "seam_mat": ((.18, .35, -.33), (1097, 1763), (2424, 1858), (1258, 1203), (3292, 2804)),
    "seam_top": ((.16, .62, .13), (1893, 1302), (1587, 1365), (1437, 831), (2877, 2441)),
    "seam_turn": ((.18, .31, .04), (1739, 1813), (1746, 1912), (1471, 1181), (2945, 2824)),
    "seam_end": ((.18, .29, .29), (2160, 1866), (1301, 1965), (1602, 1180), (2752, 2849)),
    "pocket_back": ((.18, .40, .32), (2203, 1680), (1256, 1762), (1629, 1043), (2697, 2718)),
    "pocket_low": ((.18, .32, .17), (1962, 1812), (1505, 1910), (1553, 1164), (2833, 2825)),
    "belly_screw": ((.15, .22, -.29), (1151, 1990), (2364, 2095), (1231, 1368), (3338, 2966)),
    "belly_front": ((.15, .24, -.31), (1124, 1965), (2392, 2071), (1215, 1349), (3359, 2942)),
    "belly_back": ((.15, .22, .23), None, None, None, (2819, 2943)),
    "badge_top": ((.04, .72, -.52), (789, 1170), (2749, 1232), (952, 779), (3553, 2250)),
    "signal_tip": ((.15, .61, .65), (2767, 1327), (659, 1391), None, (2490, 2480)),
    "plate_top": ((.095, .43, .85), (3090, 1636), (289, 1733), (1750, 981), (2440, 2690)),
    "plate_low": ((.095, .29, .92), (3204, 1868), (187, 1960), (1777, 1106), (2441, 2815)),
    "cap": ((.17, .2334, .64), (2743, 1989), (677, 2089), (1720, 1216), (2567, 2896)),
    "nut": ((.09, .2334, -.64), (573, 1957), (2971, 2064), (941, 1421), (3802, 2939)),
    "guard_low": ((.07, .41, -.52), (768, 1655), (2764, 1746), (1052, 1153), (3575, 2689)),
    "grip": ((.33, 1.02, -.17), (1377, 623), (2133, 661), (1487, 348), None),
    "lever": ((.30, 1.00, -.29), (1187, 655), (2316, 711), (1412, 379), (2931, 1965)),
    "boot": ((.18, 1.10, -.26), (1219, 491), (2296, 517), (1235, 253), (3066, 1790)),
    "cowl_screw": ((.05, .91, -.23), (1277, 815), (2232, 860), None, (3172, 2022)),
}
ONCE = {
    "hole": ((.08, 1.02, -.35), {"right": (2381, 632), "quarter": (905, 336), "cover": (3165, 1848)}),
    "badge_low": ((0, .67, -.57), {"left": (722, 1278), "right": (2822, 1344), "quarter": (872, 877), "cover": (3664, 2326)}),
    "ring_top": ((0, 1.09, -.35), {"left": (1075, 466), "right": (2448, 489)}),
    "ring_low": ((0, .96, -.36), {"left": (1067, 723), "right": (2456, 762)}),
    "lamp": ((0, 1.02, -.38), {"left": (1044, 593), "right": (2480, 622), "quarter": (994, 331), "cover": (3330, 1803)}),
    "hook": ((0, .77, -.25), {"left": (1234, 1108), "right": (2273, 1167)}),
}
PAIRS |= {
    "signal_end": ((.10, .57, .78), (3003, 1381), (405, 1446), None, None),
    "tail_low": ((.03, .59, .83), (3048, 1357), (356, 1421), None, None),
    "tail_top": ((.06, .68, .70), None, None, None, None),
}
ONCE["key"] = ((.07, .77, -.28), {"right": (2361, 1125)})
OTHER = {"quarter": {"leverR": (714, 396), "bootR": (892, 268), "gripR": (768, 358), "badge_topR": (851, 779)}, "cover": {"badge_topL": (3627, 2217)},
         # They stand on their side stands with the bar turned: only what is fixed to the frame is marked here.
         "white": {"signal_tipL": (1073, 853), "signal_endL": (1249, 912), "tail_lowL": (1331, 884), "capL": (1109, 1228),
                   "pocket_backL": (825, 974), "mat_tipL": (725, 955), "belly_backL": (820, 1081), "key": (700, 499), "hook": (664, 543), "strip_topR": (761, 592)},
         "yellow": {"signal_tipL": (1155, 943), "signal_endL": (1326, 1008), "tail_lowL": (1409, 982), "tail_lowR": (1449, 953), "tail_topL": (1295, 882), "tail_topR": (1371, 834), "capL": (1161, 1262),
                    "mat_tipL": (753, 973), "pocket_backL": (875, 1018), "belly_backL": (855, 1101), "key": (697, 487), "hook": (664, 543), "strip_topR": (740, 572), "strip_topL": (475, 687)},
         "green": {"signal_tipR": (736, 732), "signal_endR": (580, 809), "tail_lowR": (498, 814), "tail_lowL": (459, 811), "tail_topR": (591, 709), "tail_topL": (524, 703), "capR": (829, 1139),
                   "key": (1210, 460), "hook": (1140, 498), "strip_topR": (1358, 578), "mat_tipR": (1187, 852), "pocket_backR": (1049, 852), "belly_backR": (1107, 993), "belly_frontR": (1325, 869), "seam_turnR": (1197, 861), "seam_endR": (1067, 938)}}
# A number plate in its frame, corners from top left as read: 190 by 140 mm is the rule for motorcycles, and the frame shows some 4 mm on each side.
PLATE = (0.198, 0.148)
PLATES = {"white": [(1333, 1110), (1477, 1013), (1548, 1162), (1405, 1274)], "yellow": [(1393, 1172), (1510, 1077), (1561, 1206), (1448, 1311)], "green": [(425, 984), (545, 987), (525, 1158), (409, 1135)]}


def table():
    marks, twins = {}, []
    for name, (at, *px) in PAIRS.items():
        left = {v: p for v, p in zip(("left", "quarter"), (px[0], px[2])) if p}
        left |= {v: OTHER[v][name + "L"] for v in OTHER if name + "L" in OTHER[v]}
        right = {v: p for v, p in zip(("right", "cover"), (px[1], px[3])) if p}
        if left: marks[name + "L"] = ((-at[0], *at[1:]), left)
        marks[name + "R"] = (at, right)
        if left: twins.append((name + "L", name + "R"))
    for name, (at, px) in ONCE.items():
        marks[name] = (at, px)
        if at[0] == 0: twins.append((name, name))
    for view, more in OTHER.items():
        for name, p in more.items(): marks[name][1][view] = p
    lengths = [("nutL", "capL", 1.2825)]
    for view, corners in PLATES.items():
        n = [f"plate_{view}_{c}" for c in ("TL", "TR", "BR", "BL")]
        for name, p, x, (y, z) in zip(n, corners, (-.1, .1, .1, -.1), ((.45, .87), (.45, .87), (.32, .93), (.32, .93))): marks[name] = ((x, y, z), {view: p})
        lengths += [(n[0], n[1], PLATE[0]), (n[3], n[2], PLATE[0]), (n[0], n[3], PLATE[1]), (n[1], n[2], PLATE[1]), (n[0], n[2], float(np.hypot(*PLATE)))]
        twins += [(n[0], n[1]), (n[3], n[2])]
    return marks, twins, lengths


def settle(cameras, points):
    """Turn, move and scale everything about x so that both axles are where they are published to be."""
    f, r = ((points[n + "L"] + points[n + "R"]) / 2 for n in ("nut", "cap"))
    k = AXLES / np.hypot(*(r - f)[1:])
    a = np.arctan2((r - f)[1], (r - f)[2])
    T = Rotation.from_rotvec([a, 0, 0])
    if abs(T.apply(r - f)[1]) > 1e-9: T = T.inv()
    middle = np.array([0, *(f + r)[1:] / 2])
    move = lambda p: T.apply(np.asarray(p) - middle) * k + [0, RADIUS, 0]
    out = {}
    for v, c in cameras.items():
        q = c.c.copy()
        q[:3] = (Rotation.from_rotvec(c.c[:3]) * T.inv()).as_rotvec()
        q[3:6] = move(c.place)
        out[v] = Camera(q, c.size)
    return out, {n: move(p) for n, p in points.items()}, k


if __name__ == "__main__":
    marks, twins, lengths = table()
    rough = {"left": Camera.rough((-6.4, .75, 0.05), (0, .65, 0.05), 10800, SIZE["left"]), "right": Camera.rough((6.4, .75, 0.05), (0, .65, .05), 11200, SIZE["right"]),
             "quarter": Camera.rough((-3.0, 1.2, -5.0), (0, .6, 0), 7500, SIZE["quarter"]), "cover": Camera.rough((3.5, 1.2, -4.0), (-.2, .9, .3), 9500, SIZE["cover"]),
             # 28 mm on film, and then cut: so many pixels of 1920.
             "white": Camera.rough((-1.4, 1.6, 2.4), (-.1, .55, .1), 1844, SIZE["white"]), "yellow": Camera.rough((-1.4, 1.6, 2.4), (-.2, .6, .2), 1963, SIZE["yellow"]), "green": Camera.rough((1.6, 1.4, 2.4), (.2, .55, .0), 1902, SIZE["green"])}
    cameras, points, miss = photos.solve(marks, rough, twins, lengths, sigma=1.5, loose=["white", "yellow", "green", "cover"])
    # The studio pictures keep the axis in their middle. Left free, theirs went 700 px astray, no mark missed by more than before, and everything stood
    # 2.4 degrees out of square: 32 mm at the lamp. With it the scooter is 1.802 m from tyre to plate, and VinFast says 1.804.
    cameras, points, k = settle(cameras, points)
    for v, c in cameras.items():
        far = np.linalg.norm(c.place)
        mm = {n: round(m / c.focal * far * 1000, 1) for n, m in miss[v].items()}
        print(v, "at", c.place.round(2), "focal", round(c.focal), "axis", np.array(c.size).round() / 2, "miss mm: middle", np.median(list(mm.values())), "worst", sorted(mm.items(), key=lambda q: -q[1])[:7])
    print("scale", round(k, 4))
    for n, p in sorted(points.items()): print(n, p.round(4))
    json.dump({v: dict(c.save(), photo=v + ".png", page=SIZE[v]) for v, c in cameras.items()}, open(HERE / "measured/cameras.json", "w"), indent=1)
    json.dump(dict(points={n: p.round(5).tolist() for n, p in points.items()}, miss_px=miss), open(HERE / "measured/marks.json", "w"), indent=1)
