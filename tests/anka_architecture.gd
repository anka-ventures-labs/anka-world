extends SceneTree
# The Anka World architecture module without a GPU: nothing reaches outside
# the addon, its shaders parse, and frames, entrance lights and the light
# of lit rooms are built
# from the records of two invented buildings of different recipes and of
# one of them moved and turned (architecture_fixture.json, written and
# checked by architecture.mjs). Needs any project with
# res://addons/anka_world. No Malibu data or scripts.
#   godot --headless --path <project> --script anka_architecture.gd
const DIR := "res://addons/anka_world/architecture/"
const Kit := preload("res://addons/anka_world/architecture/kit.gd")
const Frames := preload("res://addons/anka_world/architecture/frames.gd")
const EntryLights := preload("res://addons/anka_world/architecture/entry_lights.gd")
const WindowLight := preload("res://addons/anka_world/architecture/window_light.gd")
var failed := false


func check(condition: bool, message: String) -> void:
	if not condition:
		failed = true
		push_error(message)


# Every face of a kit in a frame's own metres: its box and its normal.
func faces(kit: Kit, frame: Transform3D) -> Array:
	var inverse := frame.affine_inverse()
	var out := []
	for q in range(0, kit.points.size(), 4):
		var box := AABB(inverse * kit.points[q], Vector3.ZERO)
		for k in range(1, 4):
			box = box.expand(inverse * kit.points[q + k])
		out.append({"box": box, "normal": inverse.basis * kit.normals[q]})
	return out


# How far out the foremost outward face over a point of the wall stands,
# or -INF where the wall is left open.
func cover(found: Array, u: float, v: float) -> float:
	var out := -INF
	for face in found:
		var box: AABB = face.box
		if face.normal.z > 0.9 and u >= box.position.x and u <= box.end.x and v >= box.position.y and v <= box.end.y:
			out = maxf(out, box.end.z)
	return out


func span(found: Array) -> AABB:
	var box: AABB = found[0].box
	for face in found:
		box = box.merge(face.box)
	return box


# Triangles that look the way their normals point, by the clockwise rule.
func winds(kit: Kit) -> bool:
	for i in range(0, kit.indices.size(), 3):
		var a := kit.points[kit.indices[i]]
		var front := (kit.points[kit.indices[i + 2]] - a).cross(kit.points[kit.indices[i + 1]] - a)
		if front.dot(kit.normals[kit.indices[i]]) <= 0.0:
			return false
	return true


func glass(run: Dictionary) -> Array:
	return run.elements.filter(func(e): return e.kind == "glass")


