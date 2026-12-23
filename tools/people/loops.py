"""Loops out of long captures. Needs numpy and scipy only."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro
smooth = lambda t: t*t*(3-2*t)


def window(x, way, fps, lo, hi, pad, least=0., climb=0.):
    """Where a long capture comes back to the same pose moving the same way. `x` is (frames, joints, 3) with the walk
    taken out, `way` the hips with it in. Returns how far apart the ends are in metres, and the first and last frame of
    the best loop of lo to hi seconds. `pad` frames lie before it, to blend with. A walk must get on by `least` metres
    and stairs by `climb` metres of height, down if negative."""
    n = x.shape[1]; x = gaussian_filter1d(x, 1, axis=0, mode='nearest'); f = np.concatenate([x, np.gradient(x, axis=0)*fps*.25], 1).reshape(len(x), -1)
    T = len(f); lo, hi = int(lo*fps), min(int(hi*fps), T-1-pad); best = (np.inf, 0, T-1)
    for a in range(pad, max(T-lo, pad+1), 2):
        b = np.arange(a+lo, min(a+hi, T-1)+1)
        if len(b):
            go = way[b]-way[a]; d = np.sqrt(((f[b]-f[a])**2).sum(1)/n)+9*(np.hypot(go[:, 0], go[:, 2]) < least)+9*(climb != 0)*(go[:, 1]*np.sign(climb) < abs(climb))
            k = int(d.argmin()); best = min(best, (float(d[k]), a, int(b[k])))
    return best


def close(q, k):
    """Quaternions (frames, 4) whose end is turned onto their start, the gap shared out over the last k frames. Nothing
    slows down for it, as it would if those frames were drawn toward the first."""
    gap = (Ro.from_quat(q[0])*Ro.from_quat(q[-1]).inv()).as_rotvec(); q = q.copy()
    q[-k:] = (Ro.from_rotvec(gap*smooth(np.linspace(0, 1, k+1))[1:, None])*Ro.from_quat(q[-k:])).as_quat(); return q
