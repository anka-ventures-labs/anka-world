"""How far each measured line lies from the finished hull, in millimetres."""
import numpy as np, shape as Sh
h = Sh.load(["hull"])["hull"]
for n in Sh.L:
    if n in ("open_f","open_r","sill_lo","bump_r","hl","rv","rr","gr_top","gr_low","spoil","ws_top","ws_low"): continue
    p = Sh.put(n, 60); p = p[p[:, 0] > 0]; d = h.foot(p)[2] * 1000; i = d.argmax(); print(f"{n:9} median {np.median(d):5.1f}  worst {d.max():5.1f} at {p[i].round(2)}")
