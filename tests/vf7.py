"""Check the actual exported meshes in addition to the construction surfaces."""
import json
from pathlib import Path
import sys

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
from vehicles import far
from vehicles.visibility import depth

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "assets/cars/vinfast_vf7"
sheet = json.loads((folder / "sheet.json").read_text())
body = {(part, finish): (v, f) for part, finish, v, n, f, shade in far.rows(folder / "body.glb.bin")}

# Stay well within the daylight opening, avoiding the frit, seal and antenna.
x, z = np.linspace(-.42, .42, 85), np.linspace(-.16, 1.17, 134)
glass = depth(*body["body", "roof"], x, z)
assert (glass > 1.4).all(), "Missing roof glass"
blocked = np.zeros_like(glass, dtype=bool)
for (part, name), (points, faces) in body.items():
    if sheet["finishes"][name]["kind"] == "glass" or points[:, 1].max() < 1.4:
        continue
    # Include anything just below the glazing, such as a black backing
    # accidentally mirrored down the middle of a half-pane.
    blocked |= depth(points, faces, x, z) >= glass - .030
# The inner roof lining is assembled separately. Recheck the opening with
# the real cabin installed as well as the ceramic border on the body.
for _, name, points, _, faces, _ in far.rows(folder / "cabin.glb.bin"):
    if points[:, 1].max() >= 1.4:
        blocked |= depth(points, faces, x, z) >= glass - .060
print(f"VF 7 roof blocked at {blocked.sum()} / {glass.size} points")
assert not blocked.any(), "Opaque mesh across the panoramic glass"

for end in "fr":
    for side in "lr":
        part = "wheel-" + end + side
        wheel = sheet["parts"][part]
        pivot = np.array(wheel["pivot"])
        np.testing.assert_allclose(pivot, [.802 if side == "r" else -.802, .358, 1.42 if end == "r" else -1.42])
        points = body[part, "rubber"][0] - pivot
        assert abs(np.linalg.norm(points[:, 1:], axis=1).max() - wheel["radius"]) < .001
        assert np.abs(points[:, 0]).max() <= .125

# Test the actual tray and liner against the right and left swept shoulders.
# Ignore the lip around the outside of the arch. That is beyond the tyre
# radius in the YZ plane even at lock.
liner = body["body", "liner"][0]
for side in (-1, 1):
    well = liner[(side * liner[:, 0] > 0) & (np.hypot(liner[:, 1] - .358, liner[:, 2] + 1.42) < .387)]
    assert len(well) > 0, "Missing front liner"
    gap = .802 - (side * well[:, 0]).max() - (.1225 * np.cos(.63) + .36425 * np.sin(.63))
    print(f"VF 7 steering clearance {side:+d}: {gap * 1000:.1f} mm")
    assert gap >= .010, "Liner intersects tyre at full lock"

# Between the charge flap and the bonnet the two fitted sheets must meet.
# Inspect transverse profiles every 5 mm, across both shoulders. The
# forward tip and the split at the base of the screen are separate cuts.
for side in [-1, 1]:
    across = np.linspace(.655, .97, 316) * side
    across.sort()
    surface = depth(*body["body", "paint"], across, np.linspace(-1.50, -1.25, 51))
    steps = []
    for row in surface:
        above = np.flatnonzero(row > 1.)
        assert len(above) > 100, "Missing upper wing"
        steps.append(np.max(np.abs(np.diff(row[above]))))
    print(f"VF 7 bonnet shoulder {side:+d}: {max(steps) * 1000:.1f} mm")
    assert max(steps) < .015, "Bonnet and wing diverge"


# Check that the projector is visible through each housing on axis.
y = np.arange(.51, .81, .002)
for side in [-1, 1]:
    x = np.arange(.45, .86, .002) * side
    x.sort()
    lamp = depth(*body["body", "beam"], x, y, 2, -1)
    assert np.isfinite(lamp).sum() > 200, "No beam surface"
    stop = np.full_like(lamp, -np.inf)
    for (part, name), mesh in body.items():
        if part != "body" or name == "beam" or sheet["finishes"][name]["kind"] == "glass":
            continue
        if np.min(mesh[0][:, 2]) < -1.75:
            stop = np.maximum(stop, depth(*mesh, x, y, 2, -1))
    share = np.count_nonzero(lamp > stop) / np.isfinite(lamp).sum()
    print(f"VF 7 visible projector {side:+d}: {share:.1%}")
    assert share > .80, "Blocked beam"
print("VF 7 geometry passed")
