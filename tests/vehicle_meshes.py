"""Check the exported meshes, including the ones a game actually opens."""
import json
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from vehicles import far, pack


def area(v, f):
    a, b, c = v[f].transpose(1, 0, 2)
    return np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2


def read(path):
    meshes = {}
    for part, finish, v, n, f, seen in far.rows(path):
        key = part, finish
        assert np.isfinite(v).all() and np.isfinite(seen).all(), (path, key)
        assert len(f) and len(np.unique(f)) == len(v), (path, key)
        assert np.all(area(v, f) > 1e-11), (path, key, "collapsed triangle")
        assert np.allclose(np.linalg.norm(n, axis=1), 1, atol=1e-4), (path, key, "bad normal")
        meshes[key] = v, f
    return meshes


def fixtures():
    # Two points coalesce when exported as float32. A third is unused.
    v = np.array([[2, 1, 0], [2 + 1e-9, 1, 0], [0, 1, 0], [2, 0, 0], [3, 1, 0]])
    n = np.tile([0., 0., 1.], (5, 1))
    n[1] = 0
    f = np.array([[0, 1, 3], [0, 2, 3]])
    uv, shade = v[:, :2], np.arange(5) / 5
    row = "gate", "enamel", v, n, f, uv, shade, uv
    clean = pack.compact(row)
    assert clean[4].tolist() == [[0, 1, 2]]
    for index in (2, 3, 5, 6, 7):
        assert np.array_equal(clean[index], row[index][[0, 2, 3]])
    for invalid in (f[:0], f[:1]):
        try:
            pack.compact((*row[:4], invalid, *row[5:]))
        except ValueError as e:
            assert "gate_enamel" in str(e), e
        else:
            raise AssertionError("exported empty gate")

    # A small painted hatch, a stalk and a custom-named signal on an invented van.
    v = np.array([[0, 1, 0], [.04, 1, 0], [.04, 1.04, 0], [0, 1.04, 0]], np.float32)
    f = np.array([[0, 1, 2], [0, 2, 3]], np.uint32)
    sheet = {"finishes": {"coat": {"kind": "paint"}, "rod": {"kind": "trim"}, "signal": {"kind": "lamp"}}}
    source = [("gate", m, v, -n[:4].astype(np.float32), f, np.ones(4, np.float32)) for m in sheet["finishes"]]
    for order in (source, source[::-1]):
        made = far.plain(order, sheet, keep=["gate_rod"])
        assert len(made) == 3 and all(len(row[4]) == 2 for row in made), "lost a hatch, stalk or lamp"
    assert [r[1] for r in far.large(source, .1, {"signal"})] == ["signal"]
    assert [r[1] for r in far.large(source, .1, {"signal"}, ["gate_rod"])] == ["rod", "signal"]
    assert np.all(far.slim(source, .001)[0][3][:, 2] > .99), "back of a seam lit as front"
    # One finish for a tyre touching the ground and a bar above the van.
    both = np.vstack(((v - [0, 1, 0]) * 9, v + [0, .13, 0])).astype(np.float32)
    joined = ("gate", "rod", both, np.tile(source[1][3], (2, 1)), np.vstack((f, f + 4)), np.ones(8))
    made = far.plain([source[0], joined], sheet)
    bars = next(r for r in made if r[1] == "rod")
    assert bars[2][bars[4], 1].max() > 1.12, "lost a roof bar sharing the tyre finish"


fixtures()
for folder in sorted((root / "assets/cars").iterdir()):
    if not folder.is_dir(): continue
    looks = json.loads((folder / "sheet.json").read_text())["finishes"]
    body = read(folder / "body.glb.bin")
    if (folder / "cabin.glb.bin").exists(): read(folder / "cabin.glb.bin")
    medium = read(folder / "far.glb.bin")
    plain = read(folder / "plain.glb.bin")
    count = lambda meshes: sum(len(f) for v, f in meshes.values())
    assert count(plain) < count(medium) * 0.32, folder
    roof = max(v[:, 1].max() for (_, finish), (v, _) in medium.items() if looks[finish]["kind"] in ("paint", "glass"))
    for key, (v, f) in medium.items():
        kind = looks[key[1]]["kind"]
        if kind == "trim" and v[:, 1].max() > roof + 0.075:
            w, t = plain[key]
            assert (w[t, 1].max(axis=1) > roof).sum() >= (v[f, 1].max(axis=1) > roof).sum(), (folder, key, "lost roof bars")
        if kind in ("paint", "glass", "lamp"):
            w, t = plain[key]
            assert area(w, t).sum() >= area(v, f).sum() * 0.75, (folder, key, "missing panel")
    for part in {p for p, m in body if p.startswith("wheel-")}:
        for meshes in (medium, plain):
            wheel = np.vstack([v for (p, m), (v, f) in meshes.items() if p == part])
            assert abs(wheel[:, 1].min()) < 0.03, (folder, part, "floating wheel")
    print(folder.name, count(body), count(medium), count(plain))
print("PASS vehicle meshes")
