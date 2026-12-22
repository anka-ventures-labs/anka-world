"""tools/person_maps.py on a drawn atlas: skin of three depths, cloth of
nearly the same hue left out by an outline, hair combed two ways, and a hair
card with a slab nobody painted."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

work = Path(sys.argv[1]) / "maps"
work.mkdir()
n = 512
rng = np.random.default_rng(7)
face = np.zeros((n, n, 3))
for i, tone in enumerate([(236, 196, 172), (188, 134, 104), (104, 66, 48)]):
    face[:170, i * 170:(i + 1) * 170 + 2] = tone
face[170:340, :256] = (196, 150, 110)      # tan canvas
face[170:340, 256:] = (60, 90, 150)        # denim
strands = rng.uniform(18, 60, n)
face[340:, :256] = strands[:256][None, :, None] * np.array([1.0, 0.8, 0.65])
face[340:, 256:] = strands[340:][:, None, None] * np.array([1.0, 0.8, 0.65])
Image.fromarray(face.clip(0, 255).astype(np.uint8)).save(work / "face.png")
Image.fromarray(np.full((n, n), 90, np.uint8)).save(work / "gloss.png")
card = np.zeros((n, n, 4), np.uint8)
card[100:400, 50:250] = (90, 60, 40, 255)  # hair
card[100:400, 300:460] = (0, 0, 0, 255)    # never painted
Image.fromarray(card).save(work / "card.png")
spec = {"atlases": [
    {"name": "face", "color": "face.png", "gloss": "gloss.png", "size": {"surface": 512, "flow": 256},
     "skin": {"without": [[[0, 0.33], [0.5, 0.33], [0.5, 0.67], [0, 0.67]]]}, "hair": {"areas": [[0, 0.66, 1, 1]]}},
    {"name": "card", "color": "card.png", "cutout": True, "size": {"color": 512, "flow": 256}}]}
(work / "spec.json").write_text(json.dumps(spec))
tool = Path(__file__).parent.parent / "tools" / "person_maps.py"
# A flat colour or an atlas without skin must not turn the image black.
sys.path.insert(0, str(tool.parent))
sys.dont_write_bytecode = True
from person_maps import load, retone, skin_share
for tone in [(200., 135., 90.), (25., 42., 160.)]:
    flat = np.full((64, 64, 3), tone)
    retone(flat, flat.copy(), flat.copy(), {"area": [0, 0, .5, .5], "keep": []})
    assert np.allclose(flat, tone), "Flat tint corrupted the atlas"

for out in ("a", "b"):
    subprocess.run([sys.executable, str(tool), str(work / "spec.json"), str(work), str(work / out)], check=True, stdout=subprocess.DEVNULL)
for made in (work / "a").iterdir():
    assert made.read_bytes() == (work / "b" / made.name).read_bytes(), f"{made.name} differs between runs"
surface = np.asarray(Image.open(work / "a/face_surface.webp")).astype(float) / 255
gloss, skin, hair = (surface[..., i] for i in range(3))
raw_skin = skin_share(load(work / "face.png", n), spec["atlases"][0]["skin"])
if not raw_skin[40:130, 40:470].any():
    import person_maps as pm
    rgb = load(work / "face.png", n)
    flat = np.ones((n, n))
    print("STAGES picture", rgb[80, 80], "luma", pm.luma(rgb)[80, 80], "outline", pm.inside(spec["atlases"][0]["skin"]["without"], n)[[80, 250], [80, 80]],
          "blur of ones", pm.blur(flat, 2)[80, 80], pm.blur(flat, 1)[80, 80], "raw", raw_skin.max(), "numpy", np.__version__)
    np.show_config()
for i, name in enumerate(("light", "medium", "deep")):
    seen = surface[40:130, i * 170 + 40:i * 170 + 130]
    assert seen[..., 1].mean() > 0.95, f"{name} skin was missed: mean {seen.mean((0, 1))}, least {seen.min((0, 1))}, raw {raw_skin[40:130, i * 170 + 40:i * 170 + 130].min()}"
assert skin[200:310].mean() < 0.05, "Cloth counts as skin"
assert hair[380:480].mean() > 0.95 and hair[:300].mean() < 0.05, "Hair is in the wrong place"
assert abs(gloss.mean() - 90 / 255) < 0.02, "Gloss changed"
flow = np.asarray(Image.open(work / "a/face_flow.webp")).astype(float) / 127.5 - 1
# Twice the angle: strands down the atlas give -1, across it +1.
assert flow[190:235, 20:108, 0].mean() < -0.9 and flow[190:235, 148:236, 0].mean() > 0.9, "Strands run the wrong way"
rgba = np.asarray(Image.open(work / "a/card_color.webp").convert("RGBA")).astype(float)
assert rgba[150:350, 100:200, 3].mean() > 250, "Painted hair was trimmed"
assert rgba[150:350, 330:430, 3].mean() < 5, "The unpainted slab is still there"
assert rgba[150:350, 255:262, :3].mean() > 40, "Dark texels border the hair"
print("PASS character maps: three skins, two directions, one slab removed")