# The light of lit rooms, from the same records.
func window_light(fixture: Dictionary, motion: Transform3D) -> void:
	# Window light. The fixture's panes carry no room, as an older bake's
	# do not, and so give the street nothing.
	var w := WindowLight.profile({})
	for name in ["villa", "moved", "house"]:
		var none := WindowLight.new()
		none.setup(fixture.contexts[name].runs, {})
		check(none.lights.is_empty() and none.glass_area == 0.0, "%s: panes without a room give no light" % name)
		none.free()
	# Rooms by a rule of this test: lit, lit, dark along the villa's ground
	# floor, lit upstairs; the house's pair lit, its lone window half lit
	# and its end window dark.
	var lit_rooms := func(context: Dictionary, rooms: Dictionary) -> Array:
		var out: Array = context.runs.duplicate(true)
		for run in out:
			var given: Array = rooms[[int(run.level), glass(run).size()]]
			var k := 0
			for e in run.elements:
				if e.kind == "glass":
					e["room"] = given[k]
					k += 1
		return out
	var villa_rooms := {[0, 3]: [0.9, 0.7, 0.2], [1, 2]: [0.6, 0.6]}
	var house_rooms := {[0, 3]: [0.9, 0.9, 0.53], [0, 1]: [0.1]}
	var steps := {"rooms": [{"above": 0.52, "radiance": [0.2, 0.1, 0.05]}, {"above": 0.54, "radiance": [0.3, 0.15, 0.06]}]}
	var ws := WindowLight.profile(steps)
	check(WindowLight.radiance(0.5, ws) == Color(0, 0, 0) and is_equal_approx(WindowLight.radiance(0.53, ws).r, 0.2) and is_equal_approx(WindowLight.radiance(1.0, ws).r, 0.3), "a pane takes the last row it reaches")
	var villa_lit: Array = lit_rooms.call(fixture.contexts.villa, villa_rooms)
	var moved_lit: Array = lit_rooms.call(fixture.contexts.moved, villa_rooms)
	var house_lit: Array = lit_rooms.call(fixture.contexts.house, house_rooms)
	for run in villa_lit:
		var found := WindowLight.stretches(run, ws)
		check(found.size() == 1, "the villa's level %s has one lit stretch, found %d" % [run.level, found.size()])
		var at: Rect2 = found[0].at
		var panes := glass(run)
		if int(run.level) == 0:
			# Two lit panes and the joint between them; the dark third ends it.
			check(is_equal_approx(at.position.x, panes[0].u[0]) and is_equal_approx(at.end.x, panes[1].u[1]) and is_equal_approx(at.size.y, 2.1), "the stretch is the lit glass: %s" % at)
			check(is_equal_approx(found[0].glass, 2 * 2.0 * 2.1) and found[0].radiance.r < 0.3 and found[0].radiance.r > 0.29, "joints dilute the glass a little: %s" % found[0].radiance)
		check(WindowLight.stretches(run, WindowLight.profile(steps.merged({"levels": int(run.level)}))).is_empty(), "a storey above `levels` lights nothing")
	var front: Dictionary = house_lit.filter(func(r): return glass(r).size() == 3)[0]
	var apart := WindowLight.stretches(front, ws)
	check(apart.size() == 2 and apart[0].radiance.r > apart[1].radiance.r and is_equal_approx(apart[1].radiance.r, 0.2), "a wide pier parts two stretches and a half-lit room is dimmer: %s" % [apart])
	check(WindowLight.stretches(front, WindowLight.profile(steps.merged({"min_area": 3.0}))).size() == 1, "glass too small for a light is passed over")
	check(WindowLight.stretches(front, WindowLight.profile(steps.merged({"max_span": 2.0}))).size() == 3, "a stretch is no wider than the style allows")
	for kind in ["spot", "area"]:
		for context in [["villa", villa_lit, 2], ["house", house_lit, 2]]:
			var name: String = context[0]
			var spill := WindowLight.new()
			root.add_child(spill)
			spill.setup(context[1], steps.merged({"kind": kind}))
			check(spill.lights.size() == context[2] and spill.glass_area > 0.0, "%s %s: %d lights" % [name, kind, spill.lights.size()])
			spill.set_night(0.0)
			check(spill.lit() == 0, "%s %s: dark by day" % [name, kind])
			spill.set_night(0.5)
			var half: float = spill.lights[0].light_energy
			spill.set_night(1.0)
			check(spill.lit() == spill.lights.size() and half > 0.0 and is_equal_approx(spill.lights[0].light_energy, 2.0 * half), "%s %s: light follows the night level" % [name, kind])
			for light in spill.lights:
				# Every light stands on its own run, faces the way it does
				# and carries the flux of its glass.
				var owner: Dictionary = {}
				var here := Vector3.ZERO
				for run in context[1]:
					var inverse := Frames.frame_of(run).affine_inverse()
					var q: Vector3 = inverse * light.position
					if absf(q.z) < 0.5 and q.x > -0.01 and q.y > -0.01 and q.y < 2.5 and (inverse.basis * -light.basis.z).z > 0.999:
						owner = run
						here = q
				check(not owner.is_empty(), "%s %s: a light stands on no run" % [name, kind])
				if owner.is_empty():
					continue
				var s: Dictionary = WindowLight.stretches(owner, ws).filter(func(c): return c.at.has_point(Vector2(here.x, here.y)))[0]
				var peak: float = s.radiance.r
				check(here.distance_to(Vector3(s.at.get_center().x, s.at.get_center().y, here.z)) < 1e-3, "%s %s: the light is centred on its glass" % [name, kind])
				check(light.light_color.srgb_to_linear().is_equal_approx(Color(1.0, s.radiance.g / peak, s.radiance.b / peak)), "%s %s: the light has its room's colour" % [name, kind])
				check(not light.shadow_enabled and light.distance_fade_enabled and light.distance_fade_begin == ws.fade_begin, "%s %s: fades with distance, no shadow unless asked" % [name, kind])
				if kind == "area":
					var area := light as AreaLight3D
					check(area != null and area.area_size.is_equal_approx(s.at.size) and is_equal_approx(here.z, ws.offset) and is_equal_approx(area.light_energy, peak / PI), "%s: the rectangle is its glass, %s" % [name, area.area_size if area else null])
				else:
					var spot := light as SpotLight3D
					check(spot != null and is_equal_approx(here.z, -ws.set_back) and is_equal_approx(spot.light_energy, peak * s.at.get_area() / PI) and spot.spot_angle_attenuation == 1.0, "%s: a cosine lobe with the glass's flux" % name)
			spill.visible = false
			check(spill.lit() == 0, "%s %s: a hidden section lights nothing" % [name, kind])
			spill.free()
	# Shadows on request bring a spot out in front of its frame, and a
	# screen hung over the glass passes a share.
	var cast := WindowLight.new()
	cast.setup(villa_lit, steps.merged({"shadow_range": 12.0}))
	var open: Dictionary = villa_lit.filter(func(r): return int(r.level) == 0)[0]
	var first: Vector3 = Frames.frame_of(open).affine_inverse() * cast.lights.filter(func(l): return absf(l.position.y - (open.at[1] + 1.05)) < 0.01)[0].position
	check(cast.lights[0].shadow_enabled and cast.lights[0].distance_fade_shadow == 12.0 and is_equal_approx(first.z, ws.offset), "a shadow-casting light stands clear of the frame: %s" % first)
	cast.free()
	var hung: Array = villa_lit.duplicate(true)
	for run in hung:
		run["screened"] = true
	var plain := WindowLight.new()
	var veiled := WindowLight.new()
	plain.setup(villa_lit, steps)
	veiled.setup(hung, steps)
	plain.set_night(1.0)
	veiled.set_night(1.0)
	check(is_equal_approx(veiled.lights[0].light_energy, plain.lights[0].light_energy * ws.screened), "a screen passes its share")
	plain.free()
	veiled.free()
	# Moved and turned, the villa lights the same street somewhere else.
	var before := WindowLight.new()
	var after := WindowLight.new()
	before.setup(villa_lit, steps)
	after.setup(moved_lit, steps)
	check(before.lights.size() == after.lights.size() and absf(before.glass_area - after.glass_area) < 0.01, "the moved villa keeps its lights: %d and %d, %f and %f m2" % [before.lights.size(), after.lights.size(), before.glass_area, after.glass_area])
	var drift := 0.0
	var turn := 0.0
	for a in before.lights:
		var nearest := INF
		for b in after.lights:
			var d: float = (motion * a.position).distance_to(b.position)
			if d < nearest:
				nearest = d
				turn = (motion.basis * a.basis.z).angle_to(b.basis.z)
		drift = maxf(drift, nearest)
	check(drift < 2e-3 and turn < 1e-3, "the moved villa's lights are %f m and %f rad from where the villa's would be" % [drift, turn])
	before.free()
	after.free()
	check(WindowLight.burn(0.0, w) == 0.0 and WindowLight.burn(1.0, w) == 1.0 and is_equal_approx(WindowLight.burn(0.25, w), 0.25), "room lamps follow the glass in a line")


