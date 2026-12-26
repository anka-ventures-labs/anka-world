"""The cabin into cabin.glb.bin and the sheet's "cabin": held inside the body's skin, lit through its own glass."""
from kit import *
import pickle
import shutil
import struct

import dash as D
import shapely.geometry as sg
import seats
import steering
import tub
from export import GLASS, r4
from vehicles import pack
from vehicles.shapes import even
from vehicles.tuck import Skin

HIDE = ("#6e4e44", "#684a40")  # mocha brown, the Vietnamese Plus's, by eye from two photographs


def finishes():
    inside = lambda c, r, scan=None, size=0.3, relief=0.0, fleck=0.0, metal=0.0, **k: dict(kind="inside", pigment=c, rough=r, metal=metal, **(dict(scan=scan, scan_size=size, relief=relief, fleck=fleck) if scan else {}), **k)
    return {
        "in-hide": inside(HIDE[0], 0.50, "hide", 0.30, 1.0, 0.35), "in-perf": inside(HIDE[1], 0.52, "hide", 0.30, 1.0, 0.35, punched=0.0042),
        "in-yoke": inside("#2f3234", 0.50, "hide", 0.30, 1.0, 0.35), "in-dash": inside("#3e3e41", 0.62, "hide", 0.20, 0.9, 0.25), "in-low": inside("#3a3a3c", 0.68, "hide", 0.16, 0.9, 0.25), "in-hub": inside("#3a3a3d", 0.58, "hide", 0.12, 1.7, 0.3), "in-rimhide": inside("#37373a", 0.52, "hide", 0.20, 1.0, 0.3),
        "in-cloth": inside("#b3afa7", 0.95, "melange", 0.20, 1.2, 0.8), "in-carpet": inside("#353538", 1.0, "carpet", 0.22, 1.8, 1.4), "in-mat": inside("#39393b", 1.0, "carpet", 0.14, 1.6, 1.3),
        "in-satin": inside("#b9babd", 0.30, metal=1.0), "in-chrome": inside("#d5d8da", 0.10, metal=1.0), "in-satin2": inside("#8b8c90", 0.36, metal=1.0), "in-gloss": inside("#060607", 0.09), "in-dark": inside("#050506", 0.6), "in-liner": inside("#29292b", 0.8),
        "in-thread": inside("#a98f78", 0.75), "in-icon": dict(kind="lamp", pigment="#c9cacb", glow="#eef4ff", power=0.35), "in-red": dict(kind="lamp", pigment="#b0170f", glow="#ff2a18", power=0.35), "in-webbing": inside("#2a2a2c", 0.8, "linen", 0.05, 1.4, 0.6), "in-rubber": inside("#262627", 0.8), "in-strip": dict(kind="lamp"), "in-lamp": dict(kind="lamp"),
    }  # fmt: skip


def build(L):
    H = Heap()
    D.dash(H, L)
    display = D.screen(H)
    display["bounce"] = 0.3          # estimated: this car has no light lines, so by night only the screen lights wheel and dashboard
    D.buttons(H)
    D.console(H)
    D.door(H, L)
    D.door(H, L, "cabin", 0.335, 1.02, False)
    # From inside, the black print round the windscreen and the foot of the dash are matt: gloss there mirrors the bonnet as a dark wave.
    import flatmap as F
    from vehicles import panels
    ws = F.Skin(F.SK["screen"])
    U, V = ws.F.pu[-1], ws.F.pv[-1]
    whole = sg.box(0, 0, U, V)
    v, n, f = panels.cut(ws.S, ws.F, whole.difference(sg.box(-1, 0.10, U - 0.055, V - 0.055).buffer(-0.03).buffer(0.03)).intersection(whole), gap=0, inset=0.011, radius=0.0005, depth=0.001)
    H.put("cabin", "in-dark", (v, -n, f[:, ::-1]))
    H.put("cabin", "in-dark", (v - n * 0.0004, n, f))
    wheel = steering.wheel(H, D.WHEEL["centre"], D.WHEEL["normal"], D.WHEEL["up"])
    tub.floor(H), tub.pedals(H), tub.pillars(H, L), tub.headliner(H, L), tub.back(H, L)
    inner = tub.mirror_inside(H, L)
    for x, g in ((0.140, 1), (-0.140, -1), (-0.085, -1)):
        tub.buckle(H, (x, 0.600, 1.010), (0, 0.45, -0.9), (0, 0.9, 0.45), L=0.062)
    for x in (-0.165, 0.165):
        tub.buckle(H, (x, 0.585, 0.195), (0, 0.95, -0.25), (0, 0.25, 0.95))
    for f, m in seats.front().items():
        H.put("seat", f, *[(q[0] + tub.SEATS[0], *q[1:]) for q in m], mirror=False)
    for f, m in seats.bench(back=tub.BENCH).items():
        H.put("cabin", f, *m, mirror=False)
    return H, display, wheel, inner


