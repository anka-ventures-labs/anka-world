"""How far the finished outline lies from that in Honda's pictures, in millimetres.

    ASSET=folder PHOTOS=folder python3 check.py          writes measured/check.json and WORK/check_VIEW.jpg

The pictures come with a mask that is clear round the bike and half clear in its shadow. Seen through the solved cameras, distances are measured both ways, so that a missing part shows as well
as one too many, and turned to millimetres at the bike's middle. Only the outside counts. Left out: the lowest 6 cm, where the shadow begins, both stands, the number plate, whose shape there is a dealer's, and in
`side` the mirrors and the front brake's cables: that bike is of 2023, has its mirrors turned otherwise, and its bar stands a little to the left.
"""
import cv2
from scipy.spatial import cKDTree

from kit import *
from trace import picture
from vehicles.far import rows

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/bikes/honda_wave_alpha"))
sheet = json.loads((ASSET / "sheet.json").read_text())
read = [(part, finish, v[f].astype(float)) for part, finish, v, n, f, seen in rows(ASSET / "body.glb.bin")]
every = np.concatenate([t for part, _, t in read if part != "stand"])
report = {}
for view in ("side", "t0", "t1", "t2", "t3", "t4", "t5"):
    cam, (w, h) = CAMS[view], SIZE[view]
    k = max(1, round(1800 / w))          # small pictures enlarged, so that a pixel is no measure
    q = np.round((cam.project(every.reshape(-1, 3))[0].reshape(-1, 3, 2) + .5) * k * 16).astype(np.int32)
    drawn = np.zeros((h * k, w * k), np.uint8)
    for t in q: cv2.fillConvexPoly(drawn, t, 255, cv2.LINE_8, 4)
    mask = cv2.resize(cv2.imread(str(PHOTOS / f"{view}_alpha.png"), 0), (w * k, h * k), interpolation=cv2.INTER_CUBIC)
    seen = np.where(mask > 128, 255, 0).astype(np.uint8)
    # The shadow joins the wheels on the ground and would close the space under the engine: a strip there is cleared in both.
    g_ = cam.project(np.stack(np.meshgrid(np.linspace(-.45, .45, 40), [0.0], np.linspace(-.36, .36, 60)), -1).reshape(-1, 3))[0]
    strip = cv2.convexHull(np.round((g_ + .5) * k).astype(np.int32))
    if view not in ("t0", "t4"): cv2.fillConvexPoly(seen, strip, 0), cv2.fillConvexPoly(drawn, strip, 0)
    mm = float(np.linalg.norm(cam.place - [0, .6, 0])) / cam.focal * 1000 / k
    n_ = int(round(14 / mm)) | 1          # slits narrower than 14 mm are closed in both
    outside = lambda m: (lambda r: np.where(r[1:-1, 1:-1] == 2, 0, 255).astype(np.uint8))((lambda r: (cv2.floodFill(r, None, (0, 0), 2), r)[1])(np.pad((cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((n_, n_), np.uint8)) == 0).astype(np.uint8), 1, constant_values=1)))
    edge = lambda m: np.vstack([c[:, 0] for c in cv2.findContours(outside(m), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(c) > 300]).astype(float)
    a, b = edge(drawn), edge(seen)
    d, where = np.r_[cKDTree(b).query(a)[0], cKDTree(a).query(b)[0]] * mm, np.vstack([a, b])
    px = where / k - .5
    if view in ("t0", "t4"): P = front(px, 0.0, view); s, y = P[:, 0], P[:, 1]
    elif view in ("side", "t2"): P = side(px, 0.0, view); s, y = P[:, 2], P[:, 1]
    else:          # from a corner: where the sight line crosses the plane through the middle that the camera looks at squarely
        n = nrm_ = cam.place * [1, 0, 1]
        dirs = cam.sight(px)
        P = cam.place + dirs * (-(cam.place @ n) / (dirs @ n))[:, None]
        s, y = P[:, 2], P[:, 1]
    keep = y > .060
    if view in ("side", "t2"): keep &= ~((s > .10) & (s < .50) & (y < .235)) & ~((s > .78) & (y > .44) & (y < .70))
    if view == "side": keep &= y < 1.10
    if view in ("t3", "t5"): keep &= ~((s > .55) & (y > .38) & (y < .73)) & ~((s > -.10) & (s < .60) & (y < .26))
    if view == "t1": keep &= ~((s > .70) & (y > .40) & (y < .70)) & ~((s > -.10) & (s < .60) & (y < .26))
    if view == "t4": keep &= ~((np.abs(s) < .30) & (y < .22))
    d, where = d[keep], where[keep]
    report[view] = dict(points=len(d), median=round(float(np.median(d)), 1), p90=round(float(np.percentile(d, 90)), 1), p95=round(float(np.percentile(d, 95)), 1), worst=round(float(d.max()), 1), within_10=round(float((d < 10).mean()), 4), within_15=round(float((d < 15).mean()), 4), worst_at=(where[d.argmax()] / k).round().tolist())
    print(view, report[view])
    show = cv2.resize(picture(view, False), (w * k, h * k), interpolation=cv2.INTER_CUBIC)
    for c, col in ((b, (0, 200, 0)), (a, (0, 0, 255))): show[c[:, 1].astype(int), c[:, 0].astype(int)] = col
    big = where[d > 12]
    for p in big[:: max(1, len(big) // 60)].astype(int): cv2.circle(show, tuple(map(int, p)), max(4, w * k // 240), (255, 0, 255), 2)
    cv2.imwrite(str(WORK / f"check_{view}.jpg"), cv2.resize(show, None, fx=1600 / (w * k), fy=1600 / (w * k), interpolation=cv2.INTER_AREA))
P = np.concatenate([t for _, _, t in read]).reshape(-1, 3)
grips = np.concatenate([t for part, f, t in read if part == "bar" and f in ("rubber", "alloy")]).reshape(-1, 3)
cowl = np.concatenate([t for part, f, t in read if part == "bar" and f == "paint"]).reshape(-1, 3)
report["sizes_mm"] = {"length": round(float(np.ptp(P[:, 2]) * 1000)), "width over the grips": round(float(np.ptp(grips[:, 0]) * 1000)), "width over the mirrors": round(float(np.ptp(P[:, 0]) * 1000)), "height of the cowl": round(float(cowl[:, 1].max() * 1000)), "height of the mirrors": round(float(P[:, 1].max() * 1000)),
                      "wheelbase": round(sheet["parts"]["wheel-r"]["pivot"][2] * 1000 - sheet["parts"]["wheel-f"]["pivot"][2] * 1000)}
print(report["sizes_mm"])
(MEASURED / "check.json").write_text(json.dumps(report, indent=1) + "\n")
