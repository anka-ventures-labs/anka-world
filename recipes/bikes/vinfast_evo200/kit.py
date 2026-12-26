"""What every step of this scooter shares: cameras, measured lines, the list of finished meshes, and a quick picture through a photograph's camera."""
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ATUM = HERE.parents[2]
sys.path.insert(0, str(ATUM / "tools"))
from vehicles.photos import Camera

A = np.array
WORK = Path(os.environ.get("WORK", "."))
PHOTOS = Path(os.environ.get("PHOTOS", "photos"))
MEASURED = HERE / "measured"
CAMS = {k: Camera(r["c"], r["size"]) for k, r in json.loads((MEASURED / "cameras.json").read_text()).items()}
MARK = {k: A(v) for k, v in json.loads((MEASURED / "marks.json").read_text())["points"].items()}
LINE = {k: A(v["at"]) for k, v in json.loads((MEASURED / "lines.json").read_text()).items()}


def side(pixels, x=0.0, view="right"):
    """The place at x that a pixel of a side picture shows."""
    c = CAMS[view]
    d = c.sight(np.atleast_2d(A(pixels, float)))
    return c.place + d * ((np.broadcast_to(x, len(d)) - c.place[0]) / d[:, 0])[:, None]


class Heap(dict):
    """{(part, finish): [mesh, ...]}. Build the right side, `put` makes the left."""

    def put(s, part, finish, *meshes, mirror=False):
        for m in meshes:
            v, n, f = (np.asarray(q) for q in m[:3])
            # Every triangle winds the way its corners face.
            g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            m = v, n, np.where(((g * n[f].sum(1)).sum(1) < 0)[:, None], f[:, ::-1], f)
            s.setdefault((part, finish), []).append(m)
            if mirror:
                v, n, f = m
                other = finish[:-1] + "l" if finish.startswith("turn-") else finish
                s.setdefault((part, other), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))


SHOWN = {"paint": (40, 190, 240), "black": (38, 38, 38), "gloss": (20, 20, 20), "seat": (60, 55, 50), "rubber": (45, 45, 48), "rim": (55, 55, 55), "metal": (190, 190, 190), "chrome": (235, 235, 235), "tail": (30, 20, 200),
         "beam": (250, 250, 250), "drl": (255, 255, 255), "alloy": (215, 215, 215), "lens": (150, 140, 130), "screen": (110, 140, 130), "seat2": (45, 42, 40), "mat": (48, 48, 50), "reflector": (30, 20, 120), "mirror": (240, 230, 220), "plate": (200, 200, 200), "disc": (150, 160, 165), "groove": (15, 15, 15)}


def sketch(heap, view, out, wide=1100, crop=None):
    """The meshes through a photograph's camera beside it, far triangles first: seconds, and no graphics card. Lines are the drawing's edges."""
    import cv2
    from marks import SIZE
    cam, size = CAMS[view], SIZE[view]
    x0, y0, x1, y1 = crop or (0, 0, *size)
    k = wide / (x1 - x0)
    W, H = wide, round((y1 - y0) * k)
    tris = [(name[1], m[0][m[2]], m[1][m[2]].mean(1)) for name, ms in heap.items() for m in ms]
    corner = np.concatenate([t[1] for t in tris])
    normal = np.concatenate([t[2] for t in tris])
    kind = np.concatenate([np.tile(SHOWN.get(t[0], (60, 140, 250) if t[0].startswith("turn") else (200, 120, 200)), (len(t[1]), 1)) for t in tris])
    group = np.concatenate([np.full(len(t[1]), i) for i, t in enumerate(tris)])
    q, z = cam.project(corner.reshape(-1, 3))
    q, z = ((q.reshape(-1, 3, 2) - [x0, y0]) * k), z.reshape(-1, 3)
    normal *= np.where(((cam.place - corner[:, 0]) * normal).sum(1) < 0, -1, 1)[:, None]
    eye = cam.place / np.linalg.norm(cam.place)
    light = 0.40 + 0.38 * np.clip(normal[:, 1] / np.maximum(np.linalg.norm(normal, axis=1), 1e-9), -0.6, 1) + 0.32 * np.abs(normal @ eye)
    colour = np.clip(kind * light[:, None], 0, 255)
    img, who = np.full((H, W, 3), 225, np.uint8), np.full((H, W), 0, np.uint16)
    p = np.round(q * 16).astype(np.int32)
    for i in np.argsort(-(z.mean(1) + z.max(1)) / 2):
        cv2.fillConvexPoly(img, p[i], colour[i].tolist(), cv2.LINE_8, 4)
        cv2.fillConvexPoly(who, p[i], int(group[i]) + 1, cv2.LINE_8, 4)
    photo = cv2.imread(str(PHOTOS / (view + ".png")))[y0:y1, x0:x1]
    photo = cv2.resize(photo, (W, H), interpolation=cv2.INTER_AREA)
    edge = (who != np.roll(who, 1, 0)) | (who != np.roll(who, 1, 1))
    over = photo.copy()
    over[edge] = (0, 0, 255) if view != "quarter" else (255, 80, 0)
    page = np.hstack([photo, img, over]) if W < H * 1.4 else np.vstack([np.hstack([photo, img]), np.hstack([over, cv2.addWeighted(photo, 0.5, img, 0.5, 0)])])
    cv2.imwrite(str(out), page, [cv2.IMWRITE_JPEG_QUALITY, 88])


def asked(*usual):
    """The photographs to sketch beside: those named on the command line, none for `none`, or the usual ones."""
    return [v for v in sys.argv[1:] if v != "none"] if len(sys.argv) > 1 else usual


def pair(**seen):
    """The place on the right half that pictures of either side show: pair(right=(x, y), quarter=(x, y)). left, quarter, white and yellow show the
    left half of what is symmetrical, unless the pixel comes with a third number, 1. Prints when the sight lines pass each other by more than 6 mm."""
    M, b, rows = np.zeros((3, 3)), np.zeros(3), []
    for v, p in seen.items():
        k = A([1.0 if v in ("right", "green", "cover") or len(p) > 2 else -1.0, 1, 1])
        d, o = CAMS[v].sight([p[:2]])[0] * k, CAMS[v].place * k
        m = np.eye(3) - np.outer(d, d)
        M += m
        b += m @ o
        rows.append((m, o))
    X = np.linalg.solve(M, b)
    miss = max(np.linalg.norm(m @ (X - o)) for m, o in rows) * 1000
    if miss > 6: print("  pair", seen, X.round(3), f"{miss:.0f} mm apart")
    return X
