"""stage.py GAME CAR FOLDER COLOUR VIEWS.json: puts the files of FOLDER in place of GAME's copy of a car, parks one alone at the kerb and writes three views of it: from the side, the rear quarter and behind.
Made for the Hanoi game's street at (1207.5, 84.2); other places need their own spot and direction. GAME is a copy made for this: its files are overwritten."""
import json
import os
import shutil
import sys

game, car, folder, colour, views = sys.argv[1:6]
target = f"{game}/assets/cars/{car}"
for f in os.listdir(folder):
    if os.path.lexists(f"{target}/{f}"):
        os.unlink(f"{target}/{f}")      # it may be a link into the real thing
    shutil.copy(f"{folder}/{f}", f"{target}/{f}")
life = json.load(open(f"{game}/data/life.json"))
x, z, heading = 1207.5, 84.2, 186.9
rows = life["stands"]["rows"]
life["stands"]["rows"] = [[x, z, heading, car, colour]] + [r for r in rows if abs(r[0] - x) > 40 or abs(r[1] - z) > 40]
life["walkers"] = 0
life["whole"].update(within=60, at_most=4)
json.dump(life, open(f"{game}/data/life.json", "w"))
ahead, beside, out = (0.1201, 0.9928), (0.9928, -0.1201), []
# The first picture only warms the shaders up.
for name, a, b, high, look, fov in (("warm", -4.6, 3.2, 1.6, 0.8, 45), ("side", -0.8, 5.2, 1.6, 0.75, 48), ("rear", -4.6, 3.2, 1.6, 0.8, 45), ("behind", -5.6, 0.3, 1.45, 0.8, 40)):
    out.append(dict(id=name, hour=9.5, at=[x + ahead[0] * a + beside[0] * b, high, z + ahead[1] * a + beside[1] * b], look=[x, look, z], fov=fov))
json.dump(out, open(views, "w"))
