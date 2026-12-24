"""How hands hold things, measured from photographs: the bend of every joint, and how the hand lies on what it holds.

    python3 tools/weapons/hand_poses.py find FOUND.jsonl                     captions of 12 million free photographs that speak of hands on things
    python3 tools/weapons/hand_poses.py look FOUND.jsonl PHOTOS SHEET.jpg    fetches some and draws the hands that are found, to choose from
    python3 tools/weapons/hand_poses.py measure tools/weapons/hand_poses.json PHOTOS [SHEET.jpg]    fetches the chosen ones again and measures all
    python3 tools/weapons/hand_poses.py sum tools/weapons/hand_poses.json    the holds from the points in the file, without a photograph

What a person did is in the JSON: which hand of which photograph shows which hold, which fingers are hidden, and the lines of the bore, the
handle and the forearm as they run in the picture. The rest follows from that. The photographs are measurements: they stay out of Git and out
of every build, and nobody is named.

Three ways, compared with each other in the JSON:
  seen   angles straight from the 3D points that MediaPipe guesses from one picture
  fit    a hand of fixed bones and human joints, laid through a camera onto the 2D points of one picture. The median of these is what is given
  joint  one such hand for all pictures of a hold at once, each through its own camera

The hand's frame, as in weapons/hands.gd: from the wrist, +Y to the middle of the knuckles of index, middle and ring finger, +Z out of the
palm, X = Y x Z, which is to the thumb on a right hand. Left hands are measured in a mirror, so all numbers are those of a right hand.

`find` needs pyarrow, `look` and `measure` need opencv-python and mediapipe (Apache 2.0, github.com/google-ai-edge/mediapipe) with its model
hand_landmarker.task. They are tools: nothing of them ships. `sum` and the maths need numpy alone.
"""

import json
import sys

import numpy as np

FINGERS = ["thumb", "index", "middle", "ring", "little"]
JOINTS = ["sideways", "knuckle", "middle", "end"]  # of the thumb: sideways, out of the palm, and its two hinges
CHAIN = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]]  # MediaPipe's points. 0 is the wrist
# Roots of the fingers in the hand's frame, and the lengths of the bones, in parts of the way from the wrist to the middle knuckles. Begun with
# the bones of 66 people on X-rays (Buryanov and Kotiuk 2010, from memory and in part as quoted by a search, page not opened) over a hand of
# 88 mm, and then set so that the hands of these photographs lie best on their points: that changed them by 0 to 10 %.
ROOT = np.array([[0.331, 0.253, 0.100], [0.245, 1.001, 0.039], [-0.011, 1.031, -0.021], [-0.234, 0.969, -0.018], [-0.425, 0.844, 0.033]])
LONG = np.array([[.417, .361, .293], [.457, .280, .240], [.538, .325, .262], [.510, .316, .259], [.405, .226, .241]])
# As far as joints go, in degrees. Textbooks (Norkin & White as quoted by a search, page not opened): knuckles 30 to 45 back and 85 to 90 closed,
# 100 to 115 and 80 to 90 for the next two, 20 to a side; the thumb's hinges 50 to 55 and 80 to 90. A few degrees are added for soft flesh.
LOW = np.array([[-75, -25, -15, -25]] + [[-22, -35, -5, -10]] * 4, float)
HIGH = np.array([[10, 75, 60, 90]] + [[22, 95, 115, 85]] * 4, float)
# Where a joint lies when nothing tells, and how loosely it is held there. Wide, so that the points decide.
EASY = np.array([[-30, 25, 15, 25]] + [[0, 45, 50, 30]] * 4, float)
LOOSE = np.array([[30, 30, 30, 40]] + [[10, 60, 60, 30]] * 4, float)
POINT, DEPTH = 0.035, 0.15  # how far a point may be off, in the picture and in the depth that MediaPipe guesses, in the same parts


# --- the hand

