"""Finished meshes into the files the game reads: body.glb.bin and the sheet. `kept` reuses the traced shade."""
from kit import *
import pickle
import shutil

from vehicles import pack

ID = os.environ.get("CAR", "vinfast_vf5")
ASSET = Path(os.environ.get("ASSET", ATUM / "assets/cars" / ID))
RECIPE = json.loads((ATUM / "recipes/cars" / ID / "recipe.json").read_text())
GLASS = ["windscreen", "rearscreen", "tint", "lens", "pane-l", "pane-r"]
CURVED = ["rim", "rubber", "metal", "beam", "chrome", "mirror"]
r4 = lambda q: [round(float(x), 4) for x in q]


def finishes(pane=dict(axis=[1.0, 0.5], travel=0.3, belt=[1.05, 0.0])):
    glass = lambda p, **k: dict(kind="glass", passes=p, **k)
    trim = lambda c, r, m=0.0, **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k)
    lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, **({"rough": .2} | k))
    white, red, amber = "#f4f8ff", "#ff1c10", "#ff7a10"
    first = {k: v for k, v in next(iter(RECIPE["paints"].values())).items() if k != "also"}
    F = dict(paint=dict(kind="paint", rough=0.42, **first), roof=dict(kind="paint", rough=0.42, **first))
    F.update(windscreen=glass(.42), rearscreen=glass(.12), tint=glass(.2), lens=glass(.94, tint="#ffffff", lamp=True))
    F.update({f"pane-{s}": glass(.55, axis=[k * pane["axis"][0], pane["axis"][1]], travel=k * pane["travel"], belt=pane["belt"]) for s, k in (("l", 1), ("r", -1))})
    F.update(trim=trim("#2a2b2d", .66, stipple=.5), skid=trim("#35373a", .55, stipple=.4), pillar=trim("#2d2e30", .5), black=trim("#08080a", .2), rubber=trim("#232221", .86), rim=trim("#cdcfd0", .32, .55))
    F.update(metal=trim("#8d8f92", .38, 1.0), chrome=trim("#c9ccd0", .14, 1.0), mirror=trim("#f2f4f5", .02, 1.0), reflector=trim("#7a0a08", .16), bowl=trim("#a9aeb4", .22, .6), smoked=trim("#1d0506", .1), within=trim("#101011", .9), liner=trim("#0c0c0d", .95), gap=trim("#050506", .85))
    F.update(cover=trim("#111214", .30), sign=trim("#16b5b4", .3), signband=trim("#e9c93a", .4))
    F.update(drl=lamp("#e2e6ea", white), beam=lamp("#1d2125", white, rough=.05), tail=lamp("#6a0806", red), brake=lamp("#7d0c08", red), reverse=lamp("#b9bcc0", white))
    F.update({f"turn-{e}{s}": lamp("#b9b2a4" if e == "f" else "#aaa39b", amber) for e in "fr" for s in "lr"})
    F.update({k: dict(F.get(k, {}), **v) for k, v in RECIPE.get("finishes", {}).items()})
    return F


def lighter(v, n, f, error):
    """Half the triangles or fewer before light is traced, for it is traced at every corner. Flat things and tyre tread bring far too many."""
    v, n, f = (np.asarray(q) for q in (v, n, f))
    i = pack.thin(v.astype(np.float32), n.astype(np.float32), f.astype(np.uint32), np.ones(len(v), np.float32), error, .02)
    used, i = np.unique(i, return_inverse=True)
    return v[used], n[used], i.reshape(-1, 3)


def parts(piv):
    P = {}
    for end in "fr":
        for side, s in (("l", -1), ("r", 1)):
            x, y, z = piv[end]
            P[f"wheel-{end}{side}"] = dict(role="wheel", pivot=r4((s * x, y, z)), radius=round(y, 4))
            if end == "f":
                P[f"hub-{end}{side}"] = dict(role="hub", pivot=r4((s * x, y, z)))
    return P


