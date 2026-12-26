"""Light in boxes of a photograph or a picture, as shares of white, for exposures held beside each other: python3 patches_of_photograph.py PICTURE BOXES.json

BOXES: {"road": [0.05, 0.72, 0.35, 0.8, 50], "white wall": [0.7, 0, 0.97, 0.12, 85]}: left, top, right, bottom as shares of the picture, and which percentile. The photograph stays where it is; write down numbers only.
Mind what is behind a box: a bright top of a frame was once taken for a wall, and it was sky."""
import json
import sys

import cv2
import numpy as np

i = cv2.imread(sys.argv[1])[..., ::-1] / 255.0
y = np.where(i <= 0.04045, i / 12.92, ((i + 0.055) / 1.055) ** 2.4) @ np.array([0.2126, 0.7152, 0.0722])
h, w = y.shape
for name, (x0, y0, x1, y1, share) in json.load(open(sys.argv[2])).items(): print("%-16s %.3f" % (name, np.percentile(y[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)], share)))
