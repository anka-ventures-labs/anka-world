"""The scan tool against an invented library, with no network."""
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import polyhaven

CDN = "https://dl.polyhaven.org/file/"
data = {CDN + n: n.encode() * 9 for n in ("w_diff.jpg", "w_nor.jpg", "w_arm.jpg", "w_disp.png", "w_nor.png", "c.gltf", "c.bin", "c_t.jpg", "s.hdr", "c_alpha.png", "f.gltf", "f_a.jpg")}


def file(name):
    return {"url": CDN + name, "md5": hashlib.md5(data[CDN + name]).hexdigest()}


def answer(url):
    if url in data: return data[url]
    path = url.removeprefix(polyhaven.API)
    return json.dumps({
        "info/wall": {"type": 1, "name": "Wall", "authors": {"B": "All", "A": "All"}, "dimensions": [2100.4, 1999.96]},
        "info/chair": {"type": 2, "name": "Chair", "authors": {"C": "All"}, "dimensions": [500, 500, 900]},
        "info/fern": {"type": 2, "name": "Fern", "authors": {"C": "All"}},
        "files/fern": {"gltf": {"2k": {"gltf": file("f.gltf")}}, "Alpha": {"2k": {"jpg": file("f_a.jpg"), "png": file("f_a.jpg")}}},
        "info/sky": {"type": 0, "name": "Sky", "authors": {"D": "All"}},
        "files/wall": {"Diffuse": {"2k": {"jpg": file("w_diff.jpg")}}, "nor_gl": {"2k": {"jpg": file("w_nor.jpg"), "png": file("w_nor.png")}}, "Displacement": {"2k": {"png": file("w_disp.png")}}, "arm": {"2k": {"jpg": file("w_arm.jpg")}}},
        "files/chair": {"gltf": {"2k": {"gltf": {**file("c.gltf"), "include": {"textures/c_t.jpg": file("c_t.jpg"), "c.bin": file("c.bin")}}}}, "seat_alpha": {"2k": {"png": file("c_alpha.png")}}},
        "files/sky": {"hdri": {"2k": {"hdr": file("s.hdr")}}},
        "info/bad": {"type": 2, "name": "Bad", "authors": {}},
        "files/bad": {"gltf": {"2k": {"gltf": {**file("c.gltf"), "include": {"../../escape": file("c.bin")}}}}},
    }[path]).encode()


def refuses(call, why):
    try:
        with redirect_stdout(io.StringIO()): call()
    except SystemExit as error:
        assert why in str(error), error
    else:
        raise AssertionError("allowed: " + why)


refuses(lambda: polyhaven.fetch("https://example.invalid/x"), "Refused")
polyhaven.fetch = answer
with tempfile.TemporaryDirectory() as work:
    folder = Path(work) / "scans"
    folder.mkdir()
    said = io.StringIO()
    with redirect_stdout(said): polyhaven.get(folder, ["wall", "chair", "sky"], "2k")
    assert "| Wall | A, B | https://polyhaven.com/a/wall |" in said.getvalue()
    lock = json.loads((folder / "polyhaven.json").read_text())
    assert lock["wall"]["metres"] == [2.1004, 2.0] and lock["wall"]["license"] == "CC0-1.0"
    assert set(lock["wall"]["files"]) == {"wall_diff.jpg", "wall_nor_gl.jpg", "wall_arm.jpg"}
    assert (folder / "chair/textures/c_t.jpg").is_file() and (folder / "chair/textures/chair_seat_alpha_2k.png").is_file() and (folder / "sky/sky.hdr").is_file()

    told = (folder / "wall/wall_nor_gl.jpg.import").read_text()
    assert "mipmaps/generate=true" in told and "normal_map=1" in told and "normal_map=0" in (folder / "wall/wall_diff.jpg.import").read_text()

    (folder / "wall/wall_arm.jpg").unlink()
    (folder / "chair/c.bin").write_bytes(b"spoilt")
    said = io.StringIO()
    with redirect_stdout(said): polyhaven.restore(folder)
    assert "2 files" in said.getvalue()
    assert (folder / "chair/c.bin").read_bytes() == data[CDN + "c.bin"]

    # Leaves come with the picture that cuts them out, of which the model says nothing.
    leaves = Path(work) / "leaves"
    leaves.mkdir()
    with redirect_stdout(io.StringIO()): polyhaven.get(leaves, ["fern"], "2k")
    assert (leaves / "fern/textures/fern_alpha_2k.jpg").read_bytes() == data[CDN + "f_a.jpg"] and "textures/fern_alpha_2k.jpg" in json.loads((leaves / "polyhaven.json").read_text())["fern"]["files"]

    refuses(lambda: polyhaven.get(folder, ["wall"], "8k"), "no 8k")
    refuses(lambda: polyhaven.get(folder, ["../wall"], "2k"), "not an id")
    refuses(lambda: polyhaven.get(folder, ["bad"], "2k"), "Refused the file name")
    assert not (Path(work).parent / "escape").exists()
    deep = Path(work) / "heights"
    deep.mkdir()
    with redirect_stdout(io.StringIO()): polyhaven.get(deep, ["wall"], "2k", True)
    assert {p.name for p in (deep / "wall").glob("*.png")} == {"wall_disp.png", "wall_nor_gl.png"}
    refuses(lambda: polyhaven.get(deep, ["chair"], "2k", True), "no heights")
    data[CDN + "w_arm.jpg"] = b"changed since"
    (folder / "wall/wall_arm.jpg").unlink()
    refuses(lambda: polyhaven.restore(folder), "no longer what was pinned")
    print("PASS scans: size, credits, pinned bytes and what is refused")
