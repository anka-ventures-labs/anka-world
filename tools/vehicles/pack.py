"""Finished meshes into one GLB: joined, shaded where closed in, and thinned.

    write({(part, finish): [(v, n, f) or (v, n, f, uv), ...]}, "out.glb",
          shade=dict(reach=0.7, ground=[-0.95, -2.3, 0.95, 2.35]))

Nodes are named <part>_<finish>. How much of its surroundings each vertex sees
goes into COLOR_0.r. For a room, the square roots of its shares of sky and ground
light go into g and b. Both are traced by Blender (`BLENDER` names the program).
"""

import ctypes
import json
import os
import struct
import subprocess
from pathlib import Path

import meshoptimizer as mo
import numpy as np
from meshoptimizer._loader import lib
from scipy.spatial import cKDTree

from .seams import file as along_gaps

_a = lambda t: np.ctypeslib.ndpointer(t, flags="C")
_n = ctypes.c_size_t
_slim = lib.meshopt_simplifyWithAttributes
_slim.restype = _n
_slim.argtypes = [
    _a(np.uint32),
    _a(np.uint32),
    _n,
    _a(np.float32),
    _n,
    _n,
    _a(np.float32),
    _n,
    _a(np.float32),
    _n,
    ctypes.c_void_p,
    _n,
    ctypes.c_float,
    ctypes.c_uint,
    ctypes.c_void_p,
]


def join(pieces):
    """One mesh with one vertex per place, direction and pattern point."""
    V, N, F, T, o = [], [], [], [], 0
    for piece in pieces:
        v, n, f = piece[:3]
        t = piece[3] if len(piece) > 3 else np.zeros((len(v), 2))
        used, inv = np.unique(f, return_inverse=True)
        V.append(v[used])
        N.append(n[used])
        T.append(t[used])
        F.append(inv.reshape(-1, 3) + o)
        o += len(used)
    v, n, f, t = np.vstack(V), np.vstack(N), np.vstack(F), np.vstack(T)
    mid = np.abs(v[:, 0]) < 2e-4
    v[mid, 0] = 0
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    q = np.c_[np.round(v / 2e-6), np.round(n / 0.002), np.round(t / 1e-5)]
    _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    f = inv.ravel()[f.astype(int)].astype(np.uint32)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v[i].astype(np.float32), n[i].astype(np.float32), f, t[i].astype(np.float32)


def _blender(script, *files, log):
    here = Path(__file__).resolve().parent
    command = [os.environ.get("BLENDER", "blender"), "-b", "--factory-startup", "--python-exit-code", "1"]
    with open(log, "w") as out:
        subprocess.run(
            [*command, "-P", str(here / script), "--", *files],
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )


def _save(raw, path):
    np.savez(path, **{f"{m}.{g}_{k}": a for (g, m), t in raw.items() for k, a in zip("vnf", t)})


