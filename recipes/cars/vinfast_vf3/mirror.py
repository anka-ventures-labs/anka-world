"""The door mirror, open: an upright box with round corners on a flat foot. Its middle is where eight photographs agree to 9 mm; its
width and depth are read from its sizes in four of them, since the car seen square from the side stands with its mirrors folded."""
from kit import *
from vehicles.shapes import face, nrm, oval, plate
AT, WIDTH, HIGH, DEEP, TURN = A([.816, 1.159, -.412]), .142, .158, .078, np.radians(16)
def mirror_at(H):
    out, back = A([np.cos(TURN), 0, np.sin(TURN)]), A([-np.sin(TURN), 0, np.cos(TURN)])  # the outer end lies further back
    s = np.r_[0, .02, .06, .14, .3, .5, .7, .86, .94, .98, 1.]; k = np.clip(1 - np.abs(2 * s - 1) ** 9, 0, 1) ** .33 * .30 + .70; P = AT + (s[:, None] - .5) * WIDTH * out
    sec = np.stack([oval(DEEP / 2 * a, HIGH / 2 * (.86 + .14 * (a - .7) / .3) * (1 if .01 < t < .99 else .97), 44, 5.5) for a, t in zip(k, s)])
    H.put("door-fr", "trim", tube(P, sec, up=(0, 1, 0)))
    G = sg.box(-.053, -.062, .057, .062).buffer(-.014).buffer(.014, quad_segs=5); at = lambda p, h: AT + p[:, :1] * out + p[:, 1:] * A([[0, 1, 0]]) + (DEEP / 2 + .001 + np.reshape(h, (-1, 1))) * back
    H.put("door-fr", "mirror", face(plate(sg.polygon.orient(G), at, .008, .002, 2), AT + 9 * back))
    foot = tube(A([(.720, 1.056, -.490), (.758, 1.057, -.485), (.792, 1.061, -.462), (.815, 1.078, -.430)]), np.stack([oval(a, b, 18, 3.5) for a, b in ((.085, .015), (.072, .014), (.050, .013), (.034, .012))]), up=(0, 1, 0)); H.put("door-fr", "trim", foot)
    base = plate(sg.polygon.orient(sg.Polygon([(-.575, 1.045), (-.38, 1.052), (-.345, 1.078), (-.44, 1.082), (-.565, 1.080)]).buffer(.004)), lambda p, h: np.c_[.737 - (p[:, 1] - 1.05) * .5 + np.reshape(h, -1), p[:, 1], p[:, 0]], .03, .003, 2); H.put("door-fr", "trim", face(base, (9, 1.06, -.45)))
    sail = plate(sg.polygon.orient(sg.Polygon([(-.556, 1.082), (-.445, 1.085), (-.452, 1.17), (-.470, 1.205)]).buffer(.003)), lambda p, h: np.c_[.726 - (p[:, 1] - 1.08) * .19 + np.reshape(h, -1), p[:, 1], p[:, 0]], .012, .002, 2); H.put("door-fr", "trim", face(sail, (9, 1.1, -.45)))
    return [dict(part="door-f" + ("r" if k > 0 else "l"), center=(AT * [k, 1, 1]).round(3).tolist()) for k in (-1, 1)]
