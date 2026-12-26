"""The large smooth surfaces. Each starts from a table of places read off the solved marks and lines, then moves onto the lines themselves."""
from kit import *
L = LINES
def outlines(name, views, inside, where=None):
    """Planes that a sheet has to touch, from the car's outline against the background in each photograph."""
    from cams import load
    from vehicles import skim
    K, T = load(), measured("traces")[name]
    return [skim.planes(K[v], A(T[v])[3:-3], K[v].project([inside])[0][0], where=where) for v in views]
def once(name, S, fit):
    """Fit a sheet, or take the result of the last time if nothing that it depends on has changed."""
    import hashlib
    key = hashlib.md5(b"".join(p.read_bytes() for p in (HERE / "sheets.py", HERE / "kit.py", MEASURED / "lines.json", MEASURED / "traces.json", MEASURED / "cameras.json"))).hexdigest(); f = WORK / f"sheet-{name}.npz"
    if f.exists() and str((z := np.load(f))["key"]) == key: S.C = z["C"]; S.grid(); print(name, "as before"); return
    fit(); np.savez(f, key=key, C=S.C)
def told(name, miss, lines):
    f = lambda a: f"{np.nanmedian(np.abs(a)) * 1000:.1f}"; print(name, "points missed by", f(miss), "mm, outlines by", *[f(q) for q in lines])
ip = lambda x, a, b: float(np.interp(x, a, b))

# ---- the band: round the car from the middle of the nose to the middle of the tail, from below the doors up over the shoulder
def side(z):
    X = ip(z, [-1.33, -1.2, -1.0, -.8, -.6, -.2, .2, .62, .9, 1.1, 1.25, 1.34], [.767, .783, .795, .802, .804, .809, .813, .8155, .8135, .808, .799, .789])
    Y = ip(z, [-1.33, -1.2, -1.0, -.8, -.6, -.2, .2, .62, 1.0, 1.34], [.955, .972, .985, .995, 1.0, 1.015, 1.028, 1.04, 1.05, 1.045]); t = ip(z, [.1, .6], [1, 1.6])
    p = [(X - .066, .28), (X - .038, .42), (X - .020 * t, .58), (X - .010 * t, .72), (X - .0015 * t, .86), (X, Y - .05), (X - .006, Y), (X - .034, Y + .033)]
    if z < -.65: p += [(X - .078, Y + .062), (.60, Y + .088)]
    else: p += [(X - .080, Y + .062), (ip(z, [.8, 1.0, 1.34], [.70, .672, .655]), ip(z, [.8, 1.0], [1.25, 1.33]))]
    return [(x, y, z) for x, y in p]
def nose(x, mid, lip):
    k = [(.40, lip + .006), (.50, lip), (.565, lip), (.625, mid - .018 if x < .6 else (mid + lip) / 2), (.70, mid - .004), (.83, mid), (.945, mid + .008), (.972, mid + .027), (.992, mid + .077), (1.008, mid + .145)]
    return [(x, y, z) for y, z in k]
def tail(x, mid, lip): return [(x, y, z) for y, z in [(.42, lip - .01), (.55, lip), (.637, lip), (.668, mid - .010), (.78, mid), (.90, mid), (1.0, mid - .009), (1.03, mid - .024), (1.095, mid - .073), (1.195, mid - .148)]]
FRONT = [nose(0, -1.545, -1.604), nose(.25, -1.538, -1.601), nose(.45, -1.523, -1.590), nose(.58, -1.503, -1.566), nose(.655, -1.484, -1.536),
 [(.705, .40, -1.49), (.705, .50, -1.495), (.702, .60, -1.496), (.706, .665, -1.476), (.704, .73, -1.466), (.703, .83, -1.463), (.701, .935, -1.460), (.690, .970, -1.446), (.665, .993, -1.42), (.60, 1.015, -1.36)],
 [(.725, .40, -1.42), (.730, .50, -1.425), (.735, .62, -1.424), (.737, .70, -1.418), (.737, .78, -1.413), (.736, .86, -1.411), (.733, .94, -1.408), (.718, .980, -1.398), (.690, 1.006, -1.38), (.60, 1.028, -1.33)]]
