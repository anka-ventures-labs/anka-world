"""Unclosed channels, ambiguous sheet cuts and misplaced wheels must fail the build."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from vehicles import panels
from vehicles.datum import RunningGear
from vehicles.visibility import depth


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("accepted invalid geometry")


box = [(0, 0), (1, 0), (1, 2), (0, 2), (0, 0)]
cross = [(-.1, 1), (1.1, 1)]
rail = [(.5, -.01), (.5, .985)]
seeds = dict(left=(.2, .3), right=(.8, .3), top=(.2, 1.5))
rejects(panels.regions, [box, cross, rail], seeds)
joined = panels.crossing(rail, cross, .025)
cut = panels.regions([box, cross, joined], seeds)
np.testing.assert_allclose([p.area for p in cut.values()], [.5, .5, 1])
np.testing.assert_array_equal(panels.crossing(joined, cross, .025), joined)
rejects(panels.crossing, rail, cross, .005)
rejects(panels.crossing, [rail[1], rail[1]], cross, .025)
rejects(panels.crossing, rail, [(.6, 0), (.6, 1)], .1)
# A slanted door trim, where extending the entire tangent could cross the next seam.
belt = [(0, 1.1), (1, .9)]
trim = [(.16, -.1), (.485, .98)]
end = panels.crossing(trim, belt, .05)
assert 1 < end[-1, 1] < 1.02
panels.regions([box, belt, end], seeds)
rejects(panels.regions, [box, cross], dict(edge=(.5, 1)))
gear = RunningGear(2.6, 1.48, 205, 55, 16, .17, .31, 1.75, .37)
assert gear.pivot("f", "l") == (-.74, .31, -1.3)
marks = {a + b: gear.pivot(a, b) for a in "fr" for b in "lr"}
gear.check_marks(marks, .001)
rejects(gear.check_marks, dict(marks, fl=[-.8, .38, -1.3]), .005)
rejects(RunningGear, 2.6, 1.48, 205, 55, 16, .17, .31, 1.75, .29)
assert np.isclose(gear.inner_wall(0, .02), .74 - .1025 - .02)
assert np.isclose(gear.inner_wall(np.pi/2, 0), .74 - np.hypot(.1025, gear.radius))
rejects(gear.inner_wall, -.2, 0)
rejects(gear.inner_wall, .5, -.1)
print("Verified wheel datums and distinct sheet regions")

# Two overlapping layers with opposite winding, and a sloping roof.
v = np.array([[0, 1, 0], [0, 2, 1], [1, 1, 0]])
f = np.array([[0, 1, 2], [5, 4, 3]])
pts = np.vstack([v, v - [0, .001, 0]])
x = np.linspace(-.1, 1.1, 121)
z = depth(pts, f, x, x)
np.testing.assert_allclose(z[10:111, 10], 1 + x[10:111])
assert np.isclose(z[40, 40], 1.3) and np.isneginf(z[90, 90])
np.testing.assert_allclose(depth(pts, f, x, x, sign=-1)[40, 40], -1.299)
rejects(depth, pts, f, x[::-1], x)
print("Verified signed surface visibility")
