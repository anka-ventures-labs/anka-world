"""Finished meshes into the files the game reads: body.glb.bin and the sheet. `kept` reuses the traced shade."""
from kit import *
import pickle
import shutil

from vehicles import pack

GLASS = ["windscreen", "rearscreen", "roof", "tint", "pane-l", "pane-r", "lens", "smoke"]
CURVED = ["rim", "rubber", "metal", "caliper", "beam", "drl", "reflector", "tail", "brake", "turn-fl", "turn-fr", "turn-rl", "turn-rr", "chrome"]
r4 = lambda q: [round(float(x), 4) for x in q]

# Colours named by VinFast. `measured` in README.md says which were read from a photograph.
PAINTS = json.loads((MEASURED / "paints.json").read_text()) if (MEASURED / "paints.json").exists() else {"Neptune Grey": dict(pigment="#5f6468", metal=0.35, flake=0.5)}


def finishes():
    glass = lambda p, **k: dict(kind="glass", passes=p, **k)
    trim = lambda c, r, m=0.0, **k: dict(kind="trim", pigment=c, rough=r, metal=m, **k)
    lamp = lambda c, g, **k: dict(kind="lamp", pigment=c, glow=g, **k)
    white, red, amber = "#f4f8ff", "#ff1c10", "#ff7a10"
    first = next(iter(PAINTS.values()))
    F = dict(paint=dict(kind="paint", rough=0.42, **first), windscreen=glass(0.75), rearscreen=glass(0.24), roof=glass(0.05), tint=glass(0.24), lens=glass(0.88, tint="#ffffff"), smoke=glass(0.42, tint="#ffffff"))
    F.update(trim=trim("#1b1c1e", 0.58, stipple=0.7), black=trim("#070708", 0.22), rubber=trim("#232221", 0.86), rim=trim("#55575b", 0.36, 0.85), metal=trim("#8d8f92", 0.38, 1.0), chrome=trim("#c9ccd0", 0.12, 1.0), mirror=trim("#f2f4f5", 0.02, 1.0), caliper=trim("#3a3b3d", 0.45), reflector=trim("#6a0906", 0.12), aero=trim("#1d1e20", 0.42))
    F.update(drl=lamp("#a9adb2", white), beam=lamp("#54575b", white), tail=lamp("#4a0504", red, rough=0.2), brake=lamp("#4a0504", red, rough=0.2), reverse=lamp("#b9bcc0", white))
    F.update({"turn-fl": lamp("#a9adb2", white), "turn-fr": lamp("#a9adb2", white), "turn-rl": lamp("#6a2a08", amber, rough=0.2), "turn-rr": lamp("#6a2a08", amber, rough=0.2)})
    for side, s in (("l", 1), ("r", -1)):
        F["pane-" + side] = glass(0.69, axis=r4([s * PANE["axis"][0], PANE["axis"][1]]), travel=round(s * PANE["travel"], 4), belt=r4(PANE["belt"]))
    return F


def parts(piv, hinge):
    P = {}
    for end in "fr":
        for side, s in (("l", -1), ("r", 1)):
            x, y, z = piv[end]
            P[f"wheel-{end}{side}"] = dict(role="wheel", pivot=r4((s * x, y, z)), radius=round(TYRE / 2, 5))
            if end == "f":
                P[f"hub-{end}{side}"] = dict(role="hub", pivot=r4((s * x, y, z)))
    for side, s in (("l", -1), ("r", 1)):
        P["door-f" + side] = dict(role="door", pivot=r4((s * hinge[0], hinge[1], hinge[2])), angle=round(s * 1.12, 3))
    return P


if __name__ == "__main__":
    kept = "kept" in sys.argv
    H = pickle.load(open(WORK / "body.pkl", "rb"))
    info = json.loads((WORK / "body.json").read_text())
    PANE = info["pane"]
    TOL = dict(paint=0.00015, rubber=0.0006, rim=0.00025, trim=0.0003, black=0.0003, metal=0.0004)
    clear = ("paint", "black", "tint", "trim", "lens", "smoke", "roof", "windscreen", "rearscreen", "pane-l", "pane-r", "mirror")
    out = WORK / "body.glb"
    pack.write(
        H, str(out), error=TOL, turn=dict.fromkeys(clear, 0.02), tone={"paint": 0.003, "black": 0.0015, "trim": 0.001}, rounded=CURVED,
        shade=dict(clear=GLASS, ground=[-0.93, -2.25, 0.93, 2.2], alone=["wheel-fl", "wheel-fr", "wheel-rl", "wheel-rr"], samples=int(os.environ.get("SAMPLES", 128))), kept=kept, tmp=str(WORK / "bake-body"),
    )  # fmt: skip
    ASSET.mkdir(parents=True, exist_ok=True)
    old = json.loads((ASSET / "sheet.json").read_text()) if (ASSET / "sheet.json").exists() else {}
    S = dict(version=1, id="vinfast_vf7", units="metres, X right, Y up, -Z forward, origin on the ground between the axles")
    S["parts"] = parts(info["pivots"], info["hinge"])
    if "steer" in old.get("parts", {}):
        S["parts"]["steer"] = old["parts"]["steer"]
    S["finishes"] = finishes()
    S["finishes"].update({k: v for k, v in old.get("finishes", {}).items() if k.startswith("in-")})
    S["paints"] = PAINTS
    if "cabin" in old:
        S["cabin"] = old["cabin"]
    S["plates"] = info["plates"]
    need = {m for _, m in H}
    assert not need - set(S["finishes"]), need - set(S["finishes"])
    shutil.copy(out, str(ASSET / "body.glb.bin") + ".new")
    write_json(ASSET / "sheet.json", S)
    os.replace(str(ASSET / "body.glb.bin") + ".new", ASSET / "body.glb.bin")
