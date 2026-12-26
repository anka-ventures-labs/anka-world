"""Finished meshes into the files the game reads: body.glb.bin and the sheet. `kept` reuses the traced shade."""
from kit import *
import pickle
import shutil

from vehicles import pack

GLASS = ["windscreen", "rearscreen", "roof", "tint", "lens", "pane-l", "pane-r"]
CURVED = ["rim", "rubber", "metal", "caliper", "beam", "drl", "tail", "brake", "reverse", "turn-fl", "turn-fr", "turn-rl", "turn-rr"]
r4 = lambda q: [round(float(x), 4) for x in q]
PAINTS = json.loads((MEASURED / "paints.json").read_text())
SOURCE = dict(title="VinFast VF 8 Plus, first generation", author="the makers of Atum World", page="recipes/cars/vinfast_vf8", licence="measured from photographs, see CREDITS.md")
SIZE = [4.750, 1.934, 1.667]  # metres, VinFast


def finishes():
    glass = lambda p, **k: dict(kind="glass", passes=p, **k)
    trim = lambda c, r, m=0.0, **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k)
    lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, **k)
    white, red, amber = "#f4f8ff", "#ff1c10", "#ff7a10"
    first = {k: v for k, v in PAINTS[os.environ.get("PAINT", "Deep Ocean")].items() if k in ("pigment", "metal", "flake")}
    F = dict(paint=dict(kind="paint", rough=0.42, **first), windscreen=glass(0.70), rearscreen=glass(0.05), roof=glass(0.03), tint=glass(0.08, ahead=[0.24, 0.60]), lens=glass(0.90, tint="#ffffff", lamp=True))
    pane = json.loads((WORK / "body.json").read_text())["pane"]
    F.update({f"pane-{s}": glass(0.69, axis=[k * pane["axis"][0], pane["axis"][1]], travel=k * pane["travel"], belt=pane["belt"]) for s, k in (("l", 1), ("r", -1))})
    F.update(trim=trim("#2b2d2f", 0.62, stipple=0.7), seam=trim("#060607", 0.6), black=trim("#070708", 0.20), smoked=trim("#38383a", 0.10, 1.0), silver=trim("#b9bbbc", 0.42, 0.25), rubber=trim("#232221", 0.86), rim=trim("#b4b6b8", 0.32, 0.85), metal=trim("#8d8f92", 0.38, 1.0), chrome=trim("#c9ccd0", 0.10, 1.0), mirror=trim("#f2f4f5", 0.02, 1.0), caliper=trim("#4a4b4d", 0.45, 0.4), reflector=trim("#560806", 0.10))
    F.update(drl=lamp("#c3c7cc", white), beam=lamp("#34373b", white, rough=0.10), tail=lamp("#330908", red, rough=0.14), brake=lamp("#4a0907", red, rough=0.15), reverse=lamp("#8f9295", white, rough=0.25))
    F.update({"turn-fl": lamp("#a9adb2", amber), "turn-fr": lamp("#a9adb2", amber), "turn-rl": lamp("#4a4446", amber, rough=0.12), "turn-rr": lamp("#4a4446", amber, rough=0.12)})
    return F


MIRRORS = ("paint", "windscreen", "rearscreen", "tint", "pane-l", "pane-r", "roof")

