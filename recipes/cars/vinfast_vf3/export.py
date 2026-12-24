"""Finished meshes into the files the game reads: body.glb.bin and sheet.json, once with a white roof and once with a roof in the body's colour.
export.py [kept] [fast]: kept reuses the traced shade, fast leaves it out."""
from kit import *
import pickle, shutil
from vehicles import pack
ASSET = Path(os.environ.get("ASSET", ATUM / "assets/cars/vinfast_vf3"))
r4 = lambda q: [round(float(x), 4) for x in q]
PAINTS = measured("paints")
glass = lambda p, **k: dict(kind="glass", passes=p, **k)
trim = lambda c, r, m=0., **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k)
lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, rough=.2, **k)
WHITE, RED, AMBER = "#fff4e2", "#ff1c10", "#ff7a10"  # its lamps are halogen
def finishes(two):
    first = next(iter(PAINTS["two" if two else "one"].values()))
    F = dict(paint=dict(kind="paint", rough=.42, **first), windscreen=glass(.72), tint=glass(.24, ahead=[.62, .42]), lens=glass(.90, tint="#ffffff", lamp=True))
    if two: F["roof"] = dict(kind="paint", rough=.42, **PAINTS["roof"])
    F.update(trim=trim("#2b2c2e", .62, stipple=.7), black=trim("#070708", .20), gloss=trim("#060607", .10), grille=trim("#1a1b1d", .32), within=trim("#0b0b0c", .9), rubber=trim("#232221", .86), rim=trim("#131416", .34), cap=trim("#1b1c1e", .5), metal=trim("#8d8f92", .38, 1.), chrome=trim("#c9ccd0", .14, 1.), silver=trim("#b9bcc0", .22, .8), mirror=trim("#f2f4f5", .02, 1.))
    F.update(beam=lamp("#3a3e44", WHITE), drl=lamp("#aeb2b6", WHITE), tail=lamp("#6a0906", RED), brake=lamp("#7a0c08", RED), reverse=lamp("#c3c6c9", WHITE))
    F.update({"turn-" + e: lamp("#94552e" if e[0] == "f" else "#a05a34", AMBER) for e in ("fl", "fr", "rl", "rr")}); return F
def parts(piv):
    P = {}
    for e in "fr":
        for side, s in (("l", -1), ("r", 1)):
            x, y, z = piv[e]; P[f"wheel-{e}{side}"] = dict(role="wheel", pivot=r4((s * x, y, z)), radius=round(TYRE / 2, 5))
    for side, s in (("l", -1), ("r", 1)): P["door-f" + side] = dict(role="door", pivot=r4((s * .755, .60, -.575)), angle=round(s * 1.12, 3))
    return P
