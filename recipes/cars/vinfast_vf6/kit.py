"""What every step of this car shares: measured data, the list of finished meshes, mirroring, and a quick picture without Godot."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATUM = HERE.parents[2]
sys.path[:0] = [str(ATUM / "tools")]
import numpy as np
from vehicles.photos import Camera

A = np.array
MEASURED = Path(os.environ.get("MEASURED", HERE / "measured"))
WORK = Path(os.environ.get("WORK", "."))
ASSET = Path(os.environ.get("ASSET", WORK / "asset"))
AXLE = 2.730 / 2
TYRE = 19 * .0254 + 2 * .235 * .45      # 235/45 R19
load = lambda n: json.loads((MEASURED / (n + ".json")).read_text())
MARKS = {k: A(v) for k, v in load("points").items()}
LINES = {k: A(v) for k, v in load("lines").items()}
VIEWS = load("centred")
CAMS = {k: Camera(q["c"], q["size"]) for k, q in VIEWS.items()}


class Heap(dict):
    """{(part, finish): [mesh, ...]}. Build the right side, `put` makes the left."""

    def put(s, part, finish, *meshes, mirror=True):
        for m in meshes:
            if m is None or not len(m[2]): continue
            m = tuple(np.asarray(q) for q in m[:3]); s.setdefault((part, finish), []).append(m)
            if mirror:
                other = lambda n: n[:-1] + "l" if n.endswith(("-fr", "-rr")) else n
                v, n, f = m; s.setdefault((other(part), other(finish)), []).append((v * [-1, 1, 1], n * [-1, 1, 1], f[:, ::-1]))


def outward(m):
    """A closed mesh with its outside out, by the sign of its volume."""
    v, n, f = m[:3]; p = v - v.mean(0)
    if np.einsum("ij,ij->", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])) < 0: f = f[:, ::-1]
    if np.einsum("ij,ij->", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f[:, 0]]) < 0: n = -n
    return v, n, f


COLOUR = dict(paint=(.45, .47, .50), clad=(.13, .13, .14), black=(.02, .02, .025), within=(.02, .02, .02), trim=(.13, .13, .135), net=(.06, .06, .065), chrome=(.85, .85, .87), letters=(.85, .85, .87), windscreen=(.05, .07, .08), tint=(.03, .04, .05), rearscreen=(.03, .04, .05), lens=(.25, .27, .3), drl=(.95, .95, .95), beam=(1, 1, 1), tail=(.6, .03, .03), brake=(.7, .05, .05), rubber=(.05, .05, .05), rim=(.75, .75, .77), rimdark=(.04, .04, .045), metal=(.4, .4, .4), mirror=(.6, .65, .7), white=(.8, .8, .8))


def paint(meshes, camera, wide=1000, light=(-.3, .8, -.5)):
    """A shaded picture by sorting triangles: rough, but it needs nothing. meshes: {(part, finish): [mesh]}. Returns the picture and its scale."""
    import cv2
    k = wide / camera.size[0]; h = int(camera.size[1] * k); im = np.full((h, wide, 3), 200, np.uint8); T, C, D = [], [], []
    L = A(light, float); L /= np.linalg.norm(L)
    for (part, finish), ms in meshes.items():
        c = A(COLOUR.get(finish, (.5, .3, .5) if not finish.startswith("turn") else (.9, .5, .1)))
        for m in ms:
            v, n, f = m[:3]; q, z = camera.project(v); a = v[f].mean(1); g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-12
            look = a - camera.place; look /= np.linalg.norm(look, axis=1)[:, None]; on = ((g * look).sum(1) < 0) & (z[f].min(1) > .05)
            nn = n[f].mean(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
            r = look - 2 * (look * nn).sum(1)[:, None] * nn; sky = np.clip(r[:, 1] * 3 + .5, 0, 1) * (.35 + .65 * np.clip(r[:, 1], 0, 1))
            s = .35 + .65 * np.clip(nn @ L, 0, 1); gl = .28 if finish in ("paint", "black", "windscreen", "tint", "rearscreen", "chrome", "lens") else .05
            col = np.clip(c * s[:, None] + gl * sky[:, None], 0, 1)
            T.append((q[f][on] * k * 16).astype(np.int32)); C.append((col[on] * 255)[:, ::-1]); D.append(z[f][on].mean(1))
    T, C, D = np.concatenate(T), np.concatenate(C), np.concatenate(D)
    for i in np.argsort(-D): cv2.fillConvexPoly(im, T[i], C[i].tolist(), cv2.LINE_8, 4)
    return im, k
