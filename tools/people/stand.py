"""Somebody who stands about and moves as a real person did: visitors at a lookout, a queue, people talking.

    BLENDER=... python3 tools/people/stand.py RECIPE.json SOURCES OUT

The recipe names the person's files and the recorded motions (each with its SHA-256) below SOURCES:

    "files": {"model": {...}, "body": {...}, "head": {...}, "hair": {...}},
    "motions": {"look": {"path": "...", "sha256": "..."}, "picture": {...}},
    "holds": {"in": "picture", "hand": "R", "size": [0.147, 0.072, 0.008]}      # a telephone, or leave it out

`holds` is a thing that both hands hold up in the middle of the motion `in`: wide from hand to hand, high and thick. It stays in `hand` from then on, whose
fingers keep the grip that this motion begins with.

    "walk": {"start": {...}, "on": {...}, "stop": {...}}                         # for who also walks, or leave it out

These three are recorded with the way that they go: `start` begins in the stance and ends where `on` begins, `on` ends as it began, one step with each foot
or more, and `stop` goes on from there to the stance. The motions keep that way, so the feet stay where they are set down, and the sheet says for every
frame how far it has gone. `people/walking.gd` puts them together.

`seat`, 0.45 say, is how high somebody is to sit whose motions were recorded on another chair: the hips go there and the knees bend, the feet stay.

The first motion's first frame is the stance. All must begin and end in it, as Rocketbox's do, or nearly: then any may follow any. The tool says
how far they are from it, and leads them over in half a second.
Writes OUT/standing.glb.bin, the mesh in that stance on the ground, facing -Z, with four bones for each corner; OUT/standing.webp.bin, its picture;
OUT/standing.motion.bin, half floats, for each frame and bone a turn (x, y, z, w) and a way (x, y, z, 0) from the stance; and OUT/standing.json, which says what is where.
`people/standing.gd` draws it, and `people/visitors.gd` puts several on the ground.
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from people import seat
from vehicles import pack

RATE = 12
# Steps are quicker than gestures.
STEPS = 15
# How far apart two motions of a walk may be where one follows the other.
JOIN = np.radians(12)
# Seconds in which a motion that begins or ends a little off the stance comes from it and goes back to it.
EASE = 0.5
# Bones that are too small to be seen moving from three metres hand their corners to the next one up.
SMALL = ("Eye", "Jaw", "Lip", "Tongue", "Mouth", "Masseter", "Caninus", "Cheek", "Eyebrow", "Nose", "Nub", "Toe0")


def motions(files, tmp):
    out = Path(tmp) / "motion.npz"
    script = Path(__file__).resolve().parent / "read_motion.py"
    command = [os.environ.get("BLENDER", "blender"), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--", str(out)]
    subprocess.run(command + [str(f) for f in files], check=True, stdout=subprocess.DEVNULL)
    return dict(np.load(out))


def fewer(names, parent, weight):
    """Only bones that move something, and no more than four for each corner. Returns (kept bones, for each corner four of them, their shares)."""
    weight = weight.astype(float)
    for i in reversed(range(len(names))):
        if parent[i] >= 0 and any(s in names[i] for s in SMALL):
            weight[:, parent[i]] += weight[:, i]
            weight[:, i] = 0
    kept = np.flatnonzero(weight.max(0) > 0)
    w = weight[:, kept]
    most = np.argsort(-w, 1, kind="stable")[:, :4]
    share = np.take_along_axis(w, most, 1)
    return kept, most, share / share.sum(1, keepdims=True)


def under(parent, top):
    """The bones from `top` down, each after the one it hangs on."""
    out = [top]
    for i in out:
        out += [k for k in range(len(parent)) if parent[k] == i]
    return out


def carry(rest, at, parent, turn, hips, top):
    """A motion on somebody else's bones: every bone points as recorded, and hangs on the one above by its own length.
    rest (bones, 3, 3), at (bones, 3), turn (frames, bones, 3, 3), hips (frames, 3). Returns the turns from rest, and where the bones get to."""
    by = np.einsum("fbij,bkj->fbik", turn, rest)
    there = np.tile(at, (len(turn), 1, 1)).astype(float)
    for i in under(parent, top):
        there[:, i] = hips if i == top else there[:, parent[i]] + np.einsum("fij,j->fi", by[:, parent[i]], at[i] - at[parent[i]])
    return by, there


def lower(by, there, names, parent, down):
    """Everybody's hips `down` metres lower and the feet where they were: thigh and calf keep their lengths, and the knee goes on pointing where it did."""
    feet = {i for s in "LR" for i in under(parent, names.index(f"{s} Foot"))}
    was = there.copy()
    there[:, [i for i in range(len(names)) if i not in feet]] -= [0, down, 0]
    for s in "LR":
        hip, knee, foot = (names.index(f"{s} {part}") for part in ("Thigh", "Calf", "Foot"))
        h, a = there[:, hip], there[:, foot]
        one, two = (np.linalg.norm(was[:, b] - was[:, a], axis=1) for a, b in ((hip, knee), (knee, foot)))
        way = a - h
        far = np.linalg.norm(way, axis=1)
        if (far > one + two).any() or (far < np.abs(one - two)).any(): raise SystemExit("no leg bends that far")
        way /= far[:, None]
        along = (one**2 - two**2 + far**2) / (2 * far)
        out = was[:, knee] - was[:, hip]
        out -= way * (out * way).sum(1, keepdims=True)
        # A straight leg does not say which way its knee goes: as in the frames in which it does.
        size = np.linalg.norm(out, axis=1)
        bent = size > 0.02 * one
        if not bent.any(): raise SystemExit("legs that are straight all the time do not say which way their knees bend")
        near = np.flatnonzero(bent)[np.abs(np.arange(len(out))[:, None] - np.flatnonzero(bent)).argmin(1)]
        out = out[near] - way * (out[near] * way).sum(1, keepdims=True)
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        new = h + way * along[:, None] + out * np.sqrt(np.maximum(one**2 - along**2, 0))[:, None]
        for top, end, a0, b0, a1, b1 in ((hip, knee, was[:, hip], was[:, knee], h, new), (knee, foot, was[:, knee], was[:, foot], new, a)):
            turn = np.stack([Rotation.align_vectors(q[None], p[None])[0].as_matrix() for p, q in zip(b0 - a0, b1 - a1)])
            for i in set(under(parent, top)) - set(under(parent, end)):
                there[:, i] = np.einsum("fij,fj->fi", turn, was[:, i] - a0) + a1
                by[:, i] = np.einsum("fij,fjk->fik", turn, by[:, i])
    if not (np.isfinite(by).all() and np.isfinite(there).all()): raise SystemExit("a leg went nowhere")
    return by, there


