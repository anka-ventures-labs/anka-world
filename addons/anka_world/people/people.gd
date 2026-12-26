extends RefCounted
## Makes people out of a library of parts (see tools/people).
##
##   var people := People.new("res://people", "game")
##   var mara := people.person({body = "mara", hair = "long", top = "sweater",
##       legs = "blue_jeans", feet = "trainers", hair_color = Color("2a1c14"),
##       dye = {top = Color("31456b")}, wear = ["glasses"]})
##   add_child(mara)
##   mara.play("Idle")
##
## The first person takes a moment: pictures, clips and meshes come from disk. A game that
## must not stop says beforehand who is coming, and waits or goes on meanwhile:
##
##   await people.prepare(look)
##   add_child(people.person(look))
##
## Anybody in the scene changes clothes, hair and colours where they are, whatever they do:
##
##   await people.change(mara, {top = "blouse", over = null, dye = {legs = Color.BLACK}})
##
## `like` starts from one of the library's own looks: people.person({like = "man", top = "shirt"}).

const Part := preload("res://addons/anka_world/people/part.gd")
const Person := preload("res://addons/anka_world/people/person.gd")
const Actor := preload("res://addons/anka_world/people/actor.gd")
const Hair := preload("res://addons/anka_world/people/hair.gd")
## From the skin outwards. An outer garment hides what it covers of an inner one.
const SLOTS := ["under", "feet", "legs", "top", "over", "bag"]
## Hidden skin starts this far inside a garment's edge, in millimetres.
const EDGE := 14
## The same for a shirt tucked into trousers, which gape when the wearer sits,
## and for all under an open coat, which one can see into.
const EDGE_TUCKED := 60
## Cloth and skin are fully drawn in this far inside a garment's edge.
const SOFT := 12
## An open coat stands off what is under it, so a collar beside its lapel is left alone this far in.
const FREE := 14
## How far cloth under cloth is drawn in, in metres.
const TUCK := 0.014

## What a description may say.
const WORDS := ["like", "body", "hair", "hair_color", "root_tone", "swing", "dye", "wear", "moves", "name", "seed"] + SLOTS

var folder: String
var version: String
var size: int
var _parts := {}
var _textures := {}
var _tones := {}
var _waiting := {}
## Whole descriptions that the library brings along, by name, for `like`.
var looks := {}
var _lock := Mutex.new()


## version is "close" or "game". The game version halves the pictures too.
func _init(library: String, which := "game") -> void:
	folder = library
	version = which
	size = 4096 if which == "close" else 2048
	# Made here, so that `prepare` never makes one while a frame asks for it.
	for kind in ["surface", "cloth", "card", "fringe"]: Person.shader(kind)
	var path := folder.path_join("textures/tones.json")
	if FileAccess.file_exists(path): _tones = JSON.parse_string(FileAccess.get_file_as_string(path))
	path = folder.path_join("looks.json")
	if FileAccess.file_exists(path): looks = JSON.parse_string(FileAccess.get_file_as_string(path))
	for look: Dictionary in looks.values():
		if look.has("hair_color"): look.hair_color = Color(look.hair_color)
		for slot in look.get("dye", {}): look.dye[slot] = Color(look.dye[slot])


## Names on offer: kind is "body", "garment", "hair" or "piece".
func names(kind: String) -> Array:
	var out := {}
	for file in DirAccess.get_files_at(folder.path_join(version)):
		if file.begins_with(kind + "."): out[file.get_slice(".", 1)] = true
	return out.keys()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		for ready in _waiting.values():
			for one in ready: one.free()


## Makes the person of this description without stopping the game; `person(look)` with the
## same description then hands them over. `grips` are the half thicknesses they
## will close a hand round, which otherwise takes some 20 ms the first time.
func prepare(look: Dictionary, grips: Array = []) -> void:
	look = _full(look)
	var job := Job.new()
	# Without a screen Godot draws with a stand-in that keeps its materials in lists no two threads
	# may touch at once: one run in ten ended in "wrong RID". There it is done here and now.
	if DisplayServer.get_name() == "headless":
		_prepare.call_deferred(look.duplicate(true), grips, job)
		await job.done
		return
	# A thread of its own: loading from one of the pool's hung now and then.
	var thread := Thread.new()
	thread.start(_prepare.bind(look.duplicate(true), grips, job), Thread.PRIORITY_LOW)
	await job.done
	thread.wait_to_finish()


class Job extends RefCounted:
	signal done


