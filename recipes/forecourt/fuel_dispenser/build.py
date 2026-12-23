"""The fuel dispenser from its measures: BLENDER=... python3 build.py OUT

Widths and heights were read off two photographs of the same model that solve.py had placed and flattened (measures.json). Pictures from
the front do not hold depths: those follow the "Gas pump" model by alvaro932 (CC BY 4.0), whose bezel has the same proportions. Its mesh
is not used. The scale is the weakest number: see SCALE.
u is to the right of who stands in front, w towards them; the front looks to -Z. y = 0 is the top of the island.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
from solids.field import bar, bare, cut, join, mesh, slab
from solids.lathe import revolve
from solids.tube import cable
from vehicles import pack

sys.path.insert(0, str(HERE))
from picture import FACE, drawn

# With the depths above the photographs give 2.50 m from island to crown. A dealer lists a sister model as 96 inches (2.44 m) high. They
# are unrelated and 2.5 % apart; this is the dealer's.
SCALE = 0.975
DOOR = lambda y: np.interp(y, [0.70, 0.74, 0.85, 1.13, 1.36, 1.58], [0.35, 0.385, 0.385, 0.376, 0.362, 0.348])
BEZEL = lambda y: np.interp(y, [0.70, 1.62], [0.429, 0.411])
BOOT = 0.401


def rect(u, y, x0, y0, x1, y1, r=0.004):
    """How far from a box whose corners are places on the flattened drawing."""
    (a, b), (c, d) = drawn(x0, y1), drawn(x1, y0)
    return cut(abs(u - (a + c) / 2) - (c - a) / 2, abs(y - (b + d) / 2) - (d - b) / 2, r)


def outline(u, y):
    """The bezel, whose top and bottom are bowed."""
    d = cut(abs(u) - 0.227, np.hypot(u, np.maximum(y - 1.216, 0)) - 0.403, 0.02)
    return cut(d, np.hypot(u, y - 1.856) - 1.13, 0.012)


def cavity(u, y, w):
    """Where the nozzle hangs. Its hood keeps a lip in front."""
    d = cut(cut(abs(u - BOOT) - 0.042, abs(y - 0.970) - 0.195, 0.016), DOOR(y) - 0.055 - w, 0.012)
    return cut(d, np.minimum(y - 1.125, w - DOOR(y) - 0.080), 0.004)


def boot(x, y, z):
    u, w = -x, -z
    deep = np.interp(y, [0.76, 1.05, 1.12, 1.16, 1.195], [0.030, 0.045, 0.095, 0.095, 0.060])
    d = cut(cut(abs(u - BOOT) - 0.053, abs(y - 0.9775) - 0.2175, 0.014), w - DOOR(y) - deep, 0.012)
    return cut(cut(d, DOOR(y) - 0.062 - w), -cavity(u, y, w), 0.003)


def face(x, y, z):
    u, w = -x, -z
    door, bezel = DOOR(y), BEZEL(y)
    d = cut(cut(abs(u) - 0.4625, abs(y - 1.147) - 0.433, 0.012), w - door, 0.010)
    dent = lambda d, shape, floor, r=0.004: cut(d, -np.maximum(shape, floor - w), r)
    for x0, x1 in ((132, 285), (627, 780)):
        d = dent(d, rect(u, y, x0, 845, x1, 1105, 0.02), door - 0.004)
    d = dent(d, rect(u, y, 132, 1122, 285, 1450, 0.02), door - 0.004)
    d = dent(d, cut(abs(u - BOOT) - 0.0535, abs(y - 0.9775) - 0.218, 0.014), door - 0.070, 0.002)
    edge = outline(u, y)
    d = join(d, cut(edge, w - bezel, 0.011))
    d = dent(d, edge + 0.021, bezel - 0.010, 0.005)
    # What stands on its floor, and what is let into that.
    put = lambda d, shape, top, r=0.0025: join(d, cut(cut(shape, w - top, r), bezel - 0.045 - w))
    d = put(d, rect(u, y, 316, 958, 597, 1128), bezel - 0.004)
    d = put(d, rect(u, y, 304, 1135, 608, 1270), bezel - 0.004)
    d = dent(d, rect(u, y, 372, 862, 548, 950), bezel - 0.026)
    d = dent(d, rect(u, y, 340, 977, 575, 1115), bezel - 0.012)
    pins = slab([(-0.0353, 1.005), (0.0353, 1.005), (0.0530, 1.170), (-0.0788, 1.170)], u, y, 0.006)
    d = dent(d, pins, bezel - 0.036)
    d = put(d, rect(u, y, 424, 1180, 478, 1235, 0.002), bezel - 0.018 + (y - 1.08) * 0.12)
    d = put(d, rect(u, y, 492, 1205, 566, 1262), bezel + 0.010)
    d = dent(d, rect(u, y, 508, 1217, 550, 1255), bezel - 0.010)
    d = put(d, rect(u, y, 516, 1217, 542, 1240), bezel + 0.004)
    d = put(d, rect(u, y, 528, 1150, 576, 1188), bezel + 0.003)
    d = put(d, rect(u, y, 320, 1232, 388, 1255), bezel + 0.014, 0.005)
    d = dent(d, rect(u, y, 324, 1244, 384, 1250, 0.001), bezel - 0.012, 0.001)
    for c in (358, 461, 564):
        d = put(d, rect(u, y, c - 23, 1364, c + 23, 1412, 0.008), bezel - 0.001, 0.004)
    return cut(d, 0.285 - w)


def panel(x, y, z):
    return cut(cut(abs(x) - 0.4615, abs(y - 0.4085) - 0.3035, 0.004), abs(z + 0.325) - 0.012, 0.003)


def core(x, y, z):
    d = cut(cut(abs(x) - 0.460, abs(y - 0.8375) - 0.7395, 0.004), abs(z) - 0.325, 0.004)
    foot = cut(cut(abs(x) - 0.470, abs(y - 0.052) - 0.052, 0.002), abs(z) - 0.300, 0.004)
    return join(d, foot)


COLUMN = [(0.5774, -0.168), (0.5774, 0.168), (0.548, 0.312), (0.5277, 0.316), (0.478, 0.316), (0.425, 0.166), (0.425, -0.166), (0.478, -0.316), (0.5277, -0.316), (0.548, -0.312)]


def crown(x, y, z):
    s = (x / 0.70) ** 2
    plan = 0.443 - 0.193 * s**2
    lean = np.interp(y, [2.2, 2.55], [-0.045, 0.0])
    d = cut(abs(z) - plan - lean, abs(x) - 0.70, 0.055)
    d = cut(cut(d, y - (2.54 - 0.03 * s), 0.004), 2.229 + 0.10 * s - y, 0.002)
    # Open below, where the hoses come out.
    hollow = cut(cut(abs(z) - plan + 0.022 - lean, abs(x) - 0.678, 0.05), y - 2.36, 0.004)
    return cut(d, -hollow, 0.002)


def soffit(x, y, z):
    return cut(cut(abs(x) - 0.585, abs(z) - 0.20, 0.03), abs(y - 2.31) - 0.055, 0.02)


def nozzle(s, y, t):
    """Hanging from its hose joint, its back to the front (-t) and its guard to the cabinet. After a Husky in the photographs."""
    grip = np.hypot(np.hypot(s, t * 1.12), np.maximum(y - 0.16, 0) + np.maximum(-y, 0)) - 0.0185
    back = slab([(-0.022, 0.118), (0.026, 0.120), (0.060, 0.165), (0.064, 0.262), (0.032, 0.312), (-0.012, 0.296), (-0.032, 0.225)], t, y, 0.013)
    return join(grip, cut(back, abs(s) - 0.0345 + 0.05 * np.maximum(y - 0.25, 0), 0.015), 0.014)


def turned(profile):
    """[(radius, height), ...] from top to bottom, turned round the upright."""
    ends = [(0, profile[-1][1]), *profile[::-1], (0, profile[0][1])]
    return [(p, np.asarray(n), np.asarray(i).reshape(-1, 3)) for p, n, _, i in revolve(ends, 16)]


HANG = (0.4376, 0.709, 0.452)  # u, y, w of the joint between nozzle and hose.


def hung(bodies):
    """From the nozzle's own frame to its place, leaning a little to the middle."""
    a = np.arctan2(0.4376 - 0.403, 0.40)
    turn = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]])
    M = np.diag([-1.0, 1, 1]) @ turn @ np.diag([-1.0, 1, 1])
    return [(v @ M.T + [-HANG[0], HANG[1], -HANG[2]], n @ M.T, f) for v, n, f in bodies]


