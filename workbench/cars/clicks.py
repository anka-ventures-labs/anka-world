"""clicks.py PHOTO x0,y0,x1,y1 OUT.png [scale] [step]: a piece of a photograph enlarged, with its own pixel numbers along two edges, to read places off by eye. Keep the result out of git: it is somebody's picture."""
import sys

import cv2

photo, box, out = cv2.imread(sys.argv[1]), [int(t) for t in sys.argv[2].split(",")], sys.argv[3]
k = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
step = int(sys.argv[5]) if len(sys.argv) > 5 else 50
x0, y0, x1, y1 = box
q = cv2.convertScaleAbs(cv2.resize(photo[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC), alpha=1.3, beta=15)
for t in range((x0 // step + 1) * step, x1, step):
    x = int((t - x0) * k)
    cv2.line(q, (x, 0), (x, 12), (0, 255, 255), 1)
    cv2.putText(q, str(t), (x + 2, 14), 0, 0.4, (0, 255, 255), 1)
for t in range((y0 // step + 1) * step, y1, step):
    y = int((t - y0) * k)
    cv2.line(q, (0, y), (12, y), (0, 255, 255), 1)
    cv2.putText(q, str(t), (14, y + 4), 0, 0.4, (0, 255, 255), 1)
cv2.imwrite(out, q)
