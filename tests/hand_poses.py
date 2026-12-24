"""The maths of tools/weapons/hand_poses.py on invented hands seen by known cameras, and its results held against the points they came from.

    python3 tests/hand_poses.py [another/hand_poses.py] [another/hand_poses.json]
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parents[1] / "tools/weapons"
script = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "hand_poses.py"
data = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "hand_poses.json"
load = importlib.util.spec_from_file_location("hand_poses", script)
poses = importlib.util.module_from_spec(load)
load.loader.exec_module(poses)
some = np.random.default_rng(7)
bad = []


def check(name, good, told=""):
    print("PASS" if good else "FAIL", name, told)
    if not good:
        bad.append(name)


def near(a, b, most):
    return np.abs(np.asarray(a, float) - np.asarray(b, float)).max() <= most


def between(a, b):
    """Degrees between two turns, or two directions."""
    if a.ndim == 1:
        return np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))
    return np.degrees(np.arccos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1)))


# A hand that closes round something, the index straighter. Thumb first: sideways, out of the palm, two hinges; then sideways and three joints.
HAND = np.array([[-35, 30, 20, 25], [4, 25, 40, 20], [0, 60, 70, 30], [-3, 68, 72, 32], [-6, 70, 60, 28]], float)


# --- the frame and its signs, worked out here without the script's own turns

flat = np.zeros((5, 4))
p = poses.points(flat)
check("fingers lie along +Y when nothing is bent", near(poses.bones(flat)[1:], np.tile([0, 1, 0], (4, 3, 1)), 1e-9))
up = flat.copy()
up[1] = [0, 90, 90, 0]
b = poses.bones(up)[1]
check("closing goes to the palm (+Z) and on back to the wrist", near(b, [[0, 0, 1], [0, -1, 0], [0, -1, 0]], 1e-9), str(np.round(b, 2).tolist()))
aside = flat.copy()
aside[:, 0] = 30
b = poses.bones(aside)
check("sideways goes away from the thumb", near(b[2, 0], [-.5, np.sqrt(.75), 0], 1e-9) and b[0, 0, 0] < 0)
check("the thumb's side is +X", p[1, 0] > 0 and p[5, 0] > p[17, 0])
q = poses.points(HAND)
long = [np.linalg.norm(q[c[i + 1]] - q[c[i]]) for c in poses.CHAIN for i in range(3)]
check("bones keep their length however they are bent", near(long, poses.LONG.ravel(), 1e-9))
fold = poses.bones(HAND)[0]
check("the thumb folds towards the little finger", (fold[1] - fold[0]) @ (q[17] - q[2]) > 0 and (fold[2] - fold[1]) @ (q[17] - q[2]) > 0)
turn = poses.turned(np.array([.4, -1.1, .7]))
check("angles come back out of 21 points, wherever they lie and however large they are", near(poses.angles(q @ turn.T * 88 + 5), HAND, 1.5),
      "worst %.1f" % np.abs(poses.angles(q @ turn.T * 88 + 5) - HAND).max())


# --- through a camera

def photograph(bend, turn, far=7.0, noise=0.0, left=False):
    """Points in pixels as MediaPipe gives them (y down), with perspective, and its guess in 3D, whose depth is wrong. `far` in lengths of the hand."""
    p = poses.points(bend) @ turn.T
    p = p - p.mean(0)
    if left:
        p = p * [-1, 1, 1]
    seen = p[:, :2] * far / (far - p[:, 2:]) + some.normal(size=(21, 2)) * noise
    world = (p + some.normal(size=(21, 3)) * [.03, .03, .08]) * [1, -1, -1.25]
    return seen * [310, -310] + [900, 700], world * .088


def views(n, most=1.2):
    return [poses.turned(v) for v in some.uniform(-most, most, (n, 3))]


away, off, straight = [], [], []
for turn in views(30, 1.8):
    flat, world = photograph(HAND, turn, noise=.012)
    got = poses.fit(flat * [1, -1], world * [1, -1, -1])
    away.append(np.abs(got["bend"] - HAND))
    off.append(between(got["turn"], turn))
    straight.append(np.abs(poses.angles(world * [1, -1, -1]) - HAND))
away, straight = np.array(away), np.array(straight)
check("a known hand comes out of single photographs", np.median(away) < 5 and np.quantile(away, .9) < 14, "middle error %.1f, nine of ten under %.0f degrees" % (np.median(away), np.quantile(away, .9)))
check("and how it is turned", np.median(off) < 6, "%.1f degrees" % np.median(off))
check("the fit is better than the guess in 3D it began with", np.median(away) < np.median(straight), "%.1f against %.1f" % (np.median(away), np.median(straight)))

flat, world = photograph(HAND, views(1)[0], noise=.005)
wrong = flat.copy()
wrong[[14, 15, 16]] += [130, -90]  # a ring finger that was made up
free = poses.fit(flat * [1, -1], world * [1, -1, -1], poses.shut("r1"))["bend"]
held = poses.fit(wrong * [1, -1], world * [1, -1, -1], poses.shut("r1"))["bend"]
fooled = poses.fit(wrong * [1, -1], world * [1, -1, -1])["bend"]
check("a finger marked hidden changes nothing", near(free, held, 1.5), "%.2f" % np.abs(free - held).max())
check("one that is not marked would", np.abs(fooled - free).max() > 8, "%.0f" % np.abs(fooled - free).max())
check("marks: points after a finger's root, the wrist, the thumb's root", [np.flatnonzero(poses.shut(m) == 0).tolist() for m in ("r1", "m2 w", "t0")] == [[14, 15, 16], [0, 11, 12], [1, 2, 3, 4]])

shots = []
for turn in views(12):
    flat, world = photograph(HAND, turn, noise=.02)
    got = poses.fit(flat * [1, -1], world * [1, -1, -1])
    shots.append((flat * [1, -1], got["turn"], np.ones(21)))
many, _ = poses.fit_many(shots)
check("one hand laid on twelve photographs", np.median(np.abs(many - HAND)) < 4, "middle error %.1f" % np.median(np.abs(many - HAND)))


# --- what it holds

gun = poses.turned(np.array([.2, -.3, .1])) @ np.array([[0, 0, -1.], [1, 0, 0], [0, -1, 0]])  # rows: right, up and back of the weapon in the hand's frame
bore, high, right = -gun[2], gun[1], gun[0]


def camera(yaw, pitch):
    """One beside the weapon that is held level: right, up and towards it, in the weapon's space. 0 looks at its right side."""
    return poses.about(0, pitch) @ poses.about(1, yaw) @ np.array([[0, 0, -1.], [0, 1, 0], [1, 0, 0]])


