"""The van's lines laid on simple surfaces: its side is one cross-section drawn along the length (side.py), its nose and tail are bows seen from above that lean with height. Writes measured/laid.json, and tells how far
each line then falls from the same line in the other photographs. The nose is seen in one photograph only: the published length and the mirrored corners of lamps, windscreen and bumper hold it."""
import json
import numpy as np
from scipy.interpolate import PchipInterpolator as Smooth
from marks import HERE, survey
from side import K, T, X, lay, miss
A = np.array
SECTION = ([.20, .27, .36, .60, .95, 1.20, 1.42, 1.60, 1.665, 1.72], [.800, .826, .838, .846, .842, .812, .786, .773, .764, .735])
PLAN = ([-1.45, -1.20, 0, 1.40, 1.56, 1.66], [.012, 0, 0, 0, .008, .022])
_s, _p = Smooth(*SECTION), Smooth(*PLAN); side = lambda y, z: _s(np.clip(y, .20, 1.72)) - _p(np.clip(z, -1.45, 1.66))
TAIL = ([.20, .43, .70, 1.00, 1.20, 1.40, 1.60, 1.72], [1.930, 1.930, 1.928, 1.924, 1.916, 1.898, 1.868, 1.838]); tail = lambda x, y: Smooth(*TAIL)(np.clip(y, .20, 1.72)) - .068 * (np.abs(x) / .68) ** 3.2
BOW = ([0, .30, .55, .70, .78, .822, .840], [-1.800, -1.792, -1.768, -1.722, -1.640, -1.540, -1.400]); LEAN = ([.25, .45, .62, .80, .95, 1.03], [.030, .004, 0, .006, .024, .050]); nose = lambda x, y: Smooth(*BOW)(np.clip(np.abs(x), 0, .84)) + Smooth(*LEAN)(np.clip(y, .25, 1.03))
SCREEN = ([1.150, 1.30, 1.45, 1.60, 1.66], [-1.075, -.955, -.825, -.675, -.610]); screen = lambda x, y: Smooth(*SCREEN)(np.clip(y, 1.15, 1.66)) + np.interp(y, [1.15, 1.66], [.19, .075]) * (np.abs(x) / .76) ** 2.2
def ahead(view, px, f, start, n=60):
    """Where sight lines meet a surface z = f(x, y) of nose, tail or windscreen. The left side's are mirrored."""
    s = -1. if K[view].place[0] < 0 else 1.; o = K[view].place * [s, 1, 1]; d = K[view].sight(A(px, float)) * [s, 1, 1]; z = np.full(len(d), start)
    for _ in range(n): p = o + d * ((z - o[2]) / d[:, 2])[:, None]; z = .5 * z + .5 * f(np.clip(p[:, 0], -.84, .84), p[:, 1])
    return p
if __name__ == "__main__":
    out = {}; f = lambda y, z: side(y, z)
    for n, v in dict(groove="v7", window="v11", belt="v7", sill="v11", arch_r="v7", field="v7", arch_f="v0", bon_side="v0", dA="v7", dB="v7").items():
        p = lay(v, T[n][v], f); out[n] = p; print(n, p[[0, len(p) // 2, -1]].round(3).tolist(), {w: round(float(np.median(miss(f, n, v, w))) * 1000, 1) for w in T[n] if w != v})
    for n, v, g, z in (("gate", "v7", tail, 1.9), ("gate_foot", "v7", tail, 1.9), ("field_r", "v7", tail, 1.9), ("bon_front", "v0", nose, -1.75), ("bump_f", "v0", nose, -1.75), ("ws_side", "v0", screen, -.8), ("ws_top", "v0", screen, -.6), ("ws_low", "v0", screen, -1.)):
        p = ahead(v, T[n][v], g, z); out[n] = p; print(n, p[[0, len(p) // 2, -1]].round(3).tolist())
    (HERE / "measured/laid.json").write_text(json.dumps({k: np.round(p, 4).tolist() for k, p in out.items()}, separators=(",", ":")).replace("]],", "]],\n"))
    for n in ("vb", "nl_l", "pc_r", "gl_r", "gu_r", "bt_r", "bf", "key", "li_r", "tb_r", "ro_r", "ht_r"): x, y, z = X[n]; print(n, [round(q, 3) for q in (x, y, z)], "surface", round(float((nose if n in ("vb", "nl_l", "pc_r") else screen if n[0] == "g" else tail)(x, y)), 3))
