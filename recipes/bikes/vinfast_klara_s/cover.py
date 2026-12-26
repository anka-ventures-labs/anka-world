"""The camera of the picture on the manual's cover, a studio view from the left, from the lines that are known in space already.

    PHOTOS=folder python3 cover.py          adds "cover" and the two street views from the sides to measured/cameras.json
"""
from trace import *

LINES = {k: np.array(v["at"]) for k, v in json.loads((HERE / "measured/lines.json").read_text()).items()}
SEEN = {
    "cover": (((-6.0, .9, 0.05), (0, .6, .05), 8100, (2592, 1920)), dict(
        lid=((2349, 1055), (2320, 975), (2290, 945), (2100, 930), (1700, 925), (1612, 1005), (1610, 1040), (1700, 1215), (1850, 1260), (2330, 1095), (2349, 1055)), rim=((784, 620), (685, 960), (740, 1250), (858, 1435)),
        mat=((858, 1435), (940, 1455), (1480, 1355), (1498, 1330)), f_front=((1498, 1330), (1420, 1100), (1377, 970)), trim_top=((1720, 1427), (1310, 1480)), f_top=((1385, 965), (1560, 860), (1750, 836), (1900, 840)), lamp_edge=((2060, 860), (2200, 880), (2340, 915)))),
}


def solve(rough, traces):
    """A camera such that known lines fall on their traces. All of these show the left side."""
    at, to, f, size = rough
    c0 = Camera.rough(at, to, f, size)
    trees = {n: cKDTree(even(t, 700, False)) for n, t in traces.items()}
    P = {n: even(LINES[n], 120, False) * [-1, 1, 1] for n in traces}

    def residual(p):
        c = Camera(np.r_[p, 0, 0], size)
        r = [trees[n].query(c.project(P[n][3:-3])[0])[0] / (size[0] / 1500) for n in traces]
        r = np.concatenate(r)
        return np.r_[np.sqrt(np.log1p(r**2 / 9) * 9), (p[6] - c0.c[6]) / .5]

    p = c0.c[:7]
    for _ in range(4): p = least_squares(residual, p, x_scale="jac", max_nfev=120).x
    c = Camera(np.r_[p, 0, 0], size)
    for n in traces:
        d = trees[n].query(c.project(P[n])[0])[0] / c.focal * np.linalg.norm(c.place) * 1000
        print("   ", n, "miss mm", round(float(np.median(d)), 1), "to", round(float(np.percentile(d, 95)), 1))
    return c


if __name__ == "__main__":
    file = HERE / "measured/cameras.json"
    cams = json.loads(file.read_text())
    for v, (rough, seen) in SEEN.items():
        c = solve(rough, {n: edge(v, *p) for n, p in seen.items()})
        print(v, "at", c.place.round(2), "focal", round(c.focal))
        cams[v] = dict(c.save(), page=rough[3])
    file.write_text(json.dumps(cams, indent=1))