CURVED = ["rim", "rubber", "metal", "beam", "drl", "tail", "brake", "turn-fl", "turn-fr", "turn-rl", "turn-rr", "chrome", "cap", "reverse", "silver"]
if __name__ == "__main__":
    kept, fast = "kept" in sys.argv, "fast" in sys.argv
    if fast: np.savez(WORK / "bake-none-open.npz", none=np.zeros(1))
    H = pickle.load(open(WORK / "body.pkl", "rb")); info = json.loads((WORK / "body.json").read_text())
    tol = dict(paint=.00025, roof=.00025, rubber=.0008, rim=.0005, trim=.0005, black=.0006, within=.003, metal=.0006, chrome=.0004, gloss=.0004, tint=.0005, windscreen=.0004, lens=.0006, tail=.0006, brake=.0006, silver=.0008, cap=.0005, grille=.0001)
    count = pack.write(H, str(WORK / "body.glb"), error=tol, turn=dict.fromkeys(("paint", "roof", "gloss", "tint", "windscreen", "black"), .02), tone=dict(paint=.003, roof=.003, black=.0015, trim=.001), rounded=CURVED,
        shade=dict(clear=["windscreen", "tint", "lens"], ground=[-.80, -1.6, .80, 1.6], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 96))), kept=kept or fast, tmp=str(WORK / ("bake-none" if fast else "bake-body")), covered=.02)
    c = {}
    for n, k in count.items(): c[n.split("_")[1]] = c.get(n.split("_")[1], 0) + k
    print(c); V = np.concatenate([m[0] for ms in H.values() for m in ms]); W = np.concatenate([m[0] for (p, f), ms in H.items() for m in ms if f != "mirror" and not (p.startswith("door") and f == "trim")])
    S = dict(version=1, id="vinfast_vf3", units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["size"], S["ends"] = [round(float(np.ptp(V[:, 2])), 3), round(float(np.ptp(W[:, 0])), 3), round(float(V[:, 1].max()), 3)], [round(float(-V[:, 2].min()), 3), round(float(V[:, 2].max()), 3)]
    S["parts"], S["finishes"] = parts(info["pivots"]), None
    S["plates"] = [dict(center=[0, .468, round(float(info["front"]) - .004, 3)], size=[.52, .11], tilt=0., front=True), dict(center=[0, .507, round(float(info["rear"]) + .004, 3)], size=[.33, .165], tilt=0., front=False)]
    S["lights"] = dict(own_turns=["f"], day=False, beam=dict(at=[0, .86, -1.62], reach=24., low=.21), glow=dict(front=[.60, .88, -1.52], rear=[.62, .90, 1.52]))
    S["driver"] = [-.335, 1.265, .13]
    SOURCE = dict(title="VinFast VF 3, measured in photographs", author="Atum World", page="https://github.com/anka-ventures-labs/atum-world/tree/main/recipes/cars/vinfast_vf3")
    S["credit"] = f"{SOURCE['title']}, by {SOURCE['author']}, {SOURCE['page'][8:]}. Not made or endorsed by VinFast"
    for two, folder in ((True, ASSET), (False, ASSET.parent / (ASSET.name + "_one"))):
        T = json.loads(json.dumps(S)); T["finishes"] = finishes(two); T["paints"] = PAINTS["two" if two else "one"]; T["share"] = PAINTS["share"]["two" if two else "one"]; G = H
        if not two: T["id"] += "_one"
        folder.mkdir(parents=True, exist_ok=True); data = (WORK / "body.glb").read_bytes()
        if not two:  # the same meshes, with the roof called paint: a second node of that finish
            n = 20 + int.from_bytes(data[12:16], "little"); j = data[20:n].replace(b'"body_roof"', b'"body_paint_roof"').rstrip(); raw = data[n:]; j += b" " * (-len(j) % 4)
            data = b"glTF" + (2).to_bytes(4, "little") + (20 + len(j) + len(raw)).to_bytes(4, "little") + len(j).to_bytes(4, "little") + b"JSON" + j + raw
        (folder / "body.glb.bin.new").write_bytes(data); (folder / "sheet.json.new").write_text(json.dumps(T, indent=1)); os.replace(folder / "body.glb.bin.new", folder / "body.glb.bin"); os.replace(folder / "sheet.json.new", folder / "sheet.json")
        own = ATUM / "recipes/cars" / T["id"]; own.mkdir(exist_ok=True)  # what tests/assets.gd holds a car without a cabin to: the published size, the paints
        pack_ = dict(id=T["id"], name="VinFast VF 3, 2024 on, " + ("white roof" if two else "one colour"), built_by="recipes/cars/vinfast_vf3", source=SOURCE, credit=T["credit"], size=[3.190, 1.679, 1.622], wheelbase=2.075, paints=T["paints"], share=T["share"]); (own / "recipe.json").write_text(json.dumps(pack_, indent=1) + "\n")
        if not two: (own / "photographs.json").write_text(json.dumps(dict(about="The same car and the same photographs as in recipes/cars/vinfast_vf3/photographs.json.", base="vinfast_vf3"), indent=1) + "\n")
        print(folder, T["size"], T["ends"], sum(count.values()), "triangles", round(len(data) / 1e6, 2), "MB")
