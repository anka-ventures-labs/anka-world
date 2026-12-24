"""Finished meshes into the files the game reads: body.glb.bin and the sheet. `kept` reuses the traced shade."""
from kit import *
import pickle
import shutil

from vehicles import pack

GLASS = ["windscreen", "rearscreen", "tint", "lens", "smoke"]
CURVED = ["rim", "rimdark", "rubber", "metal", "beam", "drl", "reflector", "tail", "brake", "turn-fl", "turn-fr", "turn-rl", "turn-rr", "chrome", "mirror"]
r4 = lambda q: [round(float(x), 4) for x in q]
RECIPE = json.loads((HERE / "recipe.json").read_text()); PAINTS = RECIPE["paints"]


def finishes():
    glass = lambda p, **k: dict(kind="glass", passes=p, **k); trim = lambda c, r, m=0.0, **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k); lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, **k)
    white, red, amber = "#f4f8ff", "#ff1c10", "#ff7a10"
    F = dict(paint=dict(kind="paint", rough=.42, **next(iter(PAINTS.values()))), windscreen=glass(.55), rearscreen=glass(.20), tint=glass(.22, ahead=[.24, .45]), lens=glass(.88, tint="#ffffff", lamp=True), smoke=glass(.80, tint="#ffffff", lamp=True))
    F.update(net=trim("#1d1e20", .5), trim=trim("#38393b", .62, stipple=.7), black=trim("#070708", .20), rubber=trim("#232221", .86), rim=trim("#b9bbbd", .30, .9), rimdark=trim("#0c0c0e", .30), metal=trim("#77797c", .42, 1.0), chrome=trim("#cfd1d4", .14, 1.0), mirror=trim("#f2f4f5", .02, 1.0), reflector=trim("#5b5e62", .28, .8))
    F.update(drl=lamp("#b4b8bd", white), beam=lamp("#8a8e93", white), tail=lamp("#6a0a0a", red, rough=.2), brake=lamp("#7a0c0a", red, rough=.2))
    F.update({"turn-fl": lamp("#a9adb2", amber), "turn-fr": lamp("#a9adb2", amber), "turn-rl": lamp("#b9bcc0", amber, rough=.2), "turn-rr": lamp("#b9bcc0", amber, rough=.2)})
    return F


def parts(piv):
    P = {}
    for e in "fr":
        for side, s in (("l", -1), ("r", 1)):
            x, y, z = piv[e]; P[f"wheel-{e}{side}"] = dict(role="wheel", pivot=r4((s * x, y, z)), radius=round(TYRE / 2, 5))
            if e == "f": P[f"hub-{e}{side}"] = dict(role="hub", pivot=r4((s * x, y, z)))
    return P


if __name__ == "__main__":
    kept = "kept" in sys.argv; H = pickle.load(open(WORK / "body.pkl", "rb")); info = json.loads((WORK / "body.json").read_text()); out = WORK / "body.glb"
    TOL = dict(paint=.0003, rubber=.0015, rim=.0007, rimdark=.0012, trim=.0005, black=.0009, metal=.0012, chrome=.00012)
    clear = ("paint", "black", "net", "tint", "trim", "lens", "smoke", "windscreen", "rearscreen", "mirror")
    # A first thinning, finer than the last one, or tracing the shade takes most of an hour.
    for k in H:
        v, n, f, _ = pack.join(H[k]); f = np.asarray(pack.thin(v, n, f, np.ones(len(v), np.float32), TOL.get(k[1], .0006) * .4, .02)).reshape(-1, 3); H[k] = [(v, n, f)]
    print("traced from", sum(len(m[0][2]) for m in H.values()), "triangles")
    pack.write(H, str(out), error=TOL, usual=.0006, turn=dict.fromkeys(clear, .02), tone={"paint": .003, "black": .0008, "trim": .0008, "rubber": .0004, "rimdark": .0004}, rounded=CURVED,
        shade=dict(clear=GLASS, ground=[-.93, -2.2, .93, 2.15], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 64))), kept=kept, tmp=str(WORK / "bake-body"))  # fmt: skip
    V = np.vstack([m[0] for ms in H.values() for m in ms]); lo, hi = V.min(0), V.max(0); body = np.vstack([m[0] for (p, f), ms in H.items() for m in ms if p == "body" and f in ("trim", "paint")]); wide = body[(np.abs(body[:, 2] + .6) > .35) | (body[:, 1] < 1.05)]
    S = dict(version=1, id="vinfast_vf6", units="metres, X right, Y up, -Z forward, origin on the ground between the axles", size=[round(float(hi[2] - lo[2]), 3), round(float(2 * wide[:, 0].max()), 3), round(float(hi[1]), 3)], ends=[round(float(-lo[2]), 3), round(float(hi[2]), 3)])
    S["parts"] = parts(info["pivots"]); S["finishes"] = finishes(); S["paints"] = PAINTS; S["plates"] = info["plates"]
    S["lights"] = dict(own_turns=["f", "r"], beam=dict(at=[0, .62, -2.19], reach=28.0, low=.21), glow=dict(front=[.66, .60, -1.99], rear=[.68, .84, 1.95])); S["share"], S["credit"] = RECIPE["share"], RECIPE["credit"]; S["driver"] = [-.37, 1.13, .02]
    need = {m for _, m in H}; assert not need - set(S["finishes"]), need - set(S["finishes"]); S["finishes"] = {k: v for k, v in S["finishes"].items() if k in need}
    ASSET.mkdir(parents=True, exist_ok=True); shutil.copy(out, ASSET / "body.glb.bin"); (ASSET / "sheet.json").write_text(json.dumps(S, indent=1)); print(S["size"], S["ends"])