def unit(a):
    a = np.asarray(a, float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def about(axis, degrees):
    """Turns about one axis, for any number of angles at once."""
    a = np.radians(np.asarray(degrees, float))
    out = np.zeros(a.shape + (3, 3))
    i, j = (axis + 1) % 3, (axis + 2) % 3
    out[..., axis, axis] = 1
    out[..., i, i] = out[..., j, j] = np.cos(a)
    out[..., j, i], out[..., i, j] = np.sin(a), -np.sin(a)
    return out


def turned(v):
    """The turn that a vector of three stands for: its length is the angle."""
    v = np.asarray(v, float)
    a = np.linalg.norm(v, axis=-1)[..., None, None]
    k = np.zeros(v.shape[:-1] + (3, 3))
    k[..., 0, 1], k[..., 0, 2], k[..., 1, 2] = -v[..., 2], v[..., 1], -v[..., 0]
    k -= np.swapaxes(k, -1, -2)
    a = np.maximum(a, 1e-9)
    return np.eye(3) + np.sin(a) / a * k + (1 - np.cos(a)) / a ** 2 * (k @ k)


def vector(m):
    """And back."""
    c = np.clip((np.trace(m) - 1) / 2, -1, 1)
    w = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    if c > -0.999:
        a = np.arccos(c)
        return w / 2 * (a / np.sin(a) if a > 1e-6 else 1)
    k = np.argmax(np.diag(m))
    axis = unit((m + np.eye(3))[k])
    return axis * np.arccos(c) * (1 if axis @ w >= 0 else -1)


def bones(bend):
    """Which way each bone points in the hand's frame, for angles [..., 5, 4]. Gives [..., 5, 3, 3]."""
    bend = np.asarray(bend, float)
    base = about(2, bend[..., 0]) @ about(0, bend[..., 1])
    # The thumb folds towards the root of the little finger, whichever way it stands.
    root = ROOT[0] + base[..., 0, :, 1] * LONG[0, 0]
    y = base[..., 0, :, 1]
    to = ROOT[4] - root
    z = unit(to - y * (to * y).sum(-1, keepdims=True))
    thumb = np.stack([np.cross(y, z), y, z], -1)
    base = np.concatenate([thumb[..., None, :, :], base[..., 1:, :, :]], -3)
    next_ = base @ about(0, bend[..., 2])
    last = next_ @ about(0, bend[..., 3])
    return np.stack([base[..., 1], next_[..., 1], last[..., 1]], -2)


def points(bend):
    """MediaPipe's 21 points of a hand, wrist at the origin, in its frame."""
    way = bones(bend) * LONG[..., None]
    place = ROOT[:, None] + np.cumsum(way, -2)
    out = np.zeros(place.shape[:-3] + (21, 3))
    for f in range(5):
        out[..., CHAIN[f][0], :] = ROOT[f]
        out[..., CHAIN[f][1:], :] = place[..., f, :, :]
    return out


def frame(p):
    """The hand's frame in the space of 21 points, as columns, and its length."""
    y = p[[5, 9, 13]].mean(0) - p[0]
    long = np.linalg.norm(y)
    y = y / long
    z = np.cross(p[5] - p[0], p[17] - p[0])
    z = unit(z - y * (z @ y))
    return np.stack([np.cross(y, z), y, z], 1), long


def angles(p):
    """The angles of 21 points in 3D, straight."""
    turn, _ = frame(p)
    p = (p - p[0]) @ turn
    out = np.zeros((5, 4))
    for f in range(5):
        d = unit(np.diff(p[CHAIN[f]], axis=0))
        flat = np.hypot(d[0, 0], d[0, 1])
        over = f > 0 and d[0, 1] < 0 and d[0, 2] > 0  # closed past a right angle
        out[f, 0] = np.degrees(np.arctan2(d[0, 0], -d[0, 1]) if over else np.arctan2(-d[0, 0], d[0, 1]))
        out[f, 1] = np.degrees(np.arctan2(d[0, 2], -flat if over else flat))
        if f:
            hinge = about(2, out[f, 0])[:, 0]
        else:
            hinge = unit(np.cross(d[0], p[17] - p[2]))
        for j in (0, 1):
            c = np.cross(d[j], d[j + 1])
            out[f, 2 + j] = np.degrees(np.arctan2(np.linalg.norm(c), d[j] @ d[j + 1])) * (1 if c @ hinge >= 0 else -1)
    return out


# --- a hand through a camera
# Of a camera as far away as people stand, only the direction counts: a turn, a shift and a size. x goes right, y up, and z to the camera.

def _off(q, flat, deep, weight, start):
    """What is wrong with hands q [n, 26]: turn 3, shift 2, size 1, angles 20."""
    bend = q[:, 6:].reshape(-1, 5, 4)
    p = points(bend) @ np.swapaxes(turned(q[:, :3]), -1, -2) * np.exp(q[:, 5])[:, None, None]
    out = [((p[..., :2] + q[:, None, 3:5] - flat) * weight[:, None] / POINT).reshape(len(q), -1)]
    if deep is not None:
        z = p[..., 2] - deep
        z = z - (z * weight).sum(-1, keepdims=True) / weight.sum()
        out.append(z * weight / DEPTH)
    out.append((np.maximum(0, LOW - bend) + np.maximum(0, bend - HIGH)).reshape(len(q), -1) / 3)
    out.append(((bend - start) / LOOSE).reshape(len(q), -1))
    return np.concatenate(out, 1)


def _solve(q, wrong, rounds=60):
    """Least squares after Levenberg and Marquardt, slopes by trying."""
    step, soft = np.full(q.size, 1e-3), 1e-2
    step[6:] = 0.1
    r = wrong(q[None])[0]
    cost = r @ r
    for _ in range(rounds):
        slope = ((wrong(q + np.diag(step)) - r) / step[:, None]).T
        a, b = slope.T @ slope, slope.T @ r
        for _ in range(8):
            new = q - np.linalg.solve(a + soft * np.diag(np.diag(a) + 1e-9), b)
            s = wrong(new[None])[0]
            if s @ s < cost:
                break
            soft *= 4
        else:
            break
        done = cost - s @ s < 1e-5 * cost
        q, r, cost, soft = new, s, s @ s, max(soft / 5, 1e-7)
        if done:
            break
    return q, cost


def fit(flat, world=None, weight=None, deep=True):
    """Lays a hand on 2D points (x right, y up, any size) of a right hand. `world` is MediaPipe's guess in 3D, seen by the same camera, to begin
    with; its depth counts a little if `deep`. Points of no `weight` are hidden and do not count."""
    flat = np.asarray(flat, float)
    weight = np.ones(21) if weight is None else weight
    ok = weight > 0
    size = np.sqrt(((flat[ok] - flat[ok].mean(0)) ** 2).sum(1).mean())
    if world is not None:
        turn, long = frame(world)
        first = np.clip(angles(world), LOW, HIGH)
        z = (world - world[0])[:, 2] / long
        size /= np.sqrt((((world[ok] - world[ok].mean(0))[:, :2] / long) ** 2).sum(1).mean())
    else:
        turn, first, z, deep = np.eye(3), EASY, None, False
    flat = (flat - flat[0]) / size
    starts = [turn]
    # The same picture may show a hand that leans to the camera or away from it.
    starts.append(np.diag([1, 1, -1.]) @ turn @ np.diag([1, 1, -1.]))
    if world is None:
        starts += [about(1, a) @ about(2, b) for a in (0, 60, 120, 180, 240, 300) for b in (0, 90, 180, 270)]
    best = None
    for turn in starts:
        q = np.concatenate([vector(turn), [0, 0, 0], first.ravel()])
        loose = weight
        for again in range(3):
            q, cost = _solve(q, lambda q: _off(q, flat, z if deep else None, loose, EASY), 60 if world is not None else 25)
            # A point that is far from where a hand can be counts less.
            far = np.linalg.norm((points(q[6:].reshape(5, 4)) @ turned(q[:3]).T * np.exp(q[5]))[:, :2] + q[3:5] - flat, axis=1)
            loose = weight * np.sqrt(np.minimum(1, 2 * POINT / np.maximum(far, 1e-9)))
        if best is None or cost < best[1]:
            best = q, cost, far
    q, cost, far = best
    # In lengths of the hand, not of the picture.
    return dict(bend=q[6:].reshape(5, 4), turn=turned(q[:3]), off=float(np.sqrt((far[weight > 0] ** 2).mean()) / np.exp(q[5])), cost=float(cost))


def fit_many(hands):
    """One hand for all pictures: `hands` are (flat, turn, weight), the turn as `fit` found it. Gives the angles and a turn for each picture."""
    bend = EASY.copy()
    looks = []
    for flat, turn, weight in hands:
        flat = np.asarray(flat, float)
        p = points(bend) @ turn.T
        size = np.sqrt(((flat - flat.mean(0)) ** 2).sum() / ((p - p.mean(0))[:, :2] ** 2).sum())
        looks.append([(flat - flat[0]) / size, weight, np.concatenate([vector(turn), np.zeros(3)])])
    step = np.concatenate([np.full(6, 1e-3), np.full(20, 0.1)])
    soft, last = 1e-2, np.inf

    def total(bend, places):
        return sum((_off(np.concatenate([p, bend.ravel()])[None], l[0], None, l[1], EASY)[0] ** 2).sum() for l, p in zip(looks, places))
    for _ in range(80):
        a, b = np.zeros((20, 20)), np.zeros(20)
        parts = []
        for flat, weight, place in looks:
            q = np.concatenate([place, bend.ravel()])
            r = _off(q[None], flat, None, weight, EASY)[0]
            far = np.repeat(np.linalg.norm(r[:42].reshape(21, 2), axis=1), 2)
            some = np.concatenate([np.minimum(1, 2 / np.maximum(far, 1e-9)) ** .5, np.ones(len(r) - 42)])
            slope = ((_off(q + np.diag(step), flat, None, weight, EASY) - r) / step[:, None]).T * some[:, None]
            r = r * some
            c, s = slope[:, :6], slope[:, 6:]
            inv = np.linalg.inv(c.T @ c + soft * np.diag(np.diag(c.T @ c)))
            a += s.T @ s - s.T @ c @ inv @ c.T @ s
            b += s.T @ r - s.T @ c @ inv @ (c.T @ r)
            parts.append((inv, c, s, r))
        by = -np.linalg.solve(a + soft * np.diag(np.diag(a)), b)
        places = [l[2] - inv @ (c.T @ (r + s @ by)) for l, (inv, c, s, r) in zip(looks, parts)]
        new = bend + by.reshape(5, 4)
        now = total(new, places)
        if now > last * 1.02 + 1e-9:
            soft *= 8
            if soft > 1e6:
                break
            continue
        done = abs(last - now) < 1e-6 * now
        bend, last, soft = new, now, max(soft / 4, 1e-6)
        for l, p in zip(looks, places):
            l[2] = p
        if done:
            break
    return bend, [turned(l[2][:3]) for l in looks]


def common(turns, ways, deep=None, side=12):
    """The one direction in the hand's frame that looks like these in all pictures. `ways` are degrees in the picture, counted from the right over
    the top. A picture does not tell how far a thing points into it: each is taken to be seen from the side within some `side` degrees, or
    not at all where `deep` says so. Pictures from different sides then cross. Gives the direction, by how many degrees each picture disagrees
    in the picture, and by how many it would have to point into it."""
    a = np.radians(ways)
    turns = np.array(turns)
    near = np.einsum("nji,nj->ni", turns, np.stack([np.cos(a), np.sin(a), 0 * a], 1))
    across = np.einsum("nji,nj->ni", turns, np.stack([-np.sin(a), np.cos(a), 0 * a], 1))
    into = turns[:, 2]
    loose = np.where(np.zeros(len(a), bool) if deep is None else deep, 60, side)

    def off(d):
        d = np.atleast_2d(d)
        return np.degrees(np.arctan2(d @ across.T, d @ near.T)), np.degrees(np.arcsin(np.clip(d @ into.T, -1, 1)))

    def cost(d):
        # Not squared: a picture with a wrong hand is outvoted.
        x, z = off(d)
        return np.sqrt((x / 6) ** 2 + (z / loose) ** 2 + 0.05).sum(1)
    some = np.random.default_rng(1)
    d = unit(some.normal(size=(800, 3)))
    d = d[np.argmin(cost(d))]
    wide = 0.3
    while wide > 1e-4:
        more = np.vstack([d, unit(d + some.normal(size=(60, 3)) * wide)])
        k = np.argmin(cost(more))
        d = more[k]
        if k == 0:
            wide *= 0.6
    x, z = off(d)
    return d, np.abs(x[0]), z[0]


def upright(turns, ways, bore):
    """What is up on the thing, square to `bore`, in the hand's frame. For things that are held level and seen by a camera about as high as they
    are: then the world's up is upright in the picture and within some 12 degrees not turned to the camera, and the thing leans from it by
    the slope of its bore. Gives it, and by how much each picture disagrees across and into itself."""
    spin = np.radians(np.arange(0, 360, 0.5))
    a = unit(np.cross(bore, [0.3, 0.5, 0.8]))
    b = np.cross(bore, a)
    all_ = np.cos(spin)[:, None] * a + np.sin(spin)[:, None] * b
    x, z = np.zeros((2, len(turns), len(spin)))
    for i, (turn, way) in enumerate(zip(turns, ways)):
        slope = np.arctan(np.clip(np.tan(np.radians(way)), -0.6, 0.6)) * np.sign(np.cos(np.radians(way)))
        seen = (all_ * np.cos(slope) + bore * np.sin(slope)) @ turn.T
        x[i] = np.degrees(np.abs(np.arctan2(seen[:, 0], seen[:, 1])))
        z[i] = np.degrees(np.abs(np.arcsin(np.clip(seen[:, 2], -1, 1))))
    k = np.argmin(np.sqrt((x / 6) ** 2 + (z / 12) ** 2 + 0.05).sum(0))
    return all_[k], x[:, k], z[:, k]


# --- the holds

def spread(a):
    """Half of the way between which two thirds lie."""
    return (np.quantile(a, 0.84) - np.quantile(a, 0.16)) / 2


def shut(marks):
    """Which points are hidden: "m2" is the middle finger from the second point after its knuckle on, "w" the wrist. Gives a weight for each."""
    weight = np.ones(21)
    for mark in marks.split():
        if mark == "w":
            weight[0] = 0
        else:
            f = "timrl".index(mark[0])
            weight[CHAIN[f][int(mark[1]):]] = 0
    return weight


def way(line):
    return float(np.degrees(np.arctan2(-(line[3] - line[1]), line[2] - line[0])))


def one(hand):
    """Measures one hand of the file."""
    flat, world = np.array(hand["points"], float), np.array(hand["world"], float) / 1000
    left = hand["side"] == "left"
    flip = np.array([-1 if left else 1, -1])
    out = fit(flat * flip, world * [flip[0], -1, -1], shut(hand.get("hidden", "")))
    out["deep"] = bool(hand.get("deep"))
    out["flat"], out["weight"] = flat * flip, shut(hand.get("hidden", ""))
    out["seen"] = angles(world * [flip[0], -1, -1])
    for name in ("bore", "forearm", "bar"):
        if name in hand:
            a = way(hand[name])
            out[name] = 180 - a if left else a
    return out


def direction(hands, name):
    some = [(h["turn"], h[name], h["deep"]) for h in hands if name in h]
    if len(some) < 3:
        return None
    d, x, z = common(*zip(*some), side=30 if name == "forearm" else 12)  # an arm comes from anywhere
    side = np.array([not s[2] for s in some])
    # Seen from the side, a picture disagrees by both: across it and into it.
    return d, dict(hands=len(some), off=[round(float(np.median(x))), round(float(np.median(np.abs(z[side])))) if side.any() else None])


def hold(marks, side, edge=False, hands=None, together=True):
    """What the marked hands of one hold say together, for a hand of that side. `edge`: a hand weapon, whose tip is at the thumb's end."""
    hands = hands or [one(m) for m in marks]
    seen = np.array([shut(m.get("hidden", "")) for m in marks]) > 0
    bend, raw = np.array([h["bend"] for h in hands]), np.array([h["seen"] for h in hands])
    many, _ = fit_many([(h["flat"], h["turn"], h["weight"]) for h in hands]) if together and len(hands) > 2 else (None, None)
    out = dict(hand=side, hands=len(marks), photographs=len({m.get("photo", k) for k, m in enumerate(marks)}), bend=[], spread=[], count=[], seen=[], joint=[] if many is not None else None)
    for f in range(5):
        for j in range(4):
            ok = seen[:, CHAIN[f][max(j, 1)]]
            if j == 0:  # a finger that is closed to a right angle has no sideways
                ok = ok & (bend[:, f, 1] < 75)
            some = bend[ok, f, j] if ok.any() else bend[:, f, j]
            out["bend"].append(round(float(np.median(some))))
            out["spread"].append(round(float(spread(some))) if ok.any() else None)
            out["count"].append(int(ok.sum()))
            out["seen"].append(round(float(np.median(raw[ok, f, j]))) if ok.any() else None)
            if many is not None:
                out["joint"].append(round(float(many[f, j])) if ok.any() else None)
    flip = np.array([-1 if side == "left" else 1, 1, 1])
    out["bones"] = np.round(bones(np.reshape(out["bend"], (5, 4))) * flip, 3).reshape(15, 3).tolist()
    index = {}
    for state in ("along", "on"):
        some = np.array([h["bend"][1] for h, m in zip(hands, marks) if m.get("index") == state])
        if len(some):
            index[state] = dict(bend=np.round(np.median(some, 0)).astype(int).tolist(), spread=[round(float(spread(c))) for c in some.T], count=len(some))
    if index:
        out["index"] = index
    fore = direction(hands, "forearm")
    if fore:
        d = fore[0]
        out["wrist"] = dict(bend=round(float(np.degrees(np.arctan2(-d[2], d[1])))), side=round(float(np.degrees(np.arctan2(-d[0], d[1])))), **fore[1])
        # An arm that bends to the camera or away from it does not show it. What the pictures cannot tell is left empty.
        for key, axis in (("bend", 0), ("side", 2)):
            other = about(axis, 10) @ d
            moves = []
            for h in hands:
                if "forearm" in h:
                    p, q = (h["turn"] @ d)[:2], (h["turn"] @ other)[:2]
                    moves.append(np.degrees(np.arctan2(p[0] * q[1] - p[1] * q[0], p @ q)))
            if np.mean(np.abs(moves) > 5) < 1 / 3:
                out["wrist"][key] = None
    bar = direction(hands, "bar")
    if bar:
        out["bar"] = dict(way=np.round(bar[0] * flip, 3).tolist(), **bar[1])
        if edge:  # only the bar is measured. That the edge looks where the fingers' roots do is an ESTIMATE
            down = unit(np.array([0, 1, 0]) - bar[0] * bar[0][1])
            place = np.stack([np.cross(-down, -bar[0]), -down, -bar[0]]) * flip * flip[:, None]
            out["lies"] = dict(x=np.round(place[:, 0], 3).tolist(), y=np.round(place[:, 1], 3).tolist(), z=np.round(place[:, 2], 3).tolist(), edge="ESTIMATE", **bar[1])
    bore = direction(hands, "bore")
    if bore:
        out["bore"] = dict(way=np.round(bore[0] * flip, 3).tolist(), **bore[1])
        level = [(h["turn"], h["bore"]) for h, m in zip(hands, marks) if "bore" in h and not m.get("slung")]
        if len(level) > 2:
            up, x, z = upright(*zip(*level), bore[0])
            place = np.stack([np.cross(bore[0], up), up, -bore[0]]) * flip * flip[:, None]
            out["lies"] = dict(x=np.round(place[:, 0], 3).tolist(), y=np.round(place[:, 1], 3).tolist(), z=np.round(place[:, 2], 3).tolist(),
                               hands=len(level), off=[round(float(np.median(x))), round(float(np.median(z)))])
    return out


def total(told):
    """Every hold of the file, from the points in it. `asked` says which hands count for which, and what is only a stand-in."""
    out = {}
    done = [one(m) for m in told["hands"]]
    for name, ask in told["asked"].items():
        some = [k for k, m in enumerate(told["hands"]) if m["hold"] in ask.get("from", [name])]
        marks = [told["hands"][k] for k in some]
        if marks:
            note = {"stand_in": ask["stand_in"]} if "stand_in" in ask else {}
            out[name] = dict(note, **hold(marks, ask["hand"], ask.get("edge", False), [done[k] for k in some], "stand_in" not in ask))
    return out


def write(path, told):
    """A line for each hand and each number of a hold, so that a change can be read."""
    row = lambda v: json.dumps(v, ensure_ascii=False)
    text = []
    for key, value in told.items():
        if key == "holds":
            some = ['\t\t"%s": {\n%s\n\t\t}' % (n, ",\n".join("\t\t\t%s: %s" % (row(k), row(v)) for k, v in h.items())) for n, h in value.items()]
            text.append('\t"holds": {\n%s\n\t}' % ",\n".join(some))
        elif isinstance(value, dict):
            text.append("\t%s: {\n%s\n\t}" % (row(key), ",\n".join("\t\t%s: %s" % (row(k), row(v)) for k, v in value.items())))
        elif isinstance(value, list):
            text.append("\t%s: [\n%s\n\t]" % (row(key), ",\n".join("\t\t" + row(v) for v in value)))
        else:
            text.append("\t%s: %s" % (row(key), row(value)))
    with open(path, "w") as file:
        file.write("{\n%s\n}\n" % ",\n".join(text))


# --- photographs. Only here are other tools needed, and nothing of this ships

ROWS = "https://huggingface.co/datasets/Spawning/PD12M/resolve/main/metadata/pd12m.%03d.parquet"  # captions and licences, 125 files
THINGS = dict(
    pistol=r"pistols?|handguns?|revolvers?", rifle=r"rifles?|carbine|sniper|marksman(ship)?", mg=r"machine ?guns?", shotgun=r"shotguns?|skeet|clay (target|pigeon)",
    launcher=r"rocket launcher|grenade launcher|bazooka|rpg|missile launcher|recoilless", grenade=r"grenades?", crossbow=r"crossbows?",
    magazine=r"magazines?|ammunition|cartridges?", sword=r"swords?|sab(re|er)s?|katana|fencing|kendo", knife=r"kni(fe|ves)|dagger|machete|bayonet",
    pole=r"spears?|halberd|quarterstaff|bo staff|naginata|broom|rake|shovels?|pitchfork|paddles?|paddling|oars?|hoe", hammer=r"hammers?|mallet|axe|hatchet",
    club=r"baseball bat|batter|cricket|golf(er)?|nightstick|baton|softball")
DOES = r"\b(hands?|hold\w*|grip\w*|close[- ]?up|aim\w*|fir(es|ing)|shoot\w*|load\w*|swing\w*|throw\w*|wield\w*|us(es|ing)|paddl\w*|sweep\w*)\b"
NOT = r"\b(painting|illustration|drawing|engraving|sculpture|statue|print|sketch|etching|lithograph|woodcut|poster|cartoon|relief|tapestry|black and white)\b"
COLOURS = [(0, 165, 255), (0, 255, 255), (0, 255, 0), (255, 255, 0), (255, 0, 255)]


def find(out):
    import re
    import tempfile
    import urllib.request
    import pyarrow.parquet as parquet
    with open(out, "w") as file:
        for part in range(125):
            with tempfile.NamedTemporaryFile() as rows:
                try:
                    urllib.request.urlretrieve(ROWS % part, rows.name)
                    batches = parquet.ParquetFile(rows.name).iter_batches(columns=["url", "caption", "width", "height", "license", "source"])
                    for x in (x for b in batches for x in b.to_pylist()):
                        text = (x["caption"] or "").lower()
                        kinds = [k for k, words in THINGS.items() if re.search(rf"\b({words})\b", text)]
                        free = (x["license"] or "").startswith("https://creativecommons.org/publicdomain/")
                        if kinds and free and max(x["width"], x["height"]) >= 1300 and re.search(DOES, text) and not re.search(NOT, text):
                            file.write(json.dumps(dict(x, kinds=kinds)) + "\n")
                except Exception as error:
                    print("part", part, "left out:", error)


def fetch(url, folder):
    import hashlib
    import urllib.request
    from pathlib import Path
    import cv2
    path = Path(folder) / (hashlib.sha256(url.encode()).hexdigest()[:20] + ".img")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    return cv2.imread(str(path))


def finder(model="hand_landmarker.task"):
    """A function that finds hands in a picture: 21 points in it, the same in metres and the side, for each."""
    import cv2
    import mediapipe as mp
    vision = mp.tasks.vision
    tool = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=model), num_hands=6, min_hand_detection_confidence=0.3))

    def hands(picture):
        high, wide = picture.shape[:2]
        got = tool.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(picture, cv2.COLOR_BGR2RGB).copy()))
        return [(np.array([[p.x * wide, p.y * high] for p in flat]), np.array([[p.x, p.y, p.z] for p in world]), side[0].category_name.lower())
                for flat, world, side in zip(got.hand_landmarks, got.hand_world_landmarks, got.handedness)]
    return hands


