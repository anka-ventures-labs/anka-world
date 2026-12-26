"""How far each measured line lies from the finished hull, in millimetres: the middle and the worst tenth. Lines that lie on roof, glass or the bonnet's front are left out."""
import numpy as np, shape as Sh
h = Sh.load(["hull"])["hull"]; whole = []
for n in Sh.L:
    if n in ("ws_top", "sill_lo", "spoil", "brow", "rg_low"): continue
    p = Sh.put(n, 60, 0, .56 if n == "bonnet" else 1); p = p[p[:, 0] > 0]; d = h.foot(p)[2] * 1000; whole.append(d); print(f"{n:9} {np.median(d):5.1f} {np.percentile(d, 90):5.1f}")
print("all      ", np.percentile(np.concatenate(whole), [50, 90]).round(1))
