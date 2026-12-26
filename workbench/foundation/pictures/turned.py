"""Lays the picture of a turned eye over that of the first and compares the same spots, at the rim and inside: python3 turned.py VIEWS.json FIRST.png ID TURNED.png ID

For anything that is reckoned from what is on the screen (light, shade, mirrors): what lies outside the picture is unknown to it, so a strip along the rim changes when the eye turns. In stops. Both eyes stand at one place."""
import json
import math
import sys

import cv2
import numpy as np

views = {v["id"]: v for v in json.load(open(sys.argv[1]))}


def lens(v, w, h):
    ahead = np.array(v["look"], float) - v["at"]
    ahead /= np.linalg.norm(ahead)
    right = np.cross(ahead, [0, 1, 0])
    right /= np.linalg.norm(right)
    k = (h / 2) / math.tan(math.radians(v.get("fov", 62) / 2))
    return np.array([[k, 0, w / 2], [0, k, h / 2], [0, 0, 1.0]]) @ np.array([right, -np.cross(right, ahead), ahead])


light = lambda i: cv2.GaussianBlur(((i[:, :, ::-1] / 255.0) ** 2.2 @ [0.2126, 0.7152, 0.0722]), (0, 0), 3)
p, q = cv2.imread(sys.argv[2]), cv2.imread(sys.argv[4])
h, w = p.shape[:2]
turn = lens(views[sys.argv[3]], w, h) @ np.linalg.inv(lens(views[sys.argv[5]], w, h))
q = cv2.warpPerspective(q, turn, (w, h))
ok = cv2.erode(cv2.warpPerspective(np.ones((h, w), np.uint8), turn, (w, h), flags=0), np.ones((9, 9))) > 0
ok[:6] = ok[-6:] = ok[:, :6] = ok[:, -6:] = False
apart = np.abs(np.log2((light(q) + 0.004) / (light(p) + 0.004)))
xs, rim = np.where(ok.any(0))[0], np.zeros_like(ok)
rim[:, xs.min():xs.min() + w // 20] = rim[:, xs.max() - w // 20:xs.max() + 1] = rim[:h // 13] = rim[-h // 13:] = True
print("stops apart: at the rim %.3f, inside %.3f; worst hundredth %.2f and %.2f" % (apart[ok & rim].mean(), apart[ok & ~rim].mean(), np.percentile(apart[ok & rim], 99), np.percentile(apart[ok & ~rim], 99)))
