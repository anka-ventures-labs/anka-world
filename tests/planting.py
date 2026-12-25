"""Plants on invented leaves: python3 tests/planting.py FOLDER

Leaves are drawn here, the plants exist nowhere. What is checked is what is true of a plant, not how the tool makes it: size as asked,
no corner under the ground, the same bytes twice, a tenth of the triangles a street away, twigs that hang on boughs.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.planting import grow  # noqa: E402


def scan(folder):
    """Three invented leaves on one sheet."""
    at = folder / "Leaf"
    at.mkdir(parents=True, exist_ok=True)
    colour, opacity = np.full((300, 600, 3), (30, 90, 60), np.uint8), np.zeros((300, 600), np.uint8)
    for k in range(3):
        cv2.ellipse(opacity, (100 + 200 * k, 150), (45 + 8 * k, 120), 0, 0, 360, 255, -1)
        cv2.line(colour, (100 + 200 * k, 40), (100 + 200 * k, 260), (90, 160, 120), 4)
    cv2.imwrite(str(at / "Leaf_Color.png"), colour)
    cv2.imwrite(str(at / "Leaf_Opacity.png"), opacity)
    at = folder / "rough_bark"
    at.mkdir(exist_ok=True)
    cv2.imwrite(str(at / "rough_bark_diff.jpg"), np.random.default_rng(2).integers(40, 160, (64, 64, 3), np.uint8))
    cv2.imwrite(str(at / "rough_bark_nor_gl.jpg"), np.full((64, 64, 3), (255, 128, 128), np.uint8))
    return folder


LEAF = {"scan": "Leaf", "tone": [0.3, 0.4, 0.15]}
PLANTS = {
    "round": {"form": "tree", "height": 6.0, "reach": 2.0, "clear": 1.8, "bole": 0.08, "twig": 0.6, "boughs": 7, "leaf": LEAF, "bark": "rough", "bark_scan": {"scan": "rough_bark", "metres": 1.4, "size": 64}, "seeds": [1, 9]},
    "storeys": {"form": "tree", "height": 9.0, "reach": 3.1, "clear": 2.5, "bole": 0.1, "twig": 0.7, "tiers": {"storeys": 5, "boughs": 4, "profile": [[0, 1], [1, 0.3]]}, "leaf": LEAF, "bark": "bark", "seeds": [4]},
    "pointed": {"form": "tree", "height": 30.0, "reach": 4.0, "clear": 10.0, "bole": 0.4, "twig": 1.5, "tiers": {"storeys": 14, "boughs": 4, "tip": 0.4, "profile": [[0, 0.6], [0.3, 1], [1, 0.1]]}, "leaf": LEAF, "bark": "bark", "seeds": [5]},
    "feather": {"form": "palm", "height": 5.0, "reach": 3.0, "lean": 0.1, "stem": [[0, 0.2], [1, 0.1]], "nuts": 3, "leaf": LEAF, "bark": "bark", "seeds": [2],
                "fronds": {"kind": "feather", "count": 12, "length": 2.8, "angle": [80, -20], "droop": 1.0, "stalk": 0.2, "pairs": 20, "leaflet": 0.5, "blade": 0.05}},
    "fan": {"form": "palm", "height": 3.0, "reach": 2.2, "stem": [[0, 0.2], [1, 0.12]], "leaf": LEAF, "bark": "bark", "seeds": [3],
            "fronds": {"kind": "fan", "count": 14, "length": 1.1, "angle": [80, -30], "droop": 0.4, "blade_length": 0.8, "blades": 20, "stalk": 0.1, "leaflet": 1, "blade": 0.03}},
    "ball": {"form": "bush", "height": 1.0, "reach": 0.5, "bole": 0.02, "twig": 0.25, "twigs": 90, "leaf": LEAF, "bark": "bark", "seeds": [1]},
    "row": {"form": "hedge", "height": 0.8, "reach": 0.25, "bole": 0, "twig": 0.2, "twigs": 40, "leaf": LEAF, "bark": "bark", "seeds": [1]},
}


def plants(folder):
    sheet = folder / "plants.json"
    sheet.write_text(json.dumps({"plants": PLANTS}))
    leaves = scan(folder / "leaves")
    grow.main(sheet, leaves, folder / "plants")
    grow.main(sheet, leaves, folder / "again", ["storeys", "feather"])
    book = json.loads((folder / "plants/planting.json").read_text())
    for one in (folder / "again").iterdir():
        if one.name.split(".")[0] not in ("far", "far_n", "planting"): assert one.read_bytes() == (folder / "plants" / one.name).read_bytes(), f"{one.name} differs from run to run"
    assert book["plants"]["round"]["bark_scan"] == ["rough.bark.bin", 1.4] and cv2.imread(str(folder / "plants/rough.bark.bin")).shape == (64, 64, 3) and "bark_scan" not in book["plants"]["ball"]
    # From afar light passes leaves and not stems, and only leaves get the tone of their tree.
    seen, faced = (cv2.imread(str(folder / f"plants/{n}.bin"), cv2.IMREAD_UNCHANGED) for n in ("far", "far_n"))
    cell, across = book["far"]["cell"], book["far"]["across"]
    k = book["plants"]["storeys"]["variants"][0]["far"]
    y, x = k // across * cell, k % across * 3 * cell
    part = lambda im, a, b: im[y + int(a * cell):y + int(b * cell), x + cell // 2 - 1:x + cell // 2 + 1]
    clear = PLANTS["storeys"]["clear"] / book["plants"]["storeys"]["variants"][0]["side"]
    assert abs(part(faced, 1 - clear * 0.6, 1 - clear * 0.3)[..., 3].mean() - 128) < 12, "the stem is taken for a leaf"
    solid = seen[y:y + cell // 2, x:x + cell, 3] > 200
    assert faced[y:y + cell // 2, x:x + cell, 3][solid].mean() > 200, "the crown is taken for wood"
    for name, row in PLANTS.items():
        for k, seed in enumerate(row["seeds"]):
            plant = grow.MAKE[row["form"]](row, seed)
            tris = book["plants"][name]["variants"][k]["triangles"]
            assert tris[0] > 4 * tris[1] or row["form"] == "palm" and tris[0] > 2 * tris[1], (name, tris)
            for part in (plant.near, plant.mid):
                p = np.concatenate([m.arrays()[0] for m in part.values() if m.count])
                far = np.linalg.norm(p[:, [0, 2]], axis=1).max()
                if row["form"] == "tree": assert row["height"] * 0.85 < p[:, 1].max() < row["height"] * 1.12, (name, p[:, 1].max())
                if row["form"] in ("tree", "bush"): assert row["reach"] * 0.8 < far < row["reach"] + row["twig"] * 1.6, (name, far)
                if row["form"] == "palm": assert p[:, 1].max() > row["height"] and far < row["fronds"]["length"] * 1.25 + 0.6 + row["height"] * 0.1, (name, far)
                assert p[:, 1].min() > -0.35, (name, "grows into the ground", p[:, 1].min())
                for m in part.values():
                    if not m.count: continue
                    at, normal, uv, _, t = m.arrays()
                    assert t.max() < len(at) and np.isfinite(at).all() and np.allclose(np.linalg.norm(normal, axis=1), 1, atol=1e-6)
            # A twig that hangs in the air is what an eye finds first.
            if row["form"] == "tree":
                wood = np.concatenate([line for line, _ in plant.wood])
                feet = np.array([(q[0][2] + q[0][3]) / 2 for q in plant.quads])
                gap = np.sqrt(((feet[:, None] - wood[None]) ** 2).sum(-1)).min(1)
                assert gap.max() < 1.0, (name, "a twig hangs", gap.max())
    # With a tip the top is a point and not a plate, and below the first bough is nothing but stem.
    wide = {}
    for tip in (0.4, None):
        row = {**PLANTS["pointed"], "tiers": {k: v for k, v in PLANTS["pointed"]["tiers"].items() if k != "tip" or tip}}
        p = np.concatenate([q[0] for q in grow.MAKE["tree"](row, 5).quads])
        top = p[p[:, 1] > p[:, 1].max() - 0.8][:, [0, 2]]
        wide[tip] = np.linalg.norm(top - top.mean(0), axis=1).max()
        assert p[:, 1].min() > 8.0, ("leaves below the crown", p[:, 1].min())
    assert wide[0.4] < 0.6 * wide[None], ("the top is as broad as without a tip", wide)
    return sum(len(r["seeds"]) for r in PLANTS.values())


if __name__ == "__main__":
    folder = Path(sys.argv[1]) / "planting"
    folder.mkdir(parents=True, exist_ok=True)
    print(f"PASS {plants(folder)} plants on invented leaves")
