"""The drawn car through some of the photographs' cameras and from some sides, small and few:  python lookat.py ASSET OUT p64,p58,front_left [WIDTH]"""
import json, sys
from pathlib import Path
import cv2
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3])]
from tools.vehicles import look
from tools.vehicles.photos import Camera
import shot
C = json.loads((HERE.parent / "measured/cameras.json").read_text())
asset, out, names, wide = sys.argv[1], Path(sys.argv[2]), sys.argv[3].split(","), int(sys.argv[4]) if len(sys.argv) > 4 else 900
V = []
for n in names:
    if n in C:
        r = dict(size=C[n]["size"], page=C[n]["picture"], c=C[n]["c"])
        full, off, page = look.whole(r)
        V.append(look.view(n, Camera(r["c"], full), wide))
    else:
        at, to = look.ROUND[n]
        V.append(look.view(n, Camera.rough(at, to, 2200, (1500, 900)), wide))
look.draw(asset, out, V)
for n in names:
    if n not in C: continue
    r = dict(size=C[n]["size"], page=C[n]["picture"])
    full, off, page = look.whole(r)
    b = cv2.imread(str(out / f"{n}.png"))
    k = b.shape[1] / full[0]
    b = b[round(off[1] * k):round((off[1] + page[1]) * k), round(off[0] * k):round((off[0] + page[0]) * k)]
    cv2.imwrite(str(out / f"{n}_beside.jpg"), shot.beside(b, n), [cv2.IMWRITE_JPEG_QUALITY, 90])