## The look with changes made to it. null takes a thing off, dyes are changed one by one, and
## `wear` is the whole new list. Another garment does not take over the last one's dye.
static func altered(look: Dictionary, by: Dictionary) -> Dictionary:
	var out := look.duplicate(true)
	var dyes: Dictionary = out.get("dye", {})
	for word in by:
		if word == "dye": continue
		if word in SLOTS and by[word] != out.get(word): dyes.erase(word)
		if word == "wear":
			for id in dyes.keys():
				if not id in SLOTS and not id in (by.wear if by.wear else []): dyes.erase(id)
		if by[word] == null: out.erase(word)
		else: out[word] = by[word].duplicate(true) if by[word] is Array else by[word]
	var fresh: Variant = by.get("dye", {})
	if fresh == null: dyes = {}
	else:
		for id in fresh:
			if fresh[id] == null: dyes.erase(id)
			else: dyes[id] = fresh[id]
	if dyes.is_empty(): out.erase("dye")
	else: out.dye = dyes
	return out


# A look that starts from one of the library's, written out in full.
func _full(look: Dictionary) -> Dictionary:
	if not look.has("like"): return look
	var by := look.duplicate(true)
	by.erase("like")
	if not looks.has(look.like):
		push_error("The library has no look \"%s\"" % look.like)
		return by
	return altered(looks[look.like], by)


## Gives somebody in the scene other clothes, hair, colours or things to wear. What they are
## doing, hold, look at and feel goes on. The new things are made in the background, and all
## of them change in one frame. True when they have it on; false when a later change overtook
## this one, or they have left. `who.dressed` is emitted too, for a place that binds its
## light to `who.materials()`. The body and its moves stay what they are.
func change(who: Actor, by: Dictionary) -> bool:
	for word in ["like", "body", "moves", "name", "seed"]:
		if by.has(word) and by[word] != who.wants.get(word):
			push_error("\"%s\" belongs to the person and cannot be changed on them" % word)
			return false
	var look := altered(who.wants, by)
	who.wants = look
	who.changes += 1
	var turn := who.changes
	if not _waiting.has(look): await prepare(look)
	var one := person(look)
	if one == null: return false
	var late := not is_instance_valid(who) or who.is_queued_for_deletion() or who.changes != turn
	if not late: who.take_clothes(one)
	one.free()
	return not late


func _prepare(look: Dictionary, grips: Array, job: Job) -> void:
	var one := _person(look)
	if one: _keep(one, look, grips)
	job.done.emit.call_deferred()


func _keep(one: Actor, look: Dictionary, grips: Array) -> void:
	for radius: float in grips:
		for side in ["Left", "Right"]: one._close(side, radius)
	_lock.lock()
	_waiting.get_or_add(look, []).append(one)
	_lock.unlock()


func part(id: String) -> Resource:
	_lock.lock()
	if not _parts.has(id):
		var path := folder.path_join(version).path_join(id + ".res")
		_parts[id] = ResourceLoader.load(path) if ResourceLoader.exists(path) else null
		if _parts[id] == null: push_error("No such part of a person: " + path)
	_lock.unlock()
	return _parts[id]


func texture(name: String) -> Texture2D:
	_lock.lock()
	if not _textures.has(name): _textures[name] = _picture(name)
	_lock.unlock()
	return _textures[name]


func _picture(name: String) -> Texture2D:
	var path := folder.path_join("textures/" + name + ".webp")
	var packed := folder.path_join(version).path_join("texture." + name + ".res")
	if ResourceLoader.exists(packed):
		var ready := ResourceLoader.load(packed) as Texture2D
		var file := FileAccess.open(path, FileAccess.READ)
		if ready and (file == null or int(ready.get_meta("source", 0)) == file.get_length()): return ready
		push_warning("%s was packed from another picture than %s. Run pack.gd again." % [packed, path])
	var out: Texture2D
	if ResourceLoader.exists(path):
		out = load(path)
	elif FileAccess.file_exists(path):
		var image := Image.load_from_file(path)
		# Single hairs do not survive being halved: the strands of a lock keep their size.
		var most := 4096 if name.contains("_ribbons") else size
		if image.get_width() > most: image.resize(most, most, Image.INTERPOLATE_LANCZOS)
		image.generate_mipmaps(name.ends_with("_normal"))
		out = ImageTexture.create_from_image(image)
	return out


