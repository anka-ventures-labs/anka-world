"""The shade that tools/vehicles/occlude.py traces in Blender, traced here in half a minute: same rules, same files. Set it as BLENDER:

    BLENDER="recipes/cars/vinfast_vf6/shade.py" ...        (pack.py calls it with occlude.py's arguments)

Needs a C compiler. Only for shade: light through windows (skylit.py) still needs Blender."""
import ctypes
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np


def main(source, plan, target):
    t0 = time.time(); z = np.load(source); plan = json.loads(Path(plan).read_text()); here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["cc", "-O3", "-ffast-math", "-shared", "-fPIC", "-o", d + "/shade.so", here / "shade.c", "-lm"], check=True); lib = ctypes.CDLL(d + "/shade.so")
    names = [k[:-2] for k in z.files if k.endswith("_v") and k[:-2].split(".")[0] not in plan.get("clear", ())]; alone = plan.get("alone", ()); part = lambda n: n.split(".")[1]; P = lambda a: a.ctypes.data_as(ctypes.c_void_p); out = {}

    def bake(targets, seen, ground):
        tri = [z[n + "_v"][z[n + "_f"].astype(int)].reshape(-1, 9) for n in seen]
        if ground: x0, z0, x1, z1 = ground; tri.append(np.array([[x0, 0, z0, x1, 0, z1, x1, 0, z0], [x0, 0, z0, x0, 0, z1, x1, 0, z1]]))
        tri = np.ascontiguousarray(np.concatenate(tri), np.float32)
        for n in targets:
            v, m = (np.ascontiguousarray(z[n + k], np.float32) for k in ("_v", "_n")); a = np.empty(len(v), np.float32); lib.shade(P(tri), len(tri), P(v), P(m), len(v), int(plan.get("samples", 192)), ctypes.c_float(plan.get("reach", .7)), P(a)); out[n] = a

    bake([n for n in names if part(n) not in alone], names, plan.get("ground"))
    for p in alone:
        own = [n for n in names if part(n) == p]
        if own: bake(own, own, None)
    np.savez(target, **out); print("occlusion", round(time.time() - t0, 1), "s", {n: round(float(a.mean()), 2) for n, a in out.items()})


if __name__ == "__main__": main(*sys.argv[sys.argv.index("--") + 1:])
