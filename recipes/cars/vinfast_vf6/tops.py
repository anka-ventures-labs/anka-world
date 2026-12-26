"""Windscreen, roof and pillars as one sheet, the side glass, and the tail glass with the fins beside it.
The outline of the roof comes from the side views of two cars without rails, its cross-section from the front view."""
from kit import *
from vehicles.sheet import Sheet, resample

L = LINES
# The middle of the car from the foot of the windscreen to the edge of the spoiler: (y, z) of the outline seen from the side.
SPINE = A([(1.082, -1.170), (1.103, -1.128), (1.238, -.892), (1.370, -.652), (1.467, -.440), (1.519, -.275), (1.556, 0), (1.573, .30), (1.574, .60), (1.560, 1.05), (1.530, 1.36), (1.496, 1.57), (1.457, 1.725)])


# The gap beside the tail gate, from the roof down between the fin and the pillar: met in the side view and a rear view.
GAP = A([(.542, 1.475, 1.367), (.627, 1.381, 1.445), (.648, 1.273, 1.566), (.655, 1.236, 1.640)])
CORNER = (.530, 1.437, 1.635)      # of the spoiler


def outward_from(S, inside):
    if ((S.P - inside) * S.N).sum(1).mean() < 0: S.sign = -S.sign; S.grid()
    return S


def table(rows, bu, bv, nu=200, nv=90):
    """A sheet through rows of places: u from row to row, v along each."""
    from scipy.interpolate import PchipInterpolator
    T = A(rows, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=2).mean(1))]; t /= t[-1]; s = np.linspace(0, 1, T.shape[1])
    f = PchipInterpolator(t, T, axis=0)

    def init(u, v):
        out = np.empty((len(u), 3)); uu, i = np.unique(u, return_inverse=True); G = f(uu); vv, j = np.unique(v, return_inverse=True); return PchipInterpolator(s, G, axis=1)(vv)[i, j]
    return Sheet(bu, bv, init, nu, nv)


def edge():
    """The upper edge of the side windows' chrome, from its front tip over the doors, on past its rear tip down to the fin."""
    q = L["top"][::-1]; return np.vstack([q[:-3], [(.660, 1.282, 1.480)], GAP[2:]])


def ditch():
    """Where the screen's side edge goes on over the roof as the joint beside it. The front view gives its height over the doors."""
    return np.vstack([[(.726, 1.093, -1.030)], L["ws_s"][::-1][16:], [(.574, 1.500, -.17), (.567, 1.514, .02), (.562, 1.519, .30), (.558, 1.512, .62), (.551, 1.496, 1.00), GAP[0], CORNER]])


def roof():
    spine = resample(np.c_[np.zeros(len(SPINE)), SPINE], 400); e, s = resample(edge(), 400), resample(ditch(), 400); at = lambda q, k: A([np.interp(k * 399, np.arange(400), q[:, i]) for i in range(3)])
    # Which place on the edge and on the joint belongs to which on the spine: foot to foot, header to header, tail to tail.
    on = lambda q: (lambda z: np.interp(z, q[:, 2], np.linspace(0, 1, 400))); ce, cs, cc = on(e), on(s), on(spine)
    kc = A([0, cc(-.43), cc(-.12), cc(.35), cc(1.0), 1.0]); ke = A([0, ce(-.20), ce(.02), ce(.42), ce(1.02), 1.0]); ks = A([0, cs(-.322), cs(-.04), cs(.38), cs(.98), 1.0])
    rows = []
    for k in np.linspace(0, 1, 34):
        c, j, q = at(spine, k), at(s, np.interp(k, kc, ks)), at(e, np.interp(k, kc, ke)); w = np.linspace(0, 1, 15)[:, None]
        inner = c + (j - c) * np.c_[w, w**2.5, w**2.0]; d = inner[-1] - inner[-2]; d /= np.linalg.norm(d); t = np.linspace(0, 1, 8)[1:, None]; g = np.clip(k / .30, 0, 1); n = np.linalg.norm(q - j)
        # From the joint to the chrome a rounded shoulder: it leaves along the roof and arrives steeply.
        h = np.clip((k - .84) / .16, 0, 1); bend = (j + (q - j) * .5 * (1 - g) + d * n * .72 * g) * (1 - h) + (j + [.047, -.043, .005]) * h      # the fin's round, from the rear view
        out = j * (1 - t) ** 2 + bend * 2 * t * (1 - t) + q * t**2; rows.append(np.vstack([inner, out]))
    return outward_from(table(rows, np.linspace(0, 1, 19), [0, .18, .36, .5, .6, .68, .75, .82, .88, .94, 1], 300, 130), A([0, .8, .3]))


def rim(B, n=900):
    """The wall's upper edge, from the middle of the tail to the middle of the nose. Everything above stands on it."""
    return B.eval(np.linspace(B.gu[0], B.gu[-1], n), np.full(n, B.gv[-1]))


