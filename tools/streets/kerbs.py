"""The kerbs of one real road, read off an aerial photograph: where they are painted and how much of the paint is left, and where they are lowered for a driveway.

    python3 -m tools.streets.kerbs plan.json OUT --look     OUT/kerbs-N.jpg: both kerbs pulled straight with a ruler between them, what is marked, and where the photograph is red or yellow
    python3 -m tools.streets.kerbs plan.json OUT            OUT/kerbs.json, for addons/anka_world/streets/kerb.gd

Look at the pictures first and write down, in metres along the road, what one sees: a lowered kerb is where the line of the gutter steps back between two slanting wings, or where water stands on the
pavement. Colour next to other things of that colour says little by itself, so who marks it is a person. The tool then finds the ends of each painted run to a few centimetres, measures how strong
its colour is against the freshest on this road, and leaves out what it cannot find at all, by name. Shade does not matter to it, for it compares colours and not light.

plan.json has what tools/streets/worn.py needs, photo, line, span, step, paint, reach, and `wide` a few metres more than the kerb, and
  first    metres that the game gives to the beginning of the line, 0
  kerb     metres from the middle to the kerb in the photograph, [right, left] or one number
  sides    {"left": {"paint": {"red": [[from, to], ...], "yellow": [...]}, "drops": [[from, to], ...]}, "right": ...}
           `runs`, `steps` and whatever else is there goes on as it is. A run under trees or lorries, [from, to, share], is taken by its word: so much of the paint is left

A photograph wants 10 cm a pixel or finer: a kerb is 15 cm broad. Needs what worn.py needs.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

if not __package__: sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.streets import worn

# How a colour is told from grey: light in some bands against the others.
TELL = {"red": ((0,), (1, 2)), "yellow": ((0, 1), (2,)), "blue": ((2,), (0, 1)), "green": ((1,), (0, 2))}
LEAST = 0.035       # of that, over what lies beside it. Less is no paint
REACH = 1.2         # metres to either side of the kerb in which its line is looked for: a real one wanders
BESIDE = 0.35       # metres from it, where the gutter and the pavement are


def strip(colour, side, kerb, step, wide, reach=REACH):
    """The photograph along one kerb, the road's side first."""
    sign = 1 if side == "left" else -1
    outs = np.arange(kerb - reach, kerb + reach, step)
    rows = (wide - sign * outs) / step - 0.5
    at = np.meshgrid(rows, np.arange(colour.shape[1]), indexing="ij")
    return np.stack([ndimage.map_coordinates(colour[..., b].astype("f4"), at, order=1, mode="nearest") for b in range(3)], -1)


def told(piece, dye, step):
    """How much more of a colour the kerb has than what lies to either side of it, by the pixel along the road."""
    more, less = TELL[dye]
    light = np.log(piece + 4)
    tint = light[..., list(more)].mean(-1) - light[..., list(less)].mean(-1)
    tint = ndimage.gaussian_filter(tint, (0.05 / step, 0.3 / step))
    beside = max(1, round(BESIDE / step))
    ridge = np.full_like(tint, -1)
    ridge[beside:-beside] = tint[beside:-beside] - np.maximum(tint[2 * beside:], tint[:-2 * beside])
    return ridge.max(0)


def ends(strength, a, b, step, reach=1.5):
    """Where a run begins and ends: the outermost places near those named at which it is half as strong as in its middle."""
    lo, hi = max(0, round((a - reach) / step)), min(len(strength), round((b + reach) / step))
    inner = strength[max(0, round(a / step)):max(round(a / step) + 1, round(b / step))]
    level = float(np.median(inner))
    if level < LEAST: return None
    row = ndimage.uniform_filter1d(strength[lo:hi], max(1, round(0.3 / step)))
    # The filter that finds the line has made its ends softer, and half is where the edge was.
    on = np.flatnonzero(row > level / 2)
    near = lambda at: on[np.abs(on * step + lo * step - at).argmin()] * step + lo * step
    first, last = [k for k in on if abs(k * step + lo * step - a) <= reach], [k for k in on if abs(k * step + lo * step - b) <= reach]
    return (min(first) * step + lo * step if first else near(a)), ((max(last) + 1) * step + lo * step if last else near(b)), level


