"""Plants out of scans, on a small invented tree: python3 tests/scanned_plants.py FOLDER

The tree is written here as a glTF of the kind that tools/polyhaven.py brings: a stem with two forks, sixty twigs, and leaves whose opacity lies in a
picture of its own. What is checked is what has to be true of any plant: its size, that nothing hangs in the air or grows into the ground, that it covers
as much sky as the scan did, that slopes point the right way in their picture, and that the same bytes come out twice.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.planting import adopt, draw, grow, scan, turf  # noqa: E402

LEANS = np.array([0.0, 0.6, 0.8])


def tube(line, radii, sides=8):
    line = np.asarray(line, float)
    out = []
    for i, (p, r) in enumerate(zip(line, radii)):
        ahead = line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]
        ahead /= np.linalg.norm(ahead)
        a = np.cross(ahead, [0.31, 0.2, 0.93])
        a /= np.linalg.norm(a)
        b = np.cross(ahead, a)
        turn = np.arange(sides) / sides * 2 * np.pi
        out.append(p + r * (np.cos(turn)[:, None] * a + np.sin(turn)[:, None] * b))
    t = [q for i in range(len(line) - 1) for k in range(sides) for q in ([i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + k], [i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k])]
    return np.concatenate(out), np.array(t)


def invented(folder, name="oak", height=2.0):
    """A leaning tree with its crown to one side. Half the height that is asked for later."""
    dice = np.random.default_rng(4)
    at = folder / name
    (at / "textures").mkdir(parents=True, exist_ok=True)
    y = np.linspace(0, height * 0.9, 90)
    stem = np.column_stack([0.12 * y, y, 0.05 * y * y])
    wood = [tube(stem, np.linspace(0.07, 0.01, 90))]
    twigs, leaves = [], []
    for k in range(60):
        foot = stem[dice.integers(45, 88)]
        way = np.array([np.cos(k * 2.4), dice.uniform(0.0, 0.8), np.sin(k * 2.4)])
        long = dice.uniform(0.25, 0.5)
        line = foot + way * np.linspace(0, long, 6)[:, None]
        twigs.append(tube(line, np.linspace(0.008, 0.003, 6), 5))
        for s in np.linspace(0.3, 1, 9):
            q, side = foot + way * long * s, dice.normal(0, 1, 3)
            side = side / np.linalg.norm(side) * 0.055
            up = np.cross(side, dice.normal(0, 1, 3))
            up = up / np.linalg.norm(up) * 0.09
            leaves.append((np.array([q + up - side / 2, q + up + side / 2, q + side / 2, q - side / 2]), np.array([[0, 2, 1], [0, 3, 2]])))
    colour, alpha = np.full((64, 64, 3), (40, 120, 70), np.uint8), np.zeros((64, 64), np.uint8)
    cv2.ellipse(alpha, (32, 32), (24, 30), 0, 0, 360, 255, -1)
    slope = np.full((64, 64, 3), np.round((LEANS * 0.5 + 0.5) * 255)[::-1], np.uint8)
    for file, image in ((f"{name}_bark_diff_1k.png", np.full((8, 8, 3), (60, 80, 100), np.uint8)), (f"{name}_leaves_diff_1k.png", colour), (f"{name}_leaves_alpha_1k.png", alpha), (f"{name}_leaves_nor_gl_1k.png", slope)):
        cv2.imwrite(str(at / "textures" / file), image)
    body, views, seen, prims = b"", [], [], []

    def put(a, kind, wide):
        nonlocal body
        views.append({"buffer": 0, "byteOffset": len(body), "byteLength": a.nbytes})
        body += a.tobytes()
        seen.append({"bufferView": len(views) - 1, "componentType": kind, "count": a.size if wide == "SCALAR" else len(a), "type": wide})
        return len(seen) - 1

    for m, pieces, flat in ((0, wood, False), (0, twigs, False), (1, leaves, True)):
        many = np.cumsum([0] + [len(p) for p, _ in pieces])
        p, t = np.concatenate([p for p, _ in pieces]), np.concatenate([t + s for (_, t), s in zip(pieces, many)])
        n = np.zeros_like(p)
        for k in range(3): np.add.at(n, t[:, k], np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]))
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        uv = np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (len(pieces), 1)) if flat else p[:, :2]
        prims.append({"attributes": {"POSITION": put(p.astype("<f4"), 5126, "VEC3"), "NORMAL": put(n.astype("<f4"), 5126, "VEC3"), "TEXCOORD_0": put(uv.astype("<f4"), 5126, "VEC2")}, "indices": put(t.astype("<u4").ravel(), 5125, "SCALAR"), "material": m})
    (at / f"{name}.bin").write_bytes(body)
    pictures = [f"{name}_bark_diff_1k.png", f"{name}_leaves_diff_1k.png", f"{name}_leaves_nor_gl_1k.png"]
    (at / f"{name}.gltf").write_text(json.dumps({
        "asset": {"version": "2.0"}, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0, "translation": [3, 0, -2]}], "meshes": [{"primitives": prims}],
        "materials": [{"name": "bark", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}, {"name": "leaves", "pbrMetallicRoughness": {"baseColorTexture": {"index": 1}}, "normalTexture": {"index": 2}}],
        "textures": [{"source": i} for i in range(3)], "images": [{"uri": "textures/" + p} for p in pictures], "accessors": seen, "bufferViews": views, "buffers": [{"uri": f"{name}.bin", "byteLength": len(body)}]}))
    return folder


TREE = {"form": "scan", "scan": "oak", "height": 5.0, "reach": 1.6, "clear": 1.6, "bole": 0.09, "straight": 1.0, "round": 0.5, "sprays": 120, "sprays_mid": 40, "trials": 12, "leaf": {"tone": [0.3, 0.42, 0.15]}, "bark": "bark",
        "variants": [{}, {"mirror": True, "height": 4.0, "pruned": 0.2}]}
KINDS = {
    "whole": TREE,
    "grafted": {**TREE, "straight": 0.0, "graft": 2.6, "variants": [{}]},
    "clipped": {"form": "hedge", "height": 0.5, "reach": 0.25, "round": 0.5, "bole": 0, "twig": 0.12, "twigs": 40, "leaf": {"scan": "oak", "sprays": 30, "trials": 10, "tone": [0.4, 0.5, 0.1]}, "bark": "bark", "seeds": [1]},
    "round": {"form": "bush", "height": 0.9, "reach": 0.5, "bole": 0.02, "twig": 0.2, "twigs": 80, "leaf": {"scan": "oak", "sprays": 30, "trials": 10, "tone": [0.3, 0.4, 0.1]}, "bark": "bark", "seeds": [1]},
    "few": {"form": "scan", "scan": "oak", "height": 0.5, "keep": [2200, 40], "leaf": {"tone": [0.2, 0.3, 0.1]}, "bark": "bark", "together": [["oak", 0, 0, 0, 1.0], ["oak", 0.8, 0.0, 90, 0.8]]},
}


def slopes():
    """A leaf that leans to the top of its picture leans up when it stands upright, to the left when it is turned a quarter to the left, and mirrored as its picture is."""
    def leaf(turn, mirror, n, z=0.0):
        skin = scan.Skin(np.full((4, 4, 3), 0.5, np.float32), np.tile((np.array(n) * 0.5 + 0.5).astype(np.float32), (4, 4, 1)), np.ones((4, 4), np.float32))
        p, uv = np.array([[-0.5, 0.5, z], [0.5, 0.5, z], [0.5, -0.5, z], [-0.5, -0.5, z]]), np.array([[0, 0], [1, 0], [1, 1], [0, 1.0]])
        if mirror: uv[:, 0] = 1 - uv[:, 0]
        c, s = np.cos(turn), np.sin(turn)
        return scan.Part("leaf", (p @ [[c, s, 0], [-s, c, 0], [0, 0, 1]]).astype(np.float32), np.array([[0, 0, 1]] * 4, np.float32), uv.astype(np.float32), np.array([[0, 2, 1], [0, 3, 2]]), skin)

    see = lambda *parts: scan.look(parts, [1, 0, 0], [0, 1, 0], [0, 0, 0], 0.8, 0.8, (24, 24), 2)
    for turn, mirror, n, want in ((0, False, LEANS, LEANS), (np.pi / 2, False, LEANS, [-0.6, 0, 0.8]), (0, False, [0.6, 0, 0.8], [0.6, 0, 0.8]), (0, True, [0.6, 0, 0.8], [-0.6, 0, 0.8])):
        got = see(leaf(turn, mirror, n))[1][6:18, 6:18].mean((0, 1))
        assert np.abs(got - want).max() < 0.03, ("a slope points elsewhere", turn, mirror, got, want)
    layers = [see(*[leaf(0, False, LEANS, -0.1 * k) for k in range(many)])[2][6:18, 6:18].mean() for many in (1, 2, 3)]
    assert np.allclose(layers, [1, 2, 3], atol=0.12), ("leaves behind each other are counted wrong", layers)


def main(folder):
    scans = invented(folder / "scans")
    slopes()
    sheet = folder / "kinds.json"
    sheet.write_text(json.dumps({"plants": KINDS}))
    out, again = folder / "scanned", folder / "scanned_again"
    grow.main(sheet, scans, out)
    grow.main(sheet, scans, again, ["whole", "clipped"])
    for name in ("whole.leaf.bin", "whole.leaf_n.bin", "whole_0.glb.bin", "whole_1.glb.bin"): assert (out / name).read_bytes() == (again / name).read_bytes(), f"{name} differs from run to run"
    book = json.loads((out / "planting.json").read_text())
    for name, row in book["plants"].items():
        page, relief = (cv2.imdecode(np.fromfile(out / row[k], np.uint8), cv2.IMREAD_UNCHANGED) for k in ("leaf", "leaf_n"))
        assert page.shape == (1024, 1024, 4) and relief.shape[:2] == page.shape[:2], (name, page.shape, relief.shape)
        solid = page[:, :, 3] > 128
        assert 0.05 < solid.mean() < 0.95, (name, "an empty or a full page", solid.mean())
        for v in row["variants"]: assert v["triangles"][0] > v["triangles"][1], (name, v["triangles"])
    # The tone is the one asked for.
    page = cv2.imdecode(np.fromfile(out / "few.leaf.bin", np.uint8), cv2.IMREAD_UNCHANGED)[:, :, [2, 1, 0, 3]]
    assert np.abs(page[page[:, :, 3] > 200][:, :3].mean(0) / 255 - KINDS["few"]["leaf"]["tone"]).max() < 0.03, "another green than asked for"
    for name in ("whole", "grafted"):
        for v in KINDS[name]["variants"]:
            picture, _, plants = adopt.one({**KINDS[name], "variants": [v]}, scans, grow.Plant)
            plant, tree, own = plants[0]
            wood, _, _, told, _ = plant.near[grow.WOOD].arrays()
            leaf, normal, _, _, _ = plant.near[grow.LEAF].arrays()
            assert abs(leaf[:, 1].max() - own["height"]) < 0.45 and wood[:, 1].min() > -0.02 * own["height"], (name, leaf[:, 1].max(), wood[:, 1].min())
            assert leaf[:, 1].min() > own["clear"] - 0.6, (name, "leaves below the first bough", leaf[:, 1].min())
            assert 0.7 * own["reach"] < plant.reach < 1.6 * own["reach"], (name, plant.reach)
            foot = wood[wood[:, 1] < 0.1]
            assert np.linalg.norm(foot[:, [0, 2]].mean(0)) < 0.05 and np.allclose(np.linalg.norm(normal, axis=1), 1, atol=1e-6)
            stem, girth = plant.wood[0]
            thick = float(np.interp(1.2, stem[:, 1], girth))
            assert abs(thick - own["bole"]) < 0.02, (name, "another girth than measured", thick)
            # Every spray hangs on wood: the middle of its lower edge is near a bough or a twig.
            feet = leaf.reshape(-1, 6, 3)[:, 1]
            lines = np.concatenate([l[0] for l in tree.lines] + [wood])
            gap = np.sqrt(((feet[:, None] - lines[None]) ** 2).sum(-1)).min(1)
            assert np.quantile(gap, 0.95) < 0.25, (name, "sprays hang in the air", np.quantile(gap, 0.95))
            # From the side it covers about as much sky as the scan's own leaves.
            side = plant.side = max(plant.height, 2 * plant.reach) * 1.04
            page = draw.spread(np.dstack([np.full((8, 8, 3), 0.5), np.ones((8, 8))]).astype(np.float32), 1)
            cells = adopt.afar(plant, tree, own, page, 64)[:2]
            true = [cell[0][:, :, 3].mean() for cell in cells]
            # As in the grown ones, a stem lets no light through from afar and a crown does.
            foot, crown = (np.concatenate([c[1][:, :, 3][rows][c[0][:, :, 3][rows] > 0.6] for c in cells]) for rows in (slice(64 - int(0.8 * own["clear"] / side * 64), 62), slice(4, 30)))
            assert foot.mean() < 0.55 and np.quantile(crown, 0.8) > 0.8, (name, "the stem is taken for a leaf, or the crown for wood", foot.mean(), np.quantile(crown, 0.8))
            at, n, uv, _, t = plant.near[grow.LEAF].arrays()
            card = scan.Part("leaf", at, n, uv, t, scan.Skin(picture[:, :, :3], None, picture[:, :, 3]))
            at, n, uv, _, t = plant.near[grow.WOOD].arrays()
            bough = scan.Part("wood", at, n, uv, t, scan.Skin(np.ones((1, 1, 3), np.float32)))
            ours = [scan.look([card, bough], r, [0, 1, 0], [0, side / 2, 0], side, side, (64, 64), 2)[0][:, :, 3].mean() for r in ([1, 0, 0], [0, 0, -1])]
            assert (np.array(ours) > 0.55 * np.array(true)).all() and (np.array(ours) < 1.6 * np.array(true)).all(), (name, "another crown than the scan's", ours, true)
    # What is pruned is missing in every form, or a crown would fill as one drives away.
    full, bare = (adopt.Tree({**KINDS["whole"], "pruned": share}, scans) for share in (0.0, 0.35))
    assert 0.45 * len(full.at) < len(bare.at) < 0.85 * len(full.at), ("another share pruned than asked for", len(bare.at) / len(full.at))
    # A clipped hedge has round shoulders: nothing stands in the corner of its box.
    hedge = grow.hedge(KINDS["clipped"], 1).mid[grow.LEAF].arrays()[0]
    assert not ((np.abs(hedge[:, 2]) > 0.24) & (hedge[:, 1] > 0.49)).any() and hedge[:, 1].max() > 0.49, "a square hedge"
    # Its picture runs up one side and down the other. A triangle on which it does not move at all is a stripe.
    _, _, uv, _, t = grow.hedge(KINDS["clipped"], 1).mid[grow.LEAF].arrays()
    assert (np.ptp(uv[t][:, :, 1], axis=1) > 0.01).all(), "a hedge with stripes"
    # Turf: every strip has grass that stands on its lower edge, and the mean of its green is told.
    strips = folder / "turf.json"
    strips.write_text(json.dumps({"wide": 0.3, "high": 0.12, "rows": [{"scan": "oak", "tufts": 5, "size": [0.02, 0.04], "kinds": {"oak": 1}}]}))
    turf.main(strips, scans, out)
    told, page = json.loads((out / "turf.json").read_text()), cv2.imdecode(np.fromfile(out / "turf.bin", np.uint8), cv2.IMREAD_UNCHANGED)
    assert page.shape == (128 * told["down"], 256 * told["across"], 4) and len(told["means"]) == told["down"]
    for k in range(told["across"]): assert page[100:, k * 256:k * 256 + 256, 3].max() > 128 and page[:40, k * 256:k * 256 + 256, 3].max() < 128, "turf that floats or is as tall as its strip"
    return len(KINDS)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) / "scanned_plants"
    folder.mkdir(parents=True, exist_ok=True)
    print(f"PASS {main(folder)} kinds from an invented scan")
