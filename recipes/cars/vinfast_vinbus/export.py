"""Finished meshes into the files the game reads: body.glb.bin and the sheet. `draft` leaves the traced shade out, to look at shapes."""
from skin import *
from kit import write_json
import os
import pickle
import shutil

from vehicles import pack

WORK = Path(os.environ.get("WORK", "."))
RECIPE = json.loads((HERE / "recipe.json").read_text())
ID = RECIPE["id"]
NAME = ID + "_plain" * ("plain" in sys.argv)  # see body.py
ASSET = Path(os.environ.get("ASSET", HERE.parent.parent.parent / "assets/cars" / ID))
r4 = lambda q: [round(float(x), 4) for x in q]
GLASS = ["windscreen", "tint"]


def finishes():
    trim = lambda c, r, m=0.0, **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k)
    lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, **({"rough": .2} | k))
    white, red, amber = "#f4f8ff", "#ff1c10", "#ff7a10"
    F = dict(paint=dict(kind="paint", rough=.42, **next(iter(RECIPE["paints"].values()))), windscreen=dict(kind="glass", passes=.62), tint=dict(kind="glass", passes=.36))
    F.update(black=trim("#0b0c0d", .10), skirt=trim("#1f1f20", .55), lip=trim("#111213", .5), frame=trim("#151617", .38), matrix=trim("#0d0d0e", .32), stripe=trim("#1c86cf", .35), gap=trim("#050506", .85))
    F.update(rubber=trim("#262523", .88), steel=trim("#8b8a85", .5, .55), hub=trim("#6f6e6a", .5, .5), metal=trim("#b8babc", .35, .9), chrome=trim("#cfd2d5", .16, 1.0), mirror=trim("#f2f4f5", .02, 1.0), bowl=trim("#c2c6ca", .2, .8))
    F.update(red=trim("#c5161a", .4), white=trim("#e8e9ea", .4), yellow=trim("#e0a81c", .35), amber=trim("#c8590c", .2), reflector=trim("#7a0a08", .16))
    F.update(lining=trim("#a9abad", .7), floor=trim("#3f4247", .8), within=trim("#1a1b1c", .8), seat=trim("#23314a", .6), rail=trim("#c9a51f", .35), aircon=trim("#c9ccce", .6))
    F.update(saloon=lamp("#e6e8ea", white), drl=lamp("#d5d9dd", white), beam=lamp("#8f969c", white, rough=.05), tail=lamp("#6a0806", red), brake=lamp("#7d0c08", red), reverse=lamp("#b9bcc0", white))
    F.update({f"turn-{e}{s}": lamp("#c98a3a" if e == "f" else "#b5b3ae", amber) for e in "fr" for s in "lr"})
    return F


if __name__ == "__main__":
    H = pickle.load(open(WORK / f"{NAME}.pkl", "rb"))
    info = json.loads((WORK / f"{NAME}.json").read_text())
    F = finishes()
    need = {m for _, m in H}
    assert not need - set(F), need - set(F)
    TOL = dict(paint=.0008, black=.0012, skirt=.0015, gap=.004, lining=.004, floor=.004, within=.003, seat=.002, rail=.0012, steel=.0010, rubber=.0012, stripe=.0008, hub=.0008, tint=.002, lip=.0008, white=.0002, chrome=.0004)

    def lighter(v, n, f, error):
        """Fewer corners before light is traced, for it is traced at every one."""
        i = pack.thin(v.astype(np.float32), n.astype(np.float32), f.astype(np.uint32), np.ones(len(v), np.float32), error, .03)
        used, i = np.unique(i, return_inverse=True)
        return v[used], n[used], i.reshape(-1, 3)

    for (g, m), L in H.items():
        if m not in GLASS + ["black", "skirt", "lining", "floor", "stripe", "red", "white", "yellow"]:
            H[g, m] = [lighter(*pack.join([tuple(q[:3]) for q in L])[:3], .4 * TOL.get(m, .001))]
    if "draft" in sys.argv:
        pack.openness = lambda raw, *a, **k: {}
    out = WORK / f"{NAME}.glb"
    wheels_ = ["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"]
    count = pack.write(H, str(out), error=TOL, usual=.001, turn=dict.fromkeys(("paint", "black", "tint", "windscreen", "skirt", "mirror"), .03), tone={"paint": .004, "black": .004, "skirt": .004, "lining": .01, "floor": .01}, rounded=["stripe", "red", "white", "yellow", "amber", "rubber", "steel", "hub", "chrome", "mirror", "rail"],
                       shade=dict(clear=GLASS, ground=[-1.3, -5.2, 1.3, 5.6], alone=wheels_, reach=.7, samples=int(os.environ.get("SAMPLES", 64))), kept="kept" in sys.argv, tmp=str(WORK / f"bake-{NAME}"))  # fmt: skip
    print(sorted(count.items(), key=lambda q: -q[1])[:16])
    a = np.vstack([m[0][np.unique(m[2])] for L in H.values() for m in L])
    side = np.vstack([m[0][np.unique(m[2])] for k, L in H.items() for m in L if k == ("body", "paint")])
    lamp = lambda n: np.vstack([m[0][np.unique(m[2])] for k, L in H.items() for m in L if k[1] == n])
    parts = {}
    for end in "fr":
        for s, k in (("l", -1), ("r", 1)):
            x, y, z = info["pivots"][end]
            parts[f"wheel-{end}{s}"] = dict(role="wheel", pivot=r4((k * x, y, z)), radius=round(y, 4))
    for name, row in info["doors"].items():
        parts[name] = dict(role="door", pivot=row["pivot"], angle=row["angle"])
    nose = float(a[:, 2].min())  # the mirror reaches ahead of the bumper
    S = dict(version=1, id=ID, units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["size"] = [round(float(np.ptp(side[:, 2])), 3), round(float(np.ptp(side[:, 0])), 3), round(float(a[:, 1].max()), 3)]
    S["ends"] = [round(float(-a[:, 2].min()), 3), round(float(a[:, 2].max()), 3)]
    S["parts"], S["finishes"], S["plates"], S["displays"] = parts, {k: v for k, v in F.items() if k in need}, RECIPE["plates"], info["displays"]
    S["lights"] = dict(beam=dict(at=[0, round(float(lamp("beam")[:, 1].mean()), 3), round(nose - .02, 3)], reach=26.0, low=.21), own_turns=["f", "r"], saloon=["lining", "floor", "within", "seat", "rail", "frame"], glow=dict(front=r4(lamp("turn-fr").mean(0) + [.05, 0, -.1]), rear=r4(lamp("turn-rr").mean(0) + [.05, 0, .1])))
    S["paints"], S["share"], S["driver"], S["chairs"], S["credit"] = (RECIPE[k] for k in ("paints", "share", "driver", "chairs", "credit"))
    ASSET.mkdir(parents=True, exist_ok=True)
    shutil.copy(out, str(ASSET / "body.glb.bin") + ".new")
    write_json(ASSET / "sheet.json", S)
    os.replace(str(ASSET / "body.glb.bin") + ".new", ASSET / "body.glb.bin")
    print(S["size"], S["ends"], S["lights"])