def _soften(v, n, a, turn, wide, spread, k):
    """Average a grainy bake with neighbours that face the same way."""
    at = np.c_[v, n * turn]
    d, i = cKDTree(at).query(at, k=min(k, len(v)), distance_upper_bound=wide)
    near = np.isfinite(d)
    w = np.exp(-((np.where(near, d, 0) / spread) ** 2)) * near
    for _ in range(3):
        a = (np.vstack([a, np.zeros((1, a.shape[1]))])[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    return a


def _uncover(v, n, a, hidden, reach=0.12):
    """A corner that sees nothing is inside another part. Nobody looks at it, but
    its triangle reaches out from under that part, and would carry a dark stain
    with it. It takes the shade of the nearest corners in the open that face the
    same way."""
    if hidden.all() or not hidden.any():
        return a
    a = a.copy()
    at = np.c_[v, n * 0.05]
    clear = np.flatnonzero(~hidden)
    d, i = cKDTree(at[clear]).query(at[hidden], k=min(6, len(clear)), distance_upper_bound=reach)
    if d.ndim == 1:
        d, i = d[:, None], i[:, None]
    near = np.isfinite(d)
    w = near / np.maximum(np.where(near, d, 1), 1e-4)
    from_ = a[clear][np.where(near, i, 0)]
    some = near.any(1)
    took = (from_ * w[..., None]).sum(1)[some] / w.sum(1)[some, None]
    a[np.flatnonzero(hidden)[some]] = took
    return a


def openness(raw, tmp, shade, kept=False, covered=0.0):
    """How much of its surroundings each vertex sees. `shade` is occlude.py's plan.
    Corners that see no more than `covered` count as hidden, if it is above 0."""
    if not kept:
        _save(raw, tmp + "-raw.npz")
        Path(tmp + "-open.json").write_text(json.dumps(shade))
        _blender("occlude.py", tmp + "-raw.npz", tmp + "-open.json", tmp + "-open.npz", log=tmp + "-bake.log")
    baked, out = dict(np.load(tmp + "-open.npz")), {}
    for (g, m), (v, n, f, _) in raw.items():
        k = f"{m}.{g}"
        if k not in baked:
            continue
        if covered:
            baked[k] = _uncover(v, n, baked[k][:, None].astype(float), baked[k] <= covered)[:, 0]
        soft = _soften(v, n, baked[k][:, None].astype(float), 0.02, 0.012, 0.006, 12)[:, 0]
        # Only open places are softened: a gap keeps its dark line.
        b = np.clip((baked[k] - 0.45) / 0.15, 0, 1)
        out[g, m] = (baked[k] * (1 - b) + soft * b).astype(np.float32)
    return out


def daylight(raw, shell, plan, tmp, kept=False, hidden={}):
    """Shares of the sky's and the ground's light each vertex gets, by skylit.py.
    `hidden` marks the corners of each part that lie inside another."""
    if not kept:
        _save(raw, tmp + "-raw.npz")
        Path(tmp + "-sky.json").write_text(json.dumps(plan))
        _blender(
            "skylit.py", tmp + "-raw.npz", shell, tmp + "-sky.json", tmp + "-sky.npz", log=tmp + "-sky.log"
        )
    z, out = np.load(tmp + "-sky.npz"), {}
    for (g, m), (v, n, f, _) in raw.items():
        k = f"{m}.{g}"
        if k + "_sky" not in z.files:
            continue
        # The soft shadows of a room are centimetres wide.
        a = np.c_[z[k + "_sky"], z[k + "_ground"]].astype(float)
        if (g, m) in hidden:
            a = _uncover(v, n, a, hidden[g, m])
        out[g, m] = _soften(v, n, a, 0.03, 0.03, 0.012, 24).astype(np.float32)
    return out


def thin(v, n, f, shade, error, turn=0.004, tone=0.0005, flags=0, lock=None):
    """Drop what the eye cannot find. `error` in metres; `turn` weighs directions and
    `tone` the shading, which on light paint shows every triangle it is spread over.
    lock: True for each corner that stays as it is."""
    idx, dst = f.ravel(), np.zeros(f.size, np.uint32)
    a = np.c_[n, shade].astype(np.float32)
    keep = None if lock is None else np.ascontiguousarray(lock, np.uint8)
    r = _slim(
        dst,
        idx,
        len(idx),
        v,
        len(v),
        12,
        a,
        16,
        np.array([turn, turn, turn, tone], np.float32),
        4,
        None if lock is None else keep.ctypes.data,
        3,
        error,
        mo.SIMPLIFY_ERROR_ABSOLUTE | flags,
        None,
    )
    return dst[:r]


# For finishes that mirror: how far they may move, in metres, how much a direction counts, and from how many degrees a centimetre on a bend is a fold. A wheel arch or the corner of a bumper has 2.
# edge: the share of that direction on the rolled edge of a panel and in the dark, which nobody looks at for a reflection. dark: how open a place has to be not to count as that.
MIRROR = dict(error=0.00045, turn=0.2, fold=6.0, edge=0.25, dark=0.25)


def bends(v, n, f):
    """Each edge once, its length, how many degrees the surface turns along it, and the most that it does so at each corner."""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).astype(np.int64), 1), axis=0)
    a, b = e.T
    turn = np.degrees(np.arccos(np.clip((n[a] * n[b]).sum(1), -1, 1)))
    top = np.zeros(len(v))
    np.maximum.at(top, a, turn)
    np.maximum.at(top, b, turn)
    return e, np.linalg.norm(v[a] - v[b], axis=1), turn, top


