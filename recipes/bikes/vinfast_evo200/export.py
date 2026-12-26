"""Shade, thinning, body.glb.bin and the sheet. ASSET is the folder that the game reads."""
import pickle

from kit import *
from vehicles import pack, printed
from vehicles.twowheel import word
from vehicles.shapes import nrm

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/bikes/vinfast_evo200"))
G = {}
for name in ("body", "rest", "head"):
    for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): G.setdefault(k, []).extend(v)
axis, rest = json.loads((WORK / "axis.json").read_text()), json.loads((WORK / "rest.json").read_text())
near = lambda v, n=4: [round(float(x), n) for x in v]
trim = lambda pigment, rough, metal=0.0, **k: dict(kind="trim", pigment=pigment, rough=rough, metal=metal, **k)
lamp = lambda pigment, glow=None, **k: dict(kind="lamp", pigment=pigment, **({"glow": glow} if glow else {}), **k)
PAINTS = json.loads((MEASURED / "paints.json").read_text())["paints"]
FINISHES = {
    "paint": dict(kind="paint", **PAINTS["yellow"], rough=0.40),
    "black": trim("#1b1b1d", .62, stipple=.6), "mat": trim("#232325", .78, stipple=.8), "gloss": trim("#060607", .10), "holder": trim("#1a1a1c", .58, stipple=.5), "print": dict(kind="print", picture="name.webp.bin", rough=.10), "groove": trim("#08080a", .8), "seat": trim("#1d1c1d", .60, stipple=.9), "thread": trim("#8f8b86", .8),
    "rubber": trim("#29292a", .86), "rim": trim("#101012", .42, .15), "metal": trim("#a3a5a8", .34, 1.0), "alloy": trim("#cfd0d1", .42, .6), "chrome": trim("#e2e3e4", .16, 1.0), "disc": trim("#8c8b88", .33, .95), "mirror": trim("#f2f4f5", .02, 1.0),
    "screen": trim("#3c4a44", .12), "reflector": trim("#7a0806", .15), "cover": trim("#5c0b0d", .10), "lens": dict(kind="glass", passes=.86, tint="#ffffff", lamp=True),
    "drl": lamp("#c9ccd0", "#f4f8ff"), "beam": lamp("#8a8e93", "#f4f8ff"), "tail": lamp("#e0201a", "#ff1c10", rough=.2, metal=.85), "brake": lamp("#e0201a", "#ff1c10", rough=.16, metal=.85),
    "turn-fr": lamp("#f0952a", rough=.16, metal=.85), "turn-fl": lamp("#f0952a", rough=.16, metal=.85), "turn-rr": lamp("#dcdad4", rough=.16, metal=.9), "turn-rl": lamp("#dcdad4", rough=.16, metal=.9)}
R = 0.2334
SHEET = {
    "version": 1, "id": "vinfast_evo200", "units": "metres, X right, Y up, -Z forward, origin on the ground between the axles, standing upright",
    "size": [1.804, 0.683, 1.127], "ends": None,
    "parts": {
        "bar": dict(role="fork", pivot=near(axis["at"]), axis=near(axis["up"]), lock=0.75),
        "fork": dict(role="fork", pivot=near(axis["at"]), axis=near(axis["up"]), lock=0.75, planted=True),
        "wheel-f": dict(role="wheel", pivot=[0, R, -0.64], radius=R, on="fork"), "wheel-r": dict(role="wheel", pivot=[0, R, 0.64], radius=R),
        "arm": dict(role="arm", pivot=near([0, .2379, .2886])), "stand": dict(role="stand", pivot=near(rest["stand"]["pivot"]), axis=near(rest["stand"]["axis"]), angle=round(rest["stand"]["angle"], 4), lean=rest["stand"]["lean"], foot=near(rest["stand"]["foot"]))},
    "finishes": FINISHES,
    # Hips, wrists and ankles as tools/people/crowd.py takes them, right side given. `grips` is where the palm closes, on the middle of the bar's end.
    "rider": {"hip": [0, 0.845, 0.20], "hands": [.325, 1.046, -.183], "grips": near(np.array(axis["bar"]) + (np.array(axis["grip"]) - axis["bar"]) * .6), "bar": near(nrm(np.array(axis["grip"]) - axis["bar"])), "grip": [-.035, -.1], "feet": [.135, .415, -.13], "knees": .12, "lean": 5},
    "pillion": {"hip": [0, 0.905, 0.49], "hands": [.17, .97, .30], "feet": [.255, .50, .235], "knees": .6, "lean": 4},
    "plates": [dict(center=near(rest["plate"]["center"]), size=[0.19, 0.14], tilt=round(rest["plate"]["tilt"], 4))],
    "lights": {"beam": {"at": [0, 1.041, -0.42], "reach": 22.0, "low": 0.21}, "glow": {"front": [.18, .76, -.42], "rear": [.14, .61, .76]}, "own_turns": ["f", "r"], "day": True},
    "paints": PAINTS, "share": 1.0}

if __name__ == "__main__":
    ASSET.mkdir(parents=True, exist_ok=True)
    kept, fast = "kept" in sys.argv, "fast" in sys.argv       # fast: no traced shade, to look at shapes
    if fast: np.savez(WORK / "none-open.npz", none=np.zeros(1))
    P = np.vstack([m[0][m[2]].reshape(-1, 3) for v in G.values() for m in v])
    print("reaches", P.min(0).round(3), P.max(0).round(3))
    SHEET["ends"] = near([-P[:, 2].min(), P[:, 2].max()], 3)
    fine = float(os.environ.get("FINE", 1.0))
    printed.picture(ASSET / "name.webp.bin", word("VINFAST", 0.0092, 0.5, 0.17), (.0760, .0150), "#d2d4d6", "#060607")
    count = pack.write(G, str(ASSET / "body.glb.bin"), mapped=("print",),
                       error={k: e * fine for k, e in dict(holder=.00022, paint=.00014, black=.0006, mat=.0006, rim=.0005, rubber=.0004, groove=.0004, metal=.0005, alloy=.0004, seat=.00022, chrome=.00025, disc=.0004, gloss=.0003, brake=.0006, tail=.0006, cover=.0004).items()}, usual=.0004 * fine,
                       turn=dict(black=.0015, rim=.0015, mat=.0015, rubber=.002, groove=.001, metal=.002, brake=.001, tail=.001, cover=.002), tone=dict(black=.0002, brake=.0001, tail=.0001, rim=.0002, rubber=.0002, groove=.0001),
                       rounded=("seat", "chrome"), covered=.02, seams=dict(paint=.006), shade=dict(reach=.45, samples=128, ground=[-.45, -1.0, .45, 1.05], clear=["lens"], alone=["wheel-f", "wheel-r"]), kept=kept or fast, tmp=str(WORK / ("none" if fast else "pack")))
    print(sorted(count.items(), key=lambda q: -q[1])[:14])
    (ASSET / "sheet.json").write_text(json.dumps(SHEET, indent=1) + "\n")
