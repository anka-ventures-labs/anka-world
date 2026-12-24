"""Brings the active ragdoll this module stands on, at a pinned commit, and changes what must be changed:

    git clone https://github.com/DanilKhmyrov/godot-active-ragdoll SOURCE
    python3 tools/reacting/bring.py SOURCE

MIT, by Danil Khmyrov. Nothing is written by hand in addons/anka_world/reacting/ragdoll: a newer version is a new PIN, and every change that no
longer fits stops here instead of being lost."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

PIN = "09c62fd"
OUT = Path(__file__).resolve().parents[2] / "addons/anka_world/reacting/ragdoll"
FILES = {"ActiveRagdoll": "active_ragdoll", "BoneLengthGuard": "bone_length_guard", "LeanModifier": "lean_modifier",
         "TargetPoseModifier": "target_pose_modifier", "RagdollBuilder": "ragdoll_builder", "RagdollProfile": "ragdoll_profile"}

# (file, what is there, what comes in its place, why)
CHANGES = [
    ("ragdoll_builder", '''		pb.set_meta(&"ragdoll_radius", radius)
''', '''		pb.set_meta(&"ragdoll_radius", radius)
		pb.set_meta(&"ragdoll_along", (rest.basis.orthonormalized().inverse() * dir).normalized())
''', "Limbs need not lie along their bone's Y: people whose bones rest unturned are welcome too"),
    ("active_ragdoll", '''## Capsule of a body as a world segment and radius.
''', '''## Which way a limb goes in its bone's own axes.
func _along(n: String) -> Vector3:
	return (bones[n] as PhysicalBone3D).get_meta(&"ragdoll_along", Vector3.UP)


## Capsule of a body as a world segment and radius.
''', "the same"),
    ("active_ragdoll", "			var r := chain.basis.y.normalized()\n", "			var r := (chain.basis * _along(n)).normalized()\n", "the same"),
    ("active_ragdoll", "			var twist := Quaternion(0.0, q.y, 0.0, q.w).normalized()\n",
     "			var turned := _along(n) * Vector3(q.x, q.y, q.z).dot(_along(n))\n			var twist := Quaternion(turned.x, turned.y, turned.z, q.w).normalized()\n", "the same"),
    ("active_ragdoll", "	return Basis(Quaternion(base.y.normalized(), d.normalized())) * base\n",
     "	return Basis(Quaternion((base * _along(n)).normalized(), d.normalized())) * base\n", "the same"),
    ("active_ragdoll", "		var r := rel.y.normalized()\n", "		var r := (rel * _along(n)).normalized()\n", "the same"),
    ("active_ragdoll", "		var twist := wrapf(2.0 * atan2(q.y, q.w), -PI, PI)\n",
     "		var twist := wrapf(2.0 * atan2(Vector3(q.x, q.y, q.z).dot(_along(n)), q.w), -PI, PI)\n", "the same"),
    ("active_ragdoll", "		var axis := cur.y.normalized()\n", "		var axis := (cur * _along(n)).normalized()\n", "the same"),
    ("active_ragdoll", '''## Add a CrawlModifier (procedural prone crawl) right before the TargetPoseModifier, so puppet mode follows it.
func add_crawl_modifier() -> CrawlModifier:
	var c := skeleton.get_node_or_null("Crawl") as CrawlModifier
	if c:
		return c
	c = CrawlModifier.new()
	c.name = "Crawl"
	skeleton.add_child(c)
	if _target_mod:
		skeleton.move_child(c, _target_mod.get_index())
	return c


''', "", "The crawl is made up, not recorded, and is left out"),
    ("active_ragdoll", '''@export var stumble_brake := 1.6
''', '''@export var stumble_brake := 1.6
## Puppet, stumbling: seconds before the feet do anything about it. A step starts 0.25 s after a push on average, 0.16 s at the earliest.
@export var stumble_reflex := 0.0
''', "Nobody steps at once"),
    ("active_ragdoll", "	_step_v = (_body_v + _drift * 4.0).limit_length(stumble_step_speed)\n",
     "	_step_v = (_body_v + _drift * 4.0).limit_length(stumble_step_speed) if _stumble_t >= stumble_reflex else Vector3.ZERO\n", "the same"),
    ("active_ragdoll", '	return stumbling() and _side_lead != ""\n', '	return stumbling() and _side_lead != "" and _stumble_t >= stumble_reflex\n', "the same"),
    ("active_ragdoll", "	var phase := int(_stumble_t / SIDE_STEP_TIME)\n", "	var phase := int((_stumble_t - stumble_reflex) / SIDE_STEP_TIME)\n", "the same"),
    ("active_ragdoll", "	var t := fmod(_stumble_t, SIDE_STEP_TIME) / SIDE_STEP_TIME\n",
     "	var t := fmod(_stumble_t - stumble_reflex, SIDE_STEP_TIME) / SIDE_STEP_TIME\n", "the same"),
    ("active_ragdoll", '	create_tween().tween_property(self, "strength", 1.0, blend)\n', '	stop_rising()\n	_getup_until = _t + duration\n	strength = 0.3\n	_gaining = create_tween()\n	_gaining.tween_property(self, "strength", 1.0, blend)\n',
     "A rise that is broken off must leave nothing behind"),
    ("active_ragdoll", "## Lead a body to the place a world rotation", """## The rise is over, or broken off: balance counts again and the muscles have their whole strength.
func stop_rising() -> void:
	if _gaining: _gaining.kill()
	_gaining = null
	_getup_until = -1.0
	strength = 1.0


## Lead a body to the place a world rotation""", "the same"),
    ("active_ragdoll", "var _pose_dt := 0.0\n", "var _pose_dt := 0.0\nvar _gaining: Tween\n", "the same"),
]


def main():
    source = Path(sys.argv[1])
    head = subprocess.check_output(["git", "-C", source, "rev-parse", "--short=7", "HEAD"], text=True).strip()
    if head != PIN:
        raise SystemExit(f"The source is at {head}, the changes are made for {PIN}")
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    shutil.copy(source / "LICENSE", OUT)
    for name, file in FILES.items():
        text = (source / f"addons/active_ragdoll/{file}.gd").read_text()
        for where, old, new, _ in CHANGES:
            if where != file:
                continue
            if text.count(old) != 1:
                raise SystemExit(f"{file}: found {text.count(old)} times: {old[:80]!r}")
            text = text.replace(old, new)
        # No global names: they need the editor's list of classes, and would clash with the original in a place that has it.
        text = re.sub(rf"^class_name {name}\n", "", text, flags=re.M)
        code = re.sub(r"#.*", "", text)
        used = [other for other in FILES if other != name and re.search(rf"\b{other}\b", code)]
        lines = "".join(f'const {other} := preload("{FILES[other]}.gd")\n' for other in used)
        if re.search(rf"\b{name}\b", code):
            text = re.sub(rf"\b{name}\.new\(\)", "new()", text)
            lines += f'const {name} := preload("{file}.gd")\n' if re.search(rf"\b{name}\b", re.sub(r"#.*", "", text)) else ""
        text = re.sub(r"^(extends .*\n)", lambda m: m.group(1) + f"# From godot-active-ragdoll {PIN}, MIT, see LICENSE. Changed by tools/reacting/bring.py, do not edit here.\n" + lines, text, count=1, flags=re.M)
        (OUT / f"{file}.gd").write_text(text)
    print(f"{len(FILES)} files, {len(CHANGES)} changes")


main()