def measured(colour, plan, step, wide):
    kerbs = plan["kerb"] if isinstance(plan["kerb"], list) else [plan["kerb"]] * 2
    start, zero = plan.get("span", [0, 0])[0], plan.get("first", 0)
    out, lost, runs = {}, [], []
    for side, kerb in zip(("right", "left"), kerbs):
        row = plan["sides"].get(side)
        if row is None: continue
        keep = {k: v for k, v in row.items() if k not in ("paint", "drops", "runs", "steps")}
        out[side] = {**keep, **{k: [[round(zero + v, 2) for v in run[:2]] + run[2:] for run in row[k]] for k in ("runs", "steps", "drops") if k in row}, "paint": []}
        for dye, marks in row.get("paint", {}).items():
            strength = told(strip(colour, side, kerb, step, wide), dye, step)
            for run in marks:
                if len(run) > 2:
                    out[side]["paint"].append({"from": round(zero + run[0], 2), "to": round(zero + run[1], 2), "colour": dye, "left": run[2]})
                    continue
                found = ends(strength, run[0] - start, run[1] - start, step)
                if found is None or found[1] - found[0] < 0.3: lost.append(f"{side} {dye} {run[0]:g} to {run[1]:g}")
                else: runs.append((side, dye, found[0] + start, found[1] + start, found[2]))
    for dye in {run[1] for run in runs}:
        # The freshest of a colour are whole. Not the very strongest: that may be a cone.
        some = [run for run in runs if run[1] == dye]
        whole = float(np.percentile([run[4] for run in some], 90))
        for side, _, a, b, level in some:
            out[side]["paint"].append({"from": round(zero + a, 2), "to": round(zero + b, 2), "colour": dye, "left": round(min(1.0, level / whole), 2)})
    for side in out: out[side]["paint"].sort(key=lambda run: run["from"])
    return out, lost


def look(colour, plan, step, wide, folder, long=50.0, rows=4, tall=5.0):
    """Both kerbs of `long` metres in one row, the left one above."""
    from PIL import Image, ImageDraw
    big = 2000 / long
    kerbs = plan["kerb"] if isinstance(plan["kerb"], list) else [plan["kerb"]] * 2
    start, high = plan.get("span", [0, 0])[0], round(tall * big)
    hints = {side: {dye: told(strip(colour, side, kerb, step, wide), dye, step) for dye in ("red", "yellow")} for side, kerb in zip(("right", "left"), kerbs)}
    for n in range(0, max(1, int(np.ceil(colour.shape[1] * step / long / rows)))):
        sheet = Image.new("RGB", (2000, rows * (2 * high + 40)))
        draw = ImageDraw.Draw(sheet)
        for i in range(rows):
            a, y = (n * rows + i) * long, i * (2 * high + 40)
            cut = colour[:, round(a / step):round((a + long) / step)]
            if not cut.shape[1]: break
            for side, kerb, top in (("left", kerbs[1], y), ("right", kerbs[0], y + high + 34)):
                first = round((wide - kerb - tall * 0.7) / step) if side == "left" else round((wide + kerb - tall * 0.3) / step)
                part = np.zeros((round(tall / step), cut.shape[1], 3), "u1")
                have = cut[max(0, first):first + part.shape[0]]
                part[max(0, -first):max(0, -first) + have.shape[0]] = have
                # Shade as light as the sun beside it, or nothing is seen in it.
                light = (part / 255.0) ** 2.2
                mean = ndimage.gaussian_filter(light.mean(2), 1.2 / step, mode="nearest")
                light = np.clip(light * (0.3 / (mean + 0.02))[..., None] ** 0.75, 0, 1) ** (1 / 2.2)
                sheet.paste(Image.fromarray((light * 255).astype("u1")).resize((round(cut.shape[1] * step * big), high), Image.LANCZOS), (0, top))
                bar = y + high + (2 if side == "left" else 28)
                for dye, shade in (("red", (255, 60, 40)), ("yellow", (255, 220, 60))):
                    for k in np.flatnonzero(hints[side][dye][round(a / step):round((a + long) / step)][::3] > 2 * LEAST) * 3: draw.line([(k * step * big, bar), (k * step * big + 5, bar)], fill=shade, width=3)
                marks = plan["sides"].get(side, {})
                for lo, hi, *_ in marks.get("drops", []): draw.line([((lo - start - a) * big, bar + (5 if side == "left" else -5)), ((hi - start - a) * big, bar + (5 if side == "left" else -5))], fill=(90, 220, 255), width=3)
            for k in range(int(long / 5) + 1):
                draw.line([(k * 5 * big, y + high + 10), (k * 5 * big, y + high + 15)], fill="white")
                draw.text((k * 5 * big + 3, y + high + 10), f"{start + a + k * 5:.0f}", fill="white")
        sheet.save(folder / f"kerbs-{n}.jpg", quality=88)


def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    file, folder = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    plan = json.loads(file.read_text())
    step, wide = plan.get("step", 0.1), plan.get("wide", 12.8)
    if step > 0.12: print(f"A kerb is 15 cm broad, and these pixels are {step * 100:.0f} cm", file=sys.stderr)
    colour, first = worn.kept(plan, file.parent, folder)
    colour, _, _ = worn.straightened(colour, plan, step, wide)
    folder.mkdir(parents=True, exist_ok=True)
    if "--look" in sys.argv[3:]: look(colour, plan, step, wide, folder)
    sides, lost = measured(colour, plan, step, wide)
    (folder / "kerbs.json").write_text(json.dumps({"sides": sides}, indent=1))
    for one in lost: print("No such colour there:", one)
    print(", ".join(f"{side}: {len(row['paint'])} painted runs, {sum(r['to'] - r['from'] for r in row['paint']):.0f} m, {len(row.get('drops', []))} lowered" for side, row in sides.items()))


if __name__ == "__main__": main()