def lead():
    """Nozzle and hose of the front."""
    own = lambda s, y, t: nozzle(s, y, t)
    up = np.array([0, 0.94, 0.34])
    start = np.array([0, 0.292, 0.040])
    ribs = [0.026, 0.033, 0.027, 0.034, 0.028, 0.035, 0.029, 0.036, 0.034]
    rings = [start + up * 0.0085 * i for i in range(len(ribs))]
    spout = [start, start + up * 0.09, start + up * 0.13 + [0, -0.004, 0.004], start + up * 0.165 + [0, -0.014, 0.012]]
    guard = [(0, 0.160, 0.050), (0, 0.120, 0.064), (0, 0.075, 0.068), (0, 0.035, 0.060), (0, 0.012, 0.038), (0, 0.006, 0.010)]
    lever = [(0, 0.165, 0.040), (0, 0.130, 0.046), (0, 0.085, 0.046), (0, 0.050, 0.050), (0, 0.036, 0.056)]
    joint = turned([(0.0195, 0.006), (0.0195, -0.012), (0.0165, -0.014), (0.0165, -0.034), (0.0195, -0.036), (0.0195, -0.060)])
    path = [(0.4376, 0.655, 0.452), (0.434, 0.50, 0.455), (0.436, 0.32, 0.452), (0.452, 0.19, 0.446), (0.490, 0.128, 0.438), (0.530, 0.150, 0.428), (0.553, 0.25, 0.418), (0.557, 0.50, 0.405),
        (0.549, 0.90, 0.388), (0.533, 1.40, 0.372), (0.513, 1.80, 0.358), (0.495, 2.10, 0.346), (0.484, 2.34, 0.338)]  # fmt: skip
    path = [(-u, y, -w) for u, y, w in path]
    # Where it comes apart when somebody drives off with it.
    cut_off = turned([(0.0205, 0.115), (0.0205, 0.095), (0.0245, 0.092), (0.0245, 0.010), (0.0225, 0.007), (0.0225, -0.007), (0.0245, -0.010), (0.0245, -0.092), (0.0205, -0.095), (0.0205, -0.115)])
    cut_off = [(v + [-0.5075, 1.885, -0.3545], n, f) for v, n, f in cut_off]
    return {
        "black": hung([mesh(own, (-0.045, -0.025, -0.045), (0.045, 0.325, 0.080), 0.0028)] + cable(guard, 0.0072, 10)),
        "rubber": hung(cable(rings, ribs, 16, 0.004)) + cable(path, 0.0185, 12, 0.03),
        "chrome": hung(cable(spout, 0.0105, 12) + cable(lever, 0.0045, 8) + joint) + cut_off,
    }