def cut(picture, middle, wide, size):
    """A square out of a picture, black where it ends. With where its corner lies and how much it was enlarged."""
    import cv2
    x, y = (np.asarray(middle) - wide / 2).astype(int)
    n = int(wide)
    out = np.zeros((n, n, 3), np.uint8)
    a, b, c, d = max(x, 0), max(y, 0), min(x + n, picture.shape[1]), min(y + n, picture.shape[0])
    if c > a and d > b:
        out[b - y:d - y, a - x:c - x] = picture[b:d, a:c]
    return cv2.resize(out, (size, size), interpolation=cv2.INTER_AREA if size < n else cv2.INTER_CUBIC), np.array([x, y]), size / n


def again(hands, picture, points, side):
    """The same hand found in some eighteen cuts, and in the mirror. Gives the middle of its points and by how much they jump, in parts of the hand."""
    points = np.asarray(points, float)
    middle, wide = (points.min(0) + points.max(0)) / 2, np.ptp(points, 0).max()
    got = []
    for times in (1.9, 2.5, 3.3, 4.4, 5.8):
        for shift in ((0, 0), (.12, -.1), (-.1, .12)) if times in (2.5, 3.3) else ((0, 0),):
            small, corner, by = cut(picture, middle + np.array(shift) * wide, wide * times, 640)
            for mirror in (False, True):
                for flat, world, which in hands(small[:, ::-1] if mirror else small):
                    if mirror:
                        flat, world = flat * [-1, 1] + [640, 0], world * [-1, 1, 1]
                        which = {"left": "right", "right": "left"}[which]
                    flat = flat / by + corner
                    if which == side and np.linalg.norm((flat - points).mean(0)) < .35 * wide:
                        got.append((flat, world))
    if not got:
        return None
    flat, world = np.array([g[0] for g in got]), np.array([g[1] for g in got])
    off = np.linalg.norm(flat - np.median(flat, 0), axis=2).mean(1)
    ok = off <= max(np.median(off) * 2, .04 * wide)
    now = np.median(flat[ok], 0)
    return now, np.median(world[ok], 0), float(np.median(np.linalg.norm(flat[ok] - now, axis=2)) / wide)