REAR = [[(.762, .40, 1.40), (.768, .55, 1.41), (.772, .68, 1.41), (.776, .77, 1.408), (.778, .85, 1.405), (.778, .94, 1.402), (.773, 1.01, 1.396), (.750, 1.045, 1.382), (.705, 1.098, 1.360), (.657, 1.285, 1.345)],
 [(.748, .42, 1.455), (.752, .55, 1.465), (.755, .67, 1.462), (.758, .75, 1.455), (.760, .84, 1.452), (.760, .93, 1.455), (.752, 1.005, 1.452), (.732, 1.037, 1.436), (.695, 1.092, 1.394), (.632, 1.225, 1.368)],
 [(.70, .42, 1.500), (.70, .55, 1.514), (.70, .655, 1.512), (.700, .70, 1.500), (.700, .80, 1.501), (.700, .90, 1.504), (.697, 1.0, 1.497), (.687, 1.032, 1.478), (.662, 1.093, 1.430), (.605, 1.200, 1.382)],
 tail(.60, 1.530, 1.553), tail(.45, 1.552, 1.578), tail(.25, 1.563, 1.600), tail(0, 1.567, 1.608)]
def band():
    T = np.stack([A(q) for q in FRONT + [side(z) for z in (-1.33, -1.2, -1.0, -.8, -.6, -.2, .2, .62, .85, 1.0, 1.1, 1.2, 1.28, 1.34)] + REAR], 1)  # [row, station, 3]
    S = lofted(T, np.arange(T.shape[1]), [0, 1, 2, 3, 4, 5, 5.6, 6.1, 6.6, 7.2, 8, 9], (0, .75, 0), 420, 140)
    P, w = [], []
    def add(p, k): P.append(p); w.append(np.full(len(p), k))
    mid = lambda p: p[(p[:, 2] > -1.34) & (p[:, 2] < 1.36)]
    for n in ("door_f", "door_r", "arch_f", "arch_r"):
        p = mid(L[n]); t = np.abs(np.gradient(p, axis=0)); P.append(p); w.append(np.clip(t[:, 1] / (np.linalg.norm(t, axis=1) + 1e-9), .08, 1))  # a level run says little about its depth
    add(L["door_lo"][L["door_lo"][:, 2] < .4], 1.); add(L["belt"][L["belt"][:, 2] < .95], .6); add(L["pillar"][6:][::2], .5)
    G = S.P[::23]; keep = np.linalg.norm(np.concatenate(P)[None, ::4] - G[:, None], axis=2).min(1) > .12; add(G[keep], .15)  # the table holds where no line runs
    def fit():
        d = S.fit(np.concatenate(P), np.concatenate(w), 5e-4, ("u0", "u1")); print("band: lines missed by", *[round(float(np.sqrt((q ** 2).mean()) * 1000), 1) for q in np.split(d, np.cumsum([len(p) for p in P])[:-1])], "mm")
    once("band", S, fit)
    B = Skin(S); B.ends = (.60, -1.35, 1.39); return B

# ---- bumpers and their corners, dark plastic, out to the wheel openings
def bumper(rows):
    T = np.stack([A(r, float) for r in rows], 1); k = np.interp(T[..., 0], [.72, .80], [.945, .975]); T[..., 0] *= np.where(T[..., 2] > 0, k, .998)
    return Skin(lofted(T, np.arange(len(rows)), np.arange(len(rows[0])), (0, .45, 0), 240, 90, None))
def front_bumper():
    """Stations from the middle to the wheel opening, rows from the lowest edge up. The upper edge runs on behind the paint."""
    r = lambda x, z, k=0.: [(x, .235, z + .050), (x, .262, z + .012), (x, .32, z - .002), (x, .43, z - .006), (x, .535, z - .006), (x, .568, z + .004), (x, .60, z + .012), (x, .66, z + .030)]
    c = [r(0, -1.599), r(.25, -1.597), r(.42, -1.589), r(.55, -1.572), r(.63, -1.550)]
    c += [[(.675, .225, -1.475), (.685, .25, -1.50), (.690, .32, -1.517), (.696, .43, -1.526), (.700, .535, -1.527), (.700, .60, -1.515), (.698, .64, -1.500), (.69, .70, -1.47)],
          [(.735, .215, -1.435), (.742, .24, -1.455), (.750, .32, -1.468), (.757, .43, -1.476), (.760, .54, -1.474), (.752, .64, -1.455), (.742, .70, -1.435), (.728, .76, -1.41)],
          [(.785, .21, -1.415), (.793, .24, -1.425), (.803, .32, -1.428), (.812, .43, -1.422), (.817, .54, -1.405), (.808, .645, -1.375), (.795, .715, -1.355), (.765, .79, -1.34)],
          [(.800, .21, -1.385), (.808, .24, -1.392), (.819, .32, -1.390), (.829, .43, -1.375), (.834, .54, -1.350), (.834, .645, -1.312), (.822, .725, -1.300), (.772, .815, -1.295)],
          [(.800, .21, -1.355), (.808, .24, -1.360), (.820, .32, -1.350), (.831, .43, -1.330), (.836, .54, -1.300), (.838, .645, -1.255), (.835, .735, -1.245), (.775, .84, -1.24)]]
    return bumper(c)
