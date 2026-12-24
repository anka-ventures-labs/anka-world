"""Two arms for first-person hands, out of a rigged person: cut off below the shoulder, smoothed, with bones that a game can bend.

    GODOT=/path/to/godot python3 tools/weapons/hands.py tools/weapons/hands.json SOURCES assets/hands [person ...]

    python3 tools/weapons/hands.py measured tools/weapons/hand_poses.json addons/anka_world/weapons/holds.json

The second line hands the poses that hand_poses.py measured from photographs to the addon.

SOURCES holds the files that the recipe names, by their own names. For each person it writes a folder with arms.glb.bin (one skinned mesh of
both arms), arms.json (joints, and points on the inside of the hand that touch what is held) and three pictures: colour, normal and surface
(red: how rough, green: how much of it is skin, blue: how open it lies). `weapons/hands.gd` reads them.

Godot reads the FBX, so Blender is not needed. The left arm is the right one mirrored, pictures too: twice the texels for the same size.
Needs numpy, scipy and Pillow.
"""

import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
ARM = ["UpperArm", "Forearm", "Twist1", "Twist2", "Hand"] + [f"Finger{f}{j}" for f in range(5) for j in range(3)]
UP = [-1, 0, 1, 1, 1] + [k for f in range(5) for k in (4, 5 + f * 3, 6 + f * 3)]  # which bone each hangs on
WIDE, HIGH, SPLIT = 1024, 2048, 690  # the picture, and the row where the hand ends and the sleeve begins

READ = """extends SceneTree
func _initialize():
	var a := OS.get_cmdline_user_args()
	var doc := FBXDocument.new()
	var state := FBXState.new()
	if doc.append_from_file(a[0], state) != OK: return quit(1)
	var scene := doc.generate_scene(state)
	var seen: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	var rig: Skeleton3D = scene.find_children("*", "Skeleton3D", true, false)[0]
	var out := {"bones": [], "binds": [], "surfaces": {}}
	for i in rig.get_bone_count(): out.bones.append([rig.get_bone_name(i), row(rig.get_bone_global_rest(i))])
	for i in seen.skin.get_bind_count():
		var bone := seen.skin.get_bind_bone(i)
		out.binds.append([bone if bone >= 0 else rig.find_bone(seen.skin.get_bind_name(i)), row(seen.skin.get_bind_pose(i))])
	for i in seen.mesh.get_surface_count():
		var s := seen.mesh.surface_get_arrays(i)
		out.surfaces[seen.mesh.surface_get_material(i).resource_name] = {"v": flat(s[0]), "uv": flat(s[4]), "bone": Array(s[10]), "weight": Array(s[11]), "f": Array(s[12])}
	FileAccess.open(a[1], FileAccess.WRITE).store_string(JSON.stringify(out, "", true, true))
	scene.free()
	quit()
func row(t: Transform3D) -> Array:
	return [t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x, t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y, t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z]
func flat(points) -> Array:
	var out := []
	for p in points:
		for i in (3 if p is Vector3 else 2): out.append(p[i])
	return out
"""