def seat_of(body):
    """How high the underside of thighs and hips is, and how far ahead of the feet's origin the hips are. Nothing for who stands."""
    hips, head = (body["home"][body["bones"].index(name)] for name in ("Pelvis", "Head"))
    if hips[1] > 0.55 * head[1]: return None
    near = (np.abs(body["v"][:, 2] - hips[2]) < 0.18) & (np.abs(body["v"][:, 0] - hips[0]) < 0.2)
    return [round(float(np.quantile(body["v"][near, 1], 0.04)), 3), round(float(hips[2]), 3)]


def pose(v, n, home, turn, where, most, share):
    """Corners and directions with their bones turned by `turn` round `home` and brought to `where`."""
    there, way = np.zeros(v.shape), np.zeros(n.shape)
    for k in range(4):
        i = most[:, k]
        there += share[:, k, None] * (np.einsum("cij,cj->ci", turn[i], v - home[i]) + where[i])
        way += share[:, k, None] * np.einsum("cij,cj->ci", turn[i], n)
    return there, way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-9)


def stand(z, clips, order, holds=None, down=0.0, walk=()):
    """The stance and every motion as turns and ways from it, in the drawn frame: -Z ahead, the ground at 0. `order` names the clips, and those that are in `walk` go somewhere."""
    short = lambda row: [str(n).removeprefix("Bip01 ") for n in row]
    names, said, parent = short(z["names"]), short(clips["names"]), z["parent"]
    at, rest = z["at"][:, :3, 3], z["at"][:, :3, :3]
    rest = rest / np.linalg.norm(rest, axis=1, keepdims=True)
    kept, most, share = fewer(names, parent, z["weight"])
    if lost := [names[i] for i in kept if names[i] not in said]:
        raise SystemExit(f"the motions know nothing of {lost}")
    top = names.index("Pelvis")
    start = clips["at_0"][0]
    # Longer legs carry the hips further.
    legs = lambda p, who: p[who.index("Pelvis")][1] - (p[who.index("L Foot")][1] + p[who.index("R Foot")][1]) / 2
    grown = legs(at, names) / legs(start, said)
    moves, apart = [], 0.0
    grip = {}
    if holds:
        side, k = holds.get("hand", "R"), list(order).index(holds["in"])
        first = clips[f"turn_{k}"][0]
        grip = {i: first[said.index(f"{side} Hand")].T @ first[said.index(n)] for i, n in enumerate(names) if n.startswith(f"{side} Finger") and n in said}
    for k, name in enumerate(order):
        turn, rate = np.tile(rest, (len(clips[f"at_{k}"]), 1, 1, 1)), float(clips[f"rate_{k}"])
        for i, n in enumerate(names):
            if n in said:
                turn[:, i] = clips[f"turn_{k}"][:, said.index(n)]
        if grip and name != holds["in"]:
            for i, how in grip.items():
                turn[:, i] = turn[:, names.index(f"{side} Hand")] @ how
        hips = (clips[f"at_{k}"][:, said.index("Pelvis")] - start[said.index("Pelvis")]) * grown + at[top]
        if name in walk:
            # From where the last one stopped, straight ahead. What it drifts aside or up over the whole is taken out.
            t = np.linspace(0, 1, len(hips))[:, None]
            hips = hips - (hips[0] - at[top]) * [1, 0, 1] - t * (hips[-1] - hips[0]) * [1, 0, 0]
            by, there = carry(rest, at, parent, turn, hips, top)
            long = (len(turn) - 1) / rate
            frames = np.linspace(0, len(turn) - 1, max(round(long * STEPS), 1) + 1).round().astype(int)
            moves.append((name, by[frames][:, kept], there[frames][:, kept], (len(frames) - 1) / long, hips[frames, 2] - hips[0, 2]))
            continue
        # Weights of the motion itself, 0 at both ends where it is off the stance.
        t = np.arange(len(turn)) / rate
        s = np.clip(np.minimum(t, t[-1] - t) / EASE, 0, 1)
        s = s * s * (3 - 2 * s)
        if k == 0:
            stance = turn[0], hips[0]
        for f, i in np.argwhere((s[:, None] < 1) & (np.abs(turn - stance[0]).max((2, 3)) > 1e-3)):
            gap = Rotation.from_matrix(turn[f, i] @ stance[0][i].T).as_rotvec()
            if f in (0, len(turn) - 1):
                apart = max(apart, float(np.linalg.norm(gap)))
            turn[f, i] = Rotation.from_rotvec(gap * s[f]).as_matrix() @ stance[0][i]
        hips = stance[1] + (hips - stance[1]) * s[:, None]
        by, there = carry(rest, at, parent, turn, hips, top)
        if down: by, there = lower(by, there, names, parent, down)
        # Fewer frames, both ends kept.
        long = (len(turn) - 1) / rate
        frames = np.linspace(0, len(turn) - 1, max(round(long * RATE), 1) + 1).round().astype(int)
        moves.append((name, by[frames][:, kept], there[frames][:, kept], (len(frames) - 1) / long, None))
    _, by, there, *_ = moves[0]
    v, n = pose(z["v"], z["n"], at[kept], by[0], there[0], most, share)
    # The soles on the ground, a little less than the lowest corner: a seam may hang out.
    down = np.array([0, np.quantile(v[:, 1], 0.0005), 0])
    home = there[0] - down
    flip = np.diag(seat.FLIP)
    rows, places, first = [], {}, 0
    for name, b, t, pace, gone in moves:
        turn = np.einsum("fbij,bkj->fbik", b, by[0])
        way = t - down - np.einsum("fbij,bj->fbi", turn, home)
        q = Rotation.from_matrix((flip @ turn @ flip).reshape(-1, 3, 3)).as_quat().reshape(turn.shape[:2] + (4,))
        # A turn and its opposite are the same. Between frames, and between motions, they must not change over.
        q[0] *= np.where(q[0][:, 3:] < 0, -1, 1)
        for f in range(1, len(q)):
            q[f] *= np.where((q[f] * q[f - 1]).sum(1, keepdims=True) < 0, -1, 1)
        rows.append(np.stack([q, np.concatenate([way @ flip, np.zeros(way.shape[:2] + (1,))], 2)], 2))
        places[name] = dict(first=first, frames=len(q), rate=round(pace, 4)) | ({} if gone is None else dict(gone=[round(float(g), 3) for g in gone]))
        first += len(q)
    return dict(v=(v - down) @ flip, n=n @ flip, most=most, share=share, home=home @ flip, bones=[names[i] for i in kept]), np.vstack(rows), places, apart