def rear_bumper():
    r = lambda x, z: [(x, .275, z - .055), (x, .305, z - .015), (x, .36, z), (x, .46, z + .006), (x, .585, z + .006), (x, .625, z - .002), (x, .655, z - .012), (x, .70, z - .035)]
    c = [r(0, 1.602), r(.25, 1.598), r(.42, 1.588), r(.55, 1.573), r(.65, 1.550)]
    c += [[(.70, .265, 1.47), (.71, .295, 1.505), (.718, .36, 1.525), (.724, .46, 1.535), (.728, .585, 1.533), (.725, .64, 1.520), (.720, .69, 1.503), (.71, .74, 1.47)],
          [(.752, .25, 1.435), (.762, .28, 1.462), (.770, .36, 1.480), (.777, .46, 1.487), (.780, .585, 1.480), (.775, .67, 1.455), (.768, .73, 1.435), (.755, .78, 1.405)],
          [(.790, .235, 1.405), (.800, .27, 1.425), (.810, .36, 1.435), (.817, .46, 1.432), (.821, .585, 1.415), (.815, .68, 1.392), (.805, .75, 1.375), (.785, .815, 1.362)],
          [(.803, .23, 1.375), (.812, .27, 1.390), (.822, .36, 1.392), (.831, .46, 1.383), (.836, .585, 1.355), (.836, .68, 1.320), (.828, .75, 1.310), (.788, .835, 1.31)],
          [(.803, .23, 1.345), (.812, .27, 1.355), (.823, .36, 1.350), (.832, .46, 1.335), (.838, .585, 1.300), (.840, .68, 1.262), (.838, .76, 1.255), (.792, .86, 1.255)]]
    return bumper(c)

# ---- bonnet, from its line inwards; the height of its middle is lowered until its outline fits (measure/check.py)
zb = A([-1.470, -1.44, -1.38, -1.30, -1.22, -1.12, -1.0, -.90, -.80, -.76])
BL = np.c_[np.interp(zb, [-1.47, -1.3, -1.2, -1.1, -.94, -.8], [.646, .656, .670, .692, .706, .711]), np.interp(zb, [-1.47, -1.44, -1.38, -1.3, -1.2, -1.1, -.94, -.8, -.76], [.974, .995, 1.020, 1.040, 1.055, 1.063, 1.071, 1.077, 1.078]), zb]  # the measured line of the bonnet, evened out
def bonnet(B):
    e = B.at(B.on(BL[1:], n=9)); f = B.at(B.on(A([(x, .9615, -1.5) for x in np.linspace(0, .646, 9)]), n=9)); f = np.vstack([f[:-1], (f[-1] + 0 * e[0])[None]])
    k = np.linspace(0, 1, 9); top = [ip(z, [-1.48, -1.46, -1.38, -1.3, -1.15, -1.0, -.78], [.978, .988, 1.021, 1.042, 1.067, 1.084, 1.100]) for z in e[:, 2]]; rows = [f, *[np.c_[p[0] * k, p[1] + (t - p[1]) * (1 - k ** 2.4), p[2] - (1 - k ** 2) * d] for p, t, d in zip(e, top, np.linspace(.066, .078, 9))]]
    rows.insert(1, np.c_[f[:, 0], f[:, 1] + .006, f[:, 2] + .004]); S = lofted(rows, [0, 2, 4, 5.5, 7, 8], [0, .5, 1, 1.5, 2, 3, 4, 6, 8, 10], (0, .5, -1.1), 160, 200, None)
    return Skin(S)