func maps(name: String) -> Dictionary:
	var out := {}
	for map in ["albedo", "normal", "surface", "flow"]:
		var found := texture(name + "_" + map)
		if found: out[map] = found
	return out


## A person ready to be added to the scene. A garment that does not exist, or does not
## belong in that slot, is left out with an error. Without the body or its clips there is
## nobody: null.
func person(look: Dictionary) -> Actor:
	look = _full(look)
	_lock.lock()
	var ready: Array = _waiting.get(look, [])
	var one: Actor = ready.pop_back()
	if ready.is_empty(): _waiting.erase(look)
	_lock.unlock()
	return one if one else _person(look)


func _person(look: Dictionary) -> Actor:
	for word in look:
		if not word in WORDS: push_warning("A person's description does not know \"%s\"" % word)
	var body := part("body." + String(look.get("body", "")))
	var clips := part("clips." + String(look.get("moves", "f")))
	if body == null or clips == null: return null
	var out := Actor.new()
	out.wants = look.duplicate(true)
	out.name = look.get("name", String(look.body).capitalize())
	var rig := Skeleton3D.new()
	rig.name = "Skeleton3D"
	var skin := Skin.new()
	var about: Dictionary = body.about
	for i in about.bones.size():
		rig.add_bone(about.bones[i])
		var at := _vector(about.at[i])
		var up := int(about.parents[i])
		rig.set_bone_parent(i, up)
		rig.set_bone_rest(i, Transform3D(Basis.IDENTITY, at - (_vector(about.at[up]) if up >= 0 else Vector3.ZERO)))
		skin.add_named_bind(about.bones[i], Transform3D(Basis.IDENTITY, -at))
	rig.reset_bone_poses()
	rig.motion_scale = about.at[0][1]
	out.add_child(rig)

	var dyes: Dictionary = look.get("dye", {})
	var worn := {}
	for slot in SLOTS:
		if not look.has(slot): continue
		var garment := part("garment.%s.%s" % [look[slot], look.body])
		if garment and garment.about.get("slot", slot) != slot: push_error("%s goes in the slot \"%s\", not \"%s\"" % [look[slot], garment.about.slot, slot])
		elif garment: worn[slot] = garment
	for id in dyes:
		if not id in worn and not id in look.get("wear", []): push_warning("Nothing worn to dye: \"%s\"" % id)
	# The made-up cloth above a waistband closes the gap under a loose top. Without
	# a top it is left off, and then it must not hide what lies under it either.
	var low: bool = worn.has("legs") and not worn.has("top") and worn.legs.surfaces.has("band")
	var hides := {}
	for slot in worn:
		var garment: Resource = worn[slot]
		hides[slot] = [garment.cover, garment.rim, EDGE_TUCKED if slot == "over" else EDGE, FREE if slot == "over" else 0]
		if slot == "legs" and low and not garment.cover_low.is_empty(): hides[slot] = [garment.cover_low, garment.rim_low, EDGE, 0]
	var every := PackedInt32Array(range(int(about.get("vertices", 0))))
	var skin_gone := _hidden(every, hides.values()) if not hides.is_empty() else PackedByteArray()
	for id in body.surfaces:
		var hidden := PackedByteArray()
		if body.ids.has(id): hidden = _hidden(body.ids[id], hides.values())
		var kind: String = {"lashes": "card", "mouth": "cloth"}.get(id, "surface")          # a mouth is seen from both sides
		var iris := Vector4(about.iris[0], about.iris[1], about.iris[2], about.iris[3]) if id == "eyes" else Vector4.ZERO
		var material := _material(kind, about.textures.get(id, ""), iris)
		if look.has("hair_color") and id == "head": _dye(material, look.hair_color, look.get("root_tone", 0.02))
		_add(out, rig, skin, id, body.surfaces[id], material, hidden)
	for slot in worn:
		var garment: Resource = worn[slot]
		var over := []
		for other in worn:
			if SLOTS.find(other) > SLOTS.find(slot): over.append(hides[other])
		var gone := _hidden(garment.ids.cloth, over, EDGE_TUCKED if slot == "under" else EDGE)
		_spare(gone, garment, garment.ids.cloth, skin_gone)
		var material := _material("cloth", garment.about.textures.cloth)
		if dyes.has(slot):
			# A dye goes over the cloth without the light it was captured in, where that is known.
			var tone: String = garment.about.textures.cloth
			var plain := texture(tone + "_plain_albedo")
			if plain:
				material.set_shader_parameter("texture_albedo", plain)
				tone += "_plain"
			_dye(material, dyes[slot], _tones.get(tone, 0.2))
		_add(out, rig, skin, slot, _over(garment, worn.values()), material, gone, garment.out)
		if garment.surfaces.has("band") and not low:
			gone = _hidden(garment.ids.band, over)
			_spare(gone, garment, garment.ids.band, skin_gone)
			_add(out, rig, skin, slot + "_band", garment.surfaces.band, material, gone)
		out.lift = maxf(out.lift, garment.about.get("lift", 0.0))
		if slot == "feet": out.tread = _tread(garment.surfaces.cloth.arrays, about.bones)
		out.under = maxf(out.under, garment.about.get("under", 0.0))
	if look.has("hair"):
		var hair := part("hair.%s.%s" % [look.hair, look.body])
		if hair: style(out, rig, skin, hair, look)
	for id in look.get("wear", []):
		var piece := part("piece.%s.%s" % [id, look.body])
		if piece and not _buried(piece, hides.values()): out.wear(id, piece, _piece(piece, dyes.get(id)))
	out.flesh = body.surfaces.body.arrays
	out.setup(about, clips)
	if look.has("seed"): out.seeded(int(look.seed))
	return out


