extends RefCounted
# The current default character beside the new one, with its shipped maps and our own shader.
const Person := preload("res://addons/anka_world/people/person.gd")
func add(shot, stage: Node, who: Node3D, shots: Dictionary) -> void:
	if not shots.has("beside"): return
	var b: Dictionary = shots.beside; var dir: String = b.dir
	var root: Node3D = shot.glb(b.glb); stage.add_child(root); root.position = Vector3(b.at[0], b.at[1], b.at[2]); who.position = Vector3(-b.at[0], 0, 0)
	var rig: Skeleton3D = root.find_children("*", "Skeleton3D", true, false)[0]
	var nodes := {}; var parts := {}
	for n: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if not n.skin: continue
		for i in n.mesh.get_surface_count():
			var one := ArrayMesh.new(); one.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, n.mesh.surface_get_arrays(i)); one.surface_set_material(0, n.mesh.surface_get_material(i))
			var c := MeshInstance3D.new(); c.mesh = one; c.skin = n.skin; n.get_parent().add_child(c); c.transform = n.transform; c.skeleton = c.get_path_to(rig)
			var part := n.mesh.surface_get_material(i).resource_name.get_slice("_", 1); nodes[part] = c; parts[part] = {mesh = one, solid = part != "opacity"}
		n.visible = false
	var any: MeshInstance3D = nodes.values()[0]; var names := Person.bone_names(any.skin, rig)
	var eyes := names.filter(func(x): return String(x).ends_with("Eye")); var up: Vector3 = Vector3.UP
	var box := AABB(); for n in nodes.values(): box = box.merge(n.mesh.get_aabb())
	print(parts.keys(), " box ", box, " eyes ", eyes.slice(0, 4), " ", names.slice(0, 12))
	var toward := (any.global_transform.basis.inverse()); var metre := toward.get_scale().x
	var baked := Person.bake(parts, names, {up = (toward * Vector3.UP).normalized(), ahead = (toward * Vector3.BACK).normalized(), metre = metre}, eyes, [])
	for part in nodes:
		var maps := {}
		for k in ["color", "normal", "surface", "flow"]:
			var t = shot.tex("%s/%s_%s_%s.webp" % [dir, b.name, part, k]); if t: maps["albedo" if k == "color" else k] = t
		var m := Person.material(part == "opacity", maps, baked.iris if part == "head" else Vector4.ZERO); m.set_shader_parameter("tuck", 0.0)
		nodes[part].mesh = Person.shaded(nodes[part].mesh, baked.parts[part]); nodes[part].material_override = m
	# arms down from the T pose
	for s in [["L", -1.0], ["R", 1.0]]:
		for i in rig.get_bone_count():
			if rig.get_bone_name(i).replace("_", " ") == "Bip01 %s UpperArm" % s[0]:
				var g := rig.global_transform * rig.get_bone_global_pose(i); var parent := rig.global_transform * rig.get_bone_global_pose(rig.get_bone_parent(i))
				var turned := Basis(Vector3.BACK, 1.22 * s[1]) * g.basis
				rig.set_bone_pose_rotation(i, (parent.basis.inverse() * turned).get_rotation_quaternion())
