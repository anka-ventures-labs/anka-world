"""Finished meshes into the files the game reads: body.glb.bin and sheet.json, and recipe.json for the tests.
export.py [kept] [fast]: kept reuses the traced shade, fast leaves it out. ASSET: where they go."""
import json, os, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[2] / "tools")]
from vehicles import pack
WORK = Path(os.environ.get("WORK", ".")); ASSET = Path(os.environ.get("ASSET", HERE.parents[2] / "assets/cars/mazda_cx5")); RADIUS = .712 / 2
r4 = lambda q: [round(float(x), 4) for x in q]; PAINTS = json.loads((HERE / "measured/paints.json").read_text())
glass = lambda p, **k: dict(kind="glass", passes=p, **k); trim = lambda c, r, m=0., **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k); lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, rough=.2, **k)
WHITE, RED, AMBER = "#f1f5ff", "#ff1c10", "#ff7a10"
def finishes():
    first = next(iter(PAINTS["paints"].values())); F = dict(paint=dict(kind="paint", rough=.42, **first), windscreen=glass(.34), tint=glass(.10), rearscreen=glass(.10), lens=glass(.90, tint="#ffffff", lamp=True))
    F.update(trim=trim("#2a2b2c", .60, stipple=.7), black=trim("#070708", .24), gloss=trim("#060607", .10), grille=trim("#1b1d1f", .28, .4), within=trim("#0b0b0c", .9), rubber=trim("#232221", .86), rim=trim("#b9bbbd", .28, .85), rimdark=trim("#0d0e10", .16), chrome=trim("#c9ccd0", .14, 1.), silver=trim("#a9acb0", .24, .8), mirror=trim("#9aa0a6", .04, 1.), reflector=trim("#8c0f0c", .18))
    F.update(beam=lamp("#5a5f66", WHITE), drl=lamp("#aeb2b6", WHITE), tail=lamp("#7d0b08", RED), brake=lamp("#6b0a07", RED), taillens=trim("#560608", .08), reverse=lamp("#b9bcbf", WHITE)); F.update({"turn-" + e: lamp("#b4b2ae", AMBER) for e in ("fl", "fr", "rl", "rr")})
    return F
def parts(piv):
    P = {f"wheel-{e}{n}": dict(role="wheel", pivot=r4((s * piv[e][0], *piv[e][1:])), radius=round(RADIUS, 5)) for e in "fr" for n, s in (("l", -1), ("r", 1))}
    for e, hinge in (("f", (.85, .75, -.80)), ("r", (.86, .75, .20))):
        for n, s in (("l", -1), ("r", 1)): P[f"door-{e}{n}"] = dict(role="door", pivot=r4((s * hinge[0], *hinge[1:])), angle=round(s * 1.12, 3))
    return P
CURVED = ["rim", "rubber", "beam", "drl", "tail", "brake", "turn-fl", "turn-fr", "turn-rl", "turn-rr", "chrome", "reverse", "silver"]
if __name__ == "__main__":
    kept, fast = "kept" in sys.argv, "fast" in sys.argv
    if fast: np.savez(WORK / "bake-none-open.npz", none=np.zeros(1))
    H = pickle.load(open(WORK / "body.pkl", "rb")); H["body", "paint"] = H["body", "paint"] + H.pop(("body", "roof")); info = json.loads((WORK / "body.json").read_text())
    tol = dict(paint=.00034, rubber=.0014, rim=.0005, rimdark=.0009, trim=.0008, black=.0011, within=.004, chrome=.0005, gloss=.0006, tint=.0006, windscreen=.0005, rearscreen=.0005, lens=.0008, tail=.0007, brake=.0007, taillens=.0005, silver=.0006, grille=.0010, drl=.0006, reflector=.0007)
    count = pack.write(H, str(WORK / "body.glb"), error=tol, turn=dict.fromkeys(("paint", "gloss", "tint", "windscreen", "rearscreen", "black"), .02), tone=dict(paint=.003, black=.0015, trim=.001), rounded=CURVED,
        shade=dict(clear=["windscreen", "tint", "rearscreen", "lens"], ground=[-.95, -2.35, .95, 2.3], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 96))), kept=kept or fast, tmp=str(WORK / ("bake-none" if fast else "bake-body")), covered=.02)
    c = {}
    for n, k in count.items(): c[n.split("_")[1]] = c.get(n.split("_")[1], 0) + k
    print(c); V = np.concatenate([m[0] for ms in H.values() for m in ms]); W = np.concatenate([m[0] for (p, f), ms in H.items() for m in ms if f in ("paint", "trim") and p == "body" and np.abs(m[0][:, 0]).max() < .97])
    S = dict(version=1, id="mazda_cx5", units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["size"], S["ends"] = [round(float(np.ptp(V[:, 2])), 3), round(float(np.ptp(W[:, 0])), 3), round(float(V[:, 1].max()), 3)], [round(float(-V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)]
    S["parts"], S["finishes"] = parts(info["pivots"]), None
    S["plates"] = [dict(center=[0, .455, round(float(info["front"]), 3)], size=[.52, .11], tilt=0., front=True), dict(center=[0, .860, round(float(info["rear"]), 3)], size=[.33, .165], tilt=0., front=False)]
    S["lights"] = dict(own_turns=["f", "r"], day=True, beam=dict(at=[0, .80, -2.36], reach=30., low=.18), glow=dict(front=[.70, .82, -2.05], rear=[.72, 1.10, 2.08]))
    S["driver"] = [-.38, 1.34, .10]
    SOURCE = dict(title="Mazda CX-5, measured in photographs", author="Atum World", page="https://github.com/anka-ventures-labs/atum-world/tree/main/recipes/cars/mazda_cx5")
    S["credit"] = f"{SOURCE['title']}, by {SOURCE['author']}, {SOURCE['page'][8:]}. Not made or endorsed by Mazda"
    S["finishes"], S["paints"], S["share"] = finishes(), PAINTS["paints"], PAINTS["share"]
    ASSET.mkdir(parents=True, exist_ok=True); data = (WORK / "body.glb").read_bytes()
    (ASSET / "body.glb.bin.new").write_bytes(data); (ASSET / "sheet.json.new").write_text(json.dumps(S, indent=1)); os.replace(ASSET / "body.glb.bin.new", ASSET / "body.glb.bin"); os.replace(ASSET / "sheet.json.new", ASSET / "sheet.json")
    # What the tests hold a car without a cabin to: the published size, the paints, whom to credit.
    known = dict(id=S["id"], name="Mazda CX-5 (KF), sold in Viet Nam from 2017", source=SOURCE, credit=S["credit"], size=[4.550, 1.840, 1.680], wheelbase=2.700, paints=S["paints"], share=S["share"]); (HERE / "recipe.json").write_text(json.dumps(known, indent=1) + "\n")
    print(ASSET, S["size"], S["ends"], sum(count.values()), "triangles", round(len(data) / 1e6, 2), "MB")