## A strap runs over whatever is worn, as far off the skin as that lies.
static func _over(garment: Resource, worn: Array) -> Dictionary:
	if garment.out.is_empty() or garment.about.slot != "bag": return garment.surfaces.cloth
	var out: Dictionary = garment.surfaces.cloth.duplicate()
	out.arrays = out.arrays.duplicate()
	var places: PackedVector3Array = out.arrays[Mesh.ARRAY_VERTEX].duplicate()
	var ids: PackedInt32Array = garment.ids.cloth
	for v in places.size():
		var room := 0
		for other in worn:
			if not other.off.is_empty(): room = maxi(room, other.off[ids[v]])
		places[v] += garment.out[v] * room * 0.00025
	out.arrays[Mesh.ARRAY_VERTEX] = places
	return out


## A watch under a long cuff is not seen, and would only stick out through it.
static func _buried(piece: Resource, hides: Array) -> bool:
	var on: Array = piece.about.get("on", [])
	if on.is_empty(): return false
	var under := 0
	for v in on:
		if hides.any(func(pair): return pair[0][v] and pair[1][v] > 4): under += 1
	return under > on.size() * 0.5


## Puts a hairstyle on. Both of its layers are cut out along the strands.
func style(out: Node3D, rig: Skeleton3D, skin: Skin, hair: Resource, look: Dictionary) -> void:
	var strands: Array[ShaderMaterial] = []
	for id in hair.surfaces:
		var name: String = hair.about.textures[id]
		var material := _material("card", name)
		for layer in [material, material.next_pass]:
			layer.set_shader_parameter("grown", true)
			layer.set_shader_parameter("loose", hair.about.get("loose", 0.0))
			strands.append(layer)
		if look.has("hair_color"): _dye(material, look.hair_color, _tones.get(name, 0.05))
		var under := _pressed(hair.surfaces[id], look)
		_add(out, rig, skin, id, under[0], material, under[1])
	if hair.about.get("swings", false):
		var trail := Hair.new()
		trail.name = "Hair"
		trail.rig = rig
		trail.materials = strands
		trail.on = look.get("swing", true)
		out.add_child(trail)


## The worn sole from heel to tip, by side: [place at rest, share of the toes].
static func _tread(arrays: Array, bones: Array) -> Dictionary:
	var out := {}
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var on: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var each := on.size() / at.size()
	var low := INF
	for p in at: low = minf(low, p.y)
	for side: String in ["Left", "Right"]:
		var foot := bones.find(side + "Foot")
		var toes := bones.find(side + "Toes")
		var lowest := {}            # one point for every 8 mm of length and 2 cm of width
		for v in at.size():
			if at[v].y > low + 0.05: continue           # boots are captured in mid step, their tips stand 2 cm up
			var share := {foot: 0.0, toes: 0.0}
			for k in each:
				if share.has(on[v * each + k]): share[on[v * each + k]] += weights[v * each + k]
			if share[foot] + share[toes] < 0.9: continue
			var row := Vector2i(floori(at[v].x / 0.02), floori(at[v].z / 0.008))
			if not lowest.has(row) or at[v].y < lowest[row][0].y: lowest[row] = [at[v], share[toes] / (share[foot] + share[toes])]
		out[side] = lowest.values()
	return out


