"""The scooter's edges in space: height and place along it from VinFast's side drawing, distance from the middle from photographs.

    PHOTOS=folder python3 lines.py [NAME ...]        writes measured/lines.json

Each line is named by a few places that it passes in the drawing and in each picture; what lies between is followed along the ink or along the edge.
"""
from trace import *

I = lambda *p: ink("d_right", *p)
# name: (drawing, first guess of x or of several along it, {view: places}, more for lift)
LINES = {
    # Where the painted flank ends: at the seat, in front, below at the plastic of the footboard, above the black band.
    "flank_top": (((1390, 1170), (1515, 1222), (2315, 1520), (2535, 1605)), (.14, .16, .17), dict(n006=((505, 580), (640, 628), (760, 675), (903, 738))), {}),
    "flank_front": (((2535, 1605), (2552, 1700), (2530, 1790), (2205, 1965)), (.17, .19, .21), dict(n006=((903, 742), (903, 770), (885, 797), (777, 858))), dict(knots=6)),
    "flank_foot": (((2205, 1965), (1908, 1857)), .20, dict(n006=((777, 858), (690, 833))), dict(knots=5)),
    "flank_low": (((770, 1240), (1160, 1415), (1590, 1620), (1690, 1710), (1745, 1865)), (.15, .17, .19, .20), dict(n006=((300, 577), (400, 622), (500, 667), (600, 722), (650, 770), (675, 830))), {}),
    "crease": (((660, 1165), (1060, 1312), (1700, 1610), (1820, 1685), (1905, 1845)), (.13, .17, .20), dict(n006=((290, 548), (400, 594), (560, 662), (650, 700))), {}),
    # The long cover from the footboard to the rear axle.
    "spear_top": (((3230, 2640), (2470, 2305), (1800, 2085), (1590, 2036), (1450, 2050), (1200, 2130), (720, 2320)), (.17, .22, .23, .16), dict(n006=((1092, 1073), (950, 1018), (800, 965), (650, 896), (600, 880), (530, 873), (460, 885), (290, 947))), dict(knots=9)),
    # The painted edge of the shield against the black inside.
    "rim": (((3592, 800), (3838, 1345), (3640, 1800), (3420, 2290), (3350, 2390)), (.155, .24, .235, .21), dict(n006=((1282, 470), (1362, 675), (1312, 800), (1232, 955), (1200, 990))), dict(knots=9, stiff=.05)),
}

if __name__ == "__main__":
    file = HERE / "measured/lines.json"
    want, out = sys.argv[1:], json.loads(file.read_text()) if file.exists() else {}
    for name, (drawn, x, seen, more) in LINES.items():
        if want and name not in want: continue
        followed = {v: edge(v, *map(tuple, p)) for v, p in seen.items()}
        P = lift(I(*drawn), x, name=name, **more, **followed)
        out[name] = dict(at=P.round(5).tolist(), seen=[*seen])
    file.write_text(json.dumps(out, separators=(",", ":")).replace("},", "},\n") + "\n")
