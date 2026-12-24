"""centred.py SMALL_FOLDER OUT_FOLDER: photographs with borders, so that each lens axis is in the middle, and their cameras.
Everything after this step uses these pictures and measured/cameras.json as it leaves it."""
import json, sys
from pathlib import Path
from PIL import Image
sys.path[:0] = [str(Path(__file__).resolve().parents[4] / "tools")]
here = Path(__file__).resolve().parent.parent / "measured"


def shift(q):
    """Border left, top; and the new size."""
    ax, ay = q["axis"]; w, h = q["size"]
    return max(0, round(-2 * ax)), max(0, round(-2 * ay)), w + abs(round(2 * ax)), h + abs(round(2 * ay))


if __name__ == "__main__":
    out = Path(sys.argv[2]); out.mkdir(exist_ok=True); C = json.load(open(here / "cameras.json")); N = {}
    for v, q in C.items():
        l, t, w, h = shift(q); im = Image.new("RGB", (w, h), (90, 90, 90)); im.paste(Image.open(Path(sys.argv[1]) / (v + ".jpg")), (l, t)); im.save(out / (v + ".jpg"), quality=93)
        N[v] = dict(c=q["c"], size=[w, h], photo=v + ".jpg", border=[l, t])
    json.dump(N, open(here / "centred.json", "w"), indent=0)
