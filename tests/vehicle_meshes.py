"""Exercise the vehicle writer with seams, daylight and float32 collapse, then audit the fleet."""
import json
from pathlib import Path
import struct
import tempfile

import numpy as np
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from vehicles import far, pack


def fixture(path):
    # v[4] rounds onto v[3]. Only the latter belongs to a sound face.
    v = np.array([[1., 0, 0], [0, 0, 0], [0, 0, 1], [2, 1, 0], [2 + 1e-9, 1, 0]])
    f = np.array([[0, 3, 2], [0, 3, 4]])
    n = np.tile([0., 0., 1.], (5, 1))
    n[4] = 0.
    seam = np.arange(35).reshape(5, 7) / 35.
    seen = np.arange(5) / 5.
    day = seam[:, :2] ** 2
    counts = {}
    pack.glb([("door", "paint", v, n, f, seam, seen, None),
              ("room", "trim", v, n, f, None, seen, day)], path, {"doors": 1}, counts=counts)
    assert counts == {"door_paint": 1, "room_trim": 1}
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20 + size])
    assert doc["asset"]["extras"] == {"doors": 1}
    kept = [0, 2, 3]
    for i, (_, _, p, _, tri, shade) in enumerate(far.rows(path)):
        np.testing.assert_array_equal(tri, [[0, 2, 1]])
        np.testing.assert_array_equal(p, v[kept])
        np.testing.assert_allclose(shade, seen[kept], atol=.002)
        attrs = doc["meshes"][i]["primitives"][0]["attributes"]

        def values(name):
            a = doc["accessors"][attrs[name]]
            offset = 28 + size + doc["bufferViews"][a["bufferView"]]["byteOffset"]
            return np.frombuffer(raw, far.TYPES[a["componentType"]], a["count"] * far.WIDE[a["type"]], offset).reshape(a["count"], -1)

        if i == 0:
            for name, k in [("TEXCOORD_0", 0), ("TEXCOORD_2", 3), ("TEXCOORD_3", 5)]:
                np.testing.assert_allclose(values(name), seam[kept, k:k+2])
            np.testing.assert_allclose(values("COLOR_0")[:, 1] / 255., seam[kept, 2], atol=.002)
        else:
            np.testing.assert_allclose(values("COLOR_0")[:, 1:3] / 255., np.sqrt(day[kept]), atol=.002)


def lamps():
    # Two small lamps sharing one finish and an opaque lens. No added geometry.
    v = np.array([[.5, 0., 0.], [.6, 0., 0.], [.5, .1, 0.]])
    v = np.vstack([v, v * [-1, 1, 1], v + [1, 0, 0]])
    f = np.arange(9).reshape(3, 3)
    n = np.tile([0., 0., 1.], (9, 1))
    body = [("body", "tail", v[:6], n[:6], f[:2], np.ones(6))]
    copy = [("far", "plastic", v, n, f, None, np.ones(9), None)]
    sheet = {"finishes": {"tail": {"kind": "lamp"}}}
    kept = far.keep_lamps(copy, body, sheet)
    assert {m: len(t) for _, m, _, _, t, *_ in kept} == {"plastic": 1, "tail": 2}
    assert far.keep_lamps(kept, body, sheet) is kept
    assert far.keep_lamps(copy, [], sheet) is copy
    # One name, a missing left lamp, the other still there.
    right = ("far", "tail", v[:3], n[:3], f[:1], None, np.ones(3), None)
    left = ("far", "plastic", v[3:6], n[3:6], f[:1], None, np.ones(3), None)
    assert far.missing_lamps(body, [left, right], sheet) == {"tail": [False]}
    pair = far.keep_lamps([left, right], body, sheet)
    assert len(pair) == 1 and len(pair[0][4]) == 2 and not far.missing_lamps(body, pair, sheet)


def audit():
    paths = sorted(p for kind in ("cars", "bikes") for p in (Path("assets") / kind).glob("*/*.glb.bin"))
    assert paths
    for path in paths:
        for group, finish, v, n, f, _ in far.rows(path):
            a, b, c = v[f].transpose(1, 0, 2)
            key = (path, group, finish)
            assert len(f) and (np.linalg.norm(np.cross(b-a, c-a), axis=1) > 2e-11).all(), key
            assert len(np.unique(f)) == len(v), key
            assert np.allclose(np.linalg.norm(n, axis=1), 1., atol=1e-4), key
    for path in paths:
        if path.name != "far.glb.bin":
            continue
        whole, sheet, _ = far.folder(path.parent)
        for level in (path, path.with_name("mid.glb.bin")):
            assert level.exists(), level
            missing = far.missing_lamps(whole, far.rows(level), sheet)
            assert not missing, (level, missing)
    print(f"{len(paths)} vehicle meshes, all faces and corners checked")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        fixture(Path(tmp) / "fixture.glb")
    lamps()
    audit()
