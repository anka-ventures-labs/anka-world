"""Finished meshes into the files the game reads: body.glb.bin and sheet.json, and recipe.json for the tests. The roof is a finish of its own, for a taxi's or a customer's second colour.
export.py [kept] [fast]: kept reuses the traced shade, fast leaves it out. ASSET: where they go."""
import json, os, pickle, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[2] / "tools")]
from vehicles import pack
WORK = Path(os.environ.get("WORK", ".")); ASSET = Path(os.environ.get("ASSET", HERE.parents[2] / "assets/cars/vinfast_limo")); TYRE = .4572 + 2 * .235 * .55
r4 = lambda q: [round(float(x), 4) for x in q]; TAXI = os.environ.get("CAR") == "vinfast_limo_taxi"; OWN = HERE.parent / "vinfast_limo_taxi" if TAXI else HERE; PAINTS = json.loads((OWN / ("paints.json" if TAXI else "measured/paints.json")).read_text())
glass = lambda p, **k: dict(kind="glass", passes=p, **k); trim = lambda c, r, m=0., **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k); lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, rough=.2, **k)
WHITE, RED, AMBER = "#f1f5ff", "#ff1c10", "#ff7a10"
def finishes():
    first = next(iter(PAINTS["paints"].values())); F = dict(paint=dict(kind="paint", rough=.42, **first), roof=dict(kind="paint", rough=.42, **first), windscreen=glass(.72), tint=glass(.20, ahead=[.62, .60]), rearscreen=glass(.20), lens=glass(.90, tint="#ffffff", lamp=True))
    F.update(trim=trim("#2b2c2e", .62, stipple=.7), black=trim("#070708", .20), gloss=trim("#060607", .10), grille=trim("#1a1b1d", .40), within=trim("#0b0b0c", .9), rubber=trim("#232221", .86), rim=trim("#b4b7bb", .30, .85), rimdark=trim("#101113", .34), chrome=trim("#c9ccd0", .14, 1.), silver=trim("#b9bcc0", .22, .8), mirror=trim("#f2f4f5", .02, 1.), reflector=trim("#8d0f0c", .22))
    F.update(beam=lamp("#3a3e44", WHITE), drl=lamp("#aeb2b6", WHITE), tail=lamp("#6a0906", RED), brake=lamp("#7a0c08", RED), reverse=lamp("#c3c6c9", WHITE)); F.update({"turn-" + e: lamp("#94552e" if e[0] == "f" else "#a05a34", AMBER) for e in ("fl", "fr", "rl", "rr")})
    if TAXI: F.update(decal=trim("#e6e6e2", .45), signal=trim("#c9742c", .45))
    return F
def parts(piv):
    P = {f"wheel-{e}{n}": dict(role="wheel", pivot=r4((s * piv[e][0], *piv[e][1:])), radius=round(TYRE / 2, 5)) for e in "fr" for n, s in (("l", -1), ("r", 1))}
    for e, hinge in (("f", (.84, .65, -.90)), ("r", (.86, .65, .18))):
        for n, s in (("l", -1), ("r", 1)): P[f"door-{e}{n}"] = dict(role="door", pivot=r4((s * hinge[0], *hinge[1:])), angle=round(s * 1.12, 3))
    return P
CURVED = ["rim", "rubber", "beam", "drl", "tail", "brake", "turn-fl", "turn-fr", "turn-rl", "turn-rr", "chrome", "reverse", "silver"]
if __name__ == "__main__":
    kept, fast = "kept" in sys.argv, "fast" in sys.argv
    if fast: np.savez(WORK / "bake-none-open.npz", none=np.zeros(1))
    H = pickle.load(open(WORK / "body.pkl", "rb")); info = json.loads((WORK / "body.json").read_text())
    tol = dict(paint=.00025, roof=.00025, rubber=.0009, rim=.0005, rimdark=.0006, trim=.0005, black=.0006, within=.003, chrome=.0004, gloss=.0004, tint=.0005, windscreen=.0004, rearscreen=.0004, lens=.0006, tail=.0004, brake=.0004, silver=.0004, grille=.0002, drl=.0004, reflector=.0004)
    count = pack.write(H, str(WORK / "body.glb"), error=tol, turn=dict.fromkeys(("gloss", "black"), .02), mirrors=("paint", "roof", "tint", "windscreen", "rearscreen"), tone=dict(paint=.003, roof=.003, black=.0015, trim=.001), rounded=CURVED,
        shade=dict(clear=["windscreen", "tint", "rearscreen", "lens"], ground=[-.90, -2.3, .90, 2.4], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 96))), kept=kept or fast, tmp=str(WORK / ("bake-none" if fast else "bake-body")), covered=.02)
    c = {}
    for n, k in count.items(): c[n.split("_")[1]] = c.get(n.split("_")[1], 0) + k
    print(c); V = np.concatenate([m[0] for ms in H.values() for m in ms]); W = np.concatenate([m[0] for (p, f), ms in H.items() for m in ms if f in ("trim", "paint") and not (p.startswith("door") and np.abs(m[0][:, 0]).max() > .96)])
    S = dict(version=1, id="vinfast_limo" + "_taxi" * TAXI, units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["size"], S["ends"] = [round(float(np.ptp(V[:, 2])), 3), round(float(np.ptp(W[:, 0])), 3), round(float(V[:, 1].max()), 3)], [round(float(-V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)]
    S["parts"], S["finishes"] = parts(info["pivots"]), None
    S["plates"] = [dict(center=[0, .507, round(float(info["front"]), 3)], size=[.52, .11], tilt=0., front=True), dict(center=[0, .455, round(float(info["rear"]), 3)], size=[.33, .165], tilt=0., front=False)]
    S["lights"] = dict(own_turns=["f", "r"], day=True, beam=dict(at=[0, .68, -2.36], reach=30., low=.18), glow=dict(front=[.72, .68, -2.0], rear=[.55, 1.06, 2.30]))
    S["driver"] = [-.38, 1.33, -.02]
    SOURCE = dict(title="VinFast Limo Green" + " as a taxi" * TAXI + ", measured in photographs", author="Atum World", page="https://github.com/anka-ventures-labs/atum-world/tree/main/recipes/cars/vinfast_limo")
    S["credit"] = f"{SOURCE['title']}, by {SOURCE['author']}, {SOURCE['page'][8:]}. Not made or endorsed by VinFast"
    S["finishes"], S["paints"], S["share"] = finishes(), PAINTS["paints"], PAINTS["share"]
    ASSET.mkdir(parents=True, exist_ok=True); data = (WORK / "body.glb").read_bytes()
    (ASSET / "body.glb.bin.new").write_bytes(data); (ASSET / "sheet.json.new").write_text(json.dumps(S, indent=1)); os.replace(ASSET / "body.glb.bin.new", ASSET / "body.glb.bin"); os.replace(ASSET / "sheet.json.new", ASSET / "sheet.json")
    # What the tests hold a car without a cabin to: the published size, the paints, whom to credit.
    known = dict(id=S["id"], **({"base": "vinfast_limo"} if TAXI else {}), name="VinFast Limo Green, 2025 on" + ", as a Hanoi taxi" * TAXI, source=SOURCE, credit=S["credit"], size=[4.740, 1.872, 1.728], wheelbase=2.840, paints=S["paints"], share=S["share"]); (OWN / "recipe.json").write_text(json.dumps(known, indent=1) + "\n")
    print(ASSET, S["size"], S["ends"], sum(count.values()), "triangles", round(len(data) / 1e6, 2), "MB")
