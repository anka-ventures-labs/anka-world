"""tools/vehicles/look.py for cropped pictures: they are padded until the lens axis is in their middle. look.py OUT VIEW ... ; `round:NAME` for one of its views all round."""
from kit import *
import cv2
from vehicles import look

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
pics = Path(os.environ.get("PICS", WORK / "img"))
views, wide = [], int(os.environ.get("WIDE", 1000))
extra = dict(rear_right=((4.2, 1.6, 6.2), (0, 0.72, 0)), front_right=((4.2, 1.5, -6.2), (0, 0.70, 0)), near=((2.6, 1.6, -3.9), (0.3, 0.7, -1.2)), near_rear=((2.4, 1.6, 4.2), (0.3, 0.75, 1.5)), wheel=((3.0, 0.7, -1.475), (0, 0.45, -1.475)))
for a in sys.argv[2:]:
    if a.startswith("round:"):
        n = a[6:]
        p, q = extra.get(n) or look.ROUND[n]
        views.append(look.view(n, Camera.rough(p, q, 1500, (1280, 720)), wide))
        continue
    c = K[a]
    k = min(1, wide / c.size[0])
    im = cv2.imread(str(pics / (a + ".png")))
    im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    m = (c.mid * k).round().astype(int)
    pad = [max(0, -2 * m[1]), max(0, 2 * m[1]), max(0, -2 * m[0]), max(0, 2 * m[0])]
    im = cv2.copyMakeBorder(im, *[int(p) for p in pad], cv2.BORDER_CONSTANT, value=(128, 128, 128))
    cv2.imwrite(str(out / (a + "_photo.png")), im)
    e = c.c.copy()
    e[6] = np.log(c.focal * k)
    v = look.view(a, Camera(e, (im.shape[1], im.shape[0])), 9999)
    v["pad"] = pad
    views.append(v)
look.draw(ASSET, out, [{k: v for k, v in q.items() if k != "pad"} for q in views])
for v in views:
    if "pad" in v:
        t, b, l, r = v["pad"]
        A_, B_ = cv2.imread(str(out / (v["id"] + "_photo.png"))), cv2.imread(str(out / (v["id"] + ".png")))
        h, w = A_.shape[:2]
        A_, B_ = [i[t : h - b, l : w - r] for i in (A_, B_)]
        cv2.imwrite(str(out / (v["id"] + "_beside.jpg")), np.hstack([A_, B_]), [1, 90])
