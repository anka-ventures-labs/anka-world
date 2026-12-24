"""The finished meshes beside the photographs: python see.py p64,p58 [scale] [zebra] ; WORK/body.pkl -> WORK/see_*.jpg"""
import pickle, sys, os
from pathlib import Path
import cv2, numpy as np
import shot
W = Path(os.environ.get("WORK", "."))
COL = dict(paint=(.03, .62, .62), black=(.05, .05, .055), trim=(.16, .17, .18), within=(.07, .07, .07), tint=(.12, .14, .17), smoke=(.14, .13, .16), lens=None, chrome=(.8, .82, .85), satin=(.68, .69, .7), drl=(.92, .93, .95), beam=(.95, .95, 1), tail=(.7, .06, .05), brake=(.75, .75, .75), reverse=(.8, .8, .8), rubber=(.12, .12, .12), rim=(.1, .1, .11), cutrim=(.72, .72, .73), metal=(.5, .5, .5), mirror=(.6, .7, .8), reflector=(.5, .04, .03), bowl=(.7, .71, .74), caliper=(.4, .4, .4))
if __name__ == "__main__":
    H = pickle.load(open(W / "body.pkl", "rb"))
    rows = []
    for (p, f), L in H.items():
        c = COL.get(f, (.9, .5, .1))
        if c is None: continue
        rows += [(*m[:3], c) for m in L]
    k = float(sys.argv[2]) if len(sys.argv) > 2 else .5
    for v in sys.argv[1].split(","):
        im = shot.shot(rows, v, k, zebra="zebra" in sys.argv)
        cv2.imwrite(str(W / f"see_{v}.jpg"), np.vstack([shot.beside(im, v)]) if "over" not in sys.argv else shot.beside(im, v, mix=True))