def unit(a):
    a = np.asarray(a, float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def read(fbx):
    """Corners, weights and joints of a person's body as they are at rest, turned to look to -Z."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "project.godot").write_text("config_version=5\n")
        (Path(tmp) / "read.gd").write_text(READ)
        godot = os.environ.get("GODOT", "godot")
        # It complains about pictures that are not where the maker had them. They are read here.
        subprocess.run([godot, "--headless", "--path", tmp, "--script", "res://read.gd", "--", str(Path(fbx).resolve()), f"{tmp}/out.json"], capture_output=True)
        raw = json.loads((Path(tmp) / "out.json").read_text())
    square = lambda r: np.vstack([np.reshape(r, (3, 4)), [0, 0, 0, 1]])
    rest = np.array([square(r) for _, r in raw["bones"]])
    names = [n.removeprefix("Bip01 ") for n, _ in raw["bones"]]
    skin = next(s for n, s in raw["surfaces"].items() if n.endswith("body"))
    v = np.c_[np.reshape(skin["v"], (-1, 3)), np.ones(len(skin["v"]) // 3)]
    bone, weight = np.reshape(skin["bone"], (len(v), -1)), np.reshape(skin["weight"], (len(v), -1))
    of = np.array([b for b, _ in raw["binds"]])
    to = np.array([rest[b] @ square(r) for b, r in raw["binds"]])
    there = np.einsum("vk,vkij,vj->vi", weight, to[bone], v)[:, :3]
    turn = np.array([-1.0, 1, -1])
    return dict(names=names, at=rest[:, :3, 3] * turn, v=there * turn, uv=np.reshape(skin["uv"], (-1, 2)), bone=of[bone], weight=weight, f=np.reshape(skin["f"], (-1, 3))[:, ::-1])  # Godot winds the other way round


def arm(z, cut):
    """The right arm: places welded, uv by corner, and a weight for each of its bones. Cut off square at `cut` of the way down the upper arm."""
    at = {n: z["at"][z["names"].index("R " + n)] for n in ("UpperArm", "Forearm", "Hand")}
    for f in range(5):
        for j in range(3):
            at[f"Finger{f}{j}"] = z["at"][z["names"].index(f"R Finger{f}" + (str(j) if j else ""))]
    w = np.zeros((len(z["v"]), len(ARM)))
    mine = np.zeros(len(z["v"]))
    for k in range(z["bone"].shape[1]):
        for i, (b, x) in enumerate(zip(z["bone"][:, k], z["weight"][:, k])):
            n = z["names"][b]
            if n.startswith("R ") and n[2:] in ("UpperArm", "Forearm", "Hand") or n.startswith("R Finger"):
                n = n[2:] + ("0" if n.startswith("R Finger") and len(n) == 9 else "")
                mine[i] += x
            else:
                n = "UpperArm"
            w[i, ARM.index(n)] += x
    f = z["f"][(mine[z["f"]] > 0.3).all(1)]
    # Weld by place. A seam of the picture stays a seam: uv belongs to the corner of a triangle.
    _, first, inv = np.unique(np.round(z["v"], 5), axis=0, return_index=True, return_inverse=True)
    v, w, t, f = z["v"][first], w[first], z["uv"][f], inv.ravel()[f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    v, w, t, f = clip(v, w, t[ok], f[ok], at["UpperArm"] + (at["Forearm"] - at["UpperArm"]) * cut, unit(at["Forearm"] - at["UpperArm"]))
    return v, w / w.sum(1, keepdims=True), t, f, at


def clip(v, w, t, f, place, way):
    """Keeps what lies beyond a plane."""
    d = (v - place) @ way
    v, w, new, F, T = list(v), list(w), {}, [], []
    for tri, uv in zip(f, t):
        row = []
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            if d[a] >= 0:
                row.append((a, uv[k]))
            if (d[a] >= 0) != (d[b] >= 0):
                s = d[a] / (d[a] - d[b])
                key = (min(a, b), max(a, b))
                if key not in new:
                    new[key] = len(v)
                    v.append(v[a] + (v[b] - v[a]) * s), w.append(w[a] + (w[b] - w[a]) * s)
                row.append((new[key], uv[k] + (uv[(k + 1) % 3] - uv[k]) * s))
        for k in range(1, len(row) - 1):
            F.append([row[0][0], row[k][0], row[k + 1][0]]), T.append([row[0][1], row[k][1], row[k + 1][1]])
    F, T = np.array(F), np.array(T)
    used, inv = np.unique(F, return_inverse=True)
    return np.array(v)[used], np.array(w)[used], T, inv.reshape(-1, 3)


def smooth(v, w, t, f):
    """Every triangle into four, by Loop's rule, and then so that the corners there were stay where they were: fingers do not get thinner."""
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    edge, inv, count = np.unique(e, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    far = np.zeros((len(edge), 2), int)
    seen = np.zeros(len(edge), int)
    for i, o in zip(inv, np.r_[f[:, 2], f[:, 0], f[:, 1]]):
        far[i, min(seen[i], 1)] = o
        seen[i] += 1
    inner = count == 2
    n = np.zeros(len(v))
    np.add.at(n, edge.ravel(), 1)
    rim = np.zeros(len(v), bool)
    rim[edge[~inner].ravel()] = True
    beta = np.where(n > 3, 3 / (8 * np.maximum(n, 1)), 3 / 16)

    def old(x):
        near = np.zeros_like(x)
        np.add.at(near, edge[:, 0], x[edge[:, 1]]), np.add.at(near, edge[:, 1], x[edge[:, 0]])
        out = x * (1 - n * beta)[:, None] + near * beta[:, None]
        side = np.zeros_like(x)
        np.add.at(side, edge[~inner][:, 0], x[edge[~inner][:, 1]]), np.add.at(side, edge[~inner][:, 1], x[edge[~inner][:, 0]])
        return np.where(rim[:, None], x * 0.75 + side * 0.125, out)

    def new(x):
        mid = (x[edge[:, 0]] + x[edge[:, 1]]) / 2
        return np.where(inner[:, None], mid * 0.75 + (x[far[:, 0]] + x[far[:, 1]]) / 8, mid)

    aim = v.copy()
    for _ in range(4):
        aim += (v - old(aim)) * 0.8
    m = inv.reshape(3, -1).T + len(v)
    faces = np.vstack([np.c_[f[:, 0], m[:, 0], m[:, 2]], np.c_[m[:, 0], f[:, 1], m[:, 1]], np.c_[m[:, 2], m[:, 1], f[:, 2]], m])
    h = (t + np.roll(t, -1, 1)) / 2
    uv = np.vstack([np.stack(c, 1) for c in ((t[:, 0], h[:, 0], h[:, 2]), (h[:, 0], t[:, 1], h[:, 1]), (h[:, 2], h[:, 1], t[:, 2]), (h[:, 0], h[:, 1], h[:, 2]))])
    return np.vstack([old(aim), new(aim)]), np.vstack([old(w), new(w)]), uv, faces


def finer(v, w, t, f, longest):
    """Splits only the edges that are longer than `longest` metres, for a rounder outline where the triangles are large: the back of the hand, the
    cuff. The new corners are rounded as in smooth(), the old ones stay."""
    v4, w4, _, _ = smooth(v, w, t, f)
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    edge, inv = np.unique(e, axis=0, return_inverse=True)  # in the order smooth() has them
    inv = inv.ravel().reshape(3, -1).T
    long = np.linalg.norm(v[edge[:, 0]] - v[edge[:, 1]], axis=1) > longest
    # Only where both sides agree is a mid point a new corner; a triangle with one or two of them is cut to fit.
    name = np.full(len(edge), -1)
    name[long] = np.arange(long.sum()) + len(v)
    V = np.vstack([v, v4[len(v):][long]])
    W = np.vstack([w, w4[len(v):][long]])
    F, T = [], []
    for tri, uv, m in zip(f, t, inv):
        mid = [name[k] for k in m]
        half = [(uv[k] + uv[(k + 1) % 3]) / 2 for k in range(3)]
        n = sum(k >= 0 for k in mid)
        if n == 0:
            F.append(tri), T.append(uv)
        elif n == 3:
            for a, b, c in (((tri[0], uv[0]), (mid[0], half[0]), (mid[2], half[2])), ((mid[0], half[0]), (tri[1], uv[1]), (mid[1], half[1])),
                    ((mid[2], half[2]), (mid[1], half[1]), (tri[2], uv[2])), ((mid[0], half[0]), (mid[1], half[1]), (mid[2], half[2]))):  # fmt: skip
                F.append([a[0], b[0], c[0]]), T.append([a[1], b[1], c[1]])
        else:
            # Round the triangle with its mid points, as a fan from a corner that makes no flat piece.
            ring = []
            for k in range(3):
                ring.append((tri[k], uv[k]))
                if mid[k] >= 0:
                    ring.append((mid[k], half[k]))
            first = next(k for k, r in enumerate(ring) if r[0] in mid)
            ring = ring[first:] + ring[:first]
            for k in range(1, len(ring) - 1):
                F.append([ring[0][0], ring[k][0], ring[k + 1][0]]), T.append([ring[0][1], ring[k][1], ring[k + 1][1]])
    return V, W, np.array(T), np.array(F)


def normals(v, f):
    n = np.zeros_like(v)
    np.add.at(n, f, np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:, None])
    return unit(n)


def frames(at, v, w):
    """For each bone a frame: +Y along it, +Z to where it bends, so that a turn about +X closes a finger on either hand."""
    wrist, first, last = at["Hand"], at["Finger10"], at["Finger40"]
    palm = unit(np.cross(first - wrist, last - wrist))
    if np.dot(palm, at["Finger02"] - (wrist + first + last) / 3) < 0:
        palm = -palm  # the thumb is on the side of the palm
    out, tips = {}, {}

    def put(name, y, z):
        y = unit(y)
        z = unit(z - y * np.dot(z, y))
        out[name] = np.c_[np.cross(y, z), y, z]

    elbow = np.cross(at["Forearm"] - at["UpperArm"], wrist - at["Forearm"])
    inside = np.cross(elbow, at["Forearm"] - at["UpperArm"])
    put("UpperArm", at["Forearm"] - at["UpperArm"], inside)
    put("Forearm", wrist - at["Forearm"], np.cross(elbow, wrist - at["Forearm"]))
    # The two in the forearm look the way the palm does at rest, so half and all of the hand's roll can be given to them.
    for k, share in (("Twist1", 0.4), ("Twist2", 0.8)):
        at[k] = at["Forearm"] + (wrist - at["Forearm"]) * share
        out[k] = out["Forearm"].copy()
    put("Hand", (at["Finger20"] + at["Finger10"] + at["Finger30"]) / 3 - wrist, palm)
    for f in range(5):
        j = [at[f"Finger{f}{k}"] for k in range(3)]
        own = v[w[:, ARM.index(f"Finger{f}2")] > 0.6]
        way = unit(j[2] - j[1])
        tips[f] = j[2] + way * ((own - j[2]) @ way).max()
        for k, (a, b) in enumerate(zip(j, j[1:] + [tips[f]])):
            # A thumb bends towards the root of the little finger.
            bend = palm if f else (last + palm * 0.015) - j[1]
            put(f"Finger{f}{k}", b - a, bend)
    return out, tips, palm


def twist(v, w, at):
    """The skin of the forearm is shared out along it, so that a hand turns over without wringing the sleeve."""
    a, b = at["Forearm"], at["Hand"]
    s = np.clip((v - a) @ (b - a) / np.dot(b - a, b - a), 0, 1)
    fore = w[:, 1].copy()
    k1, k2 = np.clip(s / 0.4, 0, 1), np.clip((s - 0.4) / 0.4, 0, 1)
    w[:, 1], w[:, 2], w[:, 3] = fore * (1 - k1), fore * (k1 - k2), fore * k2
    return w


def touching(v, n, w, at, frame, tips):
    """Points on the inside of the hand, each with the bone it goes with, its place and direction in that bone's frame and how deep the flesh
    behind it is. They tell the game when a finger touches."""
    out = []
    main = w.argmax(1)
    for name in ARM[4:]:
        b = ARM.index(name)
        local, way = (v - at[name]) @ frame[name], n @ frame[name]
        if name == "Hand":
            long = np.linalg.norm(at["Finger20"] - at["Hand"])
            # A grid on the palm, from the heel to the roots of the fingers.
            inside = (w[:, b] + w[:, [5, 8, 11, 14, 17]].sum(1) > 0.8) & (way[:, 2] > 0.2)
            across = np.dot(at["Finger10"] - at["Finger40"], frame[name][:, 0])
            goals = [(x * across + np.dot(at["Finger20"] - at["Hand"], frame[name][:, 0]), y * long) for y in (0.12, 0.3, 0.45, 0.6, 0.75, 0.88, 1.0) for x in (-0.6, -0.36, -0.12, 0.12, 0.36, 0.6)]
        else:
            f, j = int(name[-2]), int(name[-1])
            end = at[f"Finger{f}{j + 1}"] if j < 2 else tips[f]
            long = np.linalg.norm(end - at[name])
            inside = (w[:, b] > 0.55) & (way[:, 2] > 0.0)
            wide = np.abs(local[inside, 0]).max() if inside.any() else 0.008
            goals = [(0, 0.55 * long)] + [(x * wide, y * long) for y in (0.2, 0.5, 0.8) for x in (-0.75, 0, 0.75)]  # the first is the pad
            if f == 0 and j < 2:  # the ball of the thumb and the fork behind it
                inside = w[:, b] > 0.4
                goals = [(x * wide, y * long) for y in (0.3, 0.6, 0.9) for x in (-0.9, -0.3, 0.3, 0.9)]
        used = set()

        def put(k, out_way):
            depth = local[k, 2] + (0.012 if name == "Hand" else 0.0)
            out.append([b, *np.round(local[k], 5).tolist(), *np.round(out_way, 4).tolist(), round(float(max(depth, 0.004)), 5)])

        for goal in goals:
            far = np.hypot(local[:, 0] - goal[0], local[:, 1] - goal[1]) + ~inside * 1.0
            k = int(far.argmin())
            if far[k] < 0.012 and k not in used:
                used.add(k)
                put(k, way[k])
        if name[-1] == "2":  # and the very end of a finger, looking ahead
            put(int((local[:, 1] - (w[:, b] < 0.55) * 1.0).argmax()), np.array([0.0, 0.8, 0.6]))
    return out


# --- the pictures


def crops(uv):
    """Where the hand and the sleeve lie in the source's picture, as shares: two islands, one above the other."""
    mid = uv.mean(1)
    # The hand is the lower one. The empty row between them is the widest gap.
    rows = np.sort(np.r_[uv[..., 1].min(1), uv[..., 1].max(1)])
    marks = [(b - a, (a + b) / 2) for a, b in zip(rows, rows[1:]) if 0.78 < (a + b) / 2 < 0.9 and not ((uv[..., 1].min(1) < (a + b) / 2) & (uv[..., 1].max(1) > (a + b) / 2)).any()]
    line = max(marks)[1]
    hand = mid[:, 1] > line
    boxes = []
    for part, (wide, high) in ((hand, (WIDE, SPLIT)), (~hand, (WIDE, HIGH - SPLIT))):
        low, top = uv[part].reshape(-1, 2).min(0) - 0.003, uv[part].reshape(-1, 2).max(0) + 0.003
        boxes.append([low[0], low[1], top[0], top[1]])
    return hand, boxes


def lay(uv, hand, boxes):
    out = np.zeros_like(uv)
    for part, box, (top, high) in ((hand, boxes[0], (0, SPLIT)), (~hand, boxes[1], (SPLIT, HIGH - SPLIT))):
        p = (uv[part] - box[:2]) / (np.array(box[2:]) - box[:2])
        out[part] = np.stack([p[..., 0], (top + p[..., 1] * high) / HIGH], -1)
    return out


def sheet(path, boxes):
    im = Image.open(path).convert("RGB")
    out = Image.new("RGB", (WIDE, HIGH))
    for box, top, high in ((boxes[0], 0, SPLIT), (boxes[1], SPLIT, HIGH - SPLIT)):
        px = [box[0] * im.width, box[1] * im.height, box[2] * im.width, box[3] * im.height]
        out.paste(im.resize((WIDE, high), Image.LANCZOS, box=px), (0, top))
    return np.asarray(out).astype(np.float32) / 255


def cells(shape, size, seed):
    """Fine lines round small fields, as skin has them. 0 in a line, 1 in a field."""
    rng = np.random.default_rng(seed)
    h, w = shape
    n = int(h * w / size**2)
    from scipy.spatial import cKDTree

    p = rng.random((n, 2)) * [h, w]
    y, x = np.mgrid[0:h, 0:w]
    d = cKDTree(p).query(np.c_[y.ravel(), x.ravel()], k=2)[0]
    return np.clip((d[:, 1] - d[:, 0]) / size * 1.6, 0, 1).reshape(h, w).astype(np.float32)


def pictures(person, files, boxes, out):
    colour, bump, shine = (sheet(files[k], boxes) for k in ("colour", "normal", "specular"))
    grey = colour @ np.array([0.3, 0.59, 0.11], np.float32)
    # Skin by its hue: red over green over blue. Below the split only what the recipe allows.
    r, g, b = colour[..., 0], colour[..., 1], colour[..., 2]
    skin = np.clip((r - b) / np.maximum(r, 0.05) * 4 - person.get("skin", 0.8), 0, 1)
    skin = ndimage.gaussian_filter(ndimage.median_filter(skin, 5), 2)
    skin[SPLIT:] = 0
    # The relief the photograph itself shows, finer than the source's own normal map holds: wrinkles and threads are darker than what lies round them.
    fine = ndimage.gaussian_filter(grey, 0.8) - ndimage.gaussian_filter(grey, 4.0)
    fine /= max(float(np.std(fine)), 1e-4)
    height = np.clip(fine, -3, 3) * np.where(skin > 0.5, person.get("wrinkles", 0.55), person.get("threads", 0.35))
    # Fields of skin about 0.8 mm wide. STAND-IN for a scan of skin.
    pores = cells((SPLIT, WIDE), 4.5, 3)
    pores = np.vstack([pores, np.zeros((HIGH - SPLIT, WIDE), np.float32)])
    height += pores * skin * person.get("pores", 0.5)
    n = bump * 2 - 1
    if person.get("green_down", True):
        n[..., 1] *= -1
    n[..., 0] -= ndimage.sobel(height, 1) / 8 * 0.9
    n[..., 1] += ndimage.sobel(height, 0) / 8 * 0.9
    n[..., 2] = np.maximum(n[..., 2], 0.25)
    n = unit(n)
    spec = ndimage.gaussian_filter(shine.mean(-1), 0.7)
    nails = np.clip((spec - 0.22) * 6, 0, 1) * skin
    rough = np.where(skin > 0.5, 0.6 - 0.55 * spec + (1 - pores) * 0.05, person.get("cloth", 0.92) - 0.9 * spec)
    rough = rough * (1 - nails) + 0.32 * nails
    open_ = np.clip(1 + (ndimage.gaussian_filter(grey, 2) - ndimage.gaussian_filter(grey, 14)) * 1.6, 0.55, 1)
    tint = np.array(person.get("tint", [1, 1, 1]), np.float32)
    # The photographs are bright, as if skin threw back nearly all light. Lighter skin gives back about a third to a half of it, by its colour.
    # What they show of folds and veins is brought out as much as the light of the photograph had flattened it.
    broad = ndimage.gaussian_filter(colour, (18, 18, 0))
    colour = np.where(skin[..., None] > 0.5, np.clip(broad + (colour - broad) * person.get("contrast", 1.5), 0, 1) * np.array(person.get("shade", [0.86, 0.8, 0.78]), np.float32), colour * tint)
    colour *= 1 + (pores[..., None] - 0.6) * 0.035 * skin[..., None]
    save = lambda a, name, q: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / name, "WEBP", quality=q, method=6)
    save(colour, "colour.webp.bin", person.get("quality", 84))
    save(n / 2 + 0.5, "normal.webp.bin", 82)
    save(np.stack([rough, skin, open_], -1), "surface.webp.bin", 72)


