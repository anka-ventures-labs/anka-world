"""Three views of each gate of the grounds of a town, from the street, from inside and from above, added to views.json: python3 gate_views.py GAME/data"""
import json
import math
import sys

data = sys.argv[1]
views = [v for v in json.load(open(data + "/views.json")) if not v["id"].startswith("gate-")]
for k, g in enumerate(json.load(open(data + "/finish/grounds.json"))["gates"]):
    x, y, z = g["at"]
    out, along = (math.sin(g["turn"]), math.cos(g["turn"])), (math.cos(g["turn"]), -math.sin(g["turn"]))
    at = lambda ahead, aside, up: [round(x + out[0] * ahead + along[0] * aside, 2), round(y + up, 2), round(z + out[1] * ahead + along[1] * aside, 2)]
    for name, eye, look in (("street", at(13, -3, 1.65), at(-6, 0, 3.0)), ("inside", at(-16, 5, 1.65), at(4, 0, 2.0)), ("above", at(30, 0, 42), at(-30, 0, 0))):
        views.append({"id": f"gate-{k}-{name}", "at": eye, "look": look, "hour": 10.0, "rain": 0.0})
json.dump(views, open(data + "/views.json", "w"), indent=1)
print(len(views), "views")