def drawn(picture, points, size, text="", hidden="", times=2.4):
    import cv2
    points = np.asarray(points, float)
    small, corner, by = cut(picture, (points.min(0) + points.max(0)) / 2, np.ptp(points, 0).max() * times, size)
    p = ((points - corner) * by).astype(int)
    seen = shut(hidden)
    for a, b in ((0, 5), (5, 9), (9, 13), (13, 17), (0, 17)):
        cv2.line(small, tuple(p[a].tolist()), tuple(p[b].tolist()), (255, 255, 255), 1, cv2.LINE_AA)
    for chain, colour in zip([[0] + CHAIN[0]] + CHAIN[1:], COLOURS):
        for a, b in zip(chain, chain[1:]):
            if seen[b]:  # what is hidden is not drawn, as it does not count
                cv2.line(small, tuple(p[a].tolist()), tuple(p[b].tolist()), colour, 1, cv2.LINE_AA)
    for wide, colour in ((3, (0, 0, 0)), (1, (255, 255, 255))):
        cv2.putText(small, text, (4, 12), 0, .36, colour, wide, cv2.LINE_AA)
    return small


def sheet(path, tiles, columns=12):
    import cv2
    if not tiles:
        return print("no hands found")
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % columns)
    cv2.imwrite(path, np.vstack([np.hstack(tiles[i:i + columns]) for i in range(0, len(tiles), columns)]))