def joined(rows, places, walk):
    """The largest turn of a bone where one motion of a walk follows another: stance, start, on, on, stop, stance."""
    start, on, stop = (places[k] for k in walk)
    first, last = (lambda p: p["first"]), (lambda p: p["first"] + p["frames"] - 1)
    pairs = [(0, first(start)), (last(start), first(on)), (last(on), first(on)), (last(on), first(stop)), (last(stop), 0)]
    return max(float((2 * np.arccos(np.clip(np.abs((rows[a][:, 0] * rows[b][:, 0]).sum(1)), 0, 1))).max()) for a, b in pairs)


def slab(size):
    """A box round the middle, with corners of its own for each side."""
    v, n, f = [], [], []
    for axis in range(3):
        for way in (1, -1):
            o, a, b = np.eye(3)[axis] * way, np.eye(3)[(axis + 1) % 3], np.eye(3)[(axis + 2) % 3]
            f += [[len(v), len(v) + 1, len(v) + 2], [len(v), len(v) + 2, len(v) + 3]]
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))[::way]:
                v.append(o + a * i + b * j), n.append(o)
    return np.array(v) * np.array(size) / 2, np.array(n), np.array(f)


def held(body, rows, places, plan):
    """A slab where both hands hold it up, brought back to the stance with the hand that keeps it. Returns (corners, directions, triangles, bone)."""
    row = places[plan["in"]]
    q, way = rows[row["first"] + row["frames"] // 2].transpose(1, 0, 2)
    turn, way = Rotation.from_quat(q).as_matrix(), way[:, :3]
    spot = lambda n: (lambda i: turn[i] @ body["home"][i] + way[i])(body["bones"].index(n))
    # Between thumb and first finger of each hand.
    left, right = ((spot(f"{s} Finger02") + spot(f"{s} Finger12")) / 2 for s in "LR")
    across = seat.unit(right - left)
    # It faces whoever looks at it.
    out = np.array([0, 0, -1.0])
    out = seat.unit(out - across * np.dot(out, across))
    v, n, f = slab(plan["size"])
    frame = np.c_[across, np.cross(-out, across), -out]
    v, n = v @ frame.T + (left + right) / 2 + np.array(plan.get("shift", [0, 0, 0])) @ frame.T, n @ frame.T
    hand = body["bones"].index(f"{plan.get('hand', 'R')} Hand")
    return (v - way[hand]) @ turn[hand], n @ turn[hand], f, hand


def main(recipe_path, sources, out, tmp=None):
    recipe = json.loads(Path(recipe_path).read_text())
    tmp = Path(tmp or f"/tmp/stand-{recipe['id']}")
    tmp.mkdir(parents=True, exist_ok=True)
    find = {}
    recipe["motions"] |= {f"walk {k}": recipe["walk"][k] for k in ("start", "on", "stop")} if "walk" in recipe else {}
    walk = [k for k in recipe["motions"] if k.startswith("walk ")]
    for kind in ("files", "motions"):
        for k, row in recipe[kind].items():
            find[kind, k] = path = Path(sources) / Path(row["path"]).name
            sum_ = hashlib.sha256(path.read_bytes()).hexdigest()
            if sum_ != row["sha256"]:
                raise SystemExit(f"{path} is not the file that the recipe was written for: {sum_}")
    files = {k: p for (kind, k), p in find.items() if kind == "files"}
    z = seat.read(files["model"], recipe["id"], tmp)
    clips = motions([p for (kind, _), p in find.items() if kind == "motions"], tmp)
    body, rows, places, apart = stand(z, clips, recipe["motions"], recipe.get("holds"), walk=walk)
    if "seat" in recipe:
        if not (sits := seat_of(body)): raise SystemExit("a seat is named, and in these motions nobody sits")
        body, rows, places, apart = stand(z, clips, recipe["motions"], recipe.get("holds"), sits[0] - recipe["seat"])
    if apart > 1.6:
        raise SystemExit(f"the motions do not begin and end in one stance: a bone is {np.degrees(apart):.0f} degrees off")
    if walk and (off := joined(rows, places, walk)) > JOIN:
        raise SystemExit(f"these are not three parts of one walk: a bone is {np.degrees(off):.0f} degrees off where they meet")
    texels = recipe.get("texels", 768)
    pictures = [k for k in ("body", "head", "hair") if k in files]
    wide, high = texels * len(pictures), texels + 16
    # Which bone and how much of it, in one number: 12.75 is three quarters of bone 12.
    bones = body["most"] + np.minimum(body["share"], 0.999)
    groups = []
    for k, m in enumerate(next((i for i, m in enumerate(z["materials"]) if str(m).endswith(k)), -1) for k in ("body", "head", "opacity")):
        f = z["f"][z["of"] == m]
        if not len(f):
            continue
        uv = z["uv"] % 1.0001
        uv = np.c_[(k + np.clip(uv[:, 0], 0.002, 0.998)) * texels / wide, np.clip(1 - uv[:, 1], 0.002, 0.998) * texels / high]
        groups.append((body["v"], body["n"], f, np.c_[uv, np.zeros(len(uv)), bones]))
    if plan := recipe.get("holds"):
        v, n, f, hand = held(body, rows, places, plan)
        groups.append((v, n, f, np.tile([0.5, 1 - 8 / high, 0, hand + 0.999, 0, 0, 0], (len(v), 1))))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    count = pack.write({("person", "person"): groups}, str(out / "standing.glb.bin"), usual=recipe.get("error", 0.001), turn=dict(person=0.02), mapped=("person",),
        shade=dict(reach=0.5, clear=[], ground=[-0.6, -0.6, 0.6, 0.6]), tmp=str(tmp / "pack"))  # fmt: skip
    seat.picture([files[k] for k in pictures], texels, pad=True).save(out / "standing.webp.bin", "WEBP", quality=86, method=6, exact=True)
    rows.astype("<f2").tofile(out / "standing.motion.bin")
    steps = {k.removeprefix("walk "): places.pop(k) for k in walk}
    # Room for every motion: how far the bones go, and flesh round them.
    where = np.einsum("fbij,bj->fbi", Rotation.from_quat(rows[:, :, 0].reshape(-1, 4)).as_matrix().reshape(rows.shape[:2] + (3, 3)), body["home"]) + rows[:, :, 1, :3]
    low, high_ = np.minimum(where.min((0, 1)), body["v"].min(0)) - 0.15, np.maximum(where.max((0, 1)), body["v"].max(0)) + 0.15
    feet = [body["bones"].index(s + " Foot") for s in "LR"]
    stands = where[: sum(p["frames"] for p in places.values())]
    slide = float(np.linalg.norm((stands[:, feet] - where[0, feet])[:, :, [0, 2]], axis=2).max())
    about = dict(id=recipe["id"], tall=round(float(body["v"][:, 1].max()), 3), room=[low.round(3).tolist(), high_.round(3).tolist()], bones=body["bones"], motions=places)
    if steps: about["walk"] = steps
    if sits := seat_of(body): about["seat"] = sits
    if pictures[-1] == "hair":
        about["hair"] = round(2 / 3, 5)
    (out / "standing.json").write_text(json.dumps(about, indent=1) + "\n")
    print(recipe["id"], about["tall"], "m tall,", len(rows), "frames of", len(body["bones"]), f"bones, ends up to {np.degrees(apart):.0f} degrees off, feet move up to {slide:.3f} m")
    return count


if __name__ == "__main__":
    main(*sys.argv[1:4])
