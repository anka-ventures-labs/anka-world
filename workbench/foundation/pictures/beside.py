"""Pictures beside each other for before and after: python3 beside.py OUT.png COLUMNS WIDTH PICTURE.png..."""
import sys

import cv2
import numpy as np

out, columns, width = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rows = []
for f in sys.argv[4:]:
    i = cv2.imread(f)
    rows.append(cv2.resize(i, (width, round(width * i.shape[0] / i.shape[1])), interpolation=cv2.INTER_AREA))
rows += [rows[0] * 0] * (-len(rows) % columns)
cv2.imwrite(out, np.vstack([np.hstack(rows[k:k + columns]) for k in range(0, len(rows), columns)]))
