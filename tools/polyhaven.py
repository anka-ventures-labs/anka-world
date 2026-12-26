"""Real scanned surfaces, things and skies from Poly Haven (CC0), pinned and credited.

    python3 polyhaven.py find WORDS... [--kind textures|models|hdris]
    python3 polyhaven.py get FOLDER ID... [--size 2k] [--heights]
    python3 polyhaven.py restore FOLDER

`get` saves FOLDER/ID/ and writes FOLDER/polyhaven.json: every file's address and SHA-256, the makers,
the page, and `metres`, the true size of what was scanned. `restore` brings back the same bytes on
another machine, so the pictures may stay out of Git. `--heights` takes the lossless height and normal
pictures of a surface instead, for tools/measuring/relief.py. Give FOLDER a place inside the game, such as
game/assets/scans, then let Godot import it once: `godot --headless --path game --import`.
`addons/anka_world/environment/scanned.gd` makes a material of a surface at its true size.
Where the packed picture of a surface has no roughness in it, the one published beside it is put in
(needs Pillow), and both are pinned.
Content comes from https://polyhaven.com through its public API, whose terms ask for a name in each call.
"""
import argparse
import hashlib
import io
import json
import sys
import urllib.request
from pathlib import Path, PurePosixPath

API = "https://api.polyhaven.com/"
AGENT = "Atum World scan tool"
KINDS = ["hdris", "textures", "models"]
# What a surface needs, and the name each picture gets here.
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "arm": "arm"}
HEIGHTS = {"Displacement": "disp", "nor_gl": "nor_gl"}


def fetch(url):
    if not url.startswith(("https://api.polyhaven.com/", "https://dl.polyhaven.org/")):
        raise SystemExit(f"Refused {url}")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as answer:
        return answer.read()


def ask(path):
    return json.loads(fetch(API + path))


def wanted(kind, files, name, size, heights=False):
    """{file name: {url, md5}} of what is worth having of one asset."""
    def at(row):
        if size not in row:
            raise SystemExit(f"{name} has no {size}. It has {', '.join(row)}")
        return row[size]
    if heights and (kind != "textures" or not HEIGHTS.keys() <= files.keys()):
        raise SystemExit(f"{name} has no heights to measure")
    if heights:
        return {f"{name}_{short}.png": at(files[key])["png"] for key, short in HEIGHTS.items()}
    if kind == "textures":
        return {f"{name}_{short}.jpg": at(files[key])["jpg"] for key, short in MAPS.items() if key in files}
    if kind == "hdris":
        return {f"{name}.hdr": at(files["hdri"])["hdr"]}
    main = at(files["gltf"])["gltf"]
    # The glTF of a plant does not name the picture that says where its leaves are. planting/scan.py reads the exact one, planting/scanned.py the small one.
    holes = {f"textures/{name}_{key}_{size}.png": files[key][size]["png"] for key in files if "alpha" in key.lower() and "png" in files[key].get(size, {})}
    if "Alpha" in files: holes[f"textures/{name}_alpha_{size}.jpg"] = at(files["Alpha"])["jpg"]
    return {f"{name}.gltf": main, **main.get("include", {}), **holes}


def mirror(data):
    """Whether a packed picture of occlusion, roughness and metal has no roughness in it. gravel_road is published so, and lies there like glass."""
    from PIL import Image
    return Image.open(io.BytesIO(data)).convert("RGB").getchannel("G").getextrema()[1] < 26


def roughened(data, rough):
    """The packed picture with the roughness that is published beside it."""
    from PIL import Image
    red, _, blue = Image.open(io.BytesIO(data)).convert("RGB").split()
    out = io.BytesIO()
    Image.merge("RGB", (red, Image.open(io.BytesIO(rough)).convert("L").resize(red.size), blue)).save(out, "JPEG", quality=92, subsampling=0)
    return out.getvalue()