if __name__ == "__main__":
    kept = "kept" in sys.argv
    H = pickle.load(open(WORK / "body.pkl", "rb"))
    piv = json.loads((WORK / "body.json").read_text())["pivots"]
    TOL = dict(paint=0.00032, rubber=0.0024, rim=0.0006, trim=0.0007, black=0.0006, seam=0.0036, metal=0.0015, silver=0.0002, chrome=0.0005, lens=0.0002, windscreen=0.0002)
    clear = ("paint", "black", "tint", "trim", "roof", "windscreen", "rearscreen", "mirror", "silver", "seam", "lens", "pane-l", "pane-r")
    out = WORK / "body.glb"
    # Thinned a little before the light is traced, which takes as long as there are corners.
    for (part, finish), M in H.items():
        v, n, f, _ = pack.join(M)
        keep = pack.folds(v, n, f, 2.0) if finish in MIRRORS else None  # generous here: what is lost now is lost for good
        i = pack.thin(v, n, f, np.ones(len(v), np.float32), {"paint": 0.00003, "silver": 0.00004, "rubber": 0.0008}.get(finish, 0.0002), 0.03 if finish in MIRRORS else 0.006, lock=keep).reshape(-1, 3)
        k, q = np.unique(i, return_inverse=True)
        H[part, finish] = [(v[k].astype(float), n[k].astype(float), q.reshape(-1, 3))]
    print("triangles to be shaded", sum(len(M[0][2]) for M in H.values()), flush=True)
    if "quick" in sys.argv:  # no shade, for a first look
        pack.openness = lambda raw, *a, **k: {key: np.ones(len(m[0]), np.float32) for key, m in raw.items()}
    count = pack.write(
        H, str(out), error=TOL, usual=0.0005, turn=dict.fromkeys(clear, 0.015) | dict(paint=0.03, silver=0.04, trim=0.025, black=0.012, chrome=0.012), tone={"paint": 0.002, "black": 0.001, "trim": 0.001}, rounded=CURVED, seams={"paint": 0.004},
        shade=dict(clear=GLASS, ground=[-0.95, -2.35, 0.95, 2.45], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 96))), kept=kept, covered=0.02, mirrors=MIRRORS, tmp=str(WORK / "bake-body"),
    )  # fmt: skip
    print({k: v for k, v in sorted(count.items(), key=lambda a: -a[1])[:14]})
    v = np.vstack([m[0][np.unique(m[2])] for M in H.values() for m in M])
    print('reaches', v.min(0).round(3), v.max(0).round(3))
    S = dict(version=1, id="vinfast_vf8", units="metres, X right, Y up, -Z forward, origin on the ground between the axles", size=SIZE, ends=[round(-float(v[:, 2].min()), 3), round(float(v[:, 2].max()), 3)])
    P = S["parts"] = {}
    for end in "fr":
        for side, s in (("l", -1), ("r", 1)):
            x, y, z = piv[end]
            P[f"wheel-{end}{side}"] = dict(role="wheel", pivot=r4((s * x, y, z)), radius=round(TYRE / 2, 4))
            if end == "f":
                P[f"hub-{end}{side}"] = dict(role="hub", pivot=r4((s * x, y, z)))
    S["finishes"] = finishes()
    S["paints"] = {k: {n: q for n, q in r.items() if n in ("pigment", "metal", "flake")} for k, r in PAINTS.items()}
    S["share"] = 1.0
    S["plates"] = [dict(center=[0, 0.555, -2.352], size=[0.33, 0.165], tilt=0.0, front=True), dict(center=[0, 0.613, 2.432], size=[0.33, 0.165], tilt=-0.04, front=False)]
    S["lights"] = dict(beam=dict(at=[0, 0.79, -2.36], reach=26.0, low=0.21), glow=dict(front=[0.70, 0.79, -2.13], rear=[0.78, 1.06, 2.21]))
    S["driver"] = [-0.38, 1.27, 0.12]
    S["port"] = dict(at=[-0.935, 0.88, -1.15], out=[-1.0, 0.05, 0.0], about="The charging door on the left wing. It does not open")
    S["credit"] = f'"{SOURCE["title"]}" by {SOURCE["author"]}, {SOURCE["page"]}, {SOURCE["licence"]}'
    # What tests/assets.gd holds a car without a cabin to
    write_json(HERE / "recipe.json", dict(about="Measured, not adopted: tools/vehicles/adopt.py does not read this file. export.py writes it for tests/assets.gd", source=SOURCE, credit=S["credit"], size=SIZE, paints=S["paints"], share=S["share"]))
    need = {m for _, m in H}
    assert not need - set(S["finishes"]), need - set(S["finishes"])
    ASSET.mkdir(parents=True, exist_ok=True)
    shutil.copy(out, ASSET / "body.glb.bin")
    write_json(ASSET / "sheet.json", S)
