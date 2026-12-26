"""Fit a sheet to outlines as well as points.

A roof seen from the side or a wing seen from behind has no mark on it that two photographs
share, but its outline against the background is sharp. Each short piece of an outline, with
its camera, makes a plane that the body touches somewhere and never crosses.

    planes = skim.planes(camera, pixels, within)      # `within`: a pixel that lies on the body
    miss = skim.fit(sheet, points, planes=[planes, ...], weight=..., stiff=...)
"""

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl

from .photos import dense


def planes(camera, pixels, within, n=60, where=None):
    """One plane for each of `n` steps along an outline: (from, normal pointing off the body, along it).

    where(points) -> bool keeps an outline to the part of the sheet that makes it."""
    p = dense(pixels, n)
    a, b = camera.sight(p), camera.sight(p + np.gradient(p, axis=0) / np.linalg.norm(np.gradient(p, axis=0), axis=1)[:, None])
    m = np.cross(a, b)
    m /= np.linalg.norm(m, axis=1)[:, None]
    m *= -np.sign(m @ camera.sight([within])[0])[:, None]
    return dict(at=camera.place, off=m, ray=a, along=np.cross(m, a), where=where)


def touch(s, q, wide=0.02, both=True, soft=0.002):
    """How far the sheet stands out past each plane of `q`, which of its samples do so as shares
    [planes, samples], and 1, or -1 where that was on the car's other side: a sheet is half a car.
    All samples within about `soft` of the outermost count, so that a small push cannot make the
    touching place jump."""
    best = None
    for way in (1, -1) if both else (1,):
        P = s.P * [way, 1, 1]
        w = P - q["at"]
        depth = q["ray"] @ w.T
        side = np.abs(q["along"] @ w.T) / np.maximum(depth, 0.1) * np.median(depth)
        out = np.where((side < wide) & (depth > 0), q["off"] @ w.T, -9.0)
        if q["where"] is not None:
            out[:, ~q["where"](P)] = -9.0
        row = (out, out.max(1), np.full(len(out), way))
        if best is None:
            best = row
        else:
            k = row[1] > best[1]
            best = tuple(np.where(k[:, None] if a.ndim > 1 else k, a, b) for a, b in zip(row, best))
    out, top, way = best
    share = np.where(out > top[:, None] - 6 * soft, np.exp((out - top[:, None]) / soft), 0)
    return top, sp.csr_matrix(share / share.sum(1, keepdims=True)), way


def fit(s, points=(), weight=1.0, planes=(), hold=1.0, stiff=1e-2, centre=(), rounds=10, reach=0.3):
    """Push a sheet in or out, square to itself, until it passes the points and just touches the
    planes. It should start near, with its edges where they belong: Sheet.fit does that. Moving
    only outwards or inwards, it cannot fold up where an outline says little.

    hold: what a plane weighs beside a point of weight 1, one number or one per outline. reach: a
    plane further off than this, in metres, is left out. centre: as in Sheet.fit.
    Returns the miss of the points and of each outline, in metres (outlines: + stands out too far)."""
    X = np.asarray(points, float).reshape(-1, 3)
    w = np.broadcast_to(np.asarray(weight, float), len(X))
    n = s.nu * s.nv
    net = np.arange(n).reshape(s.nu, s.nv)
    edge = dict(u0=net[:2], u1=net[:-3:-1], v0=net[:, :2].T, v1=net[:, :-3:-1].T)
    gu, gv = np.meshgrid(s.g(s.tu, s.nu), s.g(s.tv, s.nv), indexing="ij")
    C, N = s.C.copy(), s.frame(gu.ravel(), gv.ravel())[2]
    eye = sp.identity(n, format="csr")
    held = sp.csr_matrix((n, n))
    for c in centre:
        on, beside = edge[c]
        N[on, 0] = 0
        N[beside] = N[on]
        held = held + 1e4 * len(s.U) * ((eye[on] - eye[beside]).T @ (eye[on] - eye[beside]))
    count = len(X) + sum(len(q["off"]) for q in planes)
    fair = sum(sp.diags(N[:, a]) @ s.fair @ sp.diags(N[:, a]) for a in range(3)) * stiff * count / len(s.U)
    pull = sum(N[:, a] * (s.fair @ C[:, a]) for a in range(3)) * stiff * count / len(s.U)
    each = [hold] * len(planes) if np.isscalar(hold) else hold
    h = np.zeros(n)
    for turn in range(rounds):
        # Short steps: which sample touches a plane changes as the sheet moves.
        slow = 0.03 * count / n * 0.6**turn
        M, r = fair + held + slow * eye, slow * h - pull

        def add(R, m, d, g):
            nonlocal M, r
            T = sum(sp.diags(m[:, a]) @ R @ sp.diags(N[:, a]) for a in range(3))
            M = M + T.T @ sp.diags(g) @ T
            r = r + T.T @ (g * (d - (m * (R @ C)).sum(1)))

        if len(X):
            u, v, _d = s.foot(X)
            m = s.frame(u, v)[2]
            add(s.row(u, v), m, (m * X).sum(1), w)
        for q, g in zip(planes, each):
            out, share, way = touch(s, q)
            ok = np.abs(out) < reach
            if ok.any():
                m = q["off"][ok]
                add(share[ok] @ s.G, m * np.c_[way[ok], np.ones((ok.sum(), 2))], m @ q["at"], np.full(ok.sum(), float(g)))
        h = sl.spsolve(M.tocsc(), r)
        s.C = C + h[:, None] * N
        s.grid()
    miss = s.foot(X)[2] if len(X) else np.zeros(0)
    return miss, [np.where(np.abs(o := touch(s, q)[0]) < reach, o, np.nan) for q in planes]
