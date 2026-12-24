"""How far the finished car's outline stays from the outline of VinFast's own drawings and front view, in millimetres at the car, edge by edge.
The drawings carry roof rails, a side step and mirrors that count where they are the outermost thing."""
import sys, os, pickle
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *
import cv2

H = pickle.load(open(WORK / "body.pkl", "rb"))
pics = Path(os.environ.get("PICS", WORK / "img"))
UP = 4


def ends(m, axis):
    """First and last filled place along an axis for every row or column, NaN where there is none."""
    m = m if axis else m.T
    has = m.any(1)
    a = np.where(has, m.argmax(1), np.nan)
    return a, np.where(has, m.shape[1] - m[:, ::-1].argmax(1), np.nan)


for v, sides in (("cs", {"front end": (1, 0, 60, 430), "rear end": (1, 1, 60, 430), "roof and bonnet": (0, 0, 30, 1300)}), ("ct", {"right side": (0, 0, 180, 1850), "nose": (1, 0, 160, 500), "tail": (1, 1, 160, 500)}), ("of", {"car's right side": (1, 0, 215, 430), "car's left side": (1, 1, 215, 430)})):
    im = cv2.imread(str(pics / (v + ".png")))
    d = cv2.morphologyEx((im.min(2) < 244).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, l, s, _ = cv2.connectedComponentsWithStats(d)
    d = l == 1 + s[1:, 4].argmax()
    c = K[v]
    m = np.zeros((im.shape[0] * UP, im.shape[1] * UP), np.uint8)
    for (part, fin), M in H.items():
        for a, _, f in M:
            q = (c.project(a)[0] * UP * 16).astype(np.int32)
            for t in q[f]:
                cv2.fillConvexPoly(m, t, 1, cv2.LINE_8, 4)
    cv2.imwrite(str(WORK / f"outline_{v}.png"), np.where(np.abs(cv2.Laplacian(m, cv2.CV_16S))[::UP, ::UP, None] > 0, (0, 0, 255), im).astype(np.uint8))
    mm = np.linalg.norm(c.place - [0, 0.8, 0]) / c.focal * 1000
    for name, (axis, last, lo, hi) in sides.items():
        a = ends(d, axis)[last][lo:hi]
        b = ends(m.astype(bool), axis)[last][lo * UP : hi * UP : UP] / UP
        e = (b - a) * mm * (1 if last else -1)
        e = e[np.isfinite(e)]
        print(f"{v} {name}: median {np.median(e):+.0f} mm (+ stands out too far), half within {np.percentile(np.abs(e), 50):.0f}, nine tenths within {np.percentile(np.abs(e), 90):.0f}", flush=True)
