"""tools/measuring/light.py on two invented streets, one of them behind windows and leaves and through a camera that lets in half the light.

python3 tests/light_parts.py WORK
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.measuring import light  # noqa: E402

rng = np.random.default_rng(5)


def save(path, a):
    a = np.clip(a, 0, 1)
    Image.fromarray(np.uint8(np.where(a > 0.0031308, 1.055 * a ** (1 / 2.4) - 0.055, a * 12.92) * 255 + 0.5)).save(path)


def street(road, wall, sky, busy):
    a = np.zeros((300, 400, 3))
    a[:100], a[100:200], a[200:] = sky, wall, road
    if busy:
        # Half of the wall is dark glass, and a red awning is brighter than it.
        a[100:200, ::4] = a[100:200, 1::4] = 0.02
        a[110:130, 40:200] = [0.9, 0.1, 0.1]
    return a * rng.uniform(0.97, 1.03, (300, 400, 1))


def numbers(line): return [float(v) for v in re.findall(r"(?<= )\d\.\d{3}", line)]


def main(work):
    save(work / "one.png", street(0.16, 0.48, 0.70, False))
    save(work / "two.png", street(0.08, 0.24, 0.35, True))
    boxes = {"road": [20, 210, 380, 290], "wall": [20, 105, 380, 195], "sky": [20, 10, 380, 90]}
    book = {"photographs": [{"file": f"{n}.png", "wide": 400, "boxes": boxes} for n in ("one", "two")] + [{"file": "gone.png", "page": "https://example.invalid/gone", "wide": 400, "boxes": boxes}],
            "ours": {"wide": 400, "boxes": boxes}, "plain": ["wall"], "against": "road"}
    (work / "light.json").write_text(json.dumps(book))
    # Ours has this much light in the scene, and what is seen went through the curve.
    scene = np.array([0.2, 0.9, 2.0])
    save(work / "ours.png", street(*light.curve(scene), False))
    run = lambda *more: subprocess.run([sys.executable, ROOT / "tools/measuring/light.py", work / "light.json", work, *more], capture_output=True, text=True)
    said = run("--picture", work / "ours.png", "--gain", "1.5", "--white", "4")
    assert said.returncode == 0, said.stderr
    lines = said.stdout.splitlines()
    assert np.allclose(numbers(lines[0]), [0.16, 0.48, 0.70], rtol=0.05), lines
    # The upper quarter of what is grey: neither the glass nor the awning.
    assert np.allclose(numbers(lines[1]), [0.08, 0.24, 0.35], rtol=0.06), lines
    assert lines[2] == "Not there: gone.png, from https://example.invalid/gone" and lines[3].startswith("middle of 2"), lines
    assert np.allclose(numbers(lines[4]), light.curve(scene), rtol=0.05), lines
    assert np.allclose(numbers(lines[5]), light.curve(scene * 1.5, white=4), rtol=0.05), lines
    # The curve: middle grey stays, white is white, and it never turns back.
    x = np.geomspace(1e-4, 16.29, 500)
    assert abs(light.curve(0.18) - 0.18) < 1e-3 and abs(light.curve(16.29) - 1) < 1e-6 and (np.diff(light.curve(x)) > 0).all() and abs(light.curve(4, white=4) - 1) < 1e-6
    book["photographs"][0]["boxes"] = {"road": [20, 210, 480, 290]}
    (work / "light.json").write_text(json.dumps(book))
    assert "does not lie in a picture" in run().stderr
    print("PASS light: road, wall and sky on photographs, and what another exposure would do")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) / "light_parts"
    folder.mkdir()
    main(folder)
