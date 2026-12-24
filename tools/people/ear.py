"""An ear put where the picture has it: it travels round the head and takes the skin along. Needs numpy and scipy, nothing else."""
import numpy as np
from scipy.interpolate import RBFInterpolator


def slid(X, hd, base, away, w, near, up, on, k, ease=(.02, .07)):
    """Both ears sized by k and slid `up` and `on` (forward) metres along the head, round its upright axis. The skin about them comes along over two and a half times that way, or it folds."""
    soft = lambda t: (lambda c: c*c*(3-2*c))(np.clip(t, 0, 1)); axis = lambda P: (lambda s: (P[s][:, 2].min()+P[s][:, 2].max())/2)(hd & (base[:, 1] > base[hd][:, 1].max()-.10)); by, zb, zx = np.hypot(up, on), axis(base), axis(X); Y = X.copy()
    c = np.array([X[near][:, 1].min()+X[near][:, 1].max(), X[near][:, 2].min()+X[near][:, 2].max()])/2; Y[:, 1:] += w[:, None]*(X[:, 1:]-c)*(np.asarray(k)-1); W = Y.copy(); mid = base[near].mean(0); turn = lambda P, z: np.arctan2(np.abs(P[:, 0]), P[:, 2]-z)
    a = turn(base, zb); a0 = np.arctan2(abs(mid[0]), mid[2]-zb); out = np.hypot(base[:, 1]-mid[1], (a-a0)*np.hypot(mid[0], mid[2]-zb)); gone = out*(1-1.2/np.maximum(away, 1.2)); carry = np.where(hd, soft(1-gone/float(np.clip(2.5*by, *ease)))*soft((np.abs(base[:, 0])-.02)/.025), 0)
    for sign in (-1, 1):                                                                    # how far out the head is there without its ear: the skin and the ear keep their distance to it
        half = sign*base[:, 0] > 0; of = np.nonzero((carry > 0) & half)[0]; bare = np.nonzero(hd & half & (away > 1.75) & (out < .14))[0]; A = turn(W, zx); R = np.hypot(W[:, 0], W[:, 2]-zx); f = RBFInterpolator(np.c_[W[bare][:, 1], .08*A[bare]], R[bare], neighbors=60, smoothing=1e-5); at = lambda y, t: f(np.c_[y, .08*t])
        e = np.arctan2(abs(W[near][:, 0].mean()), c[1]-zx); t = e-np.linspace(-1, 1, 201); z = at(np.full(201, c[0]+up), t)*np.cos(t); step = t[np.argmin(np.abs(z-z[100]-on))]-e
        y1, t1 = W[of, 1]+carry[of]*up, A[of]+carry[of]*step; r1 = R[of]+at(y1, t1)-at(W[of, 1], A[of]); Y[of] = np.c_[sign*r1*np.sin(t1), y1, zx+r1*np.cos(t1)]
    return Y
