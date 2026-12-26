"""Thin light and dark lines that a picture has and the same picture without any dark has not, box by box: python3 thin_lines.py BASE.png BOXES.json PICTURE.png...

BOXES: {"sill": [left, top, right, bottom], ...}. A name with "tyre" also counts pixels that lost more than a third of their light. It cannot tell a line at a rim from the bright edge of a thing that now stands before a dark road: look at the picture too."""
import json
import sys

import cv2
import numpy as np

light = lambda p: (((cv2.imread(p)[..., ::-1] / 255.0) ** 2.2) @ np.array([0.2126, 0.7152, 0.0722])).astype(np.float32)
three = np.ones((3, 3), np.uint8)
top, low = lambda x: x - cv2.morphologyEx(x, cv2.MORPH_OPEN, three), lambda x: cv2.morphologyEx(x, cv2.MORPH_CLOSE, three) - x
a, boxes = light(sys.argv[1]), json.load(open(sys.argv[2]))
for f in sys.argv[3:]:
    b = light(f)
    pale, dark, lost = (top(b) > 0.02) & (top(b) > top(a) + 0.015), (low(b) > 0.02) & (low(b) > low(a) + 0.015), (b < 0.67 * a) & (a > 0.004) & (a < 0.06)
    print("%-26s" % f, "  ".join("%s %d/%d%s" % (k, pale[y0:y1, x0:x1].sum(), dark[y0:y1, x0:x1].sum(), " lost %d" % lost[y0:y1, x0:x1].sum() if "tyre" in k else "") for k, (x0, y0, x1, y1) in boxes.items()))
