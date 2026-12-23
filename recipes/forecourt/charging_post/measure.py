"""The post's measures from five photographs: python3 measure.py [FOLDER_OF_PHOTOGRAPHS]

Writes measures.json. With the photographs of photographs.json as <name>.jpg in a folder, writes flat.png beside them too: the front as
a drawing, half a millimetre a pixel. Height is the published one, 5 ft 6 1/4 in.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from solids.measured import flat, solve

HIGH = 1.683
START = dict(cap=0.36, shy=1.37, shz=0.10, zf=0.13, zt=0.08, toe1=0.315, seam=1.655, toe=0.31, t1=0.06, t0=0.01, scx=0.18, scy=0.03, steel=0.36, sb=0.02, st=1.32, sz=0.06,
    tx=0.2, ty=1.57, sx=0.18, sy=1.52, lx=-0.12, ly=1.53, ax=-0.21, ay=1.52, s1=1.45, s0=0.35, cx2=0.35, cy2=1.36, sz0=0.02, dot=1.45)  # fmt: skip


def points(m):
    """top, seam, slot, letters (T L A), shoulder (sh), toe (t0 t1), screws (sc), steel (sb st), and the round cap on the end (dot)."""
    arc = lambda x: -m["zf"] + (m["zf"] - m["zt"]) * (x / m["toe"]) ** 2
    q = {"m0": (0, m["t0"], -m["zf"]), "m1": (0, m["t1"], -m["zf"]), "top": (0, HIGH, -m["zf"] + 0.015), "seam": (0, m["seam"], -m["zf"]), "slot1": (0, m["s1"], -m["zf"]), "slot0": (0, m["s0"], -m["zf"])}
    for name, x, y in (("T", "tx", "ty"), ("Ts", "sx", "sy"), ("L", "lx", "ly"), ("A", "ax", "ay")):
        q[name] = (m[x], m[y], arc(m[x]))
    for s, n in ((1, "l"), (-1, "r")):
        q["sh" + n] = (s * m["cap"], m["shy"], -m["sz0"])
        q["t1" + n], q["t0" + n] = (s * m["toe1"], m["t1"], arc(m["toe"])), (s * m["toe"], m["t0"], arc(m["toe"]))
        q["sc" + n], q["sb" + n] = (s * m["scx"], m["scy"], arc(m["scx"])), (s * m["steel"], m["sb"], 0)
    q["t0b"] = (-m["toe"], m["t0"], -arc(m["toe"]))
    q["shf"], q["shb"] = (-m["cx2"], m["cy2"], -m["shz"]), (-m["cx2"], m["cy2"], m["shz"])
    q["stt"], q["se"], q["dot"] = (-m["steel"], m["st"], 0), (-m["cap"], m["seam"], 0), (-m["cap"], m["dot"], 0)
    q["sf"], q["sr"] = (-m["steel"], m["sb"], -m["sz"]), (-m["steel"], m["sb"], m["sz"])
    return q


PHOTOGRAPHS = {
    "athens_front": {
        "size": [1920, 2560], "focal": 1985, "from": [0, 1.0, -2.3], "at": [0, 0.85, 0], "slack": 3,
        "marks": {
            "top": [954.8, 245.4], "seam": [960.6, 284.5], "slot1": [960.6, 579], "slot0": [957.1, 1909.5], "T": [688.1, 397.2], "Ts": [728.3, 460.5],
            "L": [1106.6, 461.6], "A": [1216.9, 470.8], "shl": [501.9, 710], "shr": [1414.7, 710], "t1l": [550, 2257], "t1r": [1352, 2248],
            "t0l": [560, 2306], "t0r": [1340, 2294], "m0": [953, 2319], "m1": [952, 2275], "scl": [722.6, 2290.1], "scr": [1183.6, 2283.2],
            "sbl": [492.7, 2286.7], "sbr": [1414.7, 2271.8],
        },
    },
    "san_mateo_4": {
        "size": [1920, 2550], "focal": 1935, "from": [0, 1.45, -1.9], "at": [0, 0.8, 0], "slack": 3,
        "marks": {
            "top": [950.8, 175.2], "seam": [950.8, 219], "slot1": [950.8, 585.5], "slot0": [947.4, 1962.7], "T": [637.3, 365.3], "Ts": [685.7, 442.6],
            "L": [1108.7, 440.3], "A": [1234.3, 447.2], "shl": [452.9, 703], "shr": [1442.9, 708.8], "t1l": [572, 2252], "t1r": [1313, 2264],
            "t0l": [583, 2291], "t0r": [1304, 2300], "m0": [944, 2326], "m1": [944, 2290], "scl": [726.1, 2287.7], "scr": [1158.3, 2293.5],
            "sbl": [518.6, 2268.1], "sbr": [1371.5, 2268.1],
        },
    },
    "san_mateo": {
        "size": [1920, 2550], "focal": 1935, "from": [-0.2, 1.5, -1.9], "at": [0.1, 0.75, 0], "slack": 3,
        "marks": {
            "T": [494.7, 459], "Ts": [537.4, 535.1], "L": [936.4, 521.2], "A": [1062.1, 522.4], "shl": [359.8, 795.7], "shr": [1308.9, 784.2],
            "t1l": [468, 2215], "t1r": [1160, 2291], "t0l": [479, 2249], "t0r": [1150, 2322], "m0": [795, 2316], "m1": [795, 2287],
            "scl": [599.7, 2260.3], "scr": [997.5, 2307.6], "sbl": [438.2, 2219.9], "sbr": [1233.9, 2306.4],
        },
    },
    "supercharger": {
        "size": [1920, 2560], "focal": 1923, "from": [-6, 1.6, -1.2], "at": [-0.3, 1.2, -1.2], "slack": 1,
        "marks": {
            "t0r": [1584, 1345], "t0b": [1631, 1348], "m0": [1571, 1330], "shf": [1598, 955.5], "shb": [1670, 957.5], "stt": [1633.8, 980.8],
            "se": [1639.5, 887], "dot": [1637.7, 931], "sf": [1593, 1349], "sr": [1622, 1350],
        },
    },
    "athens_side": {
        "size": [1920, 2560], "focal": 1923, "from": [-5, 1.6, -1], "at": [-0.3, 1.2, -0.9], "slack": 1,
        "marks": {
            "t0r": [1496, 1435], "t0b": [1549, 1438], "m0": [1482.5, 1422], "shf": [1514.4, 1003.1], "shb": [1593.1, 1007.2], "stt": [1555, 1031.2],
            "se": [1560, 928], "dot": [1560.5, 977], "sf": [1506, 1441], "sr": [1538, 1444],
        },
    },
}


if __name__ == "__main__":
    # The foot stands on its pad, whose top is y = 0: the pictures show that, and hardly how high it is.
    got = solve(PHOTOGRAPHS, points, START, held=dict(t0=(0.012, 0.004), sb=(0.012, 0.006), cx2=(0.375, 0.01), st=(1.25, 0.2)))
    print(got.report())
    got.save(HERE / "measures.json")
    if len(sys.argv) > 1:
        from PIL import Image

        folder = Path(sys.argv[1])
        a = flat(Image.open(folder / "athens_front.jpg"), got.cameras["athens_front"], [-1, 0, 0], [0, 1, 0], [0, 0, -0.10], [-0.42, 0, 0.42, 1.7], 2000)
        Image.fromarray(a).save(folder / "flat.png")