## Hair under a cap is left out, and hair below its rim lies flat enough to
## come out from under it. The cap says how high it stands over the head in
## every direction: rings from its rim to the top, and how far down the rim
## runs. Returns the surface and what is hidden of it.
func _pressed(from: Dictionary, look: Dictionary) -> Array:
	var out := PackedByteArray()
	for id in look.get("wear", []):
		var piece := part("piece.%s.%s" % [id, look.body])
		if piece == null or not piece.about.has("dome"): continue
		var at := _vector(piece.about.dome[0])
		var rings: Array = piece.about.dome[1]
		var low: Array = piece.about.dome[2]
		from = from.duplicate()
		from.arrays = from.arrays.duplicate()
		var places: PackedVector3Array = from.arrays[Mesh.ARRAY_VERTEX].duplicate()
		out.resize(places.size())
		for v in places.size():
			var d := places[v] - at
			var way := roundi(fposmod(atan2(d.x, d.z), TAU) / TAU * (low.size() - 1))
			var up := asin(clampf(d.normalized().y, -1.0, 1.0))
			var ring: float = (up - low[way]) / (PI / 2 - low[way]) * (rings.size() - 1)
			if ring >= 0.0:
				var inside: float = rings[mini(roundi(ring), rings.size() - 1)][way]
				if d.length() < inside + 0.05: out[v] = 1
				if out[v] and d.length() > inside - 0.004: places[v] = at + d.normalized() * (inside - 0.004)
				continue
			# Pressed in by the rim, at most two centimetres, and free again a hand below it.
			var below: float = maxf(sin(low[way]) * rings[0][way] - d.y, 0.0)
			var wide := Vector2(d.x, d.z).length()
			var most: float = maxf(rings[0][way] * cos(low[way]) + 0.002 + below * 0.3, wide - 0.022)
			if wide > most: places[v] = at + d * lerpf(most / wide, 1.0, smoothstep(0.03, 0.13, below)) * Vector3(1, 0, 1) + Vector3(0, d.y, 0)
		from.arrays[Mesh.ARRAY_VERTEX] = places
	return [from, out]


## Per vertex: 0 bare, 1 under cloth and gone, from 2 under the edge of the cloth
## and drawn in: the more so the further inside, all the way at SOFT, so that a
## collar half under a lapel keeps its line.
## `hides` holds what each garment covers, how far that lies from its edges, and
## how far inside them hiding may start, and how far drawing in.
static func _hidden(ids: PackedInt32Array, hides: Array, edge := EDGE) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(ids.size())
	for pair in hides:
		var cover: PackedByteArray = pair[0]
		var rim: PackedByteArray = pair[1]
		var free: int = pair[3] if pair.size() > 3 else 0
		for v in ids.size():
			if cover[ids[v]] and out[v] != 1: out[v] = 1 if rim[ids[v]] > maxi(edge, pair[2]) else maxi(out[v], 2 + clampi(rim[ids[v]] - free, 0, SOFT))
	return out


## Cloth over bare skin, such as a collar under a lapel, is drawn in no further
## than it lies off that skin. Where the skin is gone it may go all the way.
static func _spare(gone: PackedByteArray, garment: Resource, ids: PackedInt32Array, skin_gone: PackedByteArray) -> void:
	if garment.off.is_empty() or skin_gone.is_empty(): return
	for v in gone.size():
		var on: int = ids[v]
		if gone[v] < 2 or skin_gone[on] == 1: continue
		var room := maxf(garment.off[on] * 0.00025 - 0.002, 0.0) / TUCK
		gone[v] = mini(gone[v], 2 + int(room * SOFT))


func _material(kind: String, name: String, iris := Vector4.ZERO) -> ShaderMaterial:
	var out := Person.material(kind == "card", maps(name), iris)
	if kind == "cloth": out.shader = Person.shader("cloth")
	# Cloth under cloth gives way further than skin does.
	out.set_shader_parameter("tuck", TUCK if kind == "cloth" else 0.004)
	if out.next_pass: out.next_pass.set_shader_parameter("tuck", 0.0)
	return out


static func _dye(material: Material, color: Color, tone: float) -> void:
	while material:
		material.set_shader_parameter("dye", Color(color.r, color.g, color.b, 1.0))
		material.set_shader_parameter("dye_from", tone)
		material = material.next_pass


