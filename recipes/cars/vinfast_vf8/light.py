"""light.py ASSET: far.glb.bin by tools/vehicles/far.py, and then the bright parts lit again. Thinning keeps the corners of a spoke or a strip of
chrome, which are the darkest places on it, so that wheels and trim would go black at 34 m. They get the middle shade of the whole part, and stand
out by 9 mm, for the black behind them may have moved by twice that. Paint keeps no more than a hint of the dark in its seams."""
from kit import *

from vehicles import far
from vehicles.pack import glb

folder = Path(sys.argv[1])
far.main(folder, 5800, 0.022, 0.026, 0.006, ["seam", "metal", "caliper", "lens"])
usual = {}
for part, finish, v, n, f, seen in far.rows(folder / "body.glb.bin"):
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    s = seen[f].mean(1)
    o = np.argsort(s)
    usual[part, finish] = float(np.interp(0.65, np.cumsum(a[o]) / a.sum(), s[o]))
rows = []
for part, finish, v, n, f, seen in far.rows(folder / "far.glb.bin"):
    if finish in ("rim", "chrome", "silver", "mirror"):
        seen = np.maximum(seen, usual[part, finish]).astype(np.float32)
    if finish == "paint":
        seen = np.maximum(seen, 0.8 * usual[part, finish]).astype(np.float32)
    if finish == "rim":
        v = v + A([0.009 * np.sign(v[:, 0].mean()), 0, 0])
    elif finish in ("chrome", "silver", "drl", "tail", "brake", "beam") and part == "body":
        v = v + n * 0.009
    rows.append((part, finish, v, n, f, None, seen, None))
glb(rows, str(folder / "far.glb.bin"))
print({k: round(q, 2) for k, q in usual.items() if k[1] in ("rim", "chrome", "silver")})