ROLLED = 15.0      # degrees from one row of corners to the next: no fold, but the rolled edge of a panel


def folds(v, n, f, least=6.0, long=0.014):
    """True for each corner beside a fold: where the surface turns by more than `least` degrees a centimetre along some edge no longer than `long`.
    Thinning spreads what it loses over the area, and the rows of narrow triangles beside a fold have hardly any. So they went first, and large triangles reached across from
    one side to the other: every shoulder and shelf of a tail mirrored in shards. The rolled edge of a panel is no fold."""
    e, far, turn, top = bends(v, n, f)
    on = (far < long) & (turn / np.maximum(far, 1e-4) * 0.01 > least) & (top[e] < ROLLED).all(1)
    out = np.zeros(len(v), bool)
    out[e[on].ravel()] = True
    return out


def mend(v, n, f, i, sharp=0.95):
    """Give corners back their own direction. Thinning can leave a face with
    the direction of the hem or wall beside it, which mirrors as a black
    spike. A shoulder drawn with large triangles turns up to 18 degrees and
    keeps its own. `i` are the kept triangles of v, n; returns (corners,
    normals)."""
    t = i.reshape(-1, 3)
    face = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]).astype(float)
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    face *= np.where((n[t] * face[:, None]).sum((1, 2)) < 0, -1, 1)[:, None]
    wrong = np.argwhere((n[t] * face[:, None]).sum(2) < sharp)
    if not len(wrong):
        return t, n[t]
    near = n[t].copy()
    at = t[wrong[:, 0], wrong[:, 1]]
    want = face[wrong[:, 0]]
    # Ask just inside the triangle, past the rounded edge its corner is on.
    way = v[t[wrong[:, 0]]].mean(1) - v[at]
    far = np.linalg.norm(way, axis=1, keepdims=True)
    d, k = cKDTree(v).query(
        v[at] + way / np.maximum(far, 1e-9) * np.minimum(0.006, far * 0.5),
        k=min(24, len(v)),
        distance_upper_bound=0.008,
    )
    good = np.where(
        np.isfinite(d),
        (n[np.where(np.isfinite(d), k, 0)] * want[:, None]).sum(2) - np.where(np.isfinite(d), d, 0) * 2,
        -2,
    )
    best = good.argmax(1)
    r = np.arange(len(at))
    have = (n[at] * want).sum(1)
    better = good[r, best] > have + 0.01
    lost = np.maximum(good[r, best], have) < 0.75
    fix = np.where(better[:, None], n[np.where(better, k[r, best], 0)], n[at])
    near[wrong[:, 0], wrong[:, 1]] = np.where(lost[:, None], want, fix)
    return t, near


def compact(row):
    """Remove collapsed triangles after rounding to GLB precision. Keep seams and every attribute in step."""
    g, m, v, n, f, uv, seen, day = row
    v = np.asarray(v, np.float32)
    if not len(f):
        raise ValueError(f"{g}_{m}: no triangles")
    if not np.isfinite(v).all() or f.min() < 0 or f.max() >= len(v):
        raise ValueError(f"{g}_{m}: invalid position or index")
    a, b, c = v[f].transpose(1, 0, 2)
    # 10 square micrometres in the metre frame. A collapsed face can also carry a zero normal.
    f = f[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 2e-11]
    if not len(f):
        raise ValueError(f"{g}_{m}: no triangles with area")
    used = np.zeros(len(v), bool)
    used[f] = True
    if not used.all():
        f = (used.cumsum() - 1)[f]
        v, n, uv, seen, day = (x[used] if x is not None else None for x in (v, n, uv, seen, day))
    if not np.allclose(np.linalg.norm(n, axis=1), 1, atol=1e-4):
        raise ValueError(f"{g}_{m}: invalid normal on a visible triangle")
    return g, m, v, n, f, uv, seen, day