func _piece(piece: Resource, color: Variant) -> Dictionary:
	var out := {}
	for id in piece.surfaces:
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, piece.surfaces[id].arrays)
		var how: Dictionary = piece.about.materials[id]
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(how.color)
		if color is Color and how.get("dye", false): material.albedo_color = color
		material.roughness = how.get("rough", 0.6)
		material.metallic = how.get("metal", 0.0)
		if how.has("alpha"):
			material.albedo_color.a = how.alpha
			material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		mesh.surface_set_material(0, material)
		out[id] = mesh
	return out


static func _add(out: Node3D, rig: Skeleton3D, skin: Skin, id: String, from: Dictionary, material: Material, hidden: PackedByteArray, out_of := PackedVector3Array()) -> void:
	var arrays: Array = from.arrays.duplicate()
	var lods: Dictionary = from.lods
	if hidden.size() > 0:
		arrays[Mesh.ARRAY_INDEX] = _seen(arrays[Mesh.ARRAY_INDEX], hidden)
		if arrays[Mesh.ARRAY_INDEX].is_empty(): return
		var kept := {}
		for edge in lods:
			var index := _seen(lods[edge], hidden)
			if not index.is_empty(): kept[edge] = index
		lods = kept
		var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR].duplicate()
		for v in hidden.size():
			if hidden[v]: colors[v].a = 1.0 if hidden[v] == 1 else (hidden[v] - 2) / float(SOFT)
		if out_of.size() == hidden.size():
			# Moved here and not by the shader, which only knows the normal.
			var places: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX].duplicate()
			for v in hidden.size():
				places[v] -= out_of[v] * TUCK * colors[v].a
				colors[v].a = 0.0
			arrays[Mesh.ARRAY_VERTEX] = places
		arrays[Mesh.ARRAY_COLOR] = colors
	var mesh := ArrayMesh.new()
	var shapes: Array[Array] = []
	if not from.shapes.is_empty():
		# Whole shapes, not differences: a packed normal cannot be zero, and a wrong
		# one turned the face from the light with every expression.
		mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
		for name in from.shapes:
			mesh.add_blend_shape(name)
			shapes.append(_moved(arrays, from.shapes[name]))
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, shapes, lods)
	mesh.surface_set_material(0, material)
	var node := MeshInstance3D.new()
	node.name = id.capitalize()
	node.mesh = mesh
	node.skin = skin
	node.set_meta("made", true)
	rig.add_child(node)
	node.skeleton = NodePath("..")
	if id in ["lashes", "mouth"]: node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## A surface with its vertices moved, and its normals turned as the triangles turn.
static func _moved(arrays: Array, by: PackedVector3Array) -> Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL].duplicate()
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var to := PackedVector3Array()
	to.resize(at.size())
	var stirs := PackedByteArray()
	stirs.resize(at.size())
	for v in at.size():
		to[v] = at[v] + by[v]
		stirs[v] = 1 if by[v].length_squared() > 1e-10 else 0
	var before := PackedVector3Array()
	before.resize(at.size())
	var after := before.duplicate()
	for t in range(0, index.size(), 3):
		var a := index[t]
		var b := index[t + 1]
		var c := index[t + 2]
		if not (stirs[a] or stirs[b] or stirs[c]): continue
		var old := (at[c] - at[a]).cross(at[b] - at[a])
		var new := (to[c] - to[a]).cross(to[b] - to[a])
		for v: int in [a, b, c]:
			before[v] += old
			after[v] += new
	for v in at.size():
		if before[v] == after[v]: continue
		var was := before[v].normalized()
		var now := after[v].normalized()
		if not (was.is_normalized() and now.is_normalized()): continue
		# Skin that was folded away, as an eyelid is, turns right over: no one turn
		# leads there. And a normal may already be laid for where the skin ends up.
		if was.dot(now) < 0.4 or normals[v].dot(now) > normals[v].dot(was) + 0.1: normals[v] = now
		else: normals[v] = (Quaternion(was, now) * normals[v]).normalized()
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = to
	out[Mesh.ARRAY_NORMAL] = normals
	out[Mesh.ARRAY_TANGENT] = arrays[Mesh.ARRAY_TANGENT]
	return out


static func _seen(index: PackedInt32Array, hidden: PackedByteArray) -> PackedInt32Array:
	var out := PackedInt32Array()
	for t in range(0, index.size(), 3):
		if hidden[index[t]] != 1 or hidden[index[t + 1]] != 1 or hidden[index[t + 2]] != 1:
			out.append(index[t])
			out.append(index[t + 1])
			out.append(index[t + 2])
	return out


static func _vector(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])