# ---- glasshouse: windscreen, pillars, side windows, rear screen in one, all black glass
def house():
    lo = [(0, 1.085, -.815), (.30, 1.082, -.797), (.52, 1.078, -.728), (.655, 1.075, -.668), (.715, 1.072, -.622), (.735, 1.074, -.58), (.737, 1.080, -.35), (.736, 1.090, .05), (.732, 1.098, .40), (.735, 1.103, .70), (.728, 1.115, .98), (.716, 1.125, 1.18), (.697, 1.14, 1.315), (.655, 1.150, 1.385), (.58, 1.150, 1.418), (.40, 1.149, 1.437), (0, 1.146, 1.453)]
    hi = [(0, 1.524, -.486), (.28, 1.521, -.466), (.46, 1.517, -.430), (.575, 1.515, -.385), (.638, 1.518, -.300), (.656, 1.520, -.21), (.661, 1.523, -.05), (.660, 1.524, .15), (.652, 1.523, .44), (.645, 1.520, .70), (.640, 1.505, .92), (.632, 1.49, 1.10), (.620, 1.482, 1.215), (.582, 1.480, 1.300), (.50, 1.481, 1.342), (.32, 1.486, 1.368), (0, 1.494, 1.384)]
    lo, hi = A(lo), A(hi); out = A([(0, 0, -1), (.2, 0, -1), (.4, 0, -1), (.8, 0, -.6), (1, 0, -.2), (1, 0, 0), (1, 0, 0), (1, 0, 0), (1, 0, 0), (1, 0, 0), (1, 0, 0), (1, 0, .1), (1, 0, .4), (.7, 0, .7), (.3, 0, 1), (.2, 0, 1), (0, 0, 1)], float); out /= np.linalg.norm(out, axis=1)[:, None]
    bow = A([.026, .025, .014, .008, .008, .009, .008, .008, .008, .008, .006, .004, .004, .006, .010, .013, .014])[:, None]
    rows = [lo + (hi - lo) * t + out * bow * 4 * t * (1 - t) for t in (-.12, 0, .25, .5, .75, 1, 1.025)]
    return Skin(lofted(rows, np.arange(17), [0, 1, 3, 5, 6], (0, 1.2, .2), 360, 70))

