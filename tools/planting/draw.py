"""Pictures made out of scanned leaves: twigs, fronds, and whole plants seen from afar.

All pictures here are float RGBA, straight alpha, 0 to 1, as they are on the screen (sRGB).
"""
import cv2
import numpy as np


def leaves(colour, opacity, least=0.004):
    """The leaves of a scanned sheet, each cut out and stood upright: tip up, stalk down."""
    rgb = cv2.imread(str(colour)).astype(np.float32)[:, :, ::-1] / 255
    a = cv2.imread(str(opacity), cv2.IMREAD_GRAYSCALE)
    a = cv2.resize(a, (rgb.shape[1], rgb.shape[0])).astype(np.float32) / 255
    count, label, rows, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8))
    out = []
    for i in range(1, count):
        x, y, w, h, area = rows[i]
        if area < least * a.size: continue
        mine = cv2.dilate((label == i).astype(np.uint8), np.ones((5, 5)))[y:y + h, x:x + w]
        cut = np.dstack([rgb[y:y + h, x:x + w], a[y:y + h, x:x + w] * mine])
        if w > h: cut = np.rot90(cut).copy()
        # The stalk is where it is thinnest.
        wide = cut[:, :, 3].sum(1)
        n = max(len(wide) // 6, 1)
        if wide[:n].sum() < wide[-n:].sum(): cut = cut[::-1].copy()
        out.append(spread(cut))
    return out


def spread(image, by=12):
    """Colour carried past the edge, so that no dark rim shows where a leaf is made smaller."""
    a = image[:, :, 3:4]
    known = (a > 0.6).astype(np.float32)
    rgb = image[:, :, :3] * known
    for _ in range(by):
        soft, weight = cv2.blur(rgb * known, (5, 5)), cv2.blur(known, (5, 5))
        weight = weight[:, :, None] if weight.ndim == 2 else weight
        fill = (known < 0.5) & (weight > 1e-3)
        rgb = np.where(fill, soft / np.maximum(weight, 1e-3), rgb)
        known = np.where(fill, 1.0, known).astype(np.float32)
    mean = (image[:, :, :3] * a).sum((0, 1)) / max(a.sum(), 1)
    return np.dstack([np.where(known > 0.5, rgb, mean), a]).astype(np.float32)


class Canvas:
    """A picture painted from back to front. A second one beside it takes other numbers, such as normals, as many as `beside` says."""

    def __init__(self, wide, high, fine=2, beside=3):
        self.fine = fine
        self.rgb = np.zeros((high * fine, wide * fine, 3), np.float32)
        self.a = np.zeros((high * fine, wide * fine), np.float32)
        self.also = np.zeros((high * fine, wide * fine, beside), np.float32)

    def quad(self, image, corners, tone=1.0, also=(0.5, 0.5, 1.0)):
        """Lays the whole of `image` onto four corners: upper left, upper right, lower right, lower left, in picture units."""
        c = np.asarray(corners, np.float32) * self.fine
        # A pane of a bent leaf that is seen on its edge crosses itself, and a picture laid on that is smeared all over. A straight one of its size is drawn instead.
        turns = [float((c[k] - c[k - 1])[0] * (c[(k + 1) % 4] - c[k])[1] - (c[k] - c[k - 1])[1] * (c[(k + 1) % 4] - c[k])[0]) for k in range(4)]
        if min(turns) * max(turns) <= 0 or min(np.abs(turns)) < 0.1 * max(np.abs(turns)):
            a, b = (c[1] - c[0] + c[2] - c[3]) / 4, (c[3] - c[0] + c[2] - c[1]) / 4
            c = np.float32([c.mean(0) - a - b, c.mean(0) + a - b, c.mean(0) + a + b, c.mean(0) - a + b])
        low, high = np.floor(c.min(0)).astype(int) - 1, np.ceil(c.max(0)).astype(int) + 2
        low, high = np.maximum(low, 0), np.minimum(high, [self.a.shape[1], self.a.shape[0]])
        if np.any(high - low < 1) or cv2.contourArea(c) < 0.3: return
        h, w = image.shape[:2]
        # Make it small first, or thin leaves break up.
        side = max(np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[3])), max(np.linalg.norm(c[3] - c[0]), np.linalg.norm(c[2] - c[1]))
        small = (max(min(int(side[0] * 1.5), w), 2), max(min(int(side[1] * 1.5), h), 2))
        if small[0] < w * 0.7 or small[1] < h * 0.7:
            image = cv2.resize(image, small, interpolation=cv2.INTER_AREA)
            h, w = image.shape[:2]
        turn = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), c - low.astype(np.float32))
        got = cv2.warpPerspective(image, turn, tuple((high - low).tolist()), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        a = got[:, :, 3]
        spot = (slice(low[1], high[1]), slice(low[0], high[0]))
        self.rgb[spot] = self.rgb[spot] * (1 - a[:, :, None]) + np.clip(got[:, :, :3] * tone, 0, 1) * a[:, :, None]
        self.also[spot] = self.also[spot] * (1 - a[:, :, None]) + np.asarray(also, np.float32) * a[:, :, None]
        self.a[spot] = a + self.a[spot] * (1 - a)

    def shape(self, points, colour, also=(0.5, 0.5, 1.0)):
        c = np.asarray(points, float) * self.fine
        low, high = np.maximum(np.floor(c.min(0)).astype(int) - 1, 0), np.minimum(np.ceil(c.max(0)).astype(int) + 2, [self.a.shape[1], self.a.shape[0]])
        if np.any(high - low < 1): return
        mask = np.zeros((high[1] - low[1], high[0] - low[0]), np.uint8)
        cv2.fillPoly(mask, [np.round((c - low) * 16).astype(np.int32).reshape(-1, 1, 2)], 255, cv2.LINE_AA, 4)
        a, spot = mask.astype(np.float32)[:, :, None] / 255, (slice(low[1], high[1]), slice(low[0], high[0]))
        self.rgb[spot] = self.rgb[spot] * (1 - a) + np.asarray(colour, np.float32) * a
        self.also[spot] = self.also[spot] * (1 - a) + np.asarray(also, np.float32) * a
        self.a[spot] = a[:, :, 0] + self.a[spot] * (1 - a[:, :, 0])

    def stroke(self, points, widths, colour, also=(0.5, 0.5, 1.0)):
        p, w = np.asarray(points, float), np.asarray(widths, float)
        d = np.gradient(p, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        side = np.column_stack([-d[:, 1], d[:, 0]]) * w[:, None] / 2
        self.shape(np.vstack([p + side, (p - side)[::-1]]), colour, also)

    def picture(self, also=False):
        """The finished RGBA picture at its own size, colours carried past the edges. Of the numbers beside it a fourth lies where alpha would."""
        size = (self.a.shape[1] // self.fine, self.a.shape[0] // self.fine)
        rgb = self.also if also else self.rgb
        a = cv2.resize(self.a, size, interpolation=cv2.INTER_AREA)
        flat = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA) / np.maximum(a, 1e-3)[:, :, None]
        flat = np.clip(flat, 0, 1)
        if flat.shape[2] == 4: return np.dstack([spread(np.dstack([flat[:, :, :3], a]), 24)[:, :, :3], spread(np.dstack([flat[:, :, 3:]] * 3 + [a]), 24)[:, :, 0]])
        return spread(np.dstack([flat, a]), 24)


def twig(sheet, recipe, size=512, seed=1):
    """A twig with its leaves, growing up from the middle of the lower edge.

    `leaves` along it, `leaf` their length and `width` their spread, both as shares of the picture,
    `rosettes` gathers them in whorls, `droop` lets them hang, `forks` side shoots.
    """
    dice, canvas = np.random.default_rng(seed), Canvas(size, size)
    many, long, whorls = recipe.get("leaves", 26), recipe.get("leaf", 0.2) * size, recipe.get("rosettes", 0)
    wood = np.array(recipe.get("wood", [0.36, 0.3, 0.2]))
    forks = recipe.get("forks", 5)
    lines = [np.array([[0.5, 1.0], [0.5 + dice.uniform(-0.04, 0.04), 0.62], [0.5 + dice.uniform(-0.06, 0.06), 0.24]]) * size]
    for k in range(forks):
        at = 0.86 - 0.52 * (k + dice.uniform(0, 0.6)) / max(forks, 1)
        turn = (1 if k % 2 else -1) * dice.uniform(0.6, 1.05)
        reach = dice.uniform(0.26, 0.4) * (0.7 + 0.5 * at)
        foot = np.array([0.5, at])
        tip = foot + reach * np.array([np.sin(turn), -np.cos(turn)])
        lines.append(np.array([foot, (foot + tip) / 2 + [0, 0.02], tip]) * size)
    spots = []
    for line in lines:
        steps = np.linspace(0, 1, 9)
        curve = np.array([(1 - t) ** 2 * line[0] + 2 * t * (1 - t) * line[1] + t * t * line[2] for t in steps])
        canvas.stroke(curve, np.linspace(0.012, 0.004, 9) * size, wood)
        mine = max(int(many / len(lines) * (1.6 if line is lines[0] else 0.9)), 3)
        for k in range(mine):
            t = 1 - 0.8 * (k / mine) if not whorls else 1 - 0.8 * np.floor(k / whorls) * whorls / mine
            i = min(int(t * 8), 7)
            along = curve[i + 1] - curve[i]
            turn = np.arctan2(along[0], -along[1])
            turn += (k - (k // max(whorls, 1)) * whorls) / whorls * 2 * np.pi if whorls else (1 if k % 2 else -1) * dice.uniform(0.5, 1.25) * min(1.4 - t * 0.9, 1)
            spots.append((curve[i] + (curve[i + 1] - curve[i]) * (t * 8 - i), turn + dice.normal(0, 0.2), dice.random()))
    # Lower ones first, so that the light upper ones cover them.
    for at, turn, depth in sorted(spots, key=lambda s: s[2]):
        one = sheet[dice.integers(len(sheet))]
        reach = long * dice.uniform(0.75, 1.12)
        wide = reach * one.shape[1] / one.shape[0] * recipe.get("width", 1.0) * dice.uniform(0.55, 1.0)
        turn += recipe.get("droop", 0) * np.sin(turn) * 0.6
        ahead, side = np.array([np.sin(turn), -np.cos(turn)]), np.array([np.cos(turn), np.sin(turn)])
        reach *= dice.uniform(0.7, 1.0)
        tip = at + ahead * reach
        canvas.quad(one, [tip - side * wide / 2, tip + side * wide / 2, at + side * wide / 2, at - side * wide / 2], (0.62 + 0.45 * depth) * dice.uniform(0.92, 1.08))
    return canvas.picture()


def frond(blades, recipe, size=(1024, 384), seed=1):
    """A feather leaf laid flat, its foot at the left. What a palm's leaf looks like from ten metres on."""
    dice, canvas = np.random.default_rng(seed), Canvas(*size)
    w, h = size
    pairs, stalk = recipe["pairs"], recipe["stalk"]
    longest = 0.49 * h
    for k in range(pairs):
        t = (k + 0.5) / pairs
        x = (stalk + (1 - stalk) * t * 0.985) * w
        long = longest * feather(t)
        lean = np.radians(recipe.get("lean", 38) + 34 * t + dice.normal(0, 4))
        for side in (-1, 1):
            one = blades[dice.integers(len(blades))]
            wide = recipe["blade"] * w * dice.uniform(0.8, 1.15)
            ahead = np.array([np.sin(lean), side * np.cos(lean)])
            across = np.array([ahead[1], -ahead[0]]) * wide / 2
            at = np.array([x, h / 2])
            tip = at + ahead * min(long, 0.98 * longest / max(abs(ahead[1]), 0.5))
            canvas.quad(one, [tip - across, tip + across, at + across, at - across], dice.uniform(0.75, 1.08))
    line = np.column_stack([np.linspace(0, w * 0.985, 12), np.full(12, h / 2)])
    canvas.stroke(line, np.linspace(recipe.get("rib", 0.03) * h * 1.6, 2, 12), recipe.get("rib_tone", [0.55, 0.6, 0.3]))
    return canvas.picture()


def wall(sheet, size, long, seed=3, layers=5.0):
    """A face of a clipped hedge: leaf over leaf over the dark inside. It repeats from left to right."""
    dice, canvas = np.random.default_rng(seed), Canvas(*size)
    w, h = size
    canvas.shape([[0, 0], [w, 0], [w, h], [0, h]], sheet[0][:, :, :3][sheet[0][:, :, 3] > 0.5].mean(0) * 0.28)
    many = int(layers * w * h / (long * long * 0.5))
    for k in range(many):
        one, turn, at = sheet[dice.integers(len(sheet))], dice.uniform(-1.9, 1.9), np.array([dice.uniform(0, w), dice.uniform(-0.02, 1.02) * h])
        ahead, side = np.array([np.sin(turn), -np.cos(turn)]), np.array([np.cos(turn), np.sin(turn)])
        reach = long * dice.uniform(0.7, 1.2)
        wide = reach * one.shape[1] / one.shape[0] * dice.uniform(0.5, 1.0)
        for shift in (-w, 0, w):
            foot = at + [shift, 0]
            if -long * 2 < foot[0] < w + long * 2:
                tip = foot + ahead * reach
                canvas.quad(one, [tip - side * wide / 2, tip + side * wide / 2, foot + side * wide / 2, foot - side * wide / 2], (0.42 + 0.62 * k / many) * dice.uniform(0.9, 1.1))
    return canvas.picture()


def feather(t):
    """How long a leaflet is, from the foot of the feather to its tip."""
    return np.interp(t, [0, 0.12, 0.4, 0.7, 0.9, 1], [0.5, 0.82, 1, 0.86, 0.55, 0.28])


def write(path, image, quality=92):
    """WebP with alpha, opened by Image.load_webp_from_buffer. Lossless with quality 101."""
    data = np.round(np.clip(image, 0, 1) * 255).astype(np.uint8)
    data = cv2.cvtColor(data, cv2.COLOR_RGBA2BGRA if data.shape[2] == 4 else cv2.COLOR_RGB2BGR)
    ok, packed = cv2.imencode(".webp", data, [cv2.IMWRITE_WEBP_QUALITY, quality])
    path.write_bytes(packed.tobytes())
