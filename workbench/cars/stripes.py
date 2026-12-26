"""stripes.py OLD_FOLDER NEW_FOLDER OUT.png: the full body before and after from the side, the rear quarter and behind, mirroring stripes. A wave in a panel shows as a bend in a stripe long before the eye sees it on a street."""
import sys

import cv2
import numpy as np
from gloss import buffers, heap, shine
from tools.vehicles import far
from tools.vehicles.photos import Camera

old, new, out = sys.argv[1:4]
body, sheet, _ = far.folder(old)
now, _, _ = far.folder(new)
long, wide, high = sheet["size"]
size, rows = (1060, 600), []
for at, to, focal in (
    ((-6.2, 1.45, 0.2), (0, high * 0.44, 0.1), 1230),
    ((-1.9, 1.35, long * 0.5 + 3.4), (-0.1, high * 0.47, long * 0.5 - 0.3), 1330),
    ((0.4, 1.2, long * 0.5 + 2.5), (0.1, high * 0.45, long * 0.5 - 0.2), 1080),
):
    camera, row = Camera.rough(np.array(at), np.array(to), focal, size), []
    for tag, rows_ in (("before", body), ("after", now)):
        i = shine(buffers(heap(rows_), camera, size, skip=("lens",)), camera, "stripes")
        cv2.putText(i, tag, (8, 22), 0, 0.7, 255, 2)
        row.append(i)
    rows.append(np.hstack(row))
cv2.imwrite(out, np.vstack(rows))
print({t: sum(len(r[4]) for r in x) for t, x in (("before", body), ("after", now))})
