"""How far each measured line lies from the finished hull, in millimetres: the middle and the worst tenth. The two folds are left out: they are laid down from one photograph."""
import numpy as np, shape as Sh
h = Sh.load(["hull"])["hull"]; whole = []
for n in Sh.L:
    if n in ("ws_top", "rg_top", "rg_low", "hood_a", "hood_b", "fold_hi", "fold_lo"): continue
    p = Sh.put(n, 60); p = p[p[:, 0] > 0]; d = h.foot(p)[2] * 1000; whole.append(d); print(f"{n:9} {np.median(d):5.1f} {np.percentile(d, 90):5.1f}")
print("all      ", np.percentile(np.concatenate(whole), [50, 90]).round(1))
