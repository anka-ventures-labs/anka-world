"""Cars parked along kerbs that were painted here: a wide highway with its lines off the map's, bends in them, and warm light; and a narrow street without any paint where people
drive on the left, under a blue cast. What tools/measuring/kerbside.py finds has to be what was put there."""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from shapely.geometry import LineString

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.measuring import kerbside

FINE = kerbside.FINE
PAINTS = {"white": (0.75, 0.75, 0.74), "silver": (0.42, 0.42, 0.42), "black": (0.012, 0.012, 0.012), "red": (0.30, 0.02, 0.02), "blue": (0.03, 0.08, 0.30)}


def street(seed, metres, wide, bare, road, kerb, paint=None, middle=lambda s: s * 0, cast=(1, 1, 1), sky=0.0, count=40):
    """What a camera sees: the light each thing gives back, times the cast, and in sRGB. And the cars, which is the answer."""
    r = np.random.default_rng(seed)
    s, off = (np.arange(metres * FINE) + 0.5) / FINE, wide - (np.arange(2 * wide * FINE) + 0.5) / FINE
    u = off[:, None] - middle(s)[None]
    there = np.zeros((len(off), len(s), 3)) + bare
    there[np.abs(u) > kerb] = (0.30, 0.28, 0.24)
    # Tar is mended here and there, and a gutter is darker.
    for _ in range(metres // 40):
        a = r.uniform(0, metres)
        there[(np.abs(u - r.uniform(-road, road)) < 1.0) & (np.abs(s - a) < 4)[None]] *= 0.75
    if paint: there[np.abs(np.abs(u) - paint) < 0.09] = 0.7
    cars, names = [], list(PAINTS)
    for side in (1, -1):
        at = 6.0
        while at < metres - 8 and len(cars) < count * (1 if side > 0 else 2):
            long, name, out = r.uniform(4.3, 5.2), names[r.choice(5, p=[0.32, 0.28, 0.24, 0.08, 0.08])], side * (kerb - r.uniform(1.15, 1.35))
            on = (np.abs(u - out) < 0.92) & (np.abs(s - at - long / 2) < long / 2)[None]
            along = (s - at) / long
            # Its shadow, as the photograph of Malibu has them: half a metre behind, a little to the right.
            there[(np.abs(u - out + 0.2) < 0.92) & (np.abs(s - at - long / 2 + 0.5) < long / 2)[None] & ~on] *= 0.25
            there[on] = PAINTS[name]
            # Its windows, before and behind the roof.
            there[on & ((np.abs(along - 0.33) < 0.07) | (np.abs(along - 0.8) < 0.05))[None]] = 0.02
            there[on] += np.array([0.7, 0.9, 1.4]) * sky
            cars.append({"s": at + long / 2, "off": out, "long": long, "paint": name})
            at += long + r.choice([r.uniform(1.0, 2.5), r.uniform(8, 30)])
    seen = np.clip(there * np.array(cast) * 1.3 + r.normal(0, 0.004, there.shape), 0, 1)
    coded = np.where(seen <= 0.0031308, seen * 12.92, 1.055 * np.maximum(seen, 1e-9) ** (1 / 2.4) - 0.055) * 255
    from scipy import ndimage
    return np.rint(np.clip(ndimage.gaussian_filter(coded, (0.9, 0.9, 0)), 0, 255)).astype("u1"), cars


def judge(name, plan, strip, wide, cars):
    found, mid = kerbside.marks(plan, strip, wide)
    met, tints = 0, {}
    for car in cars:
        # A black shadow behind a car looks like more of it.
        near = [one for one in found if abs(one["s"] - car["s"]) < 1.2 and abs(one["off"] - car["off"]) < 0.45 and abs(one["long"] - car["long"]) < 1.2]
        if not near: continue
        met += 1
        rgb = kerbside.light(np.array([int(near[0]["colour"][k: k + 2], 16) for k in (1, 3, 5)]))
        tints.setdefault(car["paint"], []).append(rgb)
    assert met >= 0.95 * len(cars) and len(found) - met <= 0.05 * len(cars), f"{name}: {met} of {len(cars)} cars, and {len(found) - met} that are none"
    for paint, seen in tints.items():
        seen = np.median(seen, 0)
        want = np.array(PAINTS[paint])
        grey = want.max() - want.min() < 0.05
        if grey: assert np.ptp(seen) < 0.12 * seen.max() + 0.004, f"{name}: {paint} cars have a tint, {seen}"
        else: assert seen.argmax() == want.argmax() and seen.max() > 1.5 * np.sort(seen)[1], f"{name}: {paint} cars are {seen}"
    light = {paint: float(np.median(seen, 0).mean()) for paint, seen in tints.items()}
    assert light["white"] > 1.3 * light["silver"] > 1.3 * 4 * light["black"], f"{name}: how light they are, {light}"
    return found, mid


if __name__ == "__main__":
    # A highway in the evening, whose map lies up to a metre beside it.
    bend = lambda s: 0.9 * np.sin(s / 70)
    kerbs = [{"side": "left", "road": 9.3, "kerb": 12.5}, {"side": "right", "road": 9.3, "kerb": 12.5}]
    strip, cars = street(3, 600, 17, (0.105, 0.1, 0.092), 9.3, 12.5, 9.3, bend, (1.15, 1.0, 0.85), 0.012)
    plan = {"paint": 9.3, "kerbs": kerbs}
    found, mid = judge("highway", plan, strip, 17, cars)
    off = np.abs(mid - bend((np.arange(len(mid)) + 0.5) / FINE))
    assert np.percentile(off, 95) < 0.2, f"the middle of the road lies {np.percentile(off, 95):.2f} m elsewhere"
    assert all(one["turn"] == (180 if one["off"] > 0 else 0) for one in found), "they look the wrong way"
    # What a look at the sheets corrects.
    first, other = found[0], next(one for one in found if one["s"] > 300)
    again, _ = kerbside.marks(plan | {"drop": [[first["s"], first["side"]]], "skip": [[other["s"] - 1, other["s"] + 1, other["side"]]], "add": [{"s": 599.0 - 3, "side": "left", "long": 4.4, "colour": "#123456"}]}, strip, 17)
    assert first["s"] not in [one["s"] for one in again if one["side"] == first["side"]] and other["s"] not in [one["s"] for one in again if one["side"] == other["side"]], "dropped, and still there"
    assert any(one["s"] == 596.0 and one["colour"] == "#123456" and one["off"] == round(12.5 - 1.1, 2) for one in again), "added, and not there"
    try: kerbside.marks(plan | {"drop": [[first["s"] + 0.0, "right" if first["side"] == "left" else "left"], [0.1, "left"]]}, strip, 17)
    except SystemExit: pass
    else: raise AssertionError("dropped what is not there")
    ends = kerbside.marks(plan | {"add": [{"s": 2.0, "side": "left", "long": 4.6}, {"s": 599.0, "side": "right", "long": 4.6}]}, strip, 17)[0]
    assert all(any(one["s"] == s and one["side"] == side and one["long"] == 4.6 and one["colour"] for one in ends) for s, side in ((2.0, "left"), (599.0, "right"))), "one that stands across the end is lost"
    for wrong in (lambda: kerbside.marks(plan | {"add": [{"s": 640.0, "side": "left"}]}, strip, 17), lambda: kerbside.marks(plan, np.full_like(strip, 90), 17)):
        try: wrong()
        except SystemExit: continue
        raise AssertionError("a car beyond the picture, or lines on a road that has none")
    # What was kept of a photograph is not taken for another one of the same name.
    with tempfile.TemporaryDirectory() as folder:
        here, line = Path(folder), LineString([[0, 0], [50, 0]])
        (here / "photo.json").write_text(json.dumps({"photo": str(here / "photo.tif")}))
        keys = []
        for what in (b"one", b"one", b"another"):
            if not keys or what != b"one": (here / "photo.tif").write_bytes(what)
            keys.append(kerbside.key({"photo": "photo.json"}, here, line, 17))
        assert keys[0] == keys[1] != keys[2], "another photograph, and the old strip"
    # A narrow street without a line on it, under a blue sky, on the other half of the world.
    kerbs = [{"side": "left", "road": 3.2, "kerb": 6.0}, {"side": "right", "road": 3.2, "kerb": 6.0}]
    strip, cars = street(8, 400, 10, (0.125, 0.125, 0.12), 3.2, 6.0, cast=(0.62, 0.72, 0.9), sky=0.02, count=30)
    found, _ = judge("street", {"kerbs": kerbs, "drive": "left"}, strip, 10, cars)
    assert all(one["turn"] == (0 if one["off"] > 0 else 180) for one in found), "they look the wrong way on the left"
    print("KERBSIDE OK")
