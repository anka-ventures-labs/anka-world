"""Shade, thinning, body.glb.bin and the sheet. ASSET is the folder that the game reads."""
import pickle

from kit import *
from vehicles import pack
from vehicles.shapes import nrm

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/bikes/honda_vision"))
G = {}
for name in ("body", "rest", "head"):
    for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): G.setdefault(k, []).extend(v)
axis, rest = json.loads((WORK / "axis.json").read_text()), json.loads((WORK / "rest.json").read_text())
near = lambda v, n=4: [round(float(x), n) for x in v]
trim = lambda pigment, rough, metal=0.0, **k: dict(kind="trim", pigment=pigment, rough=rough, metal=metal, **k)
lamp = lambda pigment, glow=None, **k: dict(kind="lamp", pigment=pigment, **({"glow": glow} if glow else {}), **k)
PAINTS = json.loads((MEASURED / "paints.json").read_text())["paints"]
FIRST = "Bạc đen"
OWN = PAINTS[FIRST]
FINISHES = {
    "paint": dict(kind="paint", **OWN), "mat": trim("#242527", .56, stipple=.6), "black": trim("#141416", .60, stipple=.5), "gloss": trim("#060607", .08), "groove": trim("#08080a", .8), "seat": trim("#1d1e20", .60, stipple=.8), "red": trim("#b3101c", .34), "stripe": trim("#5d626b", .32, .3), "mark": trim("#e8e9ea", .40),
    "rubber": trim("#232324", .86), "rim": trim("#202123", .40, .2), "metal": trim("#a3a5a8", .34, 1.0), "alloy": trim("#c4c5c6", .38, .7), "case": trim("#9b9da0", .46, .6), "pipe": trim("#1b1c1e", .52, .3), "chrome": trim("#e2e3e4", .14, 1.0), "silver": trim("#c9cbcd", .34, .6), "satin": trim("#aeb2b6", .22, .9),
    "disc": trim("#b4b6b8", .28, 1.0), "bore": trim("#1c1c1d", .8), "mirror": trim("#f2f4f5", .02, 1.0), "screen": dict(kind="glass", passes=.80, tint="#ffffff", lamp=True), "needle": trim("#f0561c", .4), "reflector": trim("#7a0806", .15), "label": trim("#8f9498", .5), "lens": dict(kind="glass", passes=.90, tint="#ffffff", lamp=True),
    "beam": lamp("#c9cdd0", "#fff0d8", rough=.12), "tail": lamp("#e0201a", "#ff1c10", rough=.2, metal=.85), "brake": lamp("#e0201a", "#ff1c10", rough=.16, metal=.85),
    **{f"turn-{q}": lamp("#e39a4a", rough=.16, metal=.9) for q in ("fr", "fl", "rr", "rl")}}
RF, RR = .2752, .2588
bar_, grip = np.array(axis["bar"]), np.array(axis["grip"])
SHEET = {
    "version": 1, "id": "honda_vision", "units": "metres, X right, Y up, -Z forward, origin on the ground between the axles, standing upright",
    "size": [1.925, 0.686, 1.126], "ends": None,
    "parts": {
        "bar": dict(role="fork", pivot=near(axis["at"]), axis=near(axis["up"]), lock=0.72),
        "fork": dict(role="fork", pivot=near(axis["at"]), axis=near(axis["up"]), lock=0.72, planted=True),
        "wheel-f": dict(role="wheel", pivot=near(axis["axle"]), radius=RF, on="fork"), "wheel-r": dict(role="wheel", pivot=near(rest["wheel"]), radius=RR),
        "arm": dict(role="arm", pivot=near(rest["arm"])), "stand": dict(role="stand", pivot=near(rest["stand"]["pivot"]), axis=near(rest["stand"]["axis"]), angle=round(rest["stand"]["angle"], 4), lean=round(rest["stand"]["lean"], 4), foot=near(rest["stand"]["foot"]))},
    "finishes": FINISHES,
    # Hips, wrists and ankles as tools/people/crowd.py takes them, right side given. `grips` is where the palm closes, on the middle of the bar's end.
    "rider": {"hip": [0, .872, .150], "hands": near(bar_ + (grip - bar_) * .62 + [.050, .021, .006], 3), "grips": near(bar_ + (grip - bar_) * .62), "bar": near(nrm(grip - bar_)), "grip": [-.035, -.1], "feet": [.115, .415, -.130], "knees": .12, "lean": 9},
    "pillion": {"hip": [0, .915, .480], "hands": [.17, .98, .33], "feet": [.262, .470, .300], "knees": .6, "lean": 4},
    "plates": [dict(center=near(rest["plate"]["center"]), size=[0.19, 0.14], tilt=round(rest["plate"]["tilt"], 4))],
    "lights": {"beam": {"at": [0, 1.020, -.420], "reach": 24.0, "low": 0.21}, "glow": {"front": [.155, .800, -.440], "rear": [.130, .745, .800]}, "own_turns": ["f", "r"], "day": True},
    "paints": PAINTS, "share": 1.0}

if __name__ == "__main__":
    ASSET.mkdir(parents=True, exist_ok=True)
    kept, fast = "kept" in sys.argv, "fast" in sys.argv       # fast: no traced shade, to look at shapes
    if fast: np.savez(WORK / "none-open.npz", none=np.zeros(1))
    P = np.vstack([m[0][m[2]].reshape(-1, 3) for v in G.values() for m in v])
    print("reaches", P.min(0).round(4), P.max(0).round(4), "length", round(float(np.ptp(P[:, 2])), 4))
    low = np.vstack([m[0][m[2]].reshape(-1, 3) for (part, f), v in G.items() for m in v if f != "mirror"])
    SHEET["ends"] = near([-P[:, 2].min(), P[:, 2].max()], 3)
    fine = float(os.environ.get("FINE", 1.0))
    count = pack.write(G, str(ASSET / "body.glb.bin"),
                       error={k: e * fine for k, e in dict(paint=.00025, mat=.00036, black=.0011, pipe=.0006, mark=.0005, stripe=.0004, red=.0008, case=.0007, silver=.0005, satin=.0005, label=.0005, rim=.0006, disc=.0005, bore=.0005, rubber=.0008, groove=.0009, metal=.0009, alloy=.0007, seat=.00028, thread=.0005, chrome=.0004, gloss=.0004, brake=.0004, tail=.0004, cover=.0003).items()}, usual=.0004 * fine,
                       turn=dict(black=.0018, pipe=.0025, mark=.004, stripe=.004, red=.0025, case=.003, rim=.002, bore=.004, rubber=.0025, groove=.0015, metal=.0025, alloy=.002, brake=.001, tail=.001, cover=.001), tone=dict(black=.0002, pipe=.0002, case=.0002, brake=.0001, tail=.0001, rim=.0002, rubber=.0002, groove=.0001),
                       rounded=("seat", "chrome"), covered=.02, seams=dict(paint=.006), shade=dict(reach=.45, samples=128, ground=[-.45, -1.05, .45, 1.10], clear=["lens"], alone=["wheel-f", "wheel-r"]), kept=kept or fast, tmp=str(WORK / ("none" if fast else "pack")))
    print(sorted(count.items(), key=lambda q: -q[1])[:18])
    (ASSET / "sheet.json").write_text(json.dumps(SHEET, indent=1, ensure_ascii=False) + "\n")
