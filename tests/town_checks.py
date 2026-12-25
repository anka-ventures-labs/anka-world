"""tools/play/checks on invented towns with a pond, on slopes, one of them 100 m up: open, and covered on purpose in three ways. Then things that stand where nothing can.

    python3 tests/town_checks.py WORK        # with the towns and finishes of tests/streets.py and tests/finish.py in WORK
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
WORK = Path(sys.argv[1]).resolve()
# A place of one sheet of land. sheet.json says how it is told where water is.
MAIN = '''extends Node3D
const Paving := preload("res://addons/anka_world/paving/paving.gd")
func _ready() -> void:
	var how: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/sheet.json"))
	if how.map == "none": return
	var look := ShaderMaterial.new()
	look.shader = load("res://plain.gdshader" if how.map == "plain" else "res://country.gdshader")
	var town: Array = JSON.parse_string(FileAccess.get_file_as_string("res://data/finish/finish.json")).maps.town
	if how.map == "lies": look.set_shader_parameter("anka_lies_map", Paving.lies("res://data/finish"))
	if how.map == "land": look.set_shader_parameter("anka_lies_map", Paving.map("res://data/finish/land.bin"))
	look.set_shader_parameter("anka_lies_frame", Vector4(town[0], town[1], town[2], town[3]))
	var node := MeshInstance3D.new()
	node.mesh = PlaneMesh.new()
	node.mesh.size = Vector2(4000, 4000)
	node.name = "country"
	node.material_override = look
	node.position.y = how.y
	add_child(node)
'''
COUNTRY = '''shader_type spatial;
#include "res://addons/anka_world/paving/lies.gdshaderinc"
varying vec3 at;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() { if (anka_lies(at.xz) == ANKA_WATER) discard; }
'''


def check(place, bad=None, says=None):
    done = subprocess.run([sys.executable, str(HERE / "tools/play/check.py"), str(place / "tests/checks.json")], capture_output=True, text=True, env={"GODOT": "godot", **os.environ})
    text = done.stdout + done.stderr
    assert (done.returncode != 0) == (bad is not None) and (bad is None or f"Failed: {bad}" in text) and (says or "") in text, text
    return text


with tempfile.TemporaryDirectory() as folder:
    for town in ("town_left", "town_high"):
        place = Path(folder) / town
        game = place / "game"
        (game / "addons").mkdir(parents=True)
        (place / "tests").mkdir()
        (game / "addons/anka_world").symlink_to(HERE / "addons/anka_world")
        shutil.copytree(WORK / town, game / "data/town")
        shutil.copytree(WORK / f"finish_{town}", game / "data/finish")
        for name, text in {"project.godot": '[application]\nconfig/name="t"\n', "main.gd": MAIN, "country.gdshader": COUNTRY, "plain.gdshader": "shader_type spatial;\n",
                           "main.tscn": '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://main.gd" id="1"]\n[node name="main" type="Node3D"]\nscript = ExtResource("1")\n'}.items():
            (game / name).write_text(text)

        def ask(name, *args): (place / "tests/checks.json").write_text(json.dumps({"project": "../game", "tests": [{"name": name, "args": args, "passed": f"^{name.upper()} OK"}]}))
        def sheet(how, y): (game / "data/sheet.json").write_text(json.dumps({"map": how, "y": y}))
        # Both towns lie on slopes, one of them 100 m up. The sheet lies above all of it here.
        high = 200.0
        ask("water")
        sheet("lies", high)
        check(place)
        # The map that streets are paved by, which was lent to a place once, and none at all.
        for how in ("land", "nothing"):
            sheet(how, high)
            said = check(place, bad="water", says="lie under country")
        # Where most of the pond lies, as the check says it.
        pond = [float(v) for v in re.search(r"lie under country around (\S+), (\S+)", said).groups()]
        if town == "town_left":
            # A sheet that asks nobody covers everything, if somebody says that it is one, and nothing if it lies below.
            sheet("plain", high)
            check(place, bad="water", says="No sheet of land")
            ask("water", "--sheet", "plain.gdshader")
            check(place, bad="water", says="lie under country")
            sheet("plain", -90.0)
            check(place)

        # What stands there.
        ask("stands")
        sheet("none", 0)
        check(place)
        # The rest does not hang on the town.
        if town == "town_high": break
        things = json.loads((game / "data/finish/things.json").read_text())
        lamp = things["lamp"][0]
        own = {"about": "a place's own", "set": {"urn": [[*lamp[:3], 0, 1]], "pier": [[pond[0], 0, pond[1], 0, 1]]}}
        (game / "data/own.json").write_text(json.dumps(own))
        ask("stands", "--set", "res://data/own.json")
        check(place, bad="stands", says="pier: of 1 0 stand off the map, 0 in a house, 1 in water")
        ask("stands", "--set", "res://data/own.json", "--leave", "pier")
        assert "stands" in check(place)
        # Half a metre up, unless that is said.
        own["set"] = {"urn": [[lamp[0], lamp[1] - 0.5, lamp[2], 0, 1]]}
        (game / "data/own.json").write_text(json.dumps(own))
        ask("stands", "--set", "res://data/own.json")
        check(place, bad="stands", says="1 too high or low")
        ask("stands", "--set", "res://data/own.json", "--sunk", "urn:0.5")
        check(place)
        # In a tub it may, and nobody rounds the two spots alike. Beside it, it may not.
        x, z = round(lamp[0], 1) + 0.05, round(lamp[2], 1) + 0.05
        for off, bad in ((-0.0004, None), (0.0004, None), (0.4, "stands")):
            own["set"] = {"tub": [[x, lamp[1], z, 0, 1]], "bush": [[x + off, lamp[1] + 0.2, z + off, 0, 1]]}
            (game / "data/own.json").write_text(json.dumps(own))
            ask("stands", "--set", "res://data/own.json")
            check(place, bad=bad, says="bush: of 1" if bad else None)
        ask("stands", "--set", "res://data/nowhere.json")
        check(place, bad="stands", says="No list of things")
        # A place's own test of that name comes first.
        (place / "tests/stands.gd").write_text('extends SceneTree\nfunc _initialize():\n\tprint("STANDS OK, my own")\n\tquit(0)\n')
        check(place)
print("PASS water that lies open and water that does not, and what stands where nothing can")