if __name__ == "__main__":
    kept = "kept" in sys.argv
    H = pickle.load(open(WORK / f"{ID}.pkl", "rb"))
    info = json.loads((WORK / f"{ID}.json").read_text())
    # A tyre a little too large for its axle's height is pressed flat below.
    for (g, m), rows in H.items():
        if g.startswith("wheel"):
            for v, *_ in rows:
                np.maximum(v[:, 1], 0, out=v[:, 1])
    TOL = dict(gap=.0015, paint=.0003, rubber=.0014, rim=.0003, trim=.0002, roof=.0003, black=.0007, metal=.0009, within=.003, liner=.003, chrome=.0002, cover=.0004, skid=.0006, pillar=.0004, drl=.0004)
    clear = ("paint", "roof", "black", "tint", "pane-l", "pane-r", "trim", "lens", "windscreen", "rearscreen", "pillar", "skid", "mirror")
    for (g, m), L in H.items():
        if m not in ("trim", "skid", "pillar", *GLASS):
            H[g, m] = [lighter(*pack.join([tuple(q[:3]) for q in L])[:3], (.4 if m not in ("paint", "roof") else .3) * TOL.get(m, .0005))]
    out = WORK / f"{ID}.glb"
    if "draft" in sys.argv:  # without the traced shade, to look at shapes
        pack.openness = lambda raw, *a, **k: {}
    count = pack.write(
        H, str(out), error=TOL, usual=.0005, turn=dict.fromkeys(clear, .02) | dict.fromkeys(("skid", "paint", "roof", "tail", "brake", "smoked", "reflector", "drl"), .035) | dict(trim=.05), tone={"paint": .002, "roof": .002, "black": .001, "trim": .002, "skid": .002}, rounded=CURVED,
        shade=dict(clear=GLASS, ground=[-.93, -2.2, .93, 2.1], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 96))), kept=kept, tmp=str(WORK / f"bake-{ID}"),
    )  # fmt: skip
    print(sorted(count.items(), key=lambda q: -q[1])[:14])
    a = np.vstack([m[0][np.unique(m[2])] for L in H.values() for m in L])
    side = np.vstack([m[0][np.unique(m[2])] for k, L in H.items() for m in L if k in (("body", "trim"), ("body", "paint"))])
    side = side[(side[:, 2] < -.9) | (side[:, 2] > -.4)]  # without the mirrors
    lamp = lambda *n: np.vstack([m[0][np.unique(m[2])] for k, L in H.items() for m in L if k[1] in n])
    front, rear = lamp("turn-fr").mean(0), lamp("turn-rr").mean(0)
    beam = lamp("beam")
    S = dict(version=1, id=ID, units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["size"] = [round(float(np.ptp(a[:, 2])), 3), round(float(np.ptp(side[:, 0])), 3), round(float(a[:, 1].max()), 3)]
    S["ends"] = [round(float(-a[:, 2].min()), 3), round(float(a[:, 2].max()), 3)]
    S["parts"], S["finishes"], S["plates"] = parts(info["pivots"]), finishes(info["pane"]), RECIPE["plates"]
    S["lights"] = dict(beam=dict(at=[0, round(float(beam[:, 1].mean()), 3), round(float(a[:, 2].min()) - .02, 3)], reach=26.0, low=.21), glow=dict(front=r4(front + [.05, 0, -.1]), rear=r4(rear + [.05, 0, .1])), own_turns=["f", "r"])
    S["paints"], S["share"], S["driver"], S["credit"] = (RECIPE[k] for k in ("paints", "share", "driver", "credit"))
    need = {m for _, m in H}
    assert not need - set(S["finishes"]), need - set(S["finishes"])
    S["finishes"] = {k: v for k, v in S["finishes"].items() if k in need}
    ASSET.mkdir(parents=True, exist_ok=True)
    shutil.copy(out, str(ASSET / "body.glb.bin") + ".new")
    write_json(ASSET / "sheet.json", S)
    os.replace(str(ASSET / "body.glb.bin") + ".new", ASSET / "body.glb.bin")
    print(S["size"], S["ends"], S["lights"])