def look(found, folder, out, kind="", most=200):
    """Hands to choose from: number, row of `found`, side, and the points as they go into the JSON are printed."""
    hands, tiles = finder(), []
    rows = [json.loads(line) for line in open(found)]
    for k, row in [(k, r) for k, r in enumerate(rows) if not kind or kind in r["kinds"]][:int(most)]:
        picture = fetch(row["url"], folder)
        if picture is None:
            continue
        high, wide = picture.shape[:2]
        seen = []
        for part in {max(high, wide), 1300, 800}:
            for y in range(0, max(high - part, 0) + part // 2, part // 2):
                for x in range(0, max(wide - part, 0) + part // 2, part // 2):
                    for flat, world, side in hands(picture[y:y + part, x:x + part]):
                        flat = flat + [x, y]
                        size = np.ptp(flat, 0).max()
                        if size > 120 and all(np.linalg.norm((flat - s).mean(0)) > .4 * size for s in seen):
                            seen.append(flat)
                            print(len(tiles), k, side, json.dumps(np.round(flat).astype(int).tolist()))
                            tiles.append(drawn(picture, flat, 165, str(len(tiles))))
    sheet(out, tiles)


def measure(path, folder, out=None):
    """Fetches every photograph of the file again, finds its hand where it was, and writes points and holds anew."""
    told = json.load(open(path))
    hands, tiles = finder(), []
    for mark in told["hands"]:
        picture = fetch(mark["photo"], folder)
        got = again(hands, picture, mark["points"], mark["side"]) if picture is not None else None
        if got is None:
            print("not found again, kept as it was:", mark["photo"])
        else:
            mark["points"], mark["jump"] = np.round(got[0]).astype(int).tolist(), round(got[2], 3)
            mark["world"] = np.round(got[1] * 1000).astype(int).tolist()
        if out and picture is not None:
            tiles.append(drawn(picture, mark["points"], 220, mark["hold"], mark.get("hidden", ""), 1.5))  # the hand, not the person
    told["holds"] = total(told)
    write(path, told)
    if out:
        sheet(out, tiles, 10)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what in ("find", "look", "measure"):
        {"find": find, "look": look, "measure": measure}[what](*sys.argv[2:])
    elif what == "sum":
        data = json.load(open(sys.argv[2]))
        data["holds"] = total(data)
        write(sys.argv[2], data)
    else:
        print(__doc__)
