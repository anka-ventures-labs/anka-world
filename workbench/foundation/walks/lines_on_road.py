"""Which lines that people walk lie on a carriageway, and for how many metres at one go: python3 lines_on_road.py TOWN PATHS.json [METRES], from the root of atum-world.

Asks the picture of the ground every half metre, so it is independent of tools/grounds, which reckons with shapes."""
import json
import sys

import numpy as np

sys.path.insert(0, ".")
from tools.finish.land import CODE, Land

land, most = Land(sys.argv[1]), float(sys.argv[3]) if len(sys.argv) > 3 else 9.0
kinds = {}
for line in json.load(open(sys.argv[2]))["lines"]:
    q = np.array(line["points"]).reshape(-1, 2)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    s = np.arange(0, d[-1], 0.5)
    on = land.at(np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])) == CODE["road"]
    run = max(map(len, "".join("x" if v else " " for v in on).split()), default=0) * 0.5
    kinds.setdefault(line["kind"], []).append(run)
    if run > most and line["kind"] != "crossing": print("%-9s %.0f m, %.1f of them on the road, from %s to %s" % (line["kind"], d[-1], run, q[0].round(1), q[-1].round(1)))
for kind, runs in kinds.items(): print(kind, len(runs), "lines,", sum(r > most for r in runs), "longer than", most, "m on the road at one go")