# --- the file


def write(path, v, n, t, uv, w, f, rest, up, names):
    """One skinned mesh. `rest` is a 4x4 for each bone in the mesh's space."""
    top = np.argsort(-w, 1)[:, :4]
    share = np.take_along_axis(w, top, 1)
    share[share < 0.004] = 0
    share /= share.sum(1, keepdims=True)
    top[share == 0] = 0
    parts, views, reads = [], [], []

    def put(a, kind, of, target=None):
        raw = a.tobytes()
        raw += b"\0" * (-len(raw) % 4)
        views.append(dict(buffer=0, byteOffset=sum(map(len, parts)), byteLength=len(raw), **({"target": target} if target else {})))
        parts.append(raw)
        reads.append(dict(bufferView=len(views) - 1, componentType=of, count=len(a) if kind != "SCALAR" else a.size, type=kind))
        if kind == "VEC3" and target:
            reads[-1].update(min=a.min(0).tolist(), max=a.max(0).tolist())
        return len(reads) - 1

    F = np.float32
    look = dict(POSITION=put(v.astype(F), "VEC3", 5126, 34962), NORMAL=put(n.astype(F), "VEC3", 5126, 34962), TANGENT=put(t.astype(F), "VEC4", 5126, 34962))
    look["TEXCOORD_0"] = put(uv.astype(F), "VEC2", 5126, 34962)
    look["JOINTS_0"] = put(top.astype(np.uint8), "VEC4", 5121, 34962)
    look["WEIGHTS_0"] = put(share.astype(F), "VEC4", 5126, 34962)
    faces = put(f.astype(np.uint16).ravel(), "SCALAR", 5123, 34963)
    binds = put(np.array([np.linalg.inv(m).T for m in rest]).astype(F).reshape(-1, 16), "MAT4", 5126)
    nodes = []
    for i, name in enumerate(names):
        local = rest[i] if up[i] < 0 else np.linalg.inv(rest[up[i]]) @ rest[i]
        kids = [k for k, u in enumerate(up) if u == i]
        nodes.append(dict(name=name, matrix=local.T.ravel().tolist(), **({"children": kids} if kids else {})))
    nodes.append(dict(name="Arms", mesh=0, skin=0))
    doc = dict(asset=dict(version="2.0", copyright="Microsoft Rocketbox, MIT License, Copyright (c) 2020 Microsoft. Changed: tools/weapons/hands.py"), scene=0,
        scenes=[dict(nodes=[i for i, u in enumerate(up) if u < 0] + [len(names)])], nodes=nodes, meshes=[dict(name="Arms", primitives=[dict(attributes=look, indices=faces)])],
        skins=[dict(joints=list(range(len(names))), inverseBindMatrices=binds)], buffers=[dict(byteLength=sum(map(len, parts)))], bufferViews=views, accessors=reads)  # fmt: skip
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    blob = b"".join(parts)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def tangents(v, n, uv, f):
    a, b = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    p, q = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
    det = p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]
    det = np.where(np.abs(det) < 1e-14, 1e-14, det)[:, None]
    along, down = (a * q[:, 1:] - b * p[:, 1:]) / det, (b * p[:, :1] - a * q[:, :1]) / det
    size = np.linalg.norm(np.cross(a, b), axis=1, keepdims=True)
    T, B = np.zeros_like(v), np.zeros_like(v)
    np.add.at(T, f, (unit(along) * size)[:, None]), np.add.at(B, f, (unit(down) * size)[:, None])
    T = unit(T - n * (T * n).sum(1, keepdims=True))
    # glTF's second axis goes up the picture, the rows of uv go down.
    return np.c_[T, np.where((np.cross(n, T) * -B).sum(1) >= 0, 1.0, -1.0)]


