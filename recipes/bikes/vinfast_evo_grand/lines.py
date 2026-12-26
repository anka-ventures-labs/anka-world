"""The scooter's edges in space: height and place along it from VinFast's side drawing, distance from the middle from photographs of both sides.

    PHOTOS=folder python3 lines.py [NAME ...]        writes measured/lines.json

Each line is named by a few places that it passes in the drawing and in each picture; what lies between is followed along the ink or along the edge.
"""
from trace import *
from vehicles import photos

I = lambda *p: ink("d_right", *p)
# name: (drawing, first guess of x or of several along it, {view: places}, more for lift)
LINES = {
    # Where the paint ends on the dark inside of the shield and round the footboard.
    "rim": (((3403, 1040), (3480, 1210), (3700, 1765), (3560, 2130), (3440, 2430)), (.12, .19, .22, .22, .21),
            dict(cream=((605.6, 406), (612, 432), (577.6, 552), (537.6, 680), (560, 784), (620, 932)), street1=((1403.6, 365.5), (1476.4, 529.1), (1520, 623.6), (1485.5, 747.3), (1403.6, 883.6))), dict(knots=9, stiff=.05)),
    "mat": (((3440, 2430), (3230, 2556), (2230, 2450), (2160, 2392)), .20,
            dict(cream=((620, 932), (648, 964), (680, 968), (992, 904), (1009.6, 884)), street1=((1403.6, 883.6), (1349, 931.8), (949, 938.2), (903.6, 920)), street2=((1353, 951), (1297, 989), (918, 989.5), (870, 980))), {}),
    "arch": (((4030, 1935), (3870, 2095), (3570, 2535), (3490, 2760), (3435, 2868)), (.06, .13, .18, .18, .15),
             dict(cream=((368, 748), (432, 788), (512, 904), (576, 1032), (596, 1077.6)), street1=((1530.9, 774.5), (1453.6, 879), (1403.6, 938), (1353.6, 1012.7))), dict(knots=8, stiff=.05)),
    "belly": (((3435, 2868), (3200, 2795), (2130, 2702), (1940, 2650)), .19,
              dict(cream=((596, 1077.6), (640, 1048), (992, 988), (1073.6, 968)), street1=((1353.6, 1012.7), (1267, 1017), (903.6, 1031), (823.6, 1020)), street2=((1297, 1046), (1200, 1065), (850, 1081), (798, 1074.5)), behind=((343, 411.5), (425, 411.5), (441.5, 406))), {}),
    "panel": (((1940, 2650), (2010, 2520), (2062, 2420), (2000, 2330), (1600, 2200), (1030, 2055), (650, 2120)), (.19, .20, .20, .19, .15),
              dict(cream=((1073.6, 968), (1049.6, 904), (1064, 864), (1184, 812), (1320, 760)), street1=((823, 1020), (852, 940), (835, 915), (640, 870), (400, 832), (235, 852))), dict(knots=10, stiff=.05)),
    "tail_low": (((590, 2100), (400, 2035), (200, 1967)), (.14, .11, .06), dict(street1=((235, 852), (200, 840), (105, 800), (68, 772)), behind=((596, 341), (640, 329), (680, 318), (700, 316))), {}),
    "seat": (((1060, 1462), (1600, 1551), (2100, 1660), (2500, 1815)), .14, dict(cream=((1256, 565.6), (1040, 621.6), (848, 684)), behind=((530, 243.5), (480, 251), (445, 264), (415, 286))), {}),
    "deck": (((1035, 1462), (800, 1560), (400, 1735), (233, 1803)), (.17, .13, .08, .04), dict(street1=((362, 557), (250, 605), (150, 655), (78, 694)), behind=((560, 243.5), (600, 264), (645, 287), (668, 293.5))), {}),
    "box": (((2352, 1757), (2250, 1950), (2330, 2170), (2443, 2408)), .14, dict(cream=((918.4, 664.8), (964, 732), (930, 808), (896, 890.4)), street1=((952.7, 638.2), (922.7, 743), (955, 810), (1000, 880.9))), {}),
}
# Where the light turns on the flank: soft, and in no drawing. From two photographs.
SOFT = {"haunch": ([(.05, .55, .93), (.14, .57, .72), (.18, .58, .50), (.19, .55, .34), (.20, .42, .24)], dict(street1=((75, 735), (130, 728), (250, 697), (420, 672), (620, 664), (720, 680), (780, 720), (800, 765)), cream=((1448, 664), (1360, 644), (1248, 636), (1144, 652), (1096, 696), (1068, 768), (1048, 868)), behind=((432, 345), (433, 310), (440, 287), (455, 277.5), (490, 276), (540, 279), (590, 287), (640, 296))))}

if __name__ == "__main__":
    file = HERE / "measured/lines.json"
    want, out = sys.argv[1:], json.loads(file.read_text()) if file.exists() else {}
    for name, (drawn, x, seen, more) in LINES.items():
        if want and name not in want: continue
        followed = {v: edge(v, *map(tuple, p)) for v, p in seen.items()}
        P = lift(I(*drawn), x, name=name, **more, **followed)
        out[name] = dict(at=P.round(5).tolist(), seen=[*seen])
    for name, (rough, seen) in SOFT.items():
        if want and name not in want: continue
        P, miss = photos.line({v: np.array(p, float) for v, p in seen.items()}, CAMS, rough, knots=8, mirrored=True, n=120, stiff=.15)
        print(name, "miss px", miss, P[::17].round(3).tolist())
        out[name] = dict(at=P.round(5).tolist(), seen=[*seen])
    file.write_text(json.dumps(out, separators=(",", ":")).replace("},", "},\n") + "\n")