def openings(L):
    two = lambda P: [[-x, y, z] for x, y, z in P]
    b, r = even(L["belt"], 300), even(L["rail"], 300)
    q = lambda l, z: tub.at_z(l, z).tolist()
    front = [q(b, -0.78), q(b, 0.15), q(r, 0.17), q(r, -0.42)]
    rear = [q(b, 0.31), q(b, 1.25), q(r, 1.15), q(r, 0.31)]
    m = L["roof"]
    y = lambda z: float(np.interp(z, m[:, 2], m[:, 1]))
    lo, hi, gl, gh = L["ws_low"][-1], L["ws_top"][-1], L["rg_low"][-1], L["rg_top"][-1]
    s = lambda p: [p, [-p[0], p[1], p[2]]]
    quad = lambda a, b_: [s(a.tolist())[1], a.tolist(), b_.tolist(), s(b_.tolist())[1]]
    roof = [[-0.44, y(-0.2), -0.2], [0.44, y(-0.2), -0.2], [0.44, y(1.2) - 0.01, 1.2], [-0.44, y(1.2) - 0.01, 1.2]]
    return [[p] + [r4(c) for c in cs] for p, cs in ((0.75, quad(lo, hi)), (0.69, two(front)), (0.69, front), (0.16, two(rear)), (0.16, rear), (0.05, roof), (0.12, quad(gh, gl)))]


