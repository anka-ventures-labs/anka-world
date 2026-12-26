"""Shade, thinning, body.glb.bin and the sheet. ASSET is the folder that the game reads."""
import pickle

from kit import *
from vehicles import pack, printed
from vehicles.twowheel import word
from vehicles.shapes import nrm

ASSET = Path(os.environ.get("ASSET", ATUM / "assets/bikes/vinfast_evo_grand"))
G = {}
for name in ("body", "rest", "head"):
    for k, v in pickle.load(open(WORK / f"{name}.pkl", "rb")).items(): G.setdefault(k, []).extend(v)
axis, rest = json.loads((WORK / "axis.json").read_text()), json.loads((WORK / "rest.json").read_text())
near = lambda v, n=4: [round(float(x), n) for x in v]
trim = lambda pigment, rough, metal=0.0, **k: dict(kind="trim", pigment=pigment, rough=rough, metal=metal, **k)
lamp = lambda pigment, glow=None, **k: dict(kind="lamp", pigment=pigment, **({"glow": glow} if glow else {}), **k)
PAINTS = json.loads((MEASURED / "paints.json").read_text())["paints"]
FIRST = "Vàng Cát"
FINISHES = {
    "paint": dict(kind="paint", **{k: v for k, v in PAINTS[FIRST].items() if k != "also"}, rough=0.32),
    "black": trim("#1a1a1c", .58, stipple=.5), "mat": trim("#1d1d1f", .72, stipple=.7), "gloss": trim("#060607", .10), "holder": trim("#1a1a1c", .58, stipple=.5), "print": dict(kind="print", picture="name.webp.bin", rough=.10), "groove": trim("#08080a", .8), "seat": trim("#1c1c1f", .60, stipple=.8), "thread": trim("#aeb0b2", .8),
    "rubber": trim("#232324", .86), "rim": trim("#121214", .38, .2), "metal": trim("#a3a5a8", .34, 1.0), "alloy": trim("#cfd0d1", .34, .7), "silver": trim("#b9bbbd", .38, .6), "satin": trim("#d3d5d7", .24, .9), "chrome": trim("#e2e3e4", .14, 1.0),
    "disc": trim("#1a1a1b", .36, .5), "bore": trim("#6d6d6e", .7), "mirror": trim("#f2f4f5", .02, 1.0), "screen": trim("#4b564e", .12), "reflector": trim("#7a0806", .15), "cover": trim("#6d0d10", .08), "decal": trim(PAINTS[FIRST]["also"]["decal"], .45), "gold": trim("#cdb56a", .30, .7), "label": trim("#b4b5b6", .45, .3), "lens": dict(kind="glass", passes=.86, tint="#ffffff", lamp=True),
    "drl": lamp("#d9dcdf", "#f4f8ff"), "beam": lamp("#a9adb2", "#f4f8ff"), "tail": lamp("#e0201a", "#ff1c10", rough=.2, metal=.85), "brake": lamp("#e0201a", "#ff1c10", rough=.16, metal=.85),
    **{f"turn-{q}": lamp("#dcd8d0", rough=.16, metal=.9) for q in ("fr", "fl", "rr", "rl")}}
RF, RR = .2334, .2334
bar_, grip = np.array(axis["bar"]), np.array(axis["grip"])
SHEET = {
    "version": 1, "id": "vinfast_evo_grand", "units": "metres, X right, Y up, -Z forward, origin on the ground between the axles, standing upright",
    "size": [1.856, 0.675, 1.133], "ends": None,
    "parts": {
        "bar": dict(role="fork", pivot=near(axis["at"]), axis=near(axis["up"]), lock=0.72),
        "fork": dict(role="fork", pivot=near(axis["at"]), axis=near(axis["up"]), lock=0.72, planted=True),
        "wheel-f": dict(role="wheel", pivot=near(axis["axle"]), radius=RF, on="fork"), "wheel-r": dict(role="wheel", pivot=near(rest["wheel"]), radius=RR),
        "arm": dict(role="arm", pivot=near(rest["arm"])), "stand": dict(role="stand", pivot=near(rest["stand"]["pivot"]), axis=near(rest["stand"]["axis"]), angle=round(rest["stand"]["angle"], 4), lean=round(rest["stand"]["lean"], 4), foot=near(rest["stand"]["foot"]))},
    "finishes": FINISHES,
    # Hips, wrists and ankles as tools/people/crowd.py takes them, right side given. `grips` is where the palm closes, on the middle of the bar's end.
    "rider": {"hip": [0, .858, .170], "hands": near(bar_ + (grip - bar_) * .62 + [.050, .021, .006], 3), "grips": near(bar_ + (grip - bar_) * .62), "bar": near(nrm(grip - bar_)), "grip": [-.035, -.1], "feet": [.120, .425, -.130], "knees": .12, "lean": 9},
    "pillion": {"hip": [0, .900, .520], "hands": [.17, .96, .36], "feet": [.262, .440, .235], "knees": .6, "lean": 4},
    "plates": [dict(center=near(rest["plate"]["center"]), size=[0.19, 0.14], tilt=round(rest["plate"]["tilt"], 4))],
    "lights": {"beam": {"at": [0, 1.038, -.420], "reach": 24.0, "low": 0.21}, "glow": {"front": [.17, .75, -.45], "rear": [.075, .650, .830]}, "own_turns": ["f", "r"], "day": True},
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
    printed.picture(ASSET / "name.webp.bin", word("VINFAST", 0.0105, 0.62, 0.16), (.0900, .0170), "#b4b5b6", "#060607")
    count = pack.write(G, str(ASSET / "body.glb.bin"), mapped=("print",),
                       error={k: e * fine for k, e in dict(holder=.00022, paint=.00019, black=.0007, mat=.0005, rim=.0005, rubber=.0005, groove=.0005, metal=.0006, alloy=.0005, silver=.0003, satin=.0003, seat=.00028, thread=.0005, chrome=.0004, disc=.0005, gloss=.0004, brake=.0004, tail=.0004, cover=.0003, decal=.0002, gold=.0002, label=.0005).items()}, usual=.0004 * fine,
                       turn=dict(black=.0018, rim=.0018, mat=.0015, rubber=.0025, groove=.0015, metal=.0025, alloy=.002, thread=.004, brake=.001, tail=.001, cover=.001, decal=.003, gold=.003, bore=.004), tone=dict(black=.0002, brake=.0001, tail=.0001, rim=.0002, rubber=.0002, groove=.0001, thread=.0001),
                       rounded=("seat", "chrome"), covered=.02, seams=dict(paint=.006), shade=dict(reach=.45, samples=128, ground=[-.45, -1.05, .45, 1.10], clear=["lens"], alone=["wheel-f", "wheel-r"]), kept=kept or fast, tmp=str(WORK / ("none" if fast else "pack")))
    print(sorted(count.items(), key=lambda q: -q[1])[:18])
    (ASSET / "sheet.json").write_text(json.dumps(SHEET, indent=1, ensure_ascii=False) + "\n")
