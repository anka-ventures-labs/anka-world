# Reads an invented front back off a picture of it: python3 tests/fronts_read.py [FOLDER to keep the picture in]
# A tower of known sizes is drawn through a known lens that bows lines, with noise, curtains and washing on the balconies. Its corners are
# marked a pixel or two off, as a hand marks them. Camera, storeys, openings and colours must come out again.
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from tools.fronts.read import bays, camera_of, grain, hexed, lay, light, read, solve, white

STOREY, FLOORS, FOOT = 3.3, 18, 4.2
# Left and right edge, sill and top of each opening of a storey. The second bay is a balcony.
HOLES = [(1.2, 2.7, 0.9, 2.5), (4.0, 7.1, 0.0, 2.8), (8.6, 10.1, 0.9, 2.5), (12.0, 15.2, 0.0, 2.8), (17.3, 18.8, 0.9, 2.5), (20.4, 23.4, 0.0, 2.8)]
WIDE, SIDE, HIGH = 25.0, 14.0, FOOT + STOREY * FLOORS + 1.5
WALL, HOLE, SHADE, SKY = (0.62, 0.56, 0.48), (0.06, 0.08, 0.10), 0.55, (0.55, 0.65, 0.8)
CORNER, ALONG, BACK = np.array([40.0, -90.0]), np.array([0.8, 0.6]), np.array([0.6, -0.8])


def srgb(v): return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055) * 255


def painted(s, y, dice):
    """Linear colour of the front at metres along and up."""
    out = np.broadcast_to(np.array(WALL), (*s.shape, 3)).copy()
    k = np.floor((y - FOOT) / STOREY)
    h = y - FOOT - k * STOREY
    for n, (l, r, a, b) in enumerate(HOLES):
        inside = (s > l) & (s < r) & (h > a) & (h < b) & (k >= 0) & (k < FLOORS)
        out[inside] = HOLE
        # In every third room or so a curtain, and washing on some balconies.
        d = dice[np.clip(k, 0, FLOORS - 1).astype(int), n]
        out[inside & (d < 0.3) & (s < l + (r - l) * 0.5)] = (0.5, 0.45, 0.4)
        out[inside & (d > 0.8) & (h > 1.4) & (h < 2.0)] = (0.6, 0.1, 0.1)
    out[(y > 1.0) & (y < 2.0) & (s > 1.0) & (s < 4.0)] = 0.8      # a white board near the ground
    return out


def drawn(camera, size, dice):
    x, y = np.meshgrid(np.arange(size[0]) + 0.5, np.arange(size[1]) + 0.5)
    d = np.concatenate([camera.sight(p) for p in np.array_split(np.column_stack([x.ravel(), y.ravel()]), 20)])
    out, best = np.broadcast_to(np.array(SKY), (len(d), 3)).copy(), np.full(len(d), 1e9)
    out[d[:, 1] < 0] = (0.12, 0.12, 0.12)
    for start, way, long, front in ((CORNER, ALONG, WIDE, True), (CORNER, BACK, SIDE, False)):
        n = np.array([-way[1], way[0]])
        with np.errstate(divide="ignore", invalid="ignore"): t = ((start - camera.place[[0, 2]]) @ n) / (d[:, [0, 2]] @ n)
        p = camera.place + d * t[:, None]
        s, h = (p[:, [0, 2]] - start) @ way, p[:, 1]
        hit = (t > 0) & (t < best) & (s > 0) & (s < long) & (h > 0) & (h < HIGH)
        best[hit] = t[hit]
        out[hit] = painted(s[hit], h[hit], dice) if front else np.array(WALL) * SHADE
    return out.reshape(size[1], size[0], 3)


def main(folder=None):
    dice, size = np.random.default_rng(4), (1500, 1000)
    true = camera_of([28.0, 1.7, -20.0], 19.0, 17.0, 0.8, 950.0, size, -0.03)
    room = dice.random((FLOORS, len(HOLES)))
    picture = srgb(drawn(true, size, room) * 0.9) + dice.normal(0, 3, (size[1], size[0], 3))
    photo = np.clip(picture, 0, 255).astype(np.uint8)
    end, far = CORNER + ALONG * WIDE, CORNER + BACK * SIDE
    places = [(CORNER, 0.0), (CORNER, HIGH), (end, 0.0), (end, HIGH), (far, HIGH), (CORNER, FOOT + STOREY * 9), (end, FOOT + STOREY * 9)]
    pixels, _ = true.project(np.array([[p[0], y, p[1]] for p, y in places]))
    hand = pixels + dice.normal(0, 1.2, pixels.shape)
    named = [y if k not in (1, 3, 4) else "roof" for k, (_, y) in enumerate(places)]          # nobody knows how high the roof is
    view = {"size": size, "guess": [[20, 2, -10, 10, 10, 1100], [60, 2, 0, -10, 10, 900]], "eye": [1.6, 0.4], "bend": 0.05, "unknown": {"roof": [55.0, 10.0]},
            "marks": [[*p, pl[0], y, pl[1]] for p, (pl, _), y in zip(hand.tolist(), places, named)],
            "plumb": [[*true.project([CORNER[0], 6.0, CORNER[1]])[0][0], *true.project([CORNER[0], 40.0, CORNER[1]])[0][0]]]}
    camera, unknown, miss = solve(view)
    off = float(np.linalg.norm(camera.place - true.place))
    assert off < 0.8, f"the eye is {off:.2f} m off"
    assert abs(unknown["roof"] - HIGH) < 0.4, unknown
    assert max(miss["marks"]) < 6, miss
    wall = {"from": CORNER.tolist(), "to": end.tolist(), "low": 0.0, "high": HIGH, "storey": [2.6, 4.2]}
    flat = lay(photo, camera, wall)
    at = CORNER + ALONG * 2.5
    board = camera.project([at[0], 1.5, at[1]])[0][0].astype(int)
    said = read(flat, wall, by=white(photo, [board[0] - 4, board[1] - 3, board[0] + 5, board[1] + 4]))
    assert abs(said["storey"] - STOREY) < 0.02, said["storey"]
    assert len(said["openings"]) == len(HOLES), said["openings"]
    worst = max(max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(said["openings"], HOLES))
    tall = max(abs((a[3] - a[2]) - (b[3] - b[2])) for a, b in zip(said["openings"], HOLES))
    assert worst < 0.12 and tall < 0.15, (worst, tall, said["openings"])
    wanted, got = light([[int(hexed(WALL)[i:i + 2], 16) for i in (1, 3, 5)]]), light([[int(said["wall"][i:i + 2], 16) for i in (1, 3, 5)]])
    assert np.abs(got / wanted - 1).max() < 0.08, (said["wall"], hexed(WALL))
    row, kinds = bays(said, WIDE)
    assert abs(sum(w for _, w in row) - WIDE) < 0.05 and max(abs(h[2] - w[2]) for h, w in zip(said["openings"], HOLES)) < 0.12, (row, kinds)
    fine = grain(camera, wall)
    if folder:
        from PIL import Image
        Path(folder).mkdir(parents=True, exist_ok=True)
        Image.fromarray(photo).save(Path(folder) / "invented.png"), Image.fromarray(flat).save(Path(folder) / "invented-flat.png")
    print(f"PASS a front read back: eye {off * 100:.0f} cm, roof {abs(unknown['roof'] - HIGH) * 100:.0f} cm, storey {abs(said['storey'] - STOREY) * 100:.1f} cm, "
          f"openings within {worst * 100:.0f} cm across and {tall * 100:.0f} cm up, where a pixel covers {fine[0]:.0f} cm")


if __name__ == "__main__": main(*sys.argv[1:2])
