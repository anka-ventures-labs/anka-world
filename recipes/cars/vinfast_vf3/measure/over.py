"""over.py OUT VIEW x0 y0 x1 y1 SCALE: clicked marks (red) and solved ones (green) on a piece of a photograph."""
import sys, json, cv2, numpy as np
from cams import load, HERE
from marks import V
from crop import piece
if __name__ == "__main__":
    out, v, *b = sys.argv[1:]; b = [float(q) for q in b]; K = load()[v]
    X = json.loads((HERE / "measured/points.json").read_text()); im = piece(v, *b[:4], b[4])
    for n, x in X.items():
        q, z = K.project([x]); p = ((q[0] - b[:2]) * b[4]).astype(int)
        if 0 < p[0] < im.shape[1] and 0 < p[1] < im.shape[0]: cv2.circle(im, tuple(map(int, p)), 5, (0, 255, 0), 1); cv2.putText(im, n, (int(p[0]) + 5, int(p[1]) + 12), 0, .4, (0, 255, 0), 1)
        if n in V[v]: p = ((np.array(V[v][n]) - b[:2]) * b[4]).astype(int); cv2.drawMarker(im, tuple(map(int, p)), (0, 0, 255), cv2.MARKER_CROSS, 10, 1)
    cv2.imwrite(out, im, [1, 88])
