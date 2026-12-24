"""Seams and edges in space, from their traces in two or more photographs. Writes measured/lines.json. All lie on the car's right, +x."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent.parent.parent / "tools")]
from traces import T
from vehicles.photos import Camera, line

CAMS = {k: Camera(r["c"], r["size"]) for k, r in json.loads((HERE / "measured/cameras.json").read_text()).items()}


def of(**k):
    """Traces by view: name, or (name, first, last) for part of one, or a list joined end to end."""
    out = {}
    for v, w in k.items():
        w = w if isinstance(w, list) else [w]
        out[v.split("_")[0] if v not in T else v] = np.vstack([T[v][q] if isinstance(q, str) else T[v][q[0]][q[1]:q[2]] for q in w])
    return out


# name: traces, rough places along it, knots, stiffness
SPEC = {
    "hood": (of(side="hoodL", fr="hoodR", fl="hoodL"), [(.655, .87, -1.73), (.70, .93, -1.5), (.74, 1.0, -1.2), (.65, 1.06, -.98)], 10, .3),
    "drlup": (of(front="drlupR", fr=("drlupR", 0, 9)), [(.655, .87, -1.73), (.4, .84, -1.88), (.12, .78, -2.0), (0, .77, -2.02)], 13, 1.0),
    "drllo": (of(front="drlloR", fr=("drlloR", 0, 14)), [(.655, .87, -1.73), (.4, .78, -1.92), (.2, .70, -2.0), (.1, .62, -2.03), (0, .61, -2.03)], 13, 1.0),
    "bladeup": (of(front="bladeupR", fr="bladeupR"), [(.65, .86, -1.75), (.4, .82, -1.9), (.15, .78, -2.0), (.07, .64, -2.04)], 12, 1.0),
    "bladelo": (of(front="bladeloR", fr="bladeloR"), [(.65, .86, -1.75), (.4, .79, -1.9), (.18, .74, -2.0), (.07, .64, -2.04)], 12, 1.0),
    "lampcut": (of(front="lampcutR", fr=("lampcutR", 2, 9), fl="lampcutL"), [(.62, .77, -1.8), (.5, .7, -1.9), (.42, .5, -1.97)], 8, .5),
    "bseam": (of(side="bseamL", fr="bseamR", fl="bseamL"), [(.675, .88, -1.66), (.77, .80, -1.6), (.816, .68, -1.53)], 7, .3),
    "archF": (of(side="archFL", fr="archFR", fl="archFL"), [(.80, .53, -1.68), (.82, .68, -1.53), (.84, .77, -1.26), (.85, .65, -.95), (.84, .5, -.86)], 12, .3),
    "doorA": (of(side=[("doorAL", 1, 9), ("doorA2L", 2, 5)], fr=[("doorAR", 1, 8), ("doorA2R", 4, 7)], rl=("doorAL", 1, 6)), [(.80, 1.02, -.85), (.82, .95, -.87), (.835, .6, -.84), (.82, .336, -.80)], 9, .2),
    "doorB": (of(side=("doorBL", 1, 5), rr=("doorBR", 2, 8), fr=("doorBR", 0, 9), rl=("doorBL", 1, 7), fl=("doorBL", 1, 8)), [(.768, 1.05, .18), (.83, .9, .19), (.84, .7, .18), (.82, .42, .17)], 9, .3),
    "doorC": (of(side="doorCL", rr="doorC2R", rl="doorCL", fl="doorCL"), [(.621, 1.352, 1.135), (.72, 1.2, 1.25), (.79, 1.03, 1.28), (.86, .764, 1.113)], 9, .3),
    "qseam": (of(side="qseamL", rr="qseamR", rl="qseamL"), [(.758, 1.034, 1.51), (.82, .9, 1.42), (.859, .778, 1.361)], 7, .3),
    "archR": (of(side=["archR2L", ("archRL", 4, 12)], rr=("archRR", 0, 9), rl=("archRL", 0, 10)), [(.823, .363, .831), (.85, .55, .9), (.86, .72, 1.05), (.86, .79, 1.3), (.84, .72, 1.55), (.80, .65, 1.65)], 13, .3),
    "belt": (of(side=["beltL", ("belt2L", 1, 7)], fr=("beltR", 0, 5), rr=("beltR", 0, 11), rl=("belt2L", 4, 12), fl=("beltL", 0, 6)), [(.77, 1.05, -.8), (.77, 1.05, .2), (.76, 1.08, .8), (.70, 1.2, 1.0), (.65, 1.31, 1.12)], 13, .4),
    "beltR": (of(side=("belt2L", 9, 17), rr="beltbR", rl="beltbL"), [(.66, 1.31, 1.1), (.63, 1.32, 1.25), (.62, 1.27, 1.4), (.612, 1.226, 1.487)], 9, .4),
    "roofedge": (of(side=[("rooflo2L", 0, 9)], rr=["rooflo2R", ("roofloR", 0, 9)][1], rl="rooflo2L", fl=("roofloL", 2, 9)), [(.58, 1.455, .0), (.585, 1.455, .5), (.60, 1.42, .95), (.621, 1.352, 1.135)], 11, .4),
    "roofedgeR": (of(side=("rooflo2L", 7, 11), rr=("rooflo2R", 0, 3)), [(.62, 1.352, 1.135), (.62, 1.35, 1.22), (.609, 1.352, 1.30)], 5, .3),
    "spoil": (of(side="spoilL", rr="spoilR", rl="spoilL"), [(.5, 1.5, 1.12), (.57, 1.43, 1.2), (.609, 1.352, 1.302)], 7, .3),
    "gate": (of(rear="gateR", rr="gateR", rl="gateL"), [(.60, 1.22, 1.49), (.63, 1.09, 1.73), (.625, .95, 1.80), (.60, .8, 1.86), (.599, .71, 1.839)], 12, .5),
    "rslo": (of(rear=("rsloL", 0, 7), rr=("rsloR", 0, 9), rl="rsloL"), [(.612, 1.226, 1.487), (.4, 1.19, 1.6), (0, 1.18, 1.65), (-.612, 1.226, 1.487)], 11, .4),
    "tailup": (of(rear="tailupR", rr=("tailupR", 0, 9), rl="tailupL"), [(0, 1.09, 1.86), (.4, 1.09, 1.82), (.63, 1.085, 1.73), (.757, 1.035, 1.51)], 11, .5),
    "taillo": (of(rear="tailloR", rr="tailloR", rl=("tailloL", 0, 9)), [(0, .96, 1.86), (.08, .96, 1.86), (.2, 1.04, 1.85), (.63, 1.04, 1.76), (.757, 1.035, 1.51)], 13, 1.0),
    "tredup": (of(rear="tredupR", rr="tredupR"), [(.06, .98, 1.86), (.14, 1.07, 1.85), (.4, 1.07, 1.83), (.62, 1.07, 1.75), (.73, 1.04, 1.58)], 13, 1.0),
    "tredlo": (of(rear="tredloR", rr="tredloR"), [(.06, .98, 1.86), (.15, 1.05, 1.85), (.4, 1.05, 1.83), (.62, 1.05, 1.76), (.73, 1.03, 1.58)], 13, 1.0),
    "pbot": (of(rear="pbotR", rr=("pbotR", 0, 8)), [(0, .71, 1.90), (.3, .71, 1.89), (.599, .71, 1.84), (.75, .70, 1.72)], 8, .3),
    "clad": (of(side="cladL", rr="cladR", fr=("cladR", 1, 8), fl=("cladL", 0, 4), rl=("cladL", 0, 3)), [(.822, .336, -.78), (.82, .42, -.6), (.82, .42, .17)], 7, .3),
    "wsup": (of(front=["wsupR", ("wsupL", 1, 3)], fr="wsup", fl="wsupL"), [(.535, 1.425, -.41), (.3, 1.44, -.45), (0, 1.445, -.46), (-.53, 1.428, -.41)], 9, .4),
    "pillin": (of(front="pillinR", fr="pillinR2", fl="pillinL2"), [(.535, 1.425, -.41), (.6, 1.25, -.72), (.66, 1.09, -.95)], 7, .3),
    "pillout": (of(front="pilloutR", fr="pilloutR2", fl="pilloutL2"), [(.54, 1.45, -.36), (.65, 1.25, -.65), (.74, 1.1, -.85)], 7, .3),
    "frameA": (of(side=["frameAL", ("frameA2L", 1, 6)], fl=("frameAL", 0, 5), rl="frameAL"), [(.77, 1.075, -.82), (.68, 1.25, -.55), (.58, 1.44, -.2)], 8, .3),
    "scut": (of(front="scuttleF", fr=["scutR", ("hoodback", 1, 6)], fl=[("scutL", 0, 2)]), [(.765, 1.07, -.87), (.66, 1.07, -1.0), (.3, 1.06, -1.06), (0, 1.05, -1.08), (-.765, 1.07, -.87)], 9, .5),
    "paneF": (of(side="glassFL", rr="glassFR", rl="glassFL"), [(.6, 1.42, .05)], 9, .4),
    "spoup": (of(rear=("spoup", 6, 13), rr=("spoup", 0, 5), rl=("spoup", 4, 8)), [(0, 1.5, 1.6), (.3, 1.49, 1.57), (.5, 1.43, 1.5), (.58, 1.37, 1.42)], 9, .5),
    "spomid": (of(rear="spomid", rr=("spomid", 3, 8), rl=("spolo", 0, 4)), [(.609, 1.352, 1.30), (.55, 1.40, 1.45), (.45, 1.44, 1.52), (.2, 1.46, 1.58), (0, 1.47, 1.6)], 9, .5),
    "spolo": (of(rear=("spolo", 4, 9), rr=("spolo", 5, 9), rl=("spobot", 0, 6)), [(0, 1.37, 1.45), (.3, 1.365, 1.40), (.609, 1.352, 1.3)], 8, .5),
    "lampR": (of(front=("lampR", 0, 12), fr=["lampR"][0:1], fl="lampL"), [(.70, .74, -1.74)], 9, .4),
    "sill": (of(side=["sillF"], fr="sillR", rr=("cladR", 0, 0), rl="sillL", fl="sillL"), [(.82, .336, -.8), (.826, .352, .17), (.823, .364, .83)], 5, .1),
    "silllow": (of(side="silllowL", fr="silllowR", rl="silllowL"), [(.80, .24, -.85), (.80, .25, .1), (.80, .26, .6)], 5, .1),
    "scoop": (of(side="shoulderL", fr=("shoulderR", 1, 6), fl=("handFL", 0, 0)) if 0 else of(side="shoulderL", fr=("shoulderR", 1, 6), rl=("shoulderL", 0, 3)), [(.80, .97, -.8), (.81, .97, 0), (.80, .97, .18)], 6, .3),
}
if __name__ == "__main__":
    out = {}
    only = sys.argv[1:]
    p = HERE / "measured/lines.json"
    if only and p.exists():
        out = json.loads(p.read_text())
    for k, (t, rough, n, stiff) in SPEC.items():
        if only and k not in only:
            continue
        t = {v: q for v, q in t.items() if len(q) > 1}
        if len(rough) < 2:
            continue  # closed outlines are laid onto a sheet instead
        q, miss = line(t, CAMS, rough, knots=n, mirrored=True, stiff=stiff)
        out[k] = np.round(q[::4] if len(q) > 60 else q, 4).tolist()
        print(k, miss, np.round(q[0], 3), np.round(q[80], 3), np.round(q[-1], 3), flush=True)
        p.write_text(json.dumps(out))