if __name__ == "__main__":
    kept, fast = "kept" in sys.argv, "fast" in sys.argv  # fast: without traced light, to test and to look at shapes
    if fast:
        np.savez(WORK / "bake-none-open.npz", none=np.zeros(1))
    L = {k: A(v, float) for k, v in json.loads((WORK / "lines.json").read_text()).items() if k not in ("band", "hood", "trace")}
    info = json.loads((WORK / "body.json").read_text())
    body = pickle.load(open(WORK / "body.pkl", "rb"))
    H, display, wheel, inner = build(L)
    # Nothing may show through the body or its glass.
    pieces = [(np.asarray(m[0], float), np.asarray(m[1], float), m[2], 0.007 if f == "paint" else 0.005) for (p, f), ms in body.items() if (p in ("body", "door-fl", "door-fr")) and f in ("paint", *GLASS[:6]) for m in ms]
    skin = Skin(pieces, 0.006)
    for k, ms in H.items():
        if k[0] in ("steer", "seat"):
            continue
        for i, (v, *r) in enumerate(ms):
            q, h = skin.tuck(np.asarray(v, float))
            ms[i] = (q, *r)
            if h > 0.012:
                print("tucked", k, round(float(h), 3), q[np.linalg.norm(q - v, axis=1).argmax()].round(2))
    F = finishes()
    lin = lambda h: [((q / 255 + 0.055) / 1.055) ** 2.4 if q > 10 else q / 255 / 12.92 for q in (int(h[i : i + 2], 16) for i in (1, 3, 5))]
    colour = {k: lin(v["pigment"]) for k, v in F.items() if v["kind"] == "inside"}
    colour.update({"in-icon": [0.5] * 3, "in-red": [0.3, 0.02, 0.02], "in-lamp": [0.5] * 3, "mirror": [0.6] * 3})
    np.savez(WORK / "shell.npz", **{f"{f}.{p}{i}_{a}": np.asarray(m[j]) for (p, f), ms in body.items() for i, m in enumerate(ms) for j, a in ((0, "v"), (2, "f")) if not p.startswith(("wheel", "hub"))})
    out = WORK / "cabin.glb"
    n = int(os.environ.get("SAMPLES", 112))
    sky = dict(shell=str(WORK / "shell.npz"), plan=dict(colour=colour, passes=dict(windscreen=0.75, roof=0.05, rearscreen=0.12, pane=0.69, tint=0.16), twice={"seat": [tub.SEATS[1][0] - tub.SEATS[0][0], 0, 0]}, samples=n))
    fine = {"in-thread": 0.0003, "in-satin": 0.00012, "in-gloss": 0.00015, "in-low": 0.0004, "in-carpet": 0.0006, "in-mat": 0.0006, "in-dark": 0.0004, "in-liner": 0.0004, "in-webbing": 0.0004, "in-rubber": 0.0003}
    crisp = ("in-chrome", "in-gloss", "in-satin", "in-satin2", "in-dash")
    pack.write(H, str(out), error=fine, usual=0.00025, kept=kept or fast, rounded=[m for _, m in H if m not in crisp], tmp=str(WORK / ("bake-none" if fast else "bake-cabin")), mapped=("in-perf",), shade=dict(reach=0.16, samples=n), sun=None if fast else sky, covered=0.0 if fast else 0.04)
    # A seat goes back to its own origin.
    b = open(out, "rb").read()
    size = struct.unpack("<I", b[12:16])[0]
    J, data = json.loads(b[20 : 20 + size]), bytearray(b[28 + size :])
    for node in J["nodes"]:
        if node["name"].startswith("seat_"):
            a = J["accessors"][J["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
            w = J["bufferViews"][a["bufferView"]]
            o = w["byteOffset"]
            v = np.frombuffer(bytes(data[o : o + w["byteLength"]]), "<f4").reshape(-1, 3) - A(tub.SEATS[0], np.float32)
            data[o : o + w["byteLength"]] = v.astype("<f4").tobytes()
            a.update(min=v.min(0).tolist(), max=v.max(0).tolist())
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    new = Path(str(ASSET / "cabin.glb.bin") + ".new")
    new.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(data)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(data), b"BIN\0") + bytes(data))
    (ASSET / "scans").mkdir(exist_ok=True)
    for q in ("hide", "linen", "melange", "carpet"):
        shutil.copy(ATUM / "assets/cars/model_y/scans" / (q + ".scan.bin"), ASSET / "scans")
    S = json.loads((ASSET / "sheet.json").read_text())
    S["parts"]["steer"] = dict(role="steering", **wheel)
    S["finishes"] = {k: v for k, v in S["finishes"].items() if not k.startswith("in-")} | F
    sx, _, sz = tub.SEATS[0]
    rail = even(L["rail"], 300)
    belt = even(L["belt"], 300)
    hb = tub.at_z(belt, -0.35)
    S["cabin"] = dict(
        seats=tub.SEATS, openings=openings(L), lines=[],
        entry=dict(seat=[sx, round(sz - 0.26, 3)], handle=info["handle"], grip=r4([-hb[0] + 0.05, hb[1] + 0.005, -0.37]), tow=r4([-tub.at_z(belt, 0.08)[0] + 0.05, tub.at_z(belt, 0.08)[1] + 0.01, 0.08]), elbow=[-0.36, 1.06, -0.1],
                   sill=dict(outer=-0.93, inner=-0.70, top=round(tub.FLOOR + 0.105, 3)), railX=round(-float(tub.at_z(rail, 0)[0]) - 0.02, 3), rail=[[z, round(float(tub.at_z(rail, z)[1]) - 0.03, 3)] for z in (-0.6, -0.4, -0.2, 0, 0.15, 0.25)], pillar=0.235),
        rests=dict(sill=r4([-hb[0] + 0.06, tub.at_z(belt, -0.255)[1] + 0.005, -0.255]), feet=[[-0.555, tub.FLOOR + 0.105, -0.80], [-0.215, tub.FLOOR + 0.105, -0.80]], cup=[-0.034, 0.782, -0.24]),
        mirrors=[m for m in (info["mirror"][0], inner, info["mirror"][1])], display=display, windscreen=info["windscreen"], eye=[-0.375, 1.255, 0.14],
        rain=dict(wipers=[[-0.62, -0.03, 0.20, 0.84], [-0.04, -0.035, 0.17, 0.66]], arc=[0.054, 0.729], panes=[  # spindles estimated from the front photographs
            *[dict(part="door-f" + s, finish="pane-" + s, across=[0, 0, 1], up=[0, 1, 0], drift=-0.91, opens=True) for s in "lr"], dict(part="body", finish="tint", across=[0, 0, 1], up=[0, 1, 0], drift=-0.91),
            dict(part="body", finish="roof", across=[1, 0, 0], up=[0, 0, 1], drift=0.0, flat=True), dict(part="body", finish="rearscreen", across=[1, 0, 0], up=[0, 0, -1.1], drift=-0.6)]),
    )  # fmt: skip
    write_json(ASSET / "sheet.json", S)
    os.replace(new, ASSET / "cabin.glb.bin")
