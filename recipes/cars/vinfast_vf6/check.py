"""How far the finished car's outline lies from the outline in the photographs, in millimetres: clicks on the edge between car and background,
measured against the drawn car's edge. check.py WORK/body.pkl. + the drawn car is larger."""
from kit import *
import pickle
import cv2

OUTLINES = {
    ("right", (2150, 900, 2800), "bonnet and nose"): [(200, 250), (500, 300), (700, 345), (850, 385), (1000, 430), (1100, 470), (1250, 555), (1330, 610), (1390, 660), (1430, 740), (1440, 800), (1440, 960), (1505, 1450), (1485, 1490), (1300, 1545)],
    ("right", (200, 930, 700), "tail"): [(355, 0), (300, 35), (235, 100), (225, 130), (232, 170), (275, 220), (290, 255), (280, 272), (200, 350), (135, 410), (125, 470), (150, 530), (200, 630), (165, 860), (148, 920), (155, 980), (75, 1140), (75, 1250), (150, 1400), (210, 1500)],
    ("han", (560, 380, 1560), "screen and roof"): [(140, 190), (250, 130), (340, 85), (420, 62), (560, 47), (700, 42), (850, 42), (1000, 50), (1200, 78), (1300, 96), (1372, 111)],
    ("red", (460, 560, 1560), "screen and roof"): [(480, 175), (560, 125), (640, 88), (690, 68), (760, 50), (850, 42), (1000, 40), (1140, 42), (1280, 50), (1360, 60)],
    ("front", (1500, 480, 2240), "roof and pillar"): [(0, 38), (300, 45), (500, 55), (870, 105), (950, 190), (1040, 380), (1110, 570), (1220, 850), (1330, 1000), (1420, 1100), (1460, 1290)],
    ("rear", (1450, 420, 2311.4), "roof, shoulder, bumper"): [(400, 238), (600, 255), (860, 370), (910, 470), (950, 580), (1100, 800), (1170, 845), (1208, 905), (1240, 1030), (1270, 1130)],
}


def mask(H, c, wide=2000):
    k = wide / c.size[0]; im = np.zeros((int(c.size[1] * k), wide), np.uint8)
    for (p, f), ms in H.items():
        for v, n, t in (m[:3] for m in ms):
            for a in (c.project(v)[0][t] * k * 16).astype(np.int32): cv2.fillConvexPoly(im, a, 255, cv2.LINE_8, 4)
    return im, k


if __name__ == "__main__":
    H = pickle.load(open(sys.argv[1], "rb")); H = {k: m for k, m in H.items() if k[1] not in ("lens", "net") and not k[0].startswith("hub")}; every = []; done = {}
    for (v, w, name), p in OUTLINES.items():
        if v not in done: done[v] = mask(H, CAMS[v])
        im, k = done[v]; q = (A(p, float) * (w[2] - w[0]) / 1560 + w[:2] + VIEWS[v]["border"]) * k
        inside = cv2.distanceTransform(im, cv2.DIST_L2, 5); out = cv2.distanceTransform(255 - im, cv2.DIST_L2, 5); x, y = np.clip(q.round().astype(int), 0, [im.shape[1] - 1, im.shape[0] - 1]).T
        far = np.linalg.norm(CAMS[v].place - [np.sign(CAMS[v].place[0]) * .5, .8, np.sign(CAMS[v].place[2]) * 1.0]); mm = (inside[y, x] - out[y, x]) / k / CAMS[v].focal * far * 1000; every += list(np.abs(mm)); print(f"{v:6s}{name:24s}", mm.round().astype(int).tolist())
    print("median", round(float(np.median(every)), 1), "mm, 90% within", round(float(np.percentile(every, 90)), 1), "mm of", len(every))