turns = [camera(*some.uniform(-14, 14, 2)) @ gun for _ in range(12)]
ways = []
for turn in turns:
    d = turn @ bore
    ways.append(np.degrees(np.arctan2(d[1], d[0])))
got, across, into = poses.common(turns, ways)
check("the bore out of twelve photographs from the side", between(got, bore) < 5, "%.1f degrees off" % between(got, bore))
ways[3] += 170
wrong, across, into = poses.common(turns, ways)
check("one that is wrong is outvoted, and seen to disagree", between(wrong, bore) < 6 and across[3] > 90 and np.median(across) < 4, "%.1f degrees off" % between(wrong, bore))
ways[3] -= 170
over, x, z = poses.upright(turns, ways, got)
check("what is up on it", between(over, high) < 6, "%.1f degrees off" % between(over, high))
deep = [camera(yaw, 4) @ gun for yaw in (50, 55, 60, 64, 68)]
lines = [np.degrees(np.arctan2(*(t @ bore)[[1, 0]])) for t in deep]
got, _, _ = poses.common(turns[:4] + deep, ways[:4] + lines, [False] * 4 + [True] * 5)
fooled, _, _ = poses.common(turns[:4] + deep, ways[:4] + lines, [False] * 9)
check("photographs from the front are no harm when they are marked as such, and are when not", between(got, bore) < 7 and between(fooled, bore) > between(got, bore) + 5,
      "%.1f and %.1f degrees off" % (between(got, bore), between(fooled, bore)))


def mirror_of(side):
    return np.array([-1 if side == "left" else 1, 1, 1])


# --- a whole hold, for either hand, as the file has it