def glb(rows, out, extras=None, *, counts=None):
    """One file from rows of (part, finish, v, n, f, uv, shade, daylight); the last three may be None. extras: numbers about the whole of it, for asset.extras.
    Returns its bytes of mesh."""
    data, acc, views, meshes, nodes = bytearray(), [], [], [], []
    mats = sorted({m for _, m, *_ in rows})

    def put(a, target, kind, form, box=False):
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=target))
        data.extend(a.tobytes())
        data.extend(b"\0" * (-len(data) % 4))
        d = dict(
            bufferView=len(views) - 1,
            componentType=form,
            count=a.size if kind == "SCALAR" else len(a),
            type=kind,
        )
        if box:
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        acc.append(d)
        return len(acc) - 1

    for g, m, v, n, f, t, seen, day in map(compact, rows):
        if counts is not None: counts[g + "_" + m] = len(f)
        at = dict(
            POSITION=put(v.astype("<f4"), 34962, "VEC3", 5126, True),
            NORMAL=put(n.astype("<f4"), 34962, "VEC3", 5126),
        )
        if t is not None:
            at["TEXCOORD_0"] = put(t[:, :2].astype("<f4"), 34962, "VEC2", 5126)
            if t.shape[1] == 7:
                # Godot has these two pairs as CUSTOM0.
                at["TEXCOORD_2"] = put(t[:, 3:5].astype("<f4"), 34962, "VEC2", 5126)
                at["TEXCOORD_3"] = put(t[:, 5:7].astype("<f4"), 34962, "VEC2", 5126)
        if seen is not None:
            c = np.repeat((seen * 255).round().astype(np.uint8)[:, None], 4, 1)
            c[:, 3] = 255
            if day is not None:
                c[:, 1:3] = (np.sqrt(np.clip(day, 0, 1)) * 255).round()
            elif t is not None and t.shape[1] > 2:
                c[:, 1] = (np.clip(t[:, 2], 0, 1) * 255).round()
            at["COLOR_0"] = put(c, 34962, "VEC4", 5121)
            acc[-1]["normalized"] = True
        small = len(v) < 65536
        i = put(f.astype("<u2" if small else "<u4").ravel(), 34963, "SCALAR", 5123 if small else 5125)
        meshes.append(
            dict(name=f"{g}_{m}", primitives=[dict(attributes=at, indices=i, material=mats.index(m))])
        )
        nodes.append(dict(name=f"{g}_{m}", mesh=len(meshes) - 1))
    J = dict(
        asset=dict(version="2.0", generator="Atum World vehicles", **(dict(extras=extras) if extras else {})),
        scene=0,
        scenes=[dict(nodes=list(range(len(nodes))))],
        nodes=nodes,
        meshes=meshes,
        materials=[dict(name=m) for m in mats],
        accessors=acc,
        bufferViews=views,
        buffers=[dict(byteLength=len(data))],
    )
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    with open(out, "wb") as file:
        file.write(
            struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data))
            + struct.pack("<I4s", len(j), b"JSON")
            + j
            + struct.pack("<I4s", len(data), b"BIN\0")
            + bytes(data)
        )
    return len(data)


def inside(v, n, a, t, near, reach):
    """The shade of each triangle's corners, read `reach` inside it. Thinning counts by area, so it gives up the narrow row of corners
    beside a dark seam, and the wide triangle that is left would carry the dark far into the open. Returns (corners by 3) shades."""
    way = v[t].mean(1)[:, None] - v[t]
    far = np.linalg.norm(way, axis=2, keepdims=True)
    at = v[t] + way / np.maximum(far, 1e-9) * np.minimum(reach, far * 0.5)
    d, k = cKDTree(np.c_[v, n * 0.02]).query(np.concatenate([at, near * 0.02], 2).reshape(-1, 6), k=min(4, len(v)))
    w = 1 / np.maximum(d, 1e-4)
    return ((a[k] * w).sum(1) / w.sum(1)).reshape(-1, 3)


