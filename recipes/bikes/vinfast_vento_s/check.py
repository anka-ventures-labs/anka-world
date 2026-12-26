"""How far the finished outline lies from that of VinFast's drawings, in millimetres.

    ASSET=folder PHOTOS=folder python3 check.py          writes measured/check.json and WORK/check_VIEW.jpg

An outline is where the white round the scooter ends. Distances are measured both ways, so that a missing part shows as well as one too many. Left out: the
stands, which the drawings show in use and the model folded (below 245 mm between lower body and rear wheel, and below 180 mm under the belly), the number plate, which
they do not have, the mirrors in the side views, where the manual's heading cuts them off, and in the view from the front everything below 610 mm, where that drawing ends. The one from the rider's place looks down and is not compared.
"""
import cv2
from scipy.spatial import cKDTree

from kit import *
from trace import picture
from vehicles.far import rows

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/bikes/vinfast_vento_s"))
sheet = json.loads((ASSET / "sheet.json").read_text())
read = [(part, finish, v[f].astype(float)) for part, finish, v, n, f, seen in rows(ASSET / "body.glb.bin")]
tri = {view: np.concatenate([t for part, _, t in read if part != "stand"]) for view in ("d_right", "d_left", "d_front")}
Z0 = {"d_right": .180, "d_left": .180, "d_front": .610}


def place(view, px):
    """(z or x, y) of a pixel on the plane the drawing is seen square to."""
    P = (front if view in ("d_front", "d_rider") else lambda p, *a: side(p, 0.0, view))(px, 0.0, view)
    return P[:, 0 if view in ("d_front", "d_rider") else 2], P[:, 1]


report = {}
for view in tri:
    cam, (w, h) = CAMS[view], SIZE[view]
    q = np.round(cam.project(tri[view].reshape(-1, 3))[0].reshape(-1, 3, 2) * 16).astype(np.int32)
    drawn = np.zeros((h, w), np.uint8)
    for t in q: cv2.fillConvexPoly(drawn, t, 255, cv2.LINE_8, 4)
    page = picture(view)
    ink_ = (page < 200).astype(np.uint8)
    n_ = dict(d_front=25, d_left=61, d_right=61)[view]          # small gaps in the drawn lines
    ink_ = cv2.morphologyEx(ink_, cv2.MORPH_CLOSE, np.ones((n_, n_), np.uint8))
    if view == "d_front": ink_[int(h * .945) :] = 1          # the drawing ends there
    drawn = cv2.morphologyEx(drawn, cv2.MORPH_CLOSE, np.ones((n_, n_), np.uint8))          # the same for the model, or every narrow slit would count
    room = np.pad(1 - ink_, 1, constant_values=1)
    cv2.floodFill(room, None, (0, 0), 2)
    seen = np.where(room[1:-1, 1:-1] == 2, 0, 255).astype(np.uint8)
    # Only what lies round the outside counts: through spokes one sees different things.
    outside = lambda m: (lambda r: np.where(r[1:-1, 1:-1] == 2, 0, 255).astype(np.uint8))((lambda r: (cv2.floodFill(r, None, (0, 0), 2), r)[1])(np.pad((m == 0).astype(np.uint8), 1, constant_values=1)))
    drawn, seen = outside(drawn), outside(cv2.morphologyEx(seen, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
    edge = lambda m: np.vstack([c[:, 0] for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(c) > 400]).astype(float)
    a, b = edge(drawn), edge(seen)
    mm = float(np.linalg.norm(cam.place - [0, .6, 0])) / cam.focal * 1000
    d, where = np.r_[cKDTree(b).query(a)[0], cKDTree(a).query(b)[0]] * mm, np.vstack([a, b])
    s, y = place(view, where)
    if view == "d_front": keep = y > Z0[view]
    else: keep = ((y > Z0[view]) | (np.abs(s) > .42)) & ~((s > .20) & (s < .50) & (y < .245)) & ~((s > .87) & (y > .30) & (y < .46)) & (y < 1.112)
    d, where = d[keep], where[keep]
    report[view] = dict(points=len(d), median=round(float(np.median(d)), 1), p90=round(float(np.percentile(d, 90)), 1), p95=round(float(np.percentile(d, 95)), 1), worst=round(float(d.max()), 1), within_10=round(float((d < 10).mean()), 4), within_15=round(float((d < 15).mean()), 4), worst_at=where[d.argmax()].tolist())
    print(view, report[view])
    show = picture(view, False).copy()
    for c, col in ((edge(seen), (0, 200, 0)), (edge(drawn), (0, 0, 255))): show[c[:, 1].astype(int), c[:, 0].astype(int)] = col
    big = where[d > 10]
    for p in big[:: max(1, len(big) // 60)].astype(int): cv2.circle(show, tuple(map(int, p)), 18, (255, 0, 255), 4)
    cv2.imwrite(str(WORK / f"check_{view}.jpg"), cv2.resize(show, None, fx=1500 / w, fy=1500 / w, interpolation=cv2.INTER_AREA))
P = np.concatenate([t for _, _, t in read]).reshape(-1, 3)
Q = np.concatenate([t for part, f, t in read if not (part == "bar" and f in ("mirror", "black", "rubber"))]).reshape(-1, 3)
grips = np.concatenate([t for part, f, t in read if part == "bar" and f in ("rubber", "alloy")]).reshape(-1, 3)
grips = np.vstack([grips] + [t.reshape(-1, 3)[t.reshape(-1, 3)[:, 1] < 1.05] for part, f, t in read if part == "bar" and f in ("black", "metal")])
cowl = np.concatenate([t for part, f, t in read if part == "bar" and f == "paint"]).reshape(-1, 3)
report["sizes_mm"] = {"length": round(float(np.ptp(P[:, 2]) * 1000)), "width over the grips": round(float(np.ptp(grips[:, 0]) * 1000)), "width over the mirrors": round(float(np.ptp(P[:, 0]) * 1000)), "height of the cowl": round(float(cowl[:, 1].max() * 1000)), "height of the mirrors": round(float(P[:, 1].max() * 1000)),
                      "wheelbase": round(sheet["parts"]["wheel-r"]["pivot"][2] * 1000 - sheet["parts"]["wheel-f"]["pivot"][2] * 1000)}
print(report["sizes_mm"])
(MEASURED / "check.json").write_text(json.dumps(report, indent=1) + "\n")
