"""Edges of the body in space, from the same edge in two photographs or more.

    PHOTOS=folder python3 lines.py        writes measured/lines.json

Most are the rim of the paint, found by its colour: a yellow, a red and a cyan bike stand before grey, so the rim is sharp to a pixel. A line is
then named by where it starts, passes and ends in each picture. Others are clicked, "at" instead of "rim".
"""
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from vehicles import photos
from vehicles.photos import Camera

PHOTOS = Path(os.environ.get("PHOTOS", "photos"))
HUES = {"right": ((17, 120, 60), (33, 255, 255)), "left": ((17, 120, 60), (33, 255, 255)), "yellow": ((20, 110, 70), (34, 255, 255)), "green": ((84, 110, 60), (98, 255, 255)),
        "cover": ((17, 140, 90), (32, 255, 255)), "quarter": ((0, 130, 50), (8, 255, 255), (170, 130, 50), (180, 255, 255))}
_rims = {}


def cameras():
    return {k: Camera(r["c"], r["size"]) for k, r in json.loads((HERE / "measured/cameras.json").read_text()).items()}


def paint(view):
    h = cv2.cvtColor(cv2.imread(str(PHOTOS / (view + ".png"))), cv2.COLOR_BGR2HSV)
    q = HUES[view]
    m = cv2.inRange(h, q[0], q[1])
    if len(q) > 2: m |= cv2.inRange(h, q[2], q[3])
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3)))
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5)))