def printed(body, left, bottom, across, high):
    """Places on a picture that is looked at from the front."""
    v, n, f = body
    return v, n, f, np.c_[(-v[:, 0] - left) / across, 1 - (v[:, 1] - bottom) / high]


def round_(body):
    """The same on the back."""
    return (body[0] * [-1, 1, -1], body[1] * [-1, 1, -1], *body[2:])


def build(out):
    black = bare(mesh(face, (-0.48, 0.69, -0.45), (0.48, 1.64, -0.27), 0.0045, fine=[(2, -0.42, 0.03, 0.0022)]), lambda x, y, z: (z > -0.30) & (y < 1.56))
    hood = mesh(boot, (-0.47, 0.745, -0.50), (-0.335, 1.21, -0.30), 0.0035)
    board = bare(mesh(panel, (-0.48, 0.09, -0.35), (0.48, 0.73, -0.30), 0.006, fine=[(2, -0.337, 0.008, 0.0015)]), lambda x, y, z: z > -0.326)
    band = mesh(crown, (-0.72, 2.20, -0.46), (0.72, 2.56, 0.46), (0.008, 0.004, 0.005), fine=[(1, 2.525, 0.025, 0.003)])
    one = [printed(black, *FACE, FACE[2]), printed(board, -0.4625, 0.105, 0.925, 0.607)]
    ahead = band[0][:, 2] < 0
    picture = printed(band, -0.70, 2.20, 1.40, 0.35)
    picture[3][~ahead, 0] = 1 - picture[3][~ahead, 0]
    rows = [0, 0.04, 0.12, 0.3, 0.6, 0.9, 1.2, 1.5, 1.62, 1.8, 2.0, 2.15, 2.25, 2.31]
    one_side = bar(COLUMN, 0.005, rows)
    steel = [one_side, round_(one_side)]
    groups = {
        ("case", "face"): [one[0], round_(one[0])],
        ("case", "panel"): [one[1], round_(one[1])],
        ("case", "crown"): [picture],
        ("case", "steel"): [*steel, mesh(soffit, (-0.60, 2.24, -0.21), (0.60, 2.38, 0.21), 0.01)],
        ("case", "black"): [hood, round_(hood), bare(mesh(core, (-0.48, -0.01, -0.34), (0.48, 1.60, 0.34), 0.012, fine=[(1, 0.104, 0.01, 0.003), (1, 1.577, 0.01, 0.003)]), lambda x, y, z: (abs(z) > 0.31) & (y > 0.12) & (y < 1.55))],
    }
    for finish, bodies in lead().items():
        groups["lead-front", finish] = bodies
        groups["lead-back", finish] = [round_(b) for b in bodies]
    groups = {k: [(b[0] * SCALE, *b[1:]) for b in L] for k, L in groups.items()}
    for k, L in groups.items():
        print(k, sum(len(q[2]) for q in L), flush=True)
    close = dict(face=0.006, crown=0.01, panel=0.006, steel=0.01, black=0.006, chrome=0.006, rubber=0.006)
    return pack.write(groups, out, error=dict(face=0.0006, crown=0.0005, panel=0.0005, steel=0.0004, black=0.0006, chrome=0.0004, rubber=0.0006), turn=close, tone=close, mapped=("face", "panel", "crown"), covered=0.05,
        seams=dict(face=0.005, crown=0.006, panel=0.006, steel=0.006, black=0.005), shade=dict(reach=0.6, ground=[-1.2, -1.2, 1.2, 1.2], samples=128), kept="kept" in sys.argv, tmp="/tmp/fuel_dispenser")  # fmt: skip


if __name__ == "__main__":
    print(build(sys.argv[1]))
