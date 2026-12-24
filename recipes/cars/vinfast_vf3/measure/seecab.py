"""The cabin before any light is traced, painted through the cameras that looked inside, beside the photograph. seecab.py OUT VIEW [x0 y0 x1 y1 SCALE]; views: cabf, cabr, cabin, cabs, or eye, over, tail, side."""
import sys, pickle, cv2
from kit import *
import see
from cams import load
from vehicles.photos import Camera
import cabin, sheets, shapely
C = dict(dash=(62, 60, 58), low=(66, 63, 60), grey=(150, 160, 165), cream=(190, 200, 205), accent=(150, 185, 215), knob=(120, 120, 120), dark=(12, 12, 12), gloss=(20, 18, 18), satin=(190, 190, 190), satin2=(150, 150, 150), icon=(240, 240, 240), red=(40, 40, 220), liner=(40, 40, 40), seat=(105, 98, 92), edge=(185, 190, 195), cloth=(200, 203, 205), carpet=(48, 46, 45), mat=(60, 58, 56), rubber=(38, 38, 38), rimhide=(70, 66, 64), hub=(74, 70, 68), chrome=(225, 225, 225), webbing=(45, 45, 45), thread=(170, 170, 170), lamp=(230, 230, 230))
see.TINT.update({"in-" + k: v for k, v in C.items()}, mirror=(210, 190, 170))
OWN = dict(shoulder=((.05, 1.45, 1.05), (-.31, 1.0, .38), 1100), beside=((.0, 1.3, .95), (.31, 1.0, .40), 1100), foot=((-.31, 1.255, .13), (.45, .45, -.65), 1300), rail=((.0, 1.15, -.1), (.6, 1.48, .7), 900), eye=((-.31, 1.255, .13), (-.05, .95, -.8), 700), over=((0, 2.6, .5), (0, .8, .0), 1100), tail=((.2, 1.35, 1.32), (0, .95, 0), 700), left=((.30, 1.25, .10), (-.75, .95, -.1), 700), back=((-.05, 1.35, -.55), (0, .9, .9), 700), side=((2.2, 1.35, .2), (0, .8, .05), 1200), seat=((.45, 1.25, -.5), (-.2, .8, .6), 700))
def made():
    H, L, display, steer, inner = cabin.build(sheets.house(), sheets.roof(), shapely.from_wkt((WORK / "panes.wkt").read_text())); A2 = dict(H)
    for (p, f), ms in list(H.items()):
        if p == "seat": A2["seat2", f] = [(m[0] + A(cabin.SEATS[1]) - A(cabin.SEATS[0]), *m[1:]) for m in ms]
    return A2, H, (L, display, steer, inner)
if __name__ == "__main__":
    H, _, more = made(); pickle.dump(H, open(WORK / "cab.pkl", "wb")); print({k: sum(len(m[2]) for m in v) for k, v in H.items() if k[0] != "seat2"}, more[2], more[1])
    K = load(HERE / "measured/cabin_cameras.json"); see.views = lambda: K
    for job in " ".join(sys.argv[1:]).split(" , "):
        out, name, *b = job.split(); b = [float(q) for q in b]
        if name in OWN: a, t, f = OWN[name]; im = see.paint({k: v for k, v in H.items() if not (name in ("over",) and k[1] == "in-cloth") and not (name == "side" and k[0] in ("door-fr",))}, Camera.rough(a, t, f, (1500, 900)), (1500, 900))
        else:   # through a photograph's camera the seats' backs would stand in the way
            low = {k: [(v, n, f[v[f].max(1)[:, 1] < .68]) if k[0].startswith("seat") else (v, n, f) for v, n, f in ms] for k, ms in H.items()}; low = {k: [m for m in ms if len(m[2])] for k, ms in low.items()}; im = see.beside(low, name, b[:4] or None, b[4] if b else 1.)
        cv2.imwrite(out, im, [1, 88])