func _initialize():
	run.call_deferred()


func run():
	# Lights are counted where they show, which needs a running tree.
	await process_frame
	# Nothing in the module may reach outside Anka World or name a place.
	var shaders := 0
	for file in DirAccess.get_files_at(DIR):
		if file.ends_with(".uid") or file.ends_with(".import") or file.ends_with(".md"):
			continue
		var text := FileAccess.get_file_as_string(DIR + file)
		var at := text.find("res://")
		while at >= 0:
			check(text.substr(at).begins_with("res://addons/anka_world/"), file + " reaches outside the addon")
			at = text.find("res://", at + 6)
		check(text.to_lower().find("malibu") < 0, file + " names a place")
		if file.ends_with(".gdshader"):
			var shader: Shader = load(DIR + file)
			check(shader != null and not shader.get_shader_uniform_list().is_empty(), file + " does not parse")
			shaders += 1
	check(shaders == 2, "expected two shaders, found %d" % shaders)
	# A wall or glass shader of another game can include the two libraries.
	var wall := Shader.new()
	wall.code = "shader_type spatial;\n#include \"%swall.gdshaderinc\"\nuniform float seed;\nvoid fragment(){ vec4 place = vec4(UV, 6.0, 3.0); ALBEDO = vec3(anka_wall_joints(place, vec2(3.6, 3.2), 0.012) + anka_wall_runoff(place, seed) + anka_wall_foot(place.y, place.x, seed, 0.45)); }" % DIR
	check(wall.get_shader_uniform_list().size() == 1, "a wall shader cannot include the finish")
	var pane := Shader.new()
	pane.code = "shader_type spatial;\n#include \"%spane.gdshaderinc\"\nuniform float seed;\nvoid fragment(){ NORMAL = anka_pane_normal(NORMAL, TANGENT, BINORMAL, UV, seed); ALBEDO = anka_pane_view(vec3(0.5), vec3(0.2), 1.0, 0.7); }" % DIR
	check(pane.get_shader_uniform_list().size() == 1, "a glass shader cannot include the pane")

	# The kit: a block is six outward faces, fewer where told, none when flat.
	var kit := Kit.new()
	var turned := Transform3D(Basis(Vector3.UP, 0.8), Vector3(5, 1, -3))
	kit.block(turned, Vector3(0, 0, 0), Vector3(1, 2, 0.1), Color.WHITE)
	check(kit.solids == 1 and kit.triangles() == 12 and kit.points.size() == 24 and winds(kit), "a block is twelve outward triangles")
	kit.block(turned, Vector3(0, 0, 0), Vector3(1, 2, 0.1), Color.WHITE, Kit.LOW_Z | Kit.LOW_X)
	check(kit.triangles() == 20 and winds(kit), "skipped faces are left out")
	kit.block(turned, Vector3(0, 0, 0), Vector3(1, 0, 0.1), Color.WHITE)
	check(kit.solids == 2 and kit.triangles() == 20, "a flat block adds nothing")
	var sill := Kit.new()
	sill.block(Transform3D.IDENTITY, Vector3(0, 0, 0), Vector3(1, 0.05, 0.1), Color.WHITE, 0, 0.012)
	var low := INF
	var high := -INF
	for p in sill.points:
		if p.z > 0.09:
			high = maxf(high, p.y)
		else:
			low = minf(low if p.y > 0.04 else INF, p.y) if p.y > 0.04 else low
	check(is_equal_approx(high, 0.038) and is_equal_approx(low, 0.05) and winds(sill), "a sill falls to its outer edge: %f to %f" % [low, high])
	check(sill.mesh().get_surface_count() == 1 and Kit.new().is_empty(), "a kit packs one surface")

	var folder: String = (get_script() as Script).resource_path.get_base_dir()
	var fixture = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("architecture_fixture.json")))
	if not fixture is Dictionary or fixture.get("version") != 1:
		push_error("No architecture_fixture.json beside this test")
		quit(1)
		return
	var material := ShaderMaterial.new()
	material.shader = load(DIR + "frame.gdshader")
	var p := Frames.profile({})
	check(Frames.profile({"sight": 0.07}).sight == 0.07 and Frames.profile({"sight": 0.07}).head == p.head, "a style overrides what it names")

	# Two recipes: every pane is set in, framed on four sides and left open.
	for name in ["villa", "house"]:
		var context: Dictionary = fixture.contexts[name]
		var panes := 0
		for run in context.runs:
			var coarse := Kit.new()
			var fine := Kit.new()
			var framed := Frames.add_run(coarse, fine, run, p)
			var again := Kit.new()
			Frames.add_run(again, Kit.new(), run, p)
			check(coarse.points == again.points and coarse.colors == again.colors, "%s: the same run builds the same members" % name)
			check(framed == glass(run).size() and framed > 0, "%s: %d panes framed of %d" % [name, framed, glass(run).size()])
			panes += framed
			check(winds(coarse) and (fine.is_empty() or winds(fine)), "%s: members face outward" % name)
			var frame := Frames.frame_of(run)
			var found := faces(coarse, frame)
			var box := span(found)
			var back: float = minf(run.proud, p.depth_limit)
			check(absf(box.position.z + back) < 1e-4, "%s: members reach back to the band, %f against %f" % [name, box.position.z, -back])
			check(box.end.z >= p.projection - 1e-4 and box.end.z <= maxf(p.projection + p.nosing, 0.2), "%s: members stand %f proud" % [name, box.end.z])
			check(box.position.x >= run.band[0] - 1e-4 and box.end.x <= run.band[1] + 1e-4, "%s: members stay on their band" % name)
			for e in run.elements:
				var mid_u: float = (e.u[0] + e.u[1]) * 0.5
				var mid_v: float = (e.v[0] + e.v[1]) * 0.5
				var edge := 0.008 if e.kind == "glass" else -0.008
				# Left, right and head: a member stands proud of this element there.
				for point in [Vector2(e.u[0] - 0.008, mid_v), Vector2(e.u[1] + 0.008, mid_v), Vector2(mid_u, e.v[1] + 0.008)]:
					check(cover(found, point.x, point.y) >= e.out + 0.01, "%s: no member beside a %s at %s" % [name, e.kind, point])
				if e.kind != "glass":
					# A leaf stands on a threshold that reaches in front of it.
					check(cover(found, mid_u, e.v[0] - 0.01) >= e.out + p.threshold[1] - 1e-4, "%s: no threshold under the leaf" % name)
					continue
				check(cover(found, mid_u, e.v[0] - 0.008) >= p.projection + p.nosing - 1e-4, "%s: no sill under a pane" % name)
				# The glass itself is left clear, and the members lap its edge.
				for u in [0.2, 0.5, 0.8]:
					for v in [0.2, 0.5, 0.8]:
						check(cover(found, lerpf(e.u[0], e.u[1], u), lerpf(e.v[0], e.v[1], v)) == -INF, "%s: a member crosses the glass" % name)
				check(cover(found, e.u[0] + edge, mid_v) > 0.0 and cover(found, e.u[1] - edge, mid_v) > 0.0, "%s: the frame does not lap the glass" % name)
			# A dark band is bare metal, a light one paint in the band's colour.
			var band := Color(run.finish[0], run.finish[1], run.finish[2])
			var tint := coarse.colors[0]
			if band.get_luminance() > p.painted_above:
				check(tint.a == 0.0 and is_equal_approx(tint.r, band.r), "%s: a light band is painted" % name)
			else:
				check(tint.a == 1.0 and tint.get_luminance() < 0.25, "%s: a dark band is metal" % name)
			# Sliding panes: one stile and one pull each, inside the pane.
			var wide := glass(run).filter(func(e): return e.u[1] - e.u[0] >= p.slider_width and e.v[1] - e.v[0] >= p.slider_height)
			var all := Kit.new()
			Frames.add_run(Kit.new(), all, run, Frames.profile({"slider_share": 1.0}))
			var none := Kit.new()
			Frames.add_run(Kit.new(), none, run, Frames.profile({"slider_share": 0.0}))
			check(all.solids == 2 * wide.size() and none.is_empty() and fine.solids <= all.solids, "%s: %d fine parts for %d sliders" % [name, all.solids, wide.size()])
			if not all.is_empty():
				var fittings := span(faces(all, frame))
				check(fittings.position.z > -1e-4 and fittings.end.z < p.projection and fittings.position.x > wide[0].u[0] and fittings.end.x < wide[-1].u[1],
						"%s: stiles stand on the glass, behind the frame" % name)
			# A deeper profile only changes how far the same members stand out.
			var deep := Kit.new()
			Frames.add_run(deep, Kit.new(), run, Frames.profile({"projection": 0.09}))
			check(deep.solids == coarse.solids and is_equal_approx(span(faces(deep, frame)).end.z, maxf(0.09 + p.nosing, box.end.z)), "%s: a style sets the projection" % name)
			# Behind a hung screen the members stay back.
			var screened: Dictionary = run.duplicate()
			screened["screened"] = true
			var shy := Kit.new()
			Frames.add_run(shy, Kit.new(), screened, p)
			if run.elements.all(func(e): return e.kind == "glass"):
				check(span(faces(shy, frame)).end.z <= 0.012 + p.nosing + 1e-4, "%s: a screened run stays behind its screen" % name)

		var node := Frames.build(context.runs, {"range": 120.0}, material)
		check(node.get_meta("panes") == panes and node.get_meta("members") > 4 * context.runs.size(), "%s: %s panes, %s members" % [name, node.get_meta("panes"), node.get_meta("members")])
		var triangles := 0
		for child in node.get_children():
			var part := child as MeshInstance3D
			triangles += part.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX].size() / 3
			check(part.material_override == material and part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s: one material, no shadow" % name)
			check(part.visibility_range_end == (p.fine_range if str(part.name).begins_with("Fine") else 120.0), "%s: %s is drawn to %f" % [name, part.name, part.visibility_range_end])
		check(triangles == node.get_meta("triangles") and triangles > 0, "%s: %d triangles drawn, %s counted" % [name, triangles, node.get_meta("triangles")])
		node.free()

	# Moved and turned, the villa is the same villa somewhere else.
	var home: Dictionary = fixture.contexts.villa
	var away: Dictionary = fixture.contexts.moved
	var pivot := Vector3(away.pivot[0], away.pivot[1], away.pivot[2])
	var motion := Transform3D(Basis(Vector3.UP, away.turn), pivot + Vector3(away.shift[0], away.shift[1], away.shift[2])) * Transform3D(Basis.IDENTITY, -pivot)
	var by_height := func(a, b): return a.at[1] < b.at[1]
	var here: Array = home.runs.duplicate()
	var there: Array = away.runs.duplicate()
	here.sort_custom(by_height)
	there.sort_custom(by_height)
	check(here.size() == there.size() and here.size() == 2, "the moved villa keeps its runs")
	var worst := 0.0
	for i in here.size():
		var a := Kit.new()
		var b := Kit.new()
		Frames.add_run(a, Kit.new(), here[i], p)
		Frames.add_run(b, Kit.new(), there[i], p)
		check(a.points.size() == b.points.size() and a.indices == b.indices and a.colors == b.colors, "the moved villa keeps its members")
		for k in mini(a.points.size(), b.points.size()):
			worst = maxf(worst, (motion * a.points[k]).distance_to(b.points[k]))
	check(worst < 2e-3, "the moved villa's members are %f m from where the villa's would be" % worst)
	# Far apart, two runs are drawn as separate groups.
	var spread := Frames.build(here + there, {}, material)
	check(spread.get_child_count() >= 2 and spread.get_meta("panes") == 10, "runs group by where they stand")
	spread.free()

	# Entrance lights: one fitting a door, dark by day, each on by full night.
	var glow := ShaderMaterial.new()
	glow.shader = load(DIR + "fitting.gdshader")
	var style := EntryLights.profile({})
	for name in ["villa", "moved", "house"]:
		var doors: Array = fixture.contexts[name].doors
		check(doors.size() == 1, "%s has one way in" % name)
		for share in [0.0, 2.0]:
			var lights := EntryLights.new()
			root.add_child(lights)
			lights.setup(doors, {"away": share}, glow)
			check(lights.fittings == doors.size() and lights.lights.size() == (doors.size() if share == 0.0 else 0), "%s: a house that is away keeps its fitting and no light" % name)
			lights.set_night(0.0)
			check(lights.lit() == 0, "%s: dark by day" % name)
			lights.set_night(1.0)
			check(lights.lit() == lights.lights.size(), "%s: lit at night" % name)
			for light in lights.lights:
				var door: Dictionary = doors[0]
				var frame := Transform3D(Basis(Vector3.UP, door.yaw), Vector3(door.at[0], door.at[1], door.at[2]))
				var at: Vector3 = frame.affine_inverse() * light.position
				check(at.distance_to(Vector3(0, door.height - 0.12, 0.42)) < 1e-3, "%s: the light hangs in front of the leaf, %s" % [name, at])
				check(is_equal_approx(light.light_energy, style.energy) and not light.shadow_enabled and light.distance_fade_enabled and light.omni_range == style.reach, "%s: a shadowless light that fades with distance" % name)
				var housing := (lights.get_node("Fittings") as MeshInstance3D).mesh.get_aabb()
				var foot: Vector3 = frame.affine_inverse() * housing.get_center()
				check(foot.y > door.height and foot.z > -door.recess and foot.z < 0.1 and absf(foot.x) < 1e-3, "%s: the fitting sits on the band over the leaf, %s" % [name, foot])
			# A section that streams out takes its lights with it.
			lights.visible = false
			check(lights.lit() == 0, "%s: a hidden section burns nothing" % name)
			lights.free()
	var previous := 0.0
	for step in 21:
		var night := step / 20.0
		var early := EntryLights.burn(night, 0.0, style)
		var late := EntryLights.burn(night, 1.0, style)
		check(early >= late and early >= previous, "fittings come on in turn and stay on")
		previous = early
	check(EntryLights.burn(style.dusk[0], 0.0, style) == 0.0 and EntryLights.burn(style.dusk[1], 1.0, style) == 1.0, "all dark before dusk, all lit after it")
	check(EntryLights.in_use({"seed": 0.5}, style) and not EntryLights.in_use({"seed": 0.01}, style), "a share of houses is away")
	# A style can ask the lights near the viewer for shadows.
	var shaded := EntryLights.new()
	root.add_child(shaded)
	shaded.setup(fixture.contexts.villa.doors, {"away": 0.0, "shadow_range": 22.0}, glow)
	check(shaded.lights[0].shadow_enabled and shaded.lights[0].distance_fade_shadow == 22.0, "an entrance light casts shadows to the style's range")
	shaded.free()

	window_light(fixture, motion)

	if failed:
		quit(1)
		return
	print("Anka architecture passed")
	quit()
