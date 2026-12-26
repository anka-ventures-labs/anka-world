"""crop.py OUT KEY x0 y0 x1 y1 [scale] [grid]: a piece of a photograph with a grid that carries the photograph's own pixels. PHOTOS names the folder."""
import cv2, os, sys, numpy as np
D = os.environ.get("PHOTOS", os.path.join(os.environ.get("WORK", "."), "im"))
_c = {}
def photo(k):
    if k not in _c: _c[k] = cv2.imread(f"{D}/{k}.png")
    return _c[k]
def piece(k, x0, y0, x1, y1, s=1.0, grid=50, dots=()):
    out = cv2.warpAffine(photo(k), np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), (int((x1 - x0) * s), int((y1 - y0) * s)), flags=cv2.INTER_CUBIC if s >= 1 else cv2.INTER_AREA)
    for g in range(int(np.ceil(x0 / grid)) * grid, int(x1), grid):
        x = int((g - x0) * s); o = out.copy(); cv2.line(o, (x, 0), (x, out.shape[0]), (0, 255, 255), 1); out = cv2.addWeighted(o, .4, out, .6, 0)
        for y in (11, out.shape[0] // 2): cv2.putText(out, str(g), (x + 2, y), 0, .4, (0, 0, 0), 3); cv2.putText(out, str(g), (x + 2, y), 0, .4, (0, 255, 255), 1)
    for g in range(int(np.ceil(y0 / grid)) * grid, int(y1), grid):
        y = int((g - y0) * s); o = out.copy(); cv2.line(o, (0, y), (out.shape[1], y), (0, 255, 255), 1); out = cv2.addWeighted(o, .4, out, .6, 0)
        for x in (2, out.shape[1] // 2): cv2.putText(out, str(g), (x, y - 2), 0, .4, (0, 0, 0), 3); cv2.putText(out, str(g), (x, y - 2), 0, .4, (0, 255, 255), 1)
    for x, y, t in dots:
        p = (int((x - x0) * s), int((y - y0) * s)); cv2.drawMarker(out, p, (0, 0, 255), cv2.MARKER_CROSS, 10, 1); cv2.putText(out, t, (p[0] + 5, p[1] - 5), 0, .4, (0, 0, 0), 3); cv2.putText(out, t, (p[0] + 5, p[1] - 5), 0, .4, (255, 255, 255), 1)
    return out
if __name__ == "__main__":
    a = sys.argv; b = [float(q) for q in a[3:7]]
    cv2.imwrite(a[1], piece(a[2], *b, float(a[7]) if len(a) > 7 else 1.0, int(a[8]) if len(a) > 8 else 50), [1, 90])
