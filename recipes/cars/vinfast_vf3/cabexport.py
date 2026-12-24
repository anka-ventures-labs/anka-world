"""The cabin into cabin.glb.bin and the sheet's "cabin", after body.py and export.py. cabexport.py [kept] [fast]: as in export.py."""
from kit import *
import pickle, shapely
import cabin as C, sheets
from vehicles.cabin import at_z, inside, write
from vehicles.shapes import even
ASSET = Path(os.environ.get("ASSET", ATUM / "assets/cars/vinfast_vf3")); r4 = lambda q: [round(float(x), 4) for x in q]
GLASS = dict(windscreen=.72, tint=.40)  # the light that comes in: clear front windows and dark rear ones share one finish, so this is between them
def finishes():
    """Colours by eye, from four photographs in different light."""
    lamp = lambda c, g, p=.35: dict(kind="lamp", pigment=c, glow=g, power=p)
    return {"in-dash": inside("#3a3b3d", .66, "hide", .16, .9, .25), "in-low": inside("#343537", .68, "hide", .14, .8, .22), "in-grey": inside("#8f8a83", .58, "hide", .10, .35, .1), "in-cream": inside("#c4beb3", .5), "in-accent": inside("#c9a88c", .34), "in-knob": inside("#77787a", .4),
        "in-hub": inside("#3a3a3c", .60, "hide", .16, 1.6, .3), "in-rimhide": inside("#3a3839", .60, "hide", .14, 1.3, .3), "in-seat": inside("#4b4c50", .96, "melange", .20, 1.2, .9), "in-edge": inside("#a9a59e", .95, "melange", .20, 1.0, .6), "in-thread": inside("#b9b5ad", .75), "in-cloth": inside("#aeaba5", .95, "melange", .20, .7, .4),
        "in-carpet": inside("#2f2f31", 1., "carpet", .22, 1.8, 1.4), "in-mat": inside("#343436", 1., "carpet", .14, 1.6, 1.3), "in-rubber": inside("#262627", .8), "in-liner": inside("#29292b", .8), "in-dark": inside("#050506", .6), "in-gloss": inside("#08080a", .10), "in-satin": inside("#b9babd", .30, metal=1.), "in-satin2": inside("#7f8084", .38, metal=1.), "in-chrome": inside("#d5d8da", .10, metal=1.),
        "in-webbing": inside("#2a2a2c", .8, "linen", .05, 1.4, .6), "in-icon": lamp("#c9cacb", "#eef4ff"), "in-red": lamp("#b0170f", "#ff2a18"), "in-lamp": dict(kind="lamp")}
def screen_grid(HS, across=33, up=13):
    """The windscreen as rows of points, on which rain runs and the wipers sweep."""
    U, V = HS.size; P = []; v = np.linspace(0, V, 400); y = HS.at(np.c_[np.zeros(400), v])[:, 1]
    for t in np.linspace(np.interp(1.093, y, v), np.interp(1.500, y, v), up):
        q = HS.at(np.c_[np.linspace(0, U * .4, 400), np.full(400, t)]); w = np.interp(q[0, 1], [1.09, 1.115, 1.40, 1.476, 1.50], [.600, .610, .565, .542, .50])
        for x in np.linspace(-w, w, across): P += [round(float(x), 4)] + [round(float(np.interp(abs(x), q[:, 0], q[:, k])), 4) for k in (1, 2)]
    return dict(across=across, up=up, points=P)
def openings(L):
    b, r = even(L["belt"], 300), even(L["rail"], 300); q = lambda l, z: at_z(l, z).tolist(); two = lambda P: [[-x, y, z] for x, y, z in P]; s = lambda p: [[-p[0], p[1], p[2]], list(p)]; lo, hi, gl, gh = L["ws_low"][-1], L["ws_top"][-1], L["rg_low"][-1], L["rg_top"][-1]
    quad = lambda a, c: [s(a)[0], s(a)[1], s(c)[1], s(c)[0]]; front, rear = [q(b, -.50), q(b, .54), q(r, .54), q(r, -.30)], [q(b, .66), q(b, 1.16), q(r, 1.10), q(r, .66)]
    return [[p] + [r4(c) for c in cs] for p, cs in ((.72, quad(lo, hi)), (.60, two(front)), (.60, front), (.24, two(rear)), (.24, rear), (.24, quad(gh, gl)))]
if __name__ == "__main__":
    kept, fast = "kept" in sys.argv, "fast" in sys.argv; HS = sheets.house(); body = pickle.load(open(WORK / "body.pkl", "rb"))
    H, L, display, steer, inner = C.build(HS, sheets.roof(), shapely.from_wkt((WORK / "panes.wkt").read_text())); F = finishes(); need = {f for _, f in H} - {"mirror"}; assert not need - set(F), need - set(F); F = {k: v for k, v in F.items() if k in need}
    fine = {"in-thread": .0007, "in-satin": .00012, "in-gloss": .00015, "in-low": .0004, "in-carpet": .0008, "in-mat": .0006, "in-dark": .0004, "in-liner": .0004, "in-webbing": .0004, "in-rubber": .0003, "in-cloth": .0005, "in-seat": .0004, "in-edge": .0004}
    n = write(H, body, F, C.SEATS, GLASS, ASSET, WORK, fine, free=("steer", "seat", "door-fl", "door-fr", "in-cloth"), crisp=("in-chrome", "in-gloss", "in-satin", "in-satin2", "in-accent", "in-grey", "in-cream"), samples=int(os.environ.get("SAMPLES", 112)), kept=kept, fast=fast)
    from mirror import AT, DEEP, TURN
    S = json.loads((ASSET / "sheet.json").read_text()); S["parts"]["steer"] = dict(role="steering", **steer); S["finishes"] = {k: v for k, v in S["finishes"].items() if not k.startswith("in-")} | F; out = AT + A([-np.sin(TURN), 0, np.cos(TURN)]) * (DEEP / 2 + .001); deg = round(float(np.degrees(TURN)), 1)
    side = lambda k: dict(part="door-f" + ("r" if k > 0 else "l"), center=r4(out * [k, 1, 1]), span=[.110, .124], yaw=k * deg, tilt=-2., fov=36, toe=round(-k * float(TURN), 4))
    S["cabin"] = dict(seats=C.SEATS, openings=openings(L), lines=[], mirrors=[side(-1), inner, side(1)], display=display, windscreen=screen_grid(HS), eye=C.EYE, rain=dict(wipers=[[-.55, -.03, .10, .53], [-.10, -.035, .08, .49]], arc=[.05, 1.35],  # where they turn is a guess
        panes=[dict(part="door-f" + s, finish="tint", across=[0, 0, 1], up=[0, 1, 0], drift=-.91) for s in "lr"] + [dict(part="body", finish="tint", across=[1, 0, 1], up=[0, 1, 0], drift=-.6)]))   # rear side windows run along the car and the rear screen across it: one measure does for both
    new = ASSET / "sheet.json.new"; new.write_text(json.dumps(S, indent=1)); os.replace(new, ASSET / "sheet.json"); c = {}
    for k, q in n.items(): c[k.split("_")[1]] = c.get(k.split("_")[1], 0) + q
    print(sum(n.values()), "triangles", round((ASSET / "cabin.glb.bin").stat().st_size / 1e6, 2), "MB", dict(sorted(c.items(), key=lambda a: -a[1])))
