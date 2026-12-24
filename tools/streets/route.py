"""The line of a long road across the map: python3 -m tools.streets.route PLAN.json OUT.json

  refs   the numbers that the road has on its way, {"CA 1": 1.0, "US 101": 1.0}: a larger one is taken only where it saves that many times the way
  from   [lon, lat] near its beginning
  to     near its end
  via    points between that it passes, in their order, or left out
  box    [south, west, north, east] in degrees, or left out for all that the points need and 0.3 degrees more

OUT.json has `line`, [[lon, lat], ...] from beginning to end, its `metres`, and who drew the map. Where the numbers have a gap, such as a junction, the line goes straight
over it, 400 metres at most, and says how often. It does so only between pieces that hang together nowhere under
one number. It is good for cutting a road into stretches (tools/landscape/onward.py). The road itself comes from the map of each stretch.
"""
import datetime
import heapq
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

SERVER = "https://overpass-api.de/api/interpreter"
KINDS = "motorway|trunk|primary|secondary|tertiary"
GAP = 400.0


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2)), (a[1] - b[1]) * 110950)


def ask(plan, server=SERVER, wait=20):
    """Every way with one of these numbers, as the server gives it."""
    spots = [plan["from"], *plan.get("via", []), plan["to"]]
    box = plan.get("box") or [min(p[1] for p in spots) - 0.3, min(p[0] for p in spots) - 0.3, max(p[1] for p in spots) + 0.3, max(p[0] for p in spots) + 0.3]
    names = "|".join(plan["refs"])
    asked = f'[out:json][timeout:120];way[highway~"^({KINDS})$"][ref~"(^|;) ?({names})(;|$)"]({",".join(map(str, box))});out tags geom;'
    for go in range(6):
        try:
            request = urllib.request.Request(server, urllib.parse.urlencode({"data": asked}).encode(), {"User-Agent": "Atum World map tool"})
            with urllib.request.urlopen(request, timeout=170) as answer: return json.load(answer)["elements"]
        # A busy server says so in a page that is no JSON.
        except (urllib.error.URLError, OSError, ValueError) as problem:
            if go == 5: raise SystemExit(f"{server}: {problem}")
            time.sleep(wait * 2 ** go)


def find(ways, plan):
    """The shortest way along those numbers. Both sides of a divided road count in either direction, so the line may lie on one or the other."""
    roads = defaultdict(list)
    for way in ways:
        p = [(q["lon"], q["lat"]) for q in way["geometry"]]
        dear = min(plan["refs"].get(r.strip(), math.inf) for r in way["tags"]["ref"].split(";"))
        if dear == math.inf: continue
        for a, b in zip(p, p[1:]):
            long = metres(a, b)
            roads[a].append((b, long * dear, 0)); roads[b].append((a, long * dear, 0))
    if not roads: raise SystemExit("The map has none of these roads there")
    near = defaultdict(list)
    cell = lambda p: (math.floor(p[0] * 100), math.floor(p[1] * 100))
    for p in roads: near[cell(p)].append(p)
    # Whether one gets from here to there on the road of one number. A hairpin comes near itself again, and nobody jumps across.
    parts = []
    for ref in plan["refs"]:
        beside, part = defaultdict(list), {}
        for way in ways:
            if ref not in [r.strip() for r in way["tags"]["ref"].split(";")]: continue
            p = [(q["lon"], q["lat"]) for q in way["geometry"]]
            for a, b in zip(p, p[1:]): beside[a].append(b); beside[b].append(a)
        for p in beside:
            if p in part: continue
            part[p], heap = p, [p]
            while heap:
                for q in beside[heap.pop()]:
                    if q not in part:
                        part[q] = p
                        heap.append(q)
        parts.append(part)
    joined = lambda a, b: any(a in part and part[a] == part.get(b) for part in parts)
    gaps_ = []
    for way in ways:
        for k in (0, -1):
            a = (way["geometry"][k]["lon"], way["geometry"][k]["lat"])
            if a not in roads: continue
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for b in near[(cell(a)[0] + i, cell(a)[1] + j)]:
                        long = metres(a, b)
                        # Dear enough that nobody leaves a road which goes on.
                        if 0 < long < GAP and not joined(a, b): gaps_.append((a, b, long * 4 + 50))
    for a, b, dear in gaps_: roads[a].append((b, dear, 1)); roads[b].append((a, dear, 1))
    spots = [min(roads, key=lambda p: metres(p, q)) for q in (plan["from"], *plan.get("via", []), plan["to"])]
    line, gaps = [spots[0]], 0
    for a, b in zip(spots, spots[1:]):
        cost, came, heap = {a: 0.0}, {}, [(0.0, a)]
        while heap:
            c, p = heapq.heappop(heap)
            if p == b: break
            if c > cost[p]: continue
            for q, long, gap in roads[p]:
                if c + long < cost.get(q, math.inf):
                    cost[q], came[q] = c + long, (p, gap)
                    heapq.heappush(heap, (c + long, q))
        if b not in cost: raise SystemExit(f"No way from {a} to {b}. Is a number missing in refs?")
        part = [b]
        while part[-1] != a:
            gaps += came[part[-1]][1]
            part.append(came[part[-1]][0])
        line += part[-2::-1]
    return line, gaps


def route(plan, ways=None):
    line, gaps = find(ways if ways is not None else ask(plan), plan)
    return {"version": 1, "metres": round(sum(metres(a, b) for a, b in zip(line, line[1:]))), "gaps": gaps, "taken": datetime.date.today().isoformat(),
            "credit": "© OpenStreetMap contributors", "licence": "Open Database License 1.0, https://www.openstreetmap.org/copyright", "line": [[round(p[0], 7), round(p[1], 7)] for p in line]}


if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    made = route(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_text(json.dumps(made, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{made['metres'] / 1000:.1f} km, {len(made['line'])} points, {made['gaps']} gaps in the numbers")