def write(
    groups,
    out,
    error={},
    usual=0.0002,
    turn={},
    tone={},
    rounded=(),
    mapped=(),
    shade={},
    sun=None,
    kept=False,
    covered=0.0,
    seams={},
    held={},
    mirrors=(),
    tmp="/tmp/pack",
):
    """One GLB. Returns the triangle count of each node.

    error, usual: how far a finish may move, in metres. turn: how much its reflections
    count. tone: how much its baked shading does. rounded: finishes that are curved all over and keep the directions they have.
    mapped: finishes that keep their pattern places. A third column beside u and v goes into COLOR_0.g, four more
    along as they are, into TEXCOORD_2 and 3. sun: `shell` and `plan` for
    skylit.py. kept: use the bakes already beside `tmp`. covered: corners that see no
    more than this are inside another part, and take their shade from their neighbours.
    seams: finishes whose gaps stay narrow however wide the triangles beside them, and how far in their shade is read, as 0.006.
    held: {finish: places}. Corners at these places stay, with the directions they have: for a gently curved panel that was drawn evenly on purpose, whose light thinning would break into shards.
    mirrors: finishes whose reflections somebody looks at, paint and glass. They get MIRROR's error and turn in place of those above, and keep every corner beside a fold. Where a car needs other figures, {finish: dict(edge=1)}.
    """
    raw = {k: join(L) for k, L in sorted(groups.items())}
    shades = openness(raw, tmp, shade, kept, covered)
    hidden = {}
    if covered and sun:
        seen = np.load(tmp + "-open.npz")
        hidden = {(g, m): seen[f"{m}.{g}"] <= covered for g, m in raw if f"{m}.{g}" in seen.files}
    lit = daylight(raw, tmp=tmp, kept=kept, hidden=hidden, **sun) if sun else {}
    rows, count = [], {}
    for (g, m), (v, n, f, t) in raw.items():
        seen = shades.get((g, m))
        lock = cKDTree(held[m]).query(v)[0] < 1e-5 if m in held else None
        way = n
        if m in mirrors:
            rule = {**MIRROR, **(mirrors[m] if isinstance(mirrors, dict) else {})}
            open_ = np.ones(len(v), bool) if seen is None else seen > rule["dark"]
            bent = folds(v, n, f, rule["fold"]) & open_
            lock = bent if lock is None else lock | bent
            way = (n * np.where((bends(v, n, f)[3] < ROLLED) & open_, 1, rule["edge"])[:, None]).astype(np.float32)
        i = thin(
            v,
            way,
            f,
            seen if seen is not None else np.ones(len(v), np.float32),
            rule["error"] if m in mirrors else error.get(m, usual),
            rule["turn"] if m in mirrors else turn.get(m, 0.004),
            tone.get(m, 0.0005),
            lock=lock,
        )
        t_, near = (i.reshape(-1, 3), n[i.reshape(-1, 3)]) if m in rounded else mend(v, n, f, i)
        if lock is not None:
            near = np.where(lock[t_].all(1)[:, None, None], n[t_], near)
        own = inside(v, n, seen, t_, near, seams[m]).ravel() if m in seams and seen is not None else None
        q = np.c_[t_.ravel(), np.round(near.reshape(-1, 3) / 0.002)]
        if own is not None:
            q = np.c_[q, np.round(own / 0.02)]
        _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
        used = t_.ravel()[first]
        rows.append(
            (
                g,
                m,
                v[used],
                near.reshape(-1, 3)[first],
                inv.reshape(-1, 3),
                t[used] if m in mapped else None,
                None if seen is None else seen[used] if own is None else own[first].astype(np.float32),
                lit[g, m][used] if (g, m) in lit else None,
            )
        )
    size = glb(rows, out, counts=count)
    cut = along_gaps(out)  # where paint is beside a gap, for the line that the shader draws there
    print(out, sum(count.values()), "triangles", *(["and", cut[1] - cut[0], "along the gaps"] if cut else []), len(rows), "nodes", round(size / 1e6, 1), "MB")
    return count
