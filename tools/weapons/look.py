"""Look at a free gun model before writing its recipe: fetch it, list its parts, unpack and enlarge its pictures.

    python3 tools/weapons/look.py fetch  WORK pistol ak      download into WORK, checked against models.json where a hash is known
    python3 tools/weapons/look.py parts  WORK/pistol.glb     nodes, materials, triangles and bounds
    python3 tools/weapons/look.py loose  RECIPE WORK/pistol.glb  the separate bodies in each mesh, in the recipe's metres, for `loose`
    python3 tools/weapons/look.py sheets WORK/pistol.glb     WORK/pistol_sheets/: every texture, and a relief picture of each
                                                             normal map, where pressed-in lettering shows up
    python3 tools/weapons/look.py marks  WORK/pistol.glb     one picture of every noted mark, to check the boxes

Needs numpy, scipy and Pillow. Models are named by "id" in models.json."""
import hashlib, io, json, sys, urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))
import dress

MODELS = json.loads((Path(__file__).parent / "models.json").read_text())


def entry(name):
    return next(m for m in MODELS["models"] if m.get("id") == name)


def fetch(work, *names):
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    for name in names:
        model, path = entry(name), work / f"{name}.glb"
        if not path.exists():
            request = urllib.request.Request(MODELS["mirror"] + model["path"], headers={"User-Agent": "asset-survey/1.0"})
            path.write_bytes(urllib.request.urlopen(request, timeout=300).read())
        found = hashlib.sha256(path.read_bytes()).hexdigest()
        if model.get("sha256", found) != found:
            path.unlink()
            raise SystemExit(f"{name}: the file is not the one that was looked at: {found}")
        print(name, path.stat().st_size, found)


def parts(path):
    doc, blob = dress.read(Path(path).read_bytes())

    def walk(index, above):
        node = doc["nodes"][index]
        here = above @ dress.matrix(node)
        for piece in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            at = dress.accessor(doc, blob, piece["attributes"]["POSITION"]) @ here[:3, :3].T + here[:3, 3]
            print(f"{node.get('name', '')[:38]:38} {doc['materials'][piece['material']]['name'][:22]:22}"
                  f" {doc['accessors'][piece['indices']]['count'] // 3:6} {'' if 'TANGENT' in piece['attributes'] else 'no tangents '}"
                  f"{at.min(0).round(3)} {at.max(0).round(3)}")
        for child in node.get("children", ()):
            walk(child, here)
    for root in doc["scenes"][0]["nodes"]:
        walk(root, np.eye(4))


def loose(plan, path):
    """A recipe of `turn`, `scale` and `origin` is enough. Its boxes must hold a body wholly, so add half a millimetre."""
    doc, blob = dress.read(Path(path).read_bytes())
    for piece in dress.parts(doc, blob, json.loads(Path(plan).read_text())):
        bodies = sorted(dress.loose(piece), key=lambda b: -len(b["face"]))
        print(f"{piece['name']}: {len(bodies)}")
        for body in bodies:
            print(f"  {len(body['face']):6} {body['spot'].min(0).round(4)} {body['spot'].max(0).round(4)}")


def pictures(path):
    """(material, slot) -> picture, for both ways glTF writes a material."""
    doc, blob = dress.read(Path(path).read_bytes())
    found = {}
    for material in doc["materials"]:
        plain = material.get("pbrMetallicRoughness", {})
        old = material.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {})
        slots = {"colour": plain.get("baseColorTexture"), "rough_metal": plain.get("metallicRoughnessTexture"),
                 "normal": material.get("normalTexture"), "shade": material.get("occlusionTexture"), "glow": material.get("emissiveTexture"),
                 "diffuse": old.get("diffuseTexture"), "specular_gloss": old.get("specularGlossinessTexture")}
        for slot, texture in slots.items():
            if texture:
                view = doc["bufferViews"][doc["images"][doc["textures"][texture["index"]]["source"]]["bufferView"]]
                start = view.get("byteOffset", 0)
                found[material["name"], slot] = Image.open(io.BytesIO(blob[start:start + view["byteLength"]]))
    return found


def relief(picture):
    a = np.asarray(picture.convert("RGB"), float)
    return Image.fromarray(np.clip(sum(np.abs(a[..., k] - ndimage.uniform_filter(a[..., k], 15)) for k in (0, 1)) * 6, 0, 255).astype("u1"))


def bright(picture):
    a = np.asarray(picture.convert("RGB"), float) / 255
    return Image.fromarray((np.clip(a / max(np.percentile(a, 99), 0.05), 0, 1) ** 0.6 * 255).astype("u1"))


def sheets(path):
    out = Path(path).with_suffix("").with_name(Path(path).stem + "_sheets")
    out.mkdir(exist_ok=True)
    for (material, slot), picture in pictures(path).items():
        name = f"{material.replace('/', '_')}_{slot}"
        picture.save(out / f"{name}.png")
        if slot in ("colour", "diffuse", "normal"):
            seen = (relief if slot == "normal" else bright)(picture).convert("RGB")
            pen = ImageDraw.Draw(seen)
            for k in range(0, max(seen.size), 128):  # ticks in the picture's own pixels, as a recipe's `blank` wants them
                pen.text((k + 2, 0), str(k), fill="red")
                pen.text((0, k), str(k), fill="red")
            seen.save(out / f"{name}_look.png")
        print(name, picture.size, picture.mode)


def marks(path):
    model, have, tiles = entry(Path(path).stem), pictures(path), []
    if not model.get("marks"):
        raise SystemExit(f"No marks are noted for {Path(path).stem}. Its recipe has them, as `blank`.")
    for material, boxes in model["marks"].items():
        colour = have.get((material, "colour")) or have.get((material, "diffuse"))
        for box in boxes:
            wide = [max(0, box[0] - 12), max(0, box[1] - 12), box[2] + 12, box[3] + 12]
            for picture in (bright(colour), relief(have[material, "normal"]).convert("RGB")):
                tile = picture.crop(wide)
                ImageDraw.Draw(tile).rectangle([box[0] - wide[0], box[1] - wide[1], box[2] - wide[0], box[3] - wide[1]], outline="red")
                tile.thumbnail((240, 240))
                tile = tile.resize([int(v * 240 / max(tile.size)) for v in tile.size])
                ImageDraw.Draw(tile).text((2, 2), f"{material[:12]} {box}", fill="cyan")
                tiles.append(tile)
    sheet = Image.new("RGB", (8 * 244, (len(tiles) + 7) // 8 * 244))
    for k, tile in enumerate(tiles):
        sheet.paste(tile, (k % 8 * 244, k // 8 * 244))
    out = Path(path).with_name(Path(path).stem + "_marks.png")
    sheet.save(out)
    print(out, len(tiles) // 2, "marks")


if __name__ == "__main__":
    {"fetch": fetch, "parts": parts, "loose": loose, "sheets": sheets, "marks": marks}[sys.argv[1]](*sys.argv[2:])