# ---- roof
# The black strip along the roof. Its height is the car's outline, on which five photographs agree to about 9 mm (one strays by 25 at the back) if the near strip makes it;
# where across the car it runs is what the one view from above then says.
STRIP = (lambda z: np.c_[np.interp(z, [-.24, -.18, 0, .19, .38, .56, .74, .90, 1.07, 1.23], [.558, .555, .546, .537, .532, .532, .531, .525, .513, .498]), np.interp(z, [-.3, -.15, 0, .15, .3, .45, .6, .75, .9, 1.05, 1.2, 1.35], [1.573, 1.593, 1.602, 1.609, 1.613, 1.614, 1.612, 1.608, 1.600, 1.590, 1.574, 1.551]), z])(np.linspace(-.24, 1.23, 40))
WS_TOP = resample(A([(0, 1.521, -.478), (.2, 1.5205, -.465), (.36, 1.517, -.445), (.46, 1.515, -.425), (.53, 1.513, -.405)]), 30)  # over the windscreen, evened out from six photographs
def roof():
    """Rows from the lower edge over the side to the middle, stations from the windscreen to the tail."""
    z = [-.52, -.46, -.38, -.28, -.1, .15, .45, .72, .92, 1.05, 1.16, 1.235]
    st = []
    for q in z:
        ey = ip(q, [-.55, -.4, -.29, 0, .4, .70, .84, .92, 1.01, 1.09, 1.25, 1.36, 1.40], [1.505, 1.508, 1.512, 1.518, 1.521, 1.514, 1.504, 1.482, 1.444, 1.416, 1.408, 1.418, 1.425]); ex = ip(q, [-.55, -.46, -.38, -.29, -.2, .1, .44, .72, 1.0, 1.24, 1.34, 1.42], [.33, .47, .582, .640, .661, .665, .653, .643, .648, .640, .625, .60])
        cy = ip(q, [-.55, -.5, -.42, -.3, -.15, 0, .15, .45, .75, .9, 1.05, 1.2], [1.518, 1.527, 1.550, 1.582, 1.602, 1.611, 1.618, 1.622, 1.616, 1.608, 1.597, 1.581])
        sx = ip(q, [-.5, -.366, -.24, 0, .2, .4, .74, .9, 1.07, 1.23], [.505, .575, .562, .562, .555, .553, .556, .551, .541, .526])
        sy = ip(q, [-.5, -.4, -.30, -.15, 0, .15, .45, .75, .9, 1.05, 1.2], [1.515, 1.525, 1.565, 1.593, 1.602, 1.609, 1.614, 1.608, 1.600, 1.590, 1.574])
        bz = lambda k: q - ip(q, [-.4, -.2], [.10, .0]) * (1 - k ** 2) + ip(q, [.9, 1.25], [0, .012]) * (1 - k ** 2)
        wall = max(sy - ey, .01); pts = [(ex, ey), (ex + .004 * (q > 0), ey + wall * .30), (ex - .012, ey + wall * .58), (lerpf(ex, sx, .40), ey + wall * .82), (sx, sy)]
        pts += [(sx * k, cy + (sy - cy) * k ** 2.2) for k in (.85, .6, .3, 0)]
        st.append([(x, y, bz(min(1, x / max(ex, .1)))) for x, y in pts])
    # the tail: its corner, its tip, and the face that turns in under it to the rear screen
    st += [[(.606, 1.430, 1.312), (.606, 1.468, 1.325), (.592, 1.500, 1.330), (.555, 1.530, 1.328), (.505, 1.552, 1.325), (.42, 1.556, 1.326), (.28, 1.559, 1.330), (.14, 1.561, 1.333), (0, 1.562, 1.334)],
           [(.570, 1.468, 1.366), (.570, 1.490, 1.384), (.552, 1.510, 1.396), (.510, 1.518, 1.408), (.455, 1.522, 1.416), (.39, 1.526, 1.423), (.27, 1.532, 1.432), (.14, 1.536, 1.438), (0, 1.538, 1.440)],
           [(.562, 1.470, 1.360), (.550, 1.481, 1.370), (.535, 1.487, 1.374), (.50, 1.490, 1.379), (.455, 1.491, 1.384), (.39, 1.493, 1.390), (.27, 1.497, 1.399), (.14, 1.500, 1.404), (0, 1.501, 1.406)],
           [(.560, 1.468, 1.335), (.545, 1.476, 1.335), (.525, 1.481, 1.336), (.49, 1.484, 1.338), (.445, 1.485, 1.342), (.38, 1.487, 1.348), (.265, 1.491, 1.357), (.14, 1.494, 1.362), (0, 1.495, 1.364)]]
    T = np.stack([A(r, float) for r in st], 1); n = T.shape[1]
    S = lofted(T, [*range(12), 12, 12.6, 13, 13.4, 14, 15], np.arange(9), (0, 1.2, .4), 360, 120)
    from vehicles import skim
    q = lambda n, a, b, g: L[n][a:b][(L[n][a:b, 2] > g)]
    hold = [q("roof_lo", 4, -3, -9), STRIP, WS_TOP, L["spoil"][L["spoil"][:, 0] > 0]] ; hold = [np.atleast_2d(h) for h in hold]
    mid = [np.c_[STRIP[:, 0] * k, STRIP[:, 1] + h, STRIP[:, 2]] for k, h in ((0, .009), (.35, .008), (.7, .005))]  # its crown, from the published height
    hold = hold[:-1] + mid + hold[-1:]
    w = np.concatenate([np.full(len(hold[0]), 1.), np.full(len(hold[1]), 1.), np.full(len(WS_TOP), .5), np.full(120, 1.), np.full(len(hold[-1]), .1)])
    once("roof", S, lambda: told("roof", *skim.fit(S, np.vstack(hold), w, outlines("over_side", ("side", "mint", "studr", "anta", "studf"), (0, 1.3, .3), lambda P: P[:, 2] > -.42), hold=.15, stiff=1e-2, centre=("v1",))))
    return Skin(S)
lerpf = lambda a, b, t: a + (b - a) * t
if __name__ == "__main__":
    import pickle
    H = Heap(); full = lambda s, i=0.: s.cut(s.box(), gap=0, inset=i, depth=.002)
    for f, s in (("paint", band()), ("paint", bonnet(band())), ("tint", house()), ("roof", roof()), ("trim", front_bumper()), ("trim", rear_bumper())): H.put("body", f, full(s))
    pickle.dump(dict(H), open(WORK / "body.pkl", "wb")); print({k: sum(len(m[2]) for m in v) for k, v in H.items()})