# Without smaller copies a surface glitters from ten metres on, and a large picture fills the graphics card. Godot makes them, and packs it, only when it is told to.
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/high_quality={}
compress/normal_map={}
mipmaps/generate=true
"""


def told(picture, fine=False, relief=False):
    """Writes how Godot is to keep a picture beside it, unless that is said already. `fine` for one seen as it is, `relief` for normals."""
    beside = picture.with_name(picture.name + ".import")
    if not beside.exists(): beside.write_text(IMPORT.format(str(fine).lower(), int(relief)))


def save(folder, name, data):
    parts = PurePosixPath(name).parts
    if PurePosixPath(name).is_absolute() or ".." in parts or "\\" in name:
        raise SystemExit(f"Refused the file name {name}")
    path = folder.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    if path.suffix in (".jpg", ".png"): told(path, relief="nor_gl" in path.name)


def get(folder, ids, size, heights=False):
    lock = folder / "polyhaven.json"
    held = json.loads(lock.read_text()) if lock.exists() else {}
    for name in ids:
        if not name.replace("_", "").replace("-", "").isalnum():
            raise SystemExit(f"{name} is not an id")
        info = ask("info/" + name)
        kind = KINDS[info["type"]]
        row = {"title": info["name"], "by": sorted(info["authors"]), "license": "CC0-1.0", "page": "https://polyhaven.com/a/" + name,
               "kind": kind, "size": size, "files": {}}
        if info.get("dimensions"):
            row["metres"] = [round(v / 1000, 4) for v in info["dimensions"]]
        files = ask("files/" + name)

        def bring(file, source):
            data = fetch(source["url"])
            if hashlib.md5(data).hexdigest() != source["md5"]:
                raise SystemExit(f"{file} arrived damaged")
            return data, {"url": source["url"], "sha256": hashlib.sha256(data).hexdigest()}
        for file, source in wanted(kind, files, name, size, heights).items():
            data, held_as = bring(file, source)
            if file == f"{name}_arm.jpg" and "Rough" in files and mirror(data):
                rough, held_as["rough"] = bring(f"{name}_rough.jpg", files["Rough"][size]["jpg"])
                data = roughened(data, rough)
                held_as["made"] = hashlib.sha256(data).hexdigest()
            save(folder / name, file, data)
            row["files"][file] = held_as
        held[name] = row
        # After each one, so that a break in the line loses nothing.
        lock.write_text(json.dumps(dict(sorted(held.items())), indent=1, ensure_ascii=False) + "\n")
        print(f"| {row['title']} | {', '.join(row['by'])} | {row['page']} | | CC0 1.0 | stand-in | see polyhaven.json |")


def restore(folder):
    brought = 0
    for name, row in json.loads((folder / "polyhaven.json").read_text()).items():
        for file, source in row["files"].items():
            path = folder / name / file
            if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == source.get("made", source["sha256"]):
                continue

            def pinned(one):
                data = fetch(one["url"])
                if hashlib.sha256(data).hexdigest() != one["sha256"]:
                    raise SystemExit(f"{name}/{file} is no longer what was pinned")
                return data
            data = pinned(source)
            if "rough" in source: data = roughened(data, pinned(source["rough"]))
            save(folder / name, file, data)
            brought += 1
    print(f"{brought} files brought back")


def find(words, kind):
    rows = []
    for name, info in ask("assets?type=" + kind).items():
        text = " ".join([name, info["name"], *info.get("tags", []), *info.get("categories", [])]).lower()
        if all(word.lower() in text for word in words):
            rows.append((name, info))
    for name, info in sorted(rows, key=lambda r: -r[1].get("download_count", 0))[:40]:
        size = " x ".join(f"{v / 1000:.2f}" for v in info.get("dimensions", [])) or "-"
        print(f"{name:36} {size:>20} m   {', '.join(info.get('tags', [])[:7])}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parts = parser.add_subparsers(dest="do", required=True)
    one = parts.add_parser("find")
    one.add_argument("words", nargs="+")
    one.add_argument("--kind", choices=KINDS, default="textures")
    one = parts.add_parser("get")
    one.add_argument("folder", type=Path)
    one.add_argument("ids", nargs="+")
    one.add_argument("--size", default="2k")
    one.add_argument("--heights", action="store_true")
    one = parts.add_parser("restore")
    one.add_argument("folder", type=Path)
    a = parser.parse_args()
    if a.do == "find": find(a.words, a.kind)
    elif a.do == "get": get(a.folder, a.ids, a.size, a.heights)
    else: restore(a.folder)