def rim(view, *through):
    """The rim of the paint from the first place to the last by way of the others, some 40 px steps smoothed."""
    if view not in _rims:
        c, _ = cv2.findContours(paint(view), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        _rims[view] = [q[:, 0].astype(float) for q in c if len(q) > 150]
    best = min(_rims[view], key=lambda q: sum(np.hypot(*(q - p).T).min() for p in through))
    at = [int(np.hypot(*(best - p).T).argmin()) for p in through]
    off = max(np.hypot(*(best[i] - p)) for i, p in zip(at, through))
    if off > 0.02 * max(photo_size(view)): print("  far from the rim:", view, through, round(off))
    out = []
    n = len(best)
    for a, b in zip(at[:-1], at[1:]):
        k = (b - a) % n
        way = np.arange(k + 1) if k <= n - k else -np.arange(n - k + 1)
        out.append(best[(a + way) % n])
    p = np.vstack(out)
    # Steps of a pixel make a ragged line: every place is the middle of its neighbours.
    w = max(3, int(max(photo_size(view)) * 0.002))
    pad = np.vstack([np.repeat(p[:1], w, 0), p, np.repeat(p[-1:], w, 0)])
    c = np.cumsum(np.vstack([np.zeros((1, 2)), pad]), 0)
    p = (c[2 * w + 1 :] - c[: -2 * w - 1]) / (2 * w + 1)
    return p[np.linspace(0, len(p) - 1, max(8, min(60, len(p) // 12))).astype(int)] + 0.5


def photo_size(view):
    from marks import SIZE
    return SIZE[view]


# name: rough places, then for each picture either ("rim", ...) or ("at", ...)
LINES = {
    "mat": ([(.207, .355, .068), (.20, .32, -.15), (.205, .40, -.35), (.211, .5765, -.414)],
            {"right": ("rim", (1691, 1883), (2300, 1952), (2572, 1474)), "left": ("rim", (1789, 1782), (1200, 1855), (957, 1397)), "yellow": ("at", (753, 973), (680, 943), (627, 916), (592, 897), (557, 863), (533, 807), (507, 748), (491, 716), (475, 687)),
             "quarter": ("rim", (1476, 1164), (1290, 1256), (1256, 1160))}),
    "belly": ([(.2, .24, .22), (.2, .235, 0), (.19, .235, -.2), (.158, .241, -.317)],
              {"right": ("rim", (1405, 2106), (1900, 2108), (2390, 2071)), "yellow": ("at", (855, 1101), (819, 1084), (723, 1020), (696, 1009), (627, 956), (600, 929)), "quarter": ("at", (1575, 1260), (1434, 1321), (1361, 1340), (1301, 1358), (1259, 1360), (1217, 1350))}),
    "arch": ([(.2, .24, .225), (.211, .311, .284), (.2, .42, .5), (.13, .52, .75), (.05, .545, .87)],
             {"right": ("rim", (1400, 2104), (1301, 1965), (900, 1770), (350, 1583)), "left": ("rim", (2084, 1968), (2160, 1866), (2600, 1665), (3080, 1502)), "yellow": ("rim", (856, 1100), (910, 1063), (1200, 1092), (1430, 1080)),
              "green": ("rim", (1107, 991), (1045, 938), (800, 905), (480, 900))}),
    "under_seat": ([(.12, .77, .62), (.13, .70, .35), (.13, .64, .13), (.11, .59, .01)],
                   {"right": ("rim", (965, 1254), (1399, 1322), (1703, 1424)), "left": ("rim", (2460, 1202), (2050, 1267), (1757, 1357)), "yellow": ("rim", (1040, 803), (920, 785), (800, 752)), "green": ("rim", (860, 633), (1000, 621), (1060, 650)),
                    "quarter": ("rim", (1600, 727), (1450, 807), (1350, 880))}),
    "seam_box": ([(.13, .63, .127), (.145, .56, .16), (.18, .45, .10), (.205, .355, .06)],
                 {"right": ("at", (1587, 1365), (1560, 1410), (1536, 1455), (1536, 1490), (1580, 1595), (1625, 1700), (1672, 1810), (1700, 1862)), "left": ("at", (1893, 1302), (1920, 1345), (1938, 1400), (1930, 1435), (1885, 1545), (1845, 1640), (1800, 1737), (1772, 1775)),
                  "quarter": ("at", (1437, 831), (1460, 860), (1477, 895), (1481, 930), (1478, 1000), (1467, 1070), (1452, 1130), (1444, 1152))}),
    "seam_tail": ([(.11, .74, .56), (.10, .69, .68), (.06, .62, .83), (0, .583, .885)],
                  {"right": ("at", (815, 1202), (790, 1235), (745, 1258), (700, 1273), (600, 1308), (500, 1350), (420, 1392), (360, 1430), (324, 1453)), "left": ("at", (2625, 1176), (2660, 1193), (2700, 1207), (2775, 1233), (2850, 1265), (2925, 1300), (3000, 1343), (3050, 1370), (3080, 1389)),
                   "yellow": ("at", (1113, 834), (1165, 875), (1225, 915), (1290, 960), (1350, 1000), (1385, 1013), (1420, 1010), (1455, 994), (1475, 972))}),
    "rim": ([(.10, .86, -.24), (.16, .80, -.30), (.205, .65, -.40), (.211, .5765, -.414)],
            {"right": ("at", (2357, 867), (2359, 894), (2380, 942), (2404, 995), (2470, 1143), (2547, 1297), (2585, 1363), (2589, 1418), (2574, 1473)), "quarter": ("at", (1213, 520), (1219, 540), (1219, 596), (1217, 670), (1215, 743), (1210, 819), (1207, 866))}),
    "wheel_arch": ([(0, .60, -.60), (.08, .57, -.57), (.14, .46, -.47), (.169, .36, -.404), (.158, .241, -.317)],
                   {"right": ("at", (2850, 1456), (2800, 1500), (2750, 1572), (2710, 1616), (2646, 1726), (2580, 1820), (2553, 1861), (2470, 1957), (2391, 2067)),
                    "left": ("at", (689, 1384), (716, 1400), (766, 1444), (815, 1510), (865, 1582), (920, 1675), (975, 1758), (1030, 1835), (1123, 1961)), "quarter": ("rim", (870, 958), (1000, 985), (1110, 1090), (1173, 1216), (1215, 1347)),
                    "cover": ("at", (3747, 2390), (3693, 2420), (3600, 2463), (3533, 2520), (3487, 2587), (3440, 2700), (3400, 2827), (3353, 2943))}),
    # Where the light turns on the flank: soft, so it is only good to a centimetre.
    "haunch": ([(.20, .40, .13), (.19, .52, .19), (.175, .61, .30), (.17, .64, .48), (.16, .63, .62)],
               {"right": ("at", (1590, 1773), (1535, 1633), (1469, 1540), (1395, 1465), (1301, 1400), (1189, 1377), (1040, 1361), (900, 1372), (760, 1391)), "quarter": ("at", (1520, 1040), (1535, 950), (1548, 895), (1560, 862), (1581, 825), (1613, 797), (1660, 790), (1702, 797))}),
    "vee": ([(.211, .5765, -.414), (.13, .45, -.30), (0, .40, -.22)],
            {"right": ("rim", (2570, 1474), (2430, 1650), (2325, 1790)), "left": ("rim", (959, 1396), (1080, 1560), (1190, 1696)), "yellow": ("rim", (476, 688), (580, 748), (664, 794)), "green": ("rim", (1356, 580), (1280, 680), (1200, 748))}),
}
MIDDLE = {
    # On the centre plane, seen from the side alone.
    "nose": ("right", ("rim", (2620, 1040), (2850, 1390), (2826, 1474))), "neck": ("right", ("rim", (2205, 948), (2370, 1390), (2318, 1786))),
    "box_front": ("right", ("rim", (1783, 1505), (1773, 1577), (1838, 1828))), "tail": ("right", ("rim", (640, 1222), (560, 1288), (324, 1453), (293, 1520), (308, 1566))),
}


def trace(view, q):
    return rim(view, *q[1:]) if q[0] == "rim" else np.array(q[1:], float)


def middle(view, p, cams, x=0.0):
    c = cams[view]
    d = c.sight(p)
    return c.place + d * ((x - c.place[0]) / d[:, 0])[:, None]


if __name__ == "__main__":
    cams, out, want = cameras(), {}, sys.argv[1:]
    file = HERE / "measured/lines.json"
    if want and file.exists(): out = json.loads(file.read_text())
    for name, (rough, seen) in LINES.items():
        if want and name not in want: continue
        traces = {v: trace(v, q) for v, q in seen.items()}
        P, miss = photos.line(traces, cams, rough, knots=11, mirrored=True, n=120, stiff=0.15)
        mm = {v: round(m / cams[v].focal * float(np.linalg.norm(P - cams[v].place, axis=1).mean()) * 1000, 1) for v, m in miss.items()}
        print(name, "miss mm", mm, "from", P[0].round(3), "to", P[-1].round(3), flush=True)
        out[name] = dict(at=P.round(5).tolist(), miss_mm=mm)
    for name, (v, q) in MIDDLE.items(): out[name] = dict(at=middle(v, trace(v, q), cams).round(5).tolist(), seen=[v])
    file.write_text(json.dumps(out, separators=(",", ":")).replace("},", "},\n"))
