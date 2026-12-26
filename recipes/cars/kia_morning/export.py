"""Finished meshes into the files the game reads: body.glb.bin and sheet.json, and recipe.json for the tests. The roof is a finish of its own, for a customer's second colour.
export.py [kept] [fast]: kept reuses the traced shade, fast leaves it out. ASSET: where they go."""
import json, os, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[2] / "tools")]
from vehicles import pack
WORK = Path(os.environ.get("WORK", ".")); ASSET = Path(os.environ.get("ASSET", HERE.parents[2] / "assets/cars/kia_morning")); TYRE = .4064 + 2 * .195 * .45
r4 = lambda q: [round(float(x), 4) for x in q]; PAINTS = json.loads((HERE / "measured/paints.json").read_text())
glass = lambda p, **k: dict(kind="glass", passes=p, **k); trim = lambda c, r, m=0., **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k); lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, rough=.2, **k)
WHITE, RED, AMBER = "#f1f5ff", "#ff1c10", "#ff7a10"
def finishes():
    first = next(iter(PAINTS["paints"].values())); F = dict(paint=dict(kind="paint", rough=.42, **first), roof=dict(kind="paint", rough=.42, **first), windscreen=glass(.72), tint=glass(.20, ahead=[.62, .60]), rearscreen=glass(.20), lens=glass(.90, tint="#ffffff", lamp=True))
    F.update(trim=trim("#2b2c2e", .62, stipple=.7), black=trim("#070708", .20), gloss=trim("#060607", .10), grille=trim("#17181a", .42), within=trim("#0b0b0c", .9), rubber=trim("#232221", .86), rim=trim("#b4b7bb", .30, .85), rimdark=trim("#2a2b2d", .36, .4), smoke=trim("#3a3c40", .16, .5), metal=trim("#8a8c8f", .35, 1.), chrome=trim("#c9ccd0", .14, 1.), silver=trim("#b9bcc0", .22, .8), mirror=trim("#f2f4f5", .02, 1.), reflector=trim("#8d0f0c", .22))
    F.update(beam=lamp("#5a5e64", WHITE), drl=lamp("#b4b8bc", WHITE), tail=lamp("#7a0906", RED), brake=lamp("#5e0906", RED), reverse=lamp("#b4b7ba", WHITE)); F.update({"turn-" + e: lamp("#8f8a84" if e[0] == "f" else "#aaa49c", AMBER) for e in ("fl", "fr", "rl", "rr")})
    return F
def parts(piv):
    P = {f"wheel-{e}{n}": dict(role="wheel", pivot=r4((s * piv[e][0], *piv[e][1:])), radius=round(TYRE / 2, 5)) for e in "fr" for n, s in (("l", -1), ("r", 1))}
    for e, hinge in (("f", (.74, .65, -.82)), ("r", (.76, .65, .22))):
        for n, s in (("l", -1), ("r", 1)): P[f"door-{e}{n}"] = dict(role="door", pivot=r4((s * hinge[0], *hinge[1:])), angle=round(s * 1.12, 3))
    return P
CURVED = ["rim", "rimdark", "drl", "metal", "rubber", "beam", "tail", "brake", "turn-fl", "turn-fr", "turn-rl", "turn-rr", "chrome", "reverse", "silver"]
if __name__ == "__main__":
    kept, fast = "kept" in sys.argv, "fast" in sys.argv
    if fast: np.savez(WORK / "bake-none-open.npz", none=np.zeros(1))
    H = pickle.load(open(WORK / "body.pkl", "rb")); info = json.loads((WORK / "body.json").read_text())
    tol = dict(paint=.00031, roof=.0004, rubber=.0011, rim=.0008, rimdark=.0009, smoke=.0009, drl=.0006, metal=.0010, trim=.0007, black=.0010, within=.004, chrome=.0005, gloss=.0006, tint=.0006, windscreen=.0005, rearscreen=.0005, lens=.0010, tail=.0008, brake=.0010, reverse=.0008, silver=.0009, grille=.0006, reflector=.0005)
    count = pack.write(H, str(WORK / "body.glb"), error=tol, turn=dict.fromkeys(("gloss", "black",), .02), mirrors=("paint", "roof", "tint", "windscreen", "rearscreen",), tone=dict(paint=.003, roof=.003, black=.0015, trim=.001), rounded=CURVED,
        shade=dict(clear=["windscreen", "tint", "rearscreen", "lens"], ground=[-.76, -1.84, .76, 1.67], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 96))), kept=kept or fast, tmp=str(WORK / ("bake-none" if fast else "bake-body")), covered=.02)
    c = {}
    for n, k in count.items(): c[n.split("_")[1]] = c.get(n.split("_")[1], 0) + k
    print(c); V = np.concatenate([m[0] for ms in H.values() for m in ms]); W = np.concatenate([m[0] for (p, f), ms in H.items() for m in ms if f in ("trim", "paint") and not (p.startswith("door") and np.abs(m[0][:, 0]).max() > .84)])
    S = dict(version=1, id="kia_morning", units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["size"], S["ends"] = [round(float(np.ptp(V[:, 2])), 3), round(float(np.ptp(W[:, 0])), 3), round(max(float(m[0][:, 1].max()) for (p, f), ms in H.items() if f == "roof" for m in ms), 3)], [round(float(-V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)]
    S["parts"], S["finishes"] = parts(info["pivots"]), None
    S["plates"] = [dict(center=[0, .448, round(float(info["front"]), 3)], size=[.52, .11], tilt=0., front=True), dict(center=[0, .510, round(float(info["rear"]), 3)], size=[.33, .165], tilt=0., front=False)]
    S["lights"] = dict(own_turns=["f", "r"], day=True, beam=dict(at=[0, .76, -1.91], reach=28., low=.20), glow=dict(front=[.56, .77, -1.60], rear=[.66, .90, 1.56]))
    S["driver"] = [-.32, 1.20, .08]
    SOURCE = dict(title="Kia Morning GT-Line, measured in photographs", author="Atum World", page="https://github.com/anka-ventures-labs/atum-world/tree/main/recipes/cars/kia_morning", licence="the engine's own", how="Drawn from published sizes and five photographs of one car with solved cameras, by the recipe on that page")
    S["credit"] = f"{SOURCE['title']}, by {SOURCE['author']}, {SOURCE['page'][8:]}. Not made or endorsed by Kia"
    S["finishes"], S["paints"], S["share"] = finishes(), PAINTS["paints"], PAINTS["share"]
    ASSET.mkdir(parents=True, exist_ok=True); data = (WORK / "body.glb").read_bytes()
    (ASSET / "body.glb.bin.new").write_bytes(data); (ASSET / "sheet.json.new").write_text(json.dumps(S, indent=1)); os.replace(ASSET / "body.glb.bin.new", ASSET / "body.glb.bin"); os.replace(ASSET / "sheet.json.new", ASSET / "sheet.json")
    # What the tests hold a car without a cabin to: the published size, the paints, whom to credit.
    known = dict(id=S["id"], name="Kia Morning GT-Line, 2020 on", source=SOURCE, credit=S["credit"], size=[3.595, 1.595, 1.485], wheelbase=2.400, paints=S["paints"], share=S["share"]); (HERE / "recipe.json").write_text(json.dumps(known, indent=1) + "\n")
    print(ASSET, S["size"], S["ends"], sum(count.values()), "triangles", round(len(data) / 1e6, 2), "MB")