def marks(left, above=0):
    out = []
    for k in range(9):
        turn = camera(*some.uniform(-12, 12, 2) + [0, 70 * (k < above)]) @ gun
        flat, world = photograph(HAND, turn, noise=.006, left=left)
        flip = np.array([-1 if left else 1, 1])
        d, f = (turn @ bore)[:2] * flip, (turn @ poses.about(0, -20)[:, 1])[:2] * flip  # the forearm: the wrist is bent 20 degrees to the palm
        start = np.array([500, 400])
        out.append(dict(side="left" if left else "right", points=flat.tolist(), world=(world * 1000).tolist(), index="on", slung=k < above,
                        bore=[*start, *(start + d * [300, -300])], forearm=[*start, *(start + f * [300, -300])]))
    return out


for side in ("right", "left"):
    told = poses.hold(marks(side == "left"), side)
    check(f"{side}: a wrist that bends to the camera is not guessed", told["wrist"]["bend"] is None and abs(told["wrist"]["side"]) < 7, str(told["wrist"]))
    told = poses.hold(marks(side == "left", 5), side)
    mirror = mirror_of(side)
    want = np.stack([right, high, -bore]) * mirror * mirror[:, None]  # columns: the hand's axes in the weapon's space
    have = np.array([told["lies"][k] for k in "xyz"]).T
    check(f"{side}: joints", np.median(np.abs(np.array(told["bend"]) - HAND.ravel())) < 4, "middle error %.1f" % np.median(np.abs(np.array(told["bend"]) - HAND.ravel())))
    check(f"{side}: how it lies on the weapon", between(want, have) < 8 and np.linalg.det(have) > .99, "%.1f degrees off" % between(want, have))
    check(f"{side}: bones point to that hand's own side", np.sign(told["bones"][0][0]) == mirror[0] and near(told["bones"][3], poses.bones(HAND)[1, 0] * mirror, .15))
    check(f"{side}: the wrist", abs(told["wrist"]["bend"] - 20) < 9 and abs(told["wrist"]["side"]) < 7, str(told["wrist"]))
    check(f"{side}: the trigger finger", near(told["index"]["on"]["bend"][1:], HAND[1, 1:], 9), str(told["index"]["on"]["bend"]))


# --- a tool: only its shaft is seen

for side in ("right", "left"):
    seen = marks(side == "left", 5)
    for m in seen:
        m["bar"] = m.pop("bore")
    lies = poses.hold(seen, side, True)["lies"]
    have = np.array([lies[k] for k in "xyz"]).T
    down = np.array([0, 1, 0]) - bore * bore[1]
    want = np.array([np.cross(-down, -bore), -down, -bore]) * mirror_of(side) * mirror_of(side)[:, None]
    want /= np.linalg.norm(want, axis=1, keepdims=True)
    check(f"{side}: a tool's tip is where its shaft goes and its edge where the fingers go", between(want, have) < 8 and have[1, 1] < 0, "%.1f degrees off" % between(want, have))


# --- the file

told = json.load(open(data))
free = "https://creativecommons.org/publicdomain/"
check("each hand has its photograph, a licence that is free, and who gave it", all(h["photo"].startswith("https://") and h["licence"].startswith(free) and h["source"] for h in told["hands"]), len(told["hands"]))
twice = []
for i, h in enumerate(told["hands"]):
    p = np.array(h["points"])
    twice += [h["photo"] for g in told["hands"][:i] if g["photo"] == h["photo"] and g["side"] == h["side"] and np.linalg.norm(np.mean(g["points"], 0) - p.mean(0)) < .4 * np.ptp(p, 0).max()]
check("no hand counts twice", not twice, twice[:3] or "")
asked = told["asked"]
check("every kind of hand is used, and what is made of another kind says that it is a stand-in",
      {h["hold"] for h in told["hands"]} == {k for n, a in asked.items() for k in a.get("from", [n])} and all("stand_in" in told["holds"][n] for n, a in asked.items() if len(a.get("from", [n])) > 1))
with tempfile.TemporaryDirectory() as folder:
    poses.write(folder + "/again.json", dict(told, holds=poses.total(told)))
    check("the holds are what the points in the file give", json.load(open(folder + "/again.json"))["holds"] == told["holds"])
for name, h in told["holds"].items():
    bend = np.reshape(h["bend"], (5, 4))
    check(f"{name}: within what joints can do", np.all(bend >= poses.LOW - 8) and np.all(bend <= poses.HIGH + 8) and np.isfinite(bend).all())
print("HAND POSES", "FAILED: " + ", ".join(bad) if bad else "OK")
sys.exit(bool(bad))