def make(name, person, sources, out):
    files = {}
    for k, row in person["files"].items():
        files[k] = Path(sources) / Path(row["path"]).name
        held = hashlib.sha256(files[k].read_bytes()).hexdigest()
        if held != row["sha256"]:
            raise SystemExit(f"{files[k]} is not the file that the recipe was written for: {held}")
    z = read(files["model"])
    eyes = (z["at"][z["names"].index("LEye")] + z["at"][z["names"].index("REye")]) / 2
    v, w, t, f, at = arm(z, person.get("cut", 0.2))
    v, w, t, f = smooth(v, w, t, f)
    v, w, t, f = finer(v, w, t, f, person.get("longest", 0.0085))
    w = np.maximum(w, 0)
    w = twist(v, w / w.sum(1, keepdims=True), at)
    frame, tips, palm = frames(at, v, w)
    n = normals(v, f)
    touch = touching(v, n, w, at, frame, tips)
    hand, boxes = crops(t)
    uv = lay(t, hand, boxes)
    # One corner for each place and picture point.
    key = np.c_[f.ravel(), np.round(uv.reshape(-1, 2) * 1e5)].astype(int)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    of, uv, f = f.ravel()[first], uv.reshape(-1, 2)[first], inv.reshape(-1, 3)
    v, n, w = v[of], n[of], w[of]
    tan = tangents(v, n, uv, f)
    V, N, T, U, S, F, rest, up, names = [], [], [], [], [], [], [], [], []
    flip = np.array([-1.0, 1, 1])
    for side, (letter, mirror) in enumerate((("R", 1), ("L", flip))):
        V.append(v * mirror), N.append(n * mirror), U.append(uv)
        T.append(np.c_[tan[:, :3] * mirror, tan[:, 3] * (1 if side == 0 else -1)])
        S.append(np.hstack([w, w * 0] if side == 0 else [w * 0, w]))
        F.append((f if side == 0 else f[:, ::-1]) + side * len(v))
        for k, bone in enumerate(ARM):
            m = np.eye(4)
            m[:3, 3] = at[bone] * mirror
            b = frame[bone].copy()
            if side:
                b = b * flip[:, None]
                b[:, 0] = -b[:, 0]  # a mirrored frame would be left-handed. Bending stays a positive turn, since X is Y x Z on both
                b[:, 0] = np.cross(b[:, 1], b[:, 2])
            m[:3, :3] = b
            rest.append(m), up.append(UP[k] + side * len(ARM) if UP[k] >= 0 else -1), names.append(bone + "." + letter)
    out = Path(out) / name
    out.mkdir(parents=True, exist_ok=True)
    write(out / "arms.glb.bin", np.vstack(V), np.vstack(N), np.vstack(T), np.vstack(U), np.vstack(S), np.vstack(F), rest, up, names)
    # For the game, right side only: the left is its mirror. Metres, in each bone's own frame.
    row = lambda p: np.round(p, 5).tolist()
    told = dict(source=person.get("title", name), shoulder=row(at["UpperArm"] - eyes), tips=[round(float(np.linalg.norm(tips[k] - at[f"Finger{k}2"])), 5) for k in range(5)], touch=touch)
    (out / "arms.json").write_text(json.dumps(told, separators=(",", ":")) + "\n")
    pictures(person, files, boxes, out)
    print(name, len(np.vstack(F)), "triangles,", len(np.vstack(V)), "corners,", len(touch), "points that touch,", sum(p.stat().st_size for p in out.iterdir()) // 1024, "KB")
    return dict(at=at, frame=frame, tips=tips)


def measured(poses, holds):
    """What hands.gd needs of hand_poses.json goes into holds.json, so that the addon stands alone."""
    holds, told = Path(holds), json.loads(Path(poses).read_text())
    kept = json.loads(holds.read_text())
    kept["measured"] = {}
    for name, h in told["holds"].items():
        row = dict(hand=h["hand"], photographs=h["photographs"] if isinstance(h["photographs"], int) else len(h["photographs"]), bones=h["bones"], count=h["count"])
        if h.get("stand_in"):
            row["stand_in"] = h["stand_in"]
        if "index" in h:
            row["index"] = {k: v["bend"] for k, v in h["index"].items()}
        if h.get("lies"):
            row["lies"] = {k: h["lies"][k] for k in "xyz"}
            if h["lies"].get("edge") == "ESTIMATE":  # which way round its shaft or edge the hand is, no photograph says
                row["turns"] = True
        if h.get("wrist"):
            row["wrist"] = [h["wrist"]["bend"], h["wrist"]["side"]]
        kept["measured"][name] = row
    lines = []
    for key, value in kept.items():
        flat = lambda v: json.dumps(v, ensure_ascii=False)
        if isinstance(value, dict):
            value = "{\n" + ",\n".join(f"\t\t{flat(k)}: {flat(v)}" for k, v in value.items()) + "\n\t}"
        else:
            value = flat(value)
        lines.append(f"\t{flat(key)}: {value}")
    holds.write_text("{\n" + ",\n".join(lines) + "\n}\n")
    print(len(kept["measured"]), "measured holds")


def main(recipe, sources, out, *only):
    if recipe == "measured":
        return measured(sources, out)
    recipe = json.loads(Path(recipe).read_text())
    for name, person in recipe["people"].items():
        if not only or name in only:
            make(name, person, sources, out)


if __name__ == "__main__":
    main(*sys.argv[1:])
