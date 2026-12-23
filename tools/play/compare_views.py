"""What a change did to the fixed views: how far each picture moved, and the ones that did side by side.

    python3 compare_views.py BEFORE AFTER [--sheet changed.png] [--least 0.2] [--still 0.2 --expect carbon pier]

BEFORE and AFTER are folders of captures with the same names. The first number is the mean difference of 255, the second the share of points that
moved by more than 24. Look at every row that you did not mean to change. Rain, leaves and people differ between two runs of one build: capture one
build twice to learn by how much. With --expect it fails if a view that is not named moved by more than --still.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def moved(before, after):
    a, b = (np.asarray(Image.open(p).convert("RGB")).astype(float) for p in (before, after))
    if a.shape != b.shape:
        raise SystemExit(f"{before.name}: {a.shape[1]} by {a.shape[0]} before and {b.shape[1]} by {b.shape[0]} after")
    d = np.abs(a - b)
    return d.mean(), (d.max(2) > 24).mean()


def sheet(rows, out, wide=800):
    """Before on the left, after on the right."""
    pairs = [[Image.open(p).convert("RGB") for p in row] for row in rows]
    pairs = [[i.resize((wide, round(i.height * wide / i.width)), Image.Resampling.LANCZOS) for i in row] for row in pairs]
    page = Image.new("RGB", (2 * wide, sum(a.height for a, _ in pairs)))
    y = 0
    for a, b in pairs:
        page.paste(a, (0, y))
        page.paste(b, (wide, y))
        y += a.height
    page.save(out)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("before", type=Path)
    ask.add_argument("after", type=Path)
    ask.add_argument("--sheet", type=Path)
    ask.add_argument("--least", type=float, default=0.2, help="views that moved less stay off the sheet")
    ask.add_argument("--still", type=float, default=0.2)
    ask.add_argument("--expect", nargs="*", help="the views that were meant to change")
    a = ask.parse_args()
    names, others = ({p.name for p in d.glob("*.png")} for d in (a.before, a.after))
    if not names or names != others:
        raise SystemExit(f"Not the same views in both: {sorted(names ^ others) or 'none at all'}")
    known = {Path(n).stem for n in names}
    if a.expect and set(a.expect) - known:
        raise SystemExit(f"No view called {sorted(set(a.expect) - known)}")
    much = {n: moved(a.before / n, a.after / n) for n in sorted(names)}
    for n, (mean, share) in much.items():
        print(f"{Path(n).stem:24} {mean:6.2f} of 255 {share:7.2%} of points")
    if a.sheet:
        rows = [(a.before / n, a.after / n) for n, m in sorted(much.items(), key=lambda m: -m[1][0]) if m[0] >= a.least]
        if rows:
            sheet(rows, a.sheet)
        print(f"{len(rows)} views on {a.sheet}" if rows else "Nothing moved enough for a sheet")
    if a.expect is not None:
        wrong = [Path(n).stem for n, m in much.items() if m[0] > a.still and Path(n).stem not in a.expect]
        if wrong:
            raise SystemExit("Moved without being meant to: " + ", ".join(wrong))


if __name__ == "__main__":
    main()
