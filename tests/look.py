"""The exposure and white balance that tools/measuring/look.py reads off pairs of pictures.

python3 tests/look.py WORK
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from measuring import look  # noqa: E402

rng = np.random.default_rng(3)
# Plain walls in daylight, and a dark timber room under amber lamps: other tones, another colour, one bright corner.
ROOM = rng.uniform(0.05, 0.3, (12, 16, 3)).repeat(20, 0).repeat(20, 1)
TIMBER = (rng.uniform(0.004, 0.06, (24, 32, 1)) * [1.6, 1, 0.4]).repeat(10, 0).repeat(10, 1)
TIMBER[:40, :60] = [0.5, 0.42, 0.3]


def save(path, linear):
    shown = np.where(linear > 0.0031308, 1.055 * np.clip(linear, 0, 1) ** (1 / 2.4) - 0.055, linear * 12.92)
    Image.fromarray(np.uint8(np.clip(shown, 0, 1) * 255 + 0.5)).save(path)


def main(work):
    def pair(photo, picture):
        save(work / "a.png", photo)
        save(work / "b.png", picture)
        return look.compare(work / "a.png", work / "b.png")

    for room in (ROOM, TIMBER):
        found = pair(room, room)
        assert look.advise([found] * 3) == dict(exposure=1.0, warmth=1.0), "Equal pictures change nothing"
        now = dict(exposure=1.3, warmth=0.9)
        assert look.advise([found] * 3, now) == now, "Nor from another setting"
        lift, warm = pair(np.minimum(room * 1.6 * [0.9, 1, 1.2], 1), room)
        assert abs(lift - 1.6) < 0.1 and abs(warm - 0.75) < 0.03, ("A brighter, whiter photo", lift, warm)
        # As a player shows it: applied in full, the advice makes the pair alike.
        got = look.advise([(lift, warm)] * 3, slope=1, trust=1)
        assert abs(got["exposure"] - 1.6) < 0.1 and abs(got["warmth"] - 0.75) < 0.03, got
        half = look.advise([(lift, warm)] * 3)
        assert 1.28 < half["exposure"] < 1.35 and 0.75 < half["warmth"] < 0.9, ("It goes part of the way", half)
        blown = room.copy()
        blown[:100] = 1
        assert abs(pair(blown, room)[0] - 1) < 0.15, "A blown out window is left out"
        blown[:] = 1
        assert pair(blown, room) is None
    odd = look.advise([(1.1, 1.0), (1.1, 1.0), (30.0, 9.0)])
    assert odd["exposure"] < 1.1 and odd["warmth"] == 1, "One odd pair does not decide"
    assert look.advise([(30.0, 9.0)] * 3) == dict(exposure=look.EXPOSURE[1], warmth=look.WARMTH[1])
    # The command, on three views, one of which is only in one folder.
    for folder, gain in (("photos", 1.5), ("pictures", 1)):
        (work / folder).mkdir()
        for name in ("a", "b", "c", folder):
            save(work / folder / f"{name}.png", ROOM * gain)
    run = lambda: subprocess.run([sys.executable, str(ROOT / "tools/measuring/look.py"), str(work / "photos"), str(work / "pictures")],
                                 capture_output=True, text=True)  # fmt: skip
    said = run()
    assert said.returncode == 0 and json.loads(said.stdout.split("LOOK_OK")[1])["pairs"] == 3, said
    (work / "photos/c.png").unlink()
    assert run().returncode == 1, "Two views are too few"
    print("PASS look: exposure and white balance from pairs of photo and picture")


if __name__ == "__main__":
    folder = Path(sys.argv[1]) / "look"
    folder.mkdir()
    main(folder)