def side(top):
    lo = top[(top[:, 2] < 1.67) & (top[:, 2] > -.84)][::-1]; hi = np.vstack([edge()[:-1], [(.655, 1.256, 1.61), (.656, 1.248, 1.66)]])
    a, b = resample(lo, 400), resample(hi, 400); z = np.r_[np.linspace(-.829, -.60, 8), np.linspace(-.55, 1.645, 40)]
    at = lambda q, z: np.stack([np.interp(z, q[:, 2], q[:, i]) for i in range(3)], -1)
    # The front tip is a point; rows there run up the pillar.
    rows = [at(a, z) * (1 - t) + at(b, z) * t + np.outer(np.full(len(z), 4 * t * (1 - t)), [.016, .004, 0]) * np.clip((at(b, z) - at(a, z))[:, 1:2] / .3, 0, 1) for t in np.linspace(0, 1, 9)]
    S = table(rows, np.linspace(0, 1, 6), np.linspace(0, 1, 34), 60, 300)
    return outward_from(S, A([0, 1.2, .3]))


def tail(top):
    """The gate's upper half: the glass and its black frame, from the lid's edge up to the spoiler's underside."""
    lo = top[:int(np.argmax(top[:, 2] < 1.70))]; hi = A([(0, 1.440, 1.668), (.2, 1.438, 1.662), (.4, 1.428, 1.640), (.50, 1.424, 1.636), (.545, 1.416, 1.632)])
    a, b = resample(lo, 40), resample(hi, 40)
    # Glass mirrors every wobble of the edges it is hung between: both as one even bow across the car, the lower one within 1 mm of its edge, for 8 mm off it stood out of the paint.
    for q, n in ((a, 4), (b, 3)): x = q[:, 0] / q[-1, 0]; m = np.stack([x ** (2 * i) for i in range(n)], 1); q[:, 1:] = m @ np.linalg.lstsq(m, q[:, 1:], rcond=None)[0]
    rows = [a * (1 - t) + b * t + np.outer(np.full(40, 4 * t * (1 - t)), [0, .010, .014]) for t in np.linspace(0, 1, 7)]
    return outward_from(table(rows, np.linspace(0, 1, 5), np.linspace(0, 1, 9), 50, 90), A([0, 1.1, .8]))


def hood(top):
    """From the light bar's upper edge back to the windscreen, between the shut lines. Its middle is the outline seen from the side."""
    mid = A([(0, .777, -2.098), (0, .800, -2.075), (0, .845, -2.022), (0, .905, -1.925), (0, .9465, -1.838), (0, .977, -1.738), (0, 1.005, -1.63), (0, 1.036, -1.485), (0, 1.068, -1.28), (0, 1.082, -1.170)])
    c = int(np.argmin(np.linalg.norm(top - L["hood_s"][-1], axis=1))); d = int(np.argmin(np.linalg.norm(top - L["hood_s"][0], axis=1))); front, s = top[c:][::-1], top[d:c + 1][::-1]; mid[0] = front[0]; back = A([(0, 1.082, -1.170), (.25, 1.084, -1.158), (.5, 1.086, -1.105), (.66, 1.090, -1.03), (.722, 1.095, -.985)])
    side_ = np.vstack([s, [(.722, 1.097, -1.05), back[-1]]])
    f, b, m, r = resample(front, 41), resample(back, 41), resample(mid, 41), resample(side_, 41); g = np.linspace(0, 1, 41)
    # A Coons patch between the four edges, with the middle's crown carried outwards.
    U, V = np.meshgrid(g, g, indexing="ij"); U, V = U[..., None], V[..., None]
    P = (1 - U) * f[None] + U * b[None] + (1 - V) * m[:, None] + V * r[:, None] - ((1 - U) * (1 - V) * f[0] + (1 - U) * V * f[-1] + U * (1 - V) * b[0] + U * V * b[-1])
    crown = (m - (f[0] + (b[0] - f[0]) * g[:, None]))[:, None]; bow = (r - (f[-1] + (b[-1] - f[-1]) * g[:, None]))[:, None]
    P = P + 0 * crown + (.022 * np.sin(np.pi * U) * np.sin(np.pi * V) * [0, 1, 0])
    kv = np.r_[np.linspace(0, .75, 5), .87, .94, 1]; S = table(P, np.r_[0, .06, .16, .32, .5, .68, .84, .94, 1], kv, 200, 200)
    # The patch passes its edges and is otherwise as calm as they allow.
    Q = P[::2, ::2]; held = np.zeros(Q.shape[:2]) + .004; held[[0, -1]] = 1; held[:, -1] = 1; held[:, 0] = .12; S.fit(Q.reshape(-1, 3), held.ravel(), stiff=2e-3, centre=("v0",), rounds=5); return outward_from(S, A([0, .5, -1.4]))


if __name__ == "__main__":
    import pickle, cv2
    from skins import band
    from seen import grid
    H = Heap(); B, _ = band(); q = rim(B)
    for S, f in ((B, "paint"), (roof(), "paint"), (side(q), "tint"), (tail(q), "rearscreen"), (hood(q), "paint")): H.put("body", f, grid(S))
    print({k: (m[0].min(0).round(2).tolist(), m[0].max(0).round(2).tolist(), len(m[2])) for k, ms in H.items() for m in ms[:1]})
    ims = []
    for v in sys.argv[2:]:
        im, k = paint(H, CAMS[v], 900); ph = cv2.resize(cv2.imread(f"big/{v}.jpg"), (im.shape[1], im.shape[0])); ims.append(np.hstack([im, ph]))
    cv2.imwrite(sys.argv[1], np.vstack(ims))
