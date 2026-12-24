"""How far the finished outline lies from the outline of the studio pictures, in millimetres.

    ASSET=folder PHOTOS=folder python3 check.py          writes measured/check.json and WORK/check_VIEW.jpg

The pictures come with their cut-out, NAME_mask.png, which is sharp to a pixel (0.6 mm). It holds the shadow too, so nothing below the axles'
height at the tyres' sides counts. Distances are measured both ways, so that a missing part shows as well as one too many.
"""
import cv2
from scipy.spatial import cKDTree

from kit import *
from marks import SIZE
from vehicles.far import rows

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/bikes/vinfast_evo200"))
tri = np.concatenate([v[f] for part, finish, v, n, f, seen in rows(ASSET / "body.glb.bin")]).astype(float)
report = {}
for view in ("right", "left", "quarter"):
    cam, (w, h) = CAMS[view], SIZE[view]
    q = np.round(cam.project(tri.reshape(-1, 3))[0].reshape(-1, 3, 2) * 16).astype(np.int32)
    drawn = np.zeros((h, w), np.uint8)
    for t in q: cv2.fillConvexPoly(drawn, t, 255, cv2.LINE_8, 4)
    seen = (cv2.imread(str(PHOTOS / (view + "_mask.png")), 0) > 127).astype(np.uint8) * 255
    drawn, seen = (cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) for m in (drawn, seen))
    low = {"right": 2120, "left": 2010, "quarter": 1290}[view]
    edge = lambda m: np.vstack([c[:, 0] for c in cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0] if len(c) > 80]).astype(float)
    a, b = edge(drawn), edge(seen)
    # Of holes only those that both have: a spoke wheel turns.
    mm = float(np.linalg.norm(cam.place)) / cam.focal * 1000
    d = np.r_[cKDTree(b).query(a)[0], cKDTree(a).query(b)[0]] * mm
    where = np.vstack([a, b])
    outer = where[:, 1] < low
    for hub in ("nutR", "nutL", "capR", "capL"):
        c = cam.project(MARK[hub][None])[0][0]
        outer &= np.hypot(*(where - c).T) * mm > 172
    d, where = d[outer], where[outer]
    big = where[d > 12]
    report[view] = dict(points=len(d), median=round(float(np.median(d)), 1), p90=round(float(np.percentile(d, 90)), 1), p95=round(float(np.percentile(d, 95)), 1), worst=round(float(d.max()), 1), within_15=round(float((d < 15).mean()), 4), worst_at=where[d.argmax()].tolist())
    print(view, report[view])
    photo = cv2.imread(str(PHOTOS / (view + ".png")))
    for c, col in ((edge(seen), (0, 200, 0)), (edge(drawn), (0, 0, 255))): photo[c[:, 1].astype(int), c[:, 0].astype(int)] = col
    for p in big[:: max(1, len(big) // 60)].astype(int): cv2.circle(photo, tuple(map(int, p)), 14, (255, 0, 255), 3)
    cv2.imwrite(str(WORK / f"check_{view}.jpg"), cv2.resize(photo, None, fx=1500 / w, fy=1500 / w, interpolation=cv2.INTER_AREA))
(MEASURED / "check.json").write_text(json.dumps(report, indent=1) + "\n")
